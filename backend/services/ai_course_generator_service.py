"""
AI-Powered Course Generator Service

This service generates complete professional courses with:
- Full course details (title, description, learning outcomes)
- 20-30 educational cards (knowledge, quiz, action)
- Arabic & English translations
- Professional content quality
- Smart categorization
"""

import logging
import uuid
import json
from typing import Dict, List, Optional
from django.utils.text import slugify

logger = logging.getLogger(__name__)


class AICourseGeneratorService:
    """
    Generates complete professional courses using AI.

    Takes minimal input (name + description) and produces:
    - Complete course metadata
    - 20-30 cards with professional content
    - Arabic translations
    - Learning outcomes, prerequisites
    """

    def __init__(self):
        """Initialize the AI course generator."""
        self.min_cards = 20
        self.max_cards = 30

    def generate_course(
        self,
        title: str,
        description: str,
        instructor_email: str = "admin@usamif.com",
        difficulty: str = "beginner",
        language: str = "en",
    ) -> Dict:
        """
        Generate a complete course from title and description.

        Args:
            title: Course title
            description: Brief course description
            instructor_email: Email of instructor to assign
            difficulty: beginner, intermediate, or advanced
            language: Primary language (en or ar)

        Returns:
            Dict with course data and cards ready for database insertion
        """
        logger.info(f"Generating course: {title}")

        # Generate course metadata
        course_data = self._generate_course_metadata(
            title, description, difficulty, language
        )

        # Generate cards
        cards = self._generate_cards(title, description, difficulty, language)

        # Get instructor
        instructor = self._get_instructor(instructor_email)

        # Get category
        category = self._determine_category(title, description)

        return {
            "course": course_data,
            "cards": cards,
            "instructor": instructor,
            "category": category,
        }

    def _generate_course_metadata(
        self, title: str, description: str, difficulty: str, language: str
    ) -> Dict:
        """Generate complete course metadata."""

        # Use AI service to generate comprehensive course details
        from services.ai_service import AIService

        ai_service = AIService()

        prompt = f"""Generate complete course metadata for a {difficulty} level course.

Course Title: {title}
Brief Description: {description}

Generate:
1. Extended description (150-200 words, professional, engaging)
2. Arabic title translation
3. Arabic description translation
4. 5-7 specific learning outcomes
5. Prerequisites (3-5 items)
6. Estimated duration in hours
7. Subtitle (one engaging sentence)

Return as JSON with keys: description, title_ar, description_ar, learning_outcomes, prerequisites, duration_hours, subtitle"""

        try:
            response = ai_service.coach_respond(
                prompt=prompt,
                                max_tokens=1500,
            )

            # Parse JSON response
            metadata = json.loads(response)

            # Add additional fields
            metadata.update({
                "title": title,
                "slug": slugify(title),
                "difficulty": difficulty,
                "pricing_type": "free",
                "status": "draft",
                "language": language,
            })

            return metadata

        except Exception as e:
            logger.error(f"Error generating metadata: {e}")
            # Fallback to basic metadata
            return {
                "title": title,
                "title_ar": title,  # Will need manual translation
                "slug": slugify(title),
                "description": description,
                "description_ar": description,
                "subtitle": f"Learn {title}",
                "difficulty": difficulty,
                "duration_hours": 10,
                "pricing_type": "free",
                "status": "draft",
                "language": language,
                "learning_outcomes": [f"Understand {title}"],
                "prerequisites": ["Basic knowledge"],
            }

    def _generate_cards(
        self, title: str, description: str, difficulty: str, language: str
    ) -> List[Dict]:
        """Generate 20-30 educational cards for the course."""

        from services.ai_service import AIService

        ai_service = AIService()

        prompt = f"""Generate 25 educational cards for a {difficulty} level course: "{title}"

Course Description: {description}

Create a mix of:
- 15 Knowledge cards (explanatory content)
- 7 Quiz cards (multiple choice with 4 options)
- 3 Action cards (practical exercises)

For each card, provide:
1. Title (clear, specific)
2. Card type (knowledge, quiz, or action)
3. Content (detailed explanation, question, or exercise)
4. For quizzes: 4 options and correct answer index (0-3)
5. Points value (10-30 based on complexity)
6. Arabic translations for title and content

Return as JSON array with structure:
[
  {{
    "card_type": "knowledge|quiz|action",
    "title": "...",
    "title_ar": "...",
    "content": "...",
    "content_ar": "...",
    "points": 20,
    "quiz_options": ["opt1", "opt2", "opt3", "opt4"],  // for quiz only
    "quiz_options_ar": ["..."],  // for quiz only
    "correct_answer": 0  // for quiz only
  }}
]

Make content professional, educational, and progressive in difficulty."""

        try:
            response = ai_service.coach_respond(
                prompt=prompt,
                                max_tokens=8000,
            )

            # Parse JSON response
            cards = json.loads(response)

            # Ensure we have 20-30 cards
            if len(cards) < self.min_cards:
                logger.warning(f"Only {len(cards)} cards generated, expected {self.min_cards}")
            elif len(cards) > self.max_cards:
                cards = cards[:self.max_cards]

            # Add order and format details
            for idx, card in enumerate(cards):
                card["order"] = idx + 1
                card["is_preview"] = idx < 3  # First 3 cards are preview

                # Format quiz details if quiz card
                if card["card_type"] == "quiz":
                    card["details"] = {
                        "question": card.get("content", ""),
                        "question_ar": card.get("content_ar", ""),
                        "options": card.get("quiz_options", []),
                        "options_ar": card.get("quiz_options_ar", []),
                        "correct_answer": card.get("correct_answer", 0),
                    }

                # Format action card details
                elif card["card_type"] == "action":
                    card["details"] = {
                        "prompt": card.get("content", ""),
                        "prompt_ar": card.get("content_ar", ""),
                        "example": "Complete the exercise and reflect on your learning.",
                    }

            return cards

        except Exception as e:
            logger.error(f"Error generating cards: {e}")
            # Fallback to basic cards
            return self._generate_fallback_cards(title, description)

    def _generate_fallback_cards(self, title: str, description: str) -> List[Dict]:
        """Generate basic fallback cards if AI generation fails."""
        cards = []

        # Create 20 basic cards
        for i in range(20):
            card_type = "knowledge" if i < 15 else "quiz" if i < 18 else "action"

            cards.append({
                "order": i + 1,
                "card_type": card_type,
                "title": f"{title} - Part {i + 1}",
                "title_ar": f"{title} - جزء {i + 1}",
                "content": f"Content for {title}. {description}",
                "content_ar": f"محتوى لـ {title}",
                "points": 20,
                "is_preview": i < 3,
                "details": {},
            })

        return cards

    def _get_instructor(self, instructor_email: str):
        """Get or create instructor user."""
        from django.contrib.auth import get_user_model

        User = get_user_model()

        try:
            return User.objects.get(email=instructor_email)
        except User.DoesNotExist:
            # Return first superuser as fallback
            return User.objects.filter(is_superuser=True).first()

    def _determine_category(self, title: str, description: str):
        """Determine best category for the course."""
        from api.courses.models import CourseCategory

        # Simple keyword matching for category
        title_lower = title.lower()
        desc_lower = description.lower()

        keywords = {
            "programming": ["python", "java", "code", "programming", "software", "development"],
            "business": ["business", "marketing", "management", "finance", "entrepreneurship"],
            "design": ["design", "ui", "ux", "graphic", "photoshop"],
            "data": ["data", "analytics", "statistics", "machine learning", "ai"],
        }

        for category_slug, words in keywords.items():
            if any(word in title_lower or word in desc_lower for word in words):
                category = CourseCategory.objects.filter(slug__icontains=category_slug).first()
                if category:
                    return category

        # Return first category as fallback
        return CourseCategory.objects.first()

    def create_course_in_database(self, generated_data: Dict) -> Optional["Course"]:
        """
        Create course and cards in database from generated data.

        Args:
            generated_data: Output from generate_course()

        Returns:
            Created Course instance or None
        """
        from api.courses.models import Course, Card

        try:
            course_data = generated_data["course"]
            cards_data = generated_data["cards"]
            instructor = generated_data["instructor"]
            category = generated_data["category"]

            # Create course
            course = Course.objects.create(
                title=course_data["title"],
                title_ar=course_data.get("title_ar", course_data["title"]),
                slug=course_data["slug"],
                description=course_data["description"],
                description_ar=course_data.get("description_ar", course_data["description"]),
                subtitle=course_data.get("subtitle", ""),
                difficulty=course_data["difficulty"],
                duration_hours=course_data.get("duration_hours", 10),
                instructor=instructor,
                category=category,
                status=course_data.get("status", "draft"),
                pricing_type=course_data.get("pricing_type", "free"),
                learning_outcomes=course_data.get("learning_outcomes", []),
                prerequisites=course_data.get("prerequisites", ""),
            )

            # Create cards
            for card_data in cards_data:
                Card.objects.create(
                    course=course,
                    card_id=str(uuid.uuid4()),
                    card_type=card_data["card_type"],
                    title=card_data["title"],
                    title_ar=card_data.get("title_ar", card_data["title"]),
                    content=card_data["content"],
                    content_ar=card_data.get("content_ar", card_data["content"]),
                    order=card_data["order"],
                    points=card_data["points"],
                    is_preview=card_data.get("is_preview", False),
                    details=card_data.get("details", {}),
                )

            # Update course totals
            course.calculate_totals()

            logger.info(f"Course created successfully: {course.title} (ID: {course.id})")
            return course

        except Exception as e:
            logger.error(f"Error creating course in database: {e}", exc_info=True)
            return None


# Singleton instance
_generator_service = None


def get_ai_course_generator() -> AICourseGeneratorService:
    """Get singleton instance of AI course generator."""
    global _generator_service
    if _generator_service is None:
        _generator_service = AICourseGeneratorService()
    return _generator_service
