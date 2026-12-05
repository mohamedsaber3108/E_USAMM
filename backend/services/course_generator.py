"""
AI-Powered Course & Bundle Generator
Integrates with Masar AI to automatically create comprehensive courses and bundles.

Moved from api/ai/course_generator.py — this is a service, not a Django app.
"""
import anthropic
from django.conf import settings
from api.courses.models import Course, Card, CourseBundle, CourseCategory
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.utils.text import slugify
import json
import logging

from services.pii_masking import mask_pii

logger = logging.getLogger(__name__)
User = get_user_model()

COURSE_GENERATION_PROMPT = """You are an expert educational content creator. Generate a comprehensive professional course with 30+ cards.

CRITICAL REQUIREMENTS:
- Minimum 30 cards (can be up to 40 for complex topics)
- Card types distribution:
  * 50% knowledge cards (k1, k2, k3...) - detailed explanations
  * 25% quiz cards (q1, q2, q3...) - 4 options each
  * 15% action cards (a1, a2, a3...) - practical exercises
  * 7% discussion cards (d1, d2...) - reflection prompts
  * 3% power cards (p1) - peer review/challenge cards

- Each knowledge card MUST have:
  * title: Clear, specific title
  * content: Hook paragraph (2-3 sentences)
  * details object with:
    - explanation: 3-4 paragraphs of detailed content with examples
    - example: Real-world example with specifics (companies, numbers, code if applicable)
    - whyItMatters: Why this matters professionally
  * points: 10
  * order: sequential number
  * is_preview: true for first card only

- Quiz cards MUST have:
  * 4 plausible options
  * correctAnswer: 0-indexed integer
  * explanation: Why correct answer is right and others are wrong (2-3 sentences)
  * points: 15

- Action cards MUST have:
  * timeLimit: e.g., "20 minutes"
  * expectedOutput: Specific deliverable description
  * instructorTip: Guidance for completion
  * points: 20-25

- Discussion cards:
  * discussionGoal: Learning objective
  * followUp: Secondary question
  * points: 15

- Power cards:
  * usageRule: How/when to use
  * learningEffect: Educational benefit
  * points: 0

CONTENT QUALITY STANDARDS:
- Professional grade - content worth paying for
- No gaps in topic coverage - comprehensive progression
- Real examples with specifics (company names, numbers, actual code)
- Practical, applicable knowledge
- Each card standalone valuable

TOPIC PROGRESSION:
- Start with fundamentals
- Build complexity gradually
- Include both theory and practice
- End with integration/capstone concepts

Return ONLY valid JSON (no markdown, no explanation) in this exact structure:
{{
  "course": {{
    "title": "...",
    "slug": "...",
    "subtitle": "...",
    "description": "3-4 sentences describing the course value proposition",
    "category_slug": "one of: web-development, data-science, digital-marketing, ui-ux-design, entrepreneurship, leadership, productivity, communication",
    "difficulty": "beginner | intermediate | advanced",
    "pricing_type": "one_time",
    "price": "49.00-99.00 based on complexity",
    "duration_hours": "8-20",
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": ["outcome 1", "outcome 2", "outcome 3", "outcome 4", "outcome 5", "outcome 6"],
    "status": "published",
    "is_featured": true
  }},
  "cards": [
    {{
      "card_id": "k1",
      "card_type": "knowledge",
      "title": "...",
      "content": "...",
      "details": {{
        "explanation": "...",
        "example": "...",
        "whyItMatters": "..."
      }},
      "points": 10,
      "order": 1,
      "is_preview": true
    }}
  ]
}}

TOPIC TO GENERATE: {topic}

ADDITIONAL REQUIREMENTS: {requirements}"""


BUNDLE_GENERATION_PROMPT = """You are an expert curriculum designer. Generate a comprehensive learning bundle.

Create a JSON response with this structure:
{{
  "bundle": {{
    "title": "Bundle title",
    "title_ar": "Arabic translation",
    "description": "2-3 sentences about what this bundle achieves",
    "description_ar": "Arabic translation",
    "domain": "one of: programming, ai, cybersecurity, business, marketing, uiux, data-analysis",
    "domain_ar": "Arabic translation",
    "learning_outcomes": ["outcome 1", "outcome 2", "outcome 3", "outcome 4"],
    "learning_outcomes_ar": ["Arabic outcome 1", "Arabic outcome 2", "Arabic outcome 3", "Arabic outcome 4"],
    "estimated_hours": "total hours for all courses",
    "is_official": true,
    "course_titles": ["Exact title of course 1", "Exact title of course 2", "Exact title of course 3"]
  }}
}}

REQUIREMENTS:
- Include 3-6 courses that form a coherent learning path
- Courses should progress from foundational to advanced
- Domain must match course topics
- Estimated hours = sum of course durations
- Use actual course titles from the database (will be matched)

BUNDLE TOPIC: {topic}

EXISTING COURSES TO CONSIDER: {course_titles}"""


class CourseGenerator:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.instructor = User.objects.filter(is_superuser=True).first() or User.objects.first()

    def generate_course(self, topic: str, requirements: str = "", category_slug: str = None):
        """
        Generate a complete course with 30+ cards using Claude AI.

        Args:
            topic: Course topic (e.g., "Cybersecurity Fundamentals")
            requirements: Additional requirements or constraints
            category_slug: Specific category, if desired

        Returns:
            Course object or None if generation fails
        """
        try:
            prompt = COURSE_GENERATION_PROMPT.format(
                topic=topic,
                requirements=requirements or "No additional requirements"
            )

            message = self.client.messages.create(
                model="claude-opus-4",
                max_tokens=16000,
                temperature=0.7,
                messages=[{"role": "user", "content": mask_pii(prompt)}]  # T-05b
            )

            response_text = message.content[0].text.strip()

            # Remove markdown code fences if present
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
                response_text = response_text.strip()

            data = json.loads(response_text)
            course_data = data["course"]
            cards_data = data["cards"]

            # Validate minimum cards
            if len(cards_data) < 30:
                raise ValueError(f"Generated only {len(cards_data)} cards, minimum is 30")

            # Get or create category
            cat_slug = category_slug or course_data.pop("category_slug")
            category = (
                CourseCategory.objects.filter(slug=cat_slug).first()
                or CourseCategory.objects.filter(parent__isnull=False).first()
            )

            # Check if course already exists
            slug = course_data.get("slug") or slugify(course_data["title"])
            if Course.objects.filter(slug=slug).exists():
                return Course.objects.get(slug=slug)

            # Always create as draft with no published_at: there is no live window.
            # The model may ask for "published"; that is decided by the gate below.
            wants_publish = course_data.get("status") == "published"
            course = Course.objects.create(
                **{k: v for k, v in course_data.items() if k not in ("status", "published_at", "slug")},
                status="draft",
                slug=slug,
                category=category,
                instructor=self.instructor,
            )

            # Create cards
            Card.objects.bulk_create([
                Card(
                    course=course,
                    **{k: v for k, v in card.items() if k != "is_preview"},
                    is_preview=card.get("is_preview", False),
                    is_active=True,
                )
                for card in cards_data
            ])

            # Calculate totals
            course.calculate_totals()

            # The model output may ask for status "published": keep it only if the gate passes.
            if wants_publish:
                from services.quality_assurance_service import PublishBlocked, ensure_publishable
                try:
                    ensure_publishable(course)
                    course.status = "published"
                    course.published_at = timezone.now()
                    course.save(update_fields=["status", "published_at"])
                except PublishBlocked as blocked:
                    logger.warning("Quality gate blocked publishing, course %s stays draft: %s",
                                   course.pk, blocked.blocking_issues)

            return course

        except Exception:
            logger.error("Error generating course", exc_info=True)
            return None

    def generate_bundle(self, topic: str, course_titles: list = None):
        """
        Generate a course bundle with 3-6 courses.

        Args:
            topic: Bundle topic (e.g., "Full Stack Web Development")
            course_titles: List of existing course titles to include, or None to auto-select

        Returns:
            CourseBundle object or None if generation fails
        """
        try:
            # Get all published courses if no specific titles provided
            if not course_titles:
                course_titles = list(
                    Course.objects.filter(status="published").values_list("title", flat=True)[:50]
                )

            prompt = BUNDLE_GENERATION_PROMPT.format(
                topic=topic,
                course_titles=json.dumps(course_titles)
            )

            message = self.client.messages.create(
                model="claude-opus-4",
                max_tokens=4000,
                temperature=0.7,
                messages=[{"role": "user", "content": mask_pii(prompt)}]  # T-05b
            )

            response_text = message.content[0].text.strip()

            # Remove markdown code fences
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
                response_text = response_text.strip()

            data = json.loads(response_text)
            bundle_data = data["bundle"]

            # Extract course titles
            course_titles_to_add = bundle_data.pop("course_titles", [])

            # Create bundle
            bundle = CourseBundle.objects.create(**bundle_data)

            # Add courses
            courses = Course.objects.filter(title__in=course_titles_to_add, status="published")
            bundle.courses.set(courses)

            return bundle

        except Exception as e:
            print(f"Error generating bundle: {e}")
            return None


# Convenience functions for views/management commands
def create_course_from_topic(topic: str, requirements: str = "", category_slug: str = None):
    """
    Create a complete course from a topic description.
    Usage: create_course_from_topic("Advanced React Patterns", "Focus on hooks and performance")
    """
    generator = CourseGenerator()
    return generator.generate_course(topic, requirements, category_slug)


def create_bundle_from_topic(topic: str, course_titles: list = None):
    """
    Create a bundle from a topic description.
    Usage: create_bundle_from_topic("Data Science Career Path")
    """
    generator = CourseGenerator()
    return generator.generate_bundle(topic, course_titles)
