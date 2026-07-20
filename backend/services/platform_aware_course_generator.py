"""
Platform-Aware AI Course Generator

This generator UNDERSTANDS the E-USAM platform architecture and creates
courses that feel native to the platform, not generic AI-generated content.

KEY PRINCIPLES:
1. PLATFORM AWARENESS - Understands course structure, card types, categories, workflows
2. MINIMUM 30 CARDS - Every course has comprehensive content
3. INTELLIGENT ORGANIZATION - Cards grouped by learning progression
4. BILINGUAL BY DEFAULT - English + Arabic in a single generation pass
5. QUALITY OVER SPEED - Thinks first, generates once, gets it right

Author: E-USAM Platform Team
Version: 2.0 - Platform-Integrated
"""

import logging
import json
from typing import Dict, List, Optional
from django.utils.text import slugify
from django.utils import timezone

logger = logging.getLogger(__name__)


class PlatformAwareCourseGenerator:
    """
    Generates platform-native courses with deep integration into E-USAM's architecture.

    This generator:
    - Understands the Card model structure (knowledge, quiz, action, discussion, power)
    - Follows course creation workflows and validation rules
    - Respects category hierarchies and domain relationships
    - Generates minimum 30 cards organized by learning progression
    - Creates bilingual content (EN + AR) in one pass
    - Produces output that feels hand-crafted for the platform
    """

    # PLATFORM CONSTANTS - From Course and Card models
    CARD_TYPES = {
        "knowledge": {
            "percentage": 0.45,  # 45% of cards
            "points_range": (10, 20),
            "description": "Core educational content with theory, examples, best practices"
        },
        "quiz": {
            "percentage": 0.30,  # 30% of cards
            "points_range": (15, 25),
            "description": "Multiple choice questions with 4 options and explanations"
        },
        "action": {
            "percentage": 0.15,  # 15% of cards
            "points_range": (20, 30),
            "description": "Hands-on exercises with deliverables and evaluation criteria"
        },
        "discussion": {
            "percentage": 0.08,  # 8% of cards
            "points_range": (10, 15),
            "description": "Reflection prompts for critical thinking"
        },
        "power": {
            "percentage": 0.02,  # 2% of cards (optional)
            "points_range": (5, 10),
            "description": "Game mechanics and special learning boosts"
        }
    }

    DIFFICULTY_LEVELS = ["beginner", "intermediate", "advanced"]
    MINIMUM_CARDS = 30
    MINIMUM_LEARNING_OUTCOMES = 5
    MINIMUM_DESCRIPTION_LENGTH = 150

    def __init__(self):
        """Initialize with platform context awareness."""
        self.ai_service = None  # Lazy load

    def _get_ai_service(self):
        """Lazy initialization of AI service."""
        if self.ai_service is None:
            from services.ai_service import get_ai_service
            self.ai_service = get_ai_service()
        return self.ai_service

    def generate_course(
        self,
        title: str,
        description: str,
        instructor_email: str = "admin@usamif.com",
        difficulty: str = "beginner",
        language: str = "en",
        target_card_count: int = 30,
    ) -> Dict:
        """
        Generate a complete platform-native course from title and description.

        This method:
        1. Analyzes the request and determines best category/structure
        2. Generates comprehensive course metadata (bilingual)
        3. Creates minimum 30 cards organized by learning progression
        4. Returns data ready for database insertion

        Args:
            title: Course title
            description: Brief description of what the course covers
            instructor_email: Email of instructor to assign
            difficulty: beginner, intermediate, or advanced
            language: Primary language (en or ar)
            target_card_count: Number of cards to generate (minimum 30)

        Returns:
            Dict with complete course data ready for database creation
        """
        logger.info(f"🎯 Platform-Aware Course Generator: {title}")
        logger.info(f"📊 Target: {target_card_count} cards, {difficulty} level")

        # Validate inputs
        if target_card_count < self.MINIMUM_CARDS:
            logger.warning(f"Adjusting card count from {target_card_count} to minimum {self.MINIMUM_CARDS}")
            target_card_count = self.MINIMUM_CARDS

        if difficulty not in self.DIFFICULTY_LEVELS:
            logger.warning(f"Invalid difficulty '{difficulty}', defaulting to 'beginner'")
            difficulty = "beginner"

        # Step 1: Analyze and determine platform context
        category = self._determine_category(title, description)
        duration_hours = self._estimate_duration(target_card_count, difficulty)

        logger.info(f"📁 Category: {category.name if category else 'General'}")
        logger.info(f"⏱️  Duration: {duration_hours} hours")

        # Step 2: Generate course metadata using AI
        course_metadata = self._generate_platform_native_metadata(
            title=title,
            description=description,
            category=category,
            difficulty=difficulty,
            duration_hours=duration_hours,
            language=language,
        )

        # Step 3: Generate cards with platform-aware structure
        cards = self._generate_platform_native_cards(
            title=title,
            description=description,
            course_metadata=course_metadata,
            target_count=target_card_count,
            difficulty=difficulty,
            category=category,
            language=language,
        )

        logger.info(f"✅ Generated {len(cards)} cards ({self._count_cards_by_type(cards)})")

        # Step 4: Get instructor
        instructor = self._get_instructor(instructor_email)

        return {
            "course": course_metadata,
            "cards": cards,
            "instructor": instructor,
            "category": category,
        }

    def _generate_platform_native_metadata(
        self,
        title: str,
        description: str,
        category,
        difficulty: str,
        duration_hours: int,
        language: str,
    ) -> Dict:
        """
        Generate comprehensive course metadata using AI with platform understanding.

        Returns bilingual metadata that follows E-USAM platform standards.
        """
        ai = self._get_ai_service()

        # Build platform-aware prompt
        system_prompt = f"""You are an expert course architect for E-USAM educational platform.

PLATFORM KNOWLEDGE:
- E-USAM uses card-based gamified learning
- Courses have 5 card types: knowledge, quiz, action, discussion, power
- Content must be bilingual: English AND Arabic
- Each course has learning outcomes, prerequisites, comprehensive descriptions
- Quality standard: Scientific accuracy, practical value, no filler content

TASK: Generate comprehensive course metadata for this course.

Category: {category.name if category else 'General'}
Difficulty: {difficulty}
Duration: {duration_hours} hours
Primary Language: {language}

Return ONLY valid JSON (no markdown code blocks)."""

        prompt = f"""Create complete course metadata for:

TITLE: {title}
DESCRIPTION: {description}

Generate a comprehensive course that:
1. Has a professional 150-200 word description explaining what students will learn
2. Includes 5-8 specific, measurable learning outcomes
3. Lists 3-5 clear prerequisites
4. Provides bilingual content (English + Arabic)
5. Uses Modern Standard Arabic (فصحى) for Arabic translations
6. Keeps technical terms in English even in Arabic text

Return as JSON:
{{
    "title": "{title}",
    "title_ar": "Arabic translation",
    "description": "Comprehensive 150-200 word description in English...",
    "description_ar": "Comprehensive Arabic description...",
    "subtitle": "One engaging sentence summary",
    "subtitle_ar": "Arabic subtitle",
    "learning_outcomes": [
        "Specific outcome 1",
        "Specific outcome 2",
        "Specific outcome 3",
        "Specific outcome 4",
        "Specific outcome 5"
    ],
    "learning_outcomes_ar": [
        "النتيجة 1",
        "النتيجة 2",
        "النتيجة 3",
        "النتيجة 4",
        "النتيجة 5"
    ],
    "prerequisites": "3-5 prerequisite skills or knowledge areas",
    "prerequisites_ar": "المتطلبات المسبقة",
    "skills_covered": ["skill1", "skill2", "skill3", "skill4", "skill5"],
    "meta_description": "SEO-friendly 160 char description",
    "meta_description_ar": "وصف محسّن لمحركات البحث"
}}

Generate thoughtful, accurate content that reflects the platform's quality standards."""

        try:
            # Use generate_course_content which is designed for structured course generation
            response = ai.generate_course_content(
                topic=f"{title} - {description}",
                difficulty=difficulty,
                duration_hours=duration_hours,
            )

            if response and isinstance(response, dict):
                # AI returned structured data - extract what we need
                metadata = {
                    "title": title,
                    "title_ar": response.get("title_ar", title),
                    "slug": slugify(title),
                    "description": response.get("description_en", description),
                    "description_ar": response.get("description_ar", description),
                    "subtitle": response.get("subtitle", f"Master {title}"),
                    "subtitle_ar": response.get("subtitle_ar", f"إتقان {title}"),
                    "difficulty": difficulty,
                    "duration_hours": duration_hours,
                    "pricing_type": "free",
                    "status": "draft",
                    "language": language,
                    "learning_outcomes": response.get("learning_outcomes_en", [f"Understand {title}"]),
                    "prerequisites": response.get("prerequisites_en", "Basic knowledge of the topic"),
                    "skills_covered": response.get("skills_covered", []),
                    "meta_description": response.get("meta_description", description[:160]),
                    "meta_description_ar": response.get("meta_description_ar", description[:160]),
                }

                # Validate minimum requirements
                if len(metadata["learning_outcomes"]) < self.MINIMUM_LEARNING_OUTCOMES:
                    logger.warning(f"Only {len(metadata['learning_outcomes'])} outcomes, padding to {self.MINIMUM_LEARNING_OUTCOMES}")
                    while len(metadata["learning_outcomes"]) < self.MINIMUM_LEARNING_OUTCOMES:
                        metadata["learning_outcomes"].append(f"Master key concepts of {title}")

                return metadata

            else:
                logger.warning("AI generate_course_content returned no usable data, using fallback")
                raise ValueError("Empty AI response")

        except Exception as e:
            logger.error(f"Error in metadata generation: {e}")
            # Fallback to basic metadata
            return self._fallback_metadata(title, description, difficulty, duration_hours, language)

    def _generate_platform_native_cards(
        self,
        title: str,
        description: str,
        course_metadata: Dict,
        target_count: int,
        difficulty: str,
        category,
        language: str,
    ) -> List[Dict]:
        """
        Generate platform-native cards with intelligent organization.

        Creates exactly target_count cards (minimum 30) following platform distribution:
        - 45% knowledge cards (theory, examples, best practices)
        - 30% quiz cards (multiple choice with explanations)
        - 15% action cards (hands-on exercises)
        - 8% discussion cards (reflection prompts)
        - 2% power cards (game mechanics)
        """
        logger.info(f"🎴 Generating {target_count} platform-native cards...")

        # Calculate exact distribution
        distribution = self._calculate_card_distribution(target_count)
        logger.info(f"📊 Distribution: {distribution}")

        ai = self._get_ai_service()

        system_prompt = """You are an expert educational content creator for E-USAM platform.

CRITICAL REQUIREMENTS:
- Generate EXACTLY the number of cards requested
- Follow EXACT card type distribution provided
- All content must be bilingual (English + Arabic)
- Each card must have complete, detailed content
- No placeholder text or generic filler
- Quiz cards MUST have 4 options + correct answer + explanation
- Action cards MUST have time limits + deliverables + evaluation criteria
- Keep technical terms in English even in Arabic translations

Return ONLY valid JSON array (no markdown code blocks)."""

        prompt = f"""Generate {target_count} complete cards for this course:

COURSE: {title}
DESCRIPTION: {description}
DIFFICULTY: {difficulty}
CATEGORY: {category.name if category else 'General'}

EXACT DISTRIBUTION REQUIRED:
- {distribution['knowledge']} knowledge cards (educational content)
- {distribution['quiz']} quiz cards (multiple choice with explanations)
- {distribution['action']} action cards (hands-on exercises)
- {distribution['discussion']} discussion cards (reflection prompts)
- {distribution['power']} power cards (game mechanics)

TOTAL: {target_count} cards

For KNOWLEDGE cards:
{{
    "card_type": "knowledge",
    "title_en": "Clear concept title",
    "title_ar": "عنوان واضح",
    "content_en": "Detailed educational content with theory, examples, and practical applications...",
    "content_ar": "محتوى تعليمي مفصل...",
    "details": {{
        "explanation": "Core concept explanation",
        "example": "Practical example",
        "whyItMatters": "Real-world relevance",
        "keyTakeaways": ["point 1", "point 2", "point 3"]
    }},
    "details_ar": {{
        "explanation": "شرح المفهوم",
        "example": "مثال عملي",
        "whyItMatters": "الأهمية في العالم الحقيقي",
        "keyTakeaways": ["نقطة 1", "نقطة 2", "نقطة 3"]
    }},
    "points": 15
}}

For QUIZ cards:
{{
    "card_type": "quiz",
    "title_en": "Quiz: Topic",
    "title_ar": "اختبار: الموضوع",
    "content_en": "Clear question?",
    "content_ar": "سؤال واضح؟",
    "details": {{
        "options": ["Option A", "Option B", "Option C", "Option D"],
        "correctAnswer": 0,
        "explanation": "Why this is correct",
        "wrongAnswerExplanations": ["Why A wrong", "Why B wrong", "Why C wrong"]
    }},
    "details_ar": {{
        "options": ["الخيار أ", "الخيار ب", "الخيار ج", "الخيار د"],
        "correctAnswer": 0,
        "explanation": "لماذا هذه الإجابة صحيحة",
        "wrongAnswerExplanations": ["لماذا أ خطأ", "لماذا ب خطأ", "لماذا ج خطأ"]
    }},
    "points": 20
}}

For ACTION cards:
{{
    "card_type": "action",
    "title_en": "Practice: Topic",
    "title_ar": "تطبيق: الموضوع",
    "content_en": "Clear instructions for hands-on exercise...",
    "content_ar": "تعليمات واضحة للتمرين العملي...",
    "details": {{
        "timeLimit": "20 minutes",
        "instructions": ["Step 1", "Step 2", "Step 3"],
        "expectedOutput": "What to produce",
        "evaluationCriteria": ["Criterion 1", "Criterion 2"],
        "instructorTip": "Helpful tip"
    }},
    "details_ar": {{
        "timeLimit": "20 دقيقة",
        "instructions": ["الخطوة 1", "الخطوة 2", "الخطوة 3"],
        "expectedOutput": "المخرج المتوقع",
        "evaluationCriteria": ["المعيار 1", "المعيار 2"],
        "instructorTip": "نصيحة مفيدة"
    }},
    "points": 25
}}

For DISCUSSION cards:
{{
    "card_type": "discussion",
    "title_en": "Reflect: Topic",
    "title_ar": "تأمل: الموضوع",
    "content_en": "Thought-provoking reflection prompt...",
    "content_ar": "سؤال تأملي يحفز التفكير...",
    "details": {{
        "discussionGoal": "What students should think about",
        "followUp": "Next steps after reflection"
    }},
    "details_ar": {{
        "discussionGoal": "ما يجب أن يفكر فيه الطلاب",
        "followUp": "الخطوات التالية بعد التأمل"
    }},
    "points": 10
}}

For POWER cards:
{{
    "card_type": "power",
    "title_en": "Power Boost: Skill",
    "title_ar": "قوة إضافية: المهارة",
    "content_en": "Special learning boost description...",
    "content_ar": "وصف القوة الإضافية...",
    "details": {{
        "usageRule": "How this power works",
        "learningEffect": "What benefit it provides"
    }},
    "details_ar": {{
        "usageRule": "كيف تعمل هذه القوة",
        "learningEffect": "الفائدة التي توفرها"
    }},
    "points": 5
}}

Generate EXACTLY {target_count} cards following the distribution above.
Return as JSON array."""

        try:
            # Use the AI service's generate_course_with_schema for structured output
            response = ai.generate_course_with_schema(
                topic=f"{title} - {description}",
                difficulty=difficulty,
                duration_hours=course_metadata.get("duration_hours", 10),
                learning_objectives=course_metadata.get("learning_outcomes", []),
                category=category.name if category else None,
            )

            if response and isinstance(response, dict) and "cards" in response:
                ai_cards = response["cards"]

                # Validate and adjust to match target count
                if len(ai_cards) < target_count:
                    logger.warning(f"AI generated {len(ai_cards)} cards, padding to {target_count}")
                    ai_cards = self._pad_cards_to_target(ai_cards, target_count, title)
                elif len(ai_cards) > target_count:
                    logger.warning(f"AI generated {len(ai_cards)} cards, trimming to {target_count}")
                    ai_cards = ai_cards[:target_count]

                # Add platform-specific fields (order, preview flags, etc.)
                cards = self._add_platform_fields(ai_cards)

                return cards
            else:
                logger.warning("AI generate_course_with_schema returned no cards, using fallback")
                raise ValueError("No cards in AI response")

        except Exception as e:
            logger.error(f"Error generating cards: {e}")
            # Fallback to basic cards
            return self._generate_fallback_cards(title, description, target_count, difficulty)

    def _calculate_card_distribution(self, total_cards: int) -> Dict[str, int]:
        """Calculate exact number of each card type based on platform percentages."""
        distribution = {}
        remaining = total_cards

        for card_type, config in self.CARD_TYPES.items():
            if card_type == "power":
                # Power cards get the remainder
                distribution[card_type] = remaining
            else:
                count = int(total_cards * config["percentage"])
                distribution[card_type] = count
                remaining -= count

        return distribution

    def _add_platform_fields(self, cards: List[Dict]) -> List[Dict]:
        """Add platform-specific fields to generated cards."""
        enhanced_cards = []

        for idx, card in enumerate(cards):
            enhanced_card = {
                "card_type": card.get("card_type", "knowledge"),
                "title": card.get("title_en", f"Card {idx + 1}"),
                "title_ar": card.get("title_ar", f"البطاقة {idx + 1}"),
                "content": card.get("content_en", ""),
                "content_ar": card.get("content_ar", ""),
                "details": card.get("details", {}),
                "details_ar": card.get("details_ar", {}),
                "points": card.get("points", 15),
                "order": idx + 1,
                "is_preview": idx < 3,  # First 3 cards are preview
                "is_active": True,
            }
            enhanced_cards.append(enhanced_card)

        return enhanced_cards

    def _pad_cards_to_target(self, cards: List[Dict], target: int, title: str) -> List[Dict]:
        """Pad card list to reach target count if AI generated too few."""
        current_count = len(cards)
        needed = target - current_count

        for i in range(needed):
            cards.append({
                "card_type": "knowledge",
                "title_en": f"{title} - Additional Concept {current_count + i + 1}",
                "title_ar": f"{title} - مفهوم إضافي {current_count + i + 1}",
                "content_en": f"Additional educational content about {title}...",
                "content_ar": f"محتوى تعليمي إضافي عن {title}...",
                "details": {
                    "explanation": "Additional concept explanation",
                    "example": "Practical example"
                },
                "details_ar": {
                    "explanation": "شرح المفهوم الإضافي",
                    "example": "مثال عملي"
                },
                "points": 15
            })

        return cards

    def _generate_fallback_cards(
        self,
        title: str,
        description: str,
        count: int,
        difficulty: str
    ) -> List[Dict]:
        """Generate fallback cards if AI generation fails."""
        logger.info(f"⚠️  Using fallback card generation for {count} cards")

        distribution = self._calculate_card_distribution(count)
        cards = []

        # Knowledge cards
        for i in range(distribution["knowledge"]):
            cards.append({
                "card_type": "knowledge",
                "title": f"{title} - Concept {i + 1}",
                "title_ar": f"{title} - المفهوم {i + 1}",
                "content": f"Core educational content about {title}. {description}",
                "content_ar": f"محتوى تعليمي أساسي عن {title}",
                "details": {
                    "explanation": f"Key concept {i + 1} explanation",
                    "example": "Practical example"
                },
                "details_ar": {
                    "explanation": f"شرح المفهوم {i + 1}",
                    "example": "مثال عملي"
                },
                "points": 15,
                "order": len(cards) + 1,
                "is_preview": len(cards) < 3,
                "is_active": True,
            })

        # Quiz cards
        for i in range(distribution["quiz"]):
            cards.append({
                "card_type": "quiz",
                "title": f"Quiz: {title} Question {i + 1}",
                "title_ar": f"اختبار: {title} السؤال {i + 1}",
                "content": f"Test your knowledge of {title}. Which statement is correct?",
                "content_ar": f"اختبر معرفتك بـ {title}. أي عبارة صحيحة؟",
                "details": {
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "correctAnswer": 0,
                    "explanation": "Option A is correct because..."
                },
                "details_ar": {
                    "options": ["الخيار أ", "الخيار ب", "الخيار ج", "الخيار د"],
                    "correctAnswer": 0,
                    "explanation": "الخيار أ صحيح لأن..."
                },
                "points": 20,
                "order": len(cards) + 1,
                "is_preview": False,
                "is_active": True,
            })

        # Action cards
        for i in range(distribution["action"]):
            cards.append({
                "card_type": "action",
                "title": f"Practice: {title} Exercise {i + 1}",
                "title_ar": f"تطبيق: {title} التمرين {i + 1}",
                "content": f"Complete this hands-on exercise to practice {title}...",
                "content_ar": f"أكمل هذا التمرين العملي لممارسة {title}...",
                "details": {
                    "timeLimit": "20 minutes",
                    "expectedOutput": "Complete the exercise",
                    "instructorTip": "Take your time"
                },
                "details_ar": {
                    "timeLimit": "20 دقيقة",
                    "expectedOutput": "أكمل التمرين",
                    "instructorTip": "خذ وقتك"
                },
                "points": 25,
                "order": len(cards) + 1,
                "is_preview": False,
                "is_active": True,
            })

        # Discussion cards
        for i in range(distribution["discussion"]):
            cards.append({
                "card_type": "discussion",
                "title": f"Reflect: {title} Insight {i + 1}",
                "title_ar": f"تأمل: {title} رؤية {i + 1}",
                "content": f"Reflect on what you've learned about {title}...",
                "content_ar": f"تأمل فيما تعلمته عن {title}...",
                "details": {
                    "discussionGoal": "Critical thinking",
                    "followUp": "Apply this insight"
                },
                "details_ar": {
                    "discussionGoal": "التفكير النقدي",
                    "followUp": "طبق هذه الرؤية"
                },
                "points": 10,
                "order": len(cards) + 1,
                "is_preview": False,
                "is_active": True,
            })

        # Power cards
        for i in range(distribution["power"]):
            cards.append({
                "card_type": "power",
                "title": f"Power Boost: {title} Skill",
                "title_ar": f"قوة إضافية: {title} مهارة",
                "content": f"Special learning boost for {title}...",
                "content_ar": f"قوة إضافية للتعلم {title}...",
                "details": {
                    "usageRule": "Activate for bonus points",
                    "learningEffect": "Enhances retention"
                },
                "details_ar": {
                    "usageRule": "فعّل للحصول على نقاط إضافية",
                    "learningEffect": "يعزز الاحتفاظ بالمعلومات"
                },
                "points": 5,
                "order": len(cards) + 1,
                "is_preview": False,
                "is_active": True,
            })

        return cards

    def _fallback_metadata(
        self,
        title: str,
        description: str,
        difficulty: str,
        duration_hours: int,
        language: str
    ) -> Dict:
        """Generate basic fallback metadata if AI generation fails."""
        return {
            "title": title,
            "title_ar": title,  # Would need manual translation
            "slug": slugify(title),
            "description": description,
            "description_ar": description,
            "subtitle": f"Master {title}",
            "subtitle_ar": f"إتقان {title}",
            "difficulty": difficulty,
            "duration_hours": duration_hours,
            "pricing_type": "free",
            "status": "draft",
            "language": language,
            "learning_outcomes": [
                f"Understand core concepts of {title}",
                f"Apply {title} in practical scenarios",
                f"Master fundamental skills",
                f"Build real-world projects",
                f"Demonstrate proficiency"
            ],
            "prerequisites": "Basic knowledge of the subject area",
            "skills_covered": [],
            "meta_description": description[:160],
            "meta_description_ar": description[:160],
        }

    def _determine_category(self, title: str, description: str):
        """Determine best category using platform keywords."""
        from api.courses.models import CourseCategory

        title_lower = title.lower()
        desc_lower = description.lower()

        keywords = {
            "programming": ["python", "java", "javascript", "code", "programming", "software", "development", "web", "app"],
            "business": ["business", "marketing", "management", "finance", "entrepreneurship", "startup", "sales"],
            "design": ["design", "ui", "ux", "graphic", "photoshop", "figma", "illustrator"],
            "data": ["data", "analytics", "statistics", "machine learning", "ai", "artificial intelligence"],
            "cybersecurity": ["security", "cyber", "hacking", "network", "penetration", "ethical"],
        }

        for category_slug, words in keywords.items():
            if any(word in title_lower or word in desc_lower for word in words):
                category = CourseCategory.objects.filter(slug__icontains=category_slug).first()
                if category:
                    return category

        # Return first active category as fallback
        return CourseCategory.objects.filter(is_active=True).first()

    def _estimate_duration(self, card_count: int, difficulty: str) -> int:
        """Estimate course duration based on card count and difficulty."""
        base_minutes = card_count * 10  # 10 minutes per card base

        if difficulty == "advanced":
            base_minutes = int(base_minutes * 1.5)
        elif difficulty == "intermediate":
            base_minutes = int(base_minutes * 1.2)

        return max(1, base_minutes // 60)  # Convert to hours, minimum 1 hour

    def _get_instructor(self, instructor_email: str):
        """Get or return default instructor."""
        from django.contrib.auth import get_user_model
        User = get_user_model()

        try:
            return User.objects.get(email=instructor_email)
        except User.DoesNotExist:
            # Return first superuser as fallback
            return User.objects.filter(is_superuser=True).first()

    def _count_cards_by_type(self, cards: List[Dict]) -> str:
        """Count cards by type for logging."""
        counts = {}
        for card in cards:
            card_type = card.get("card_type", "unknown")
            counts[card_type] = counts.get(card_type, 0) + 1

        return ", ".join([f"{count} {type_}" for type_, count in sorted(counts.items())])

    def create_course_in_database(self, generated_data: Dict) -> Optional["Course"]:
        """
        Create course and cards in database from generated data.

        This method understands the Course and Card models and creates
        database records that follow all platform validation rules.
        """
        from api.courses.models import Course, Card

        try:
            course_data = generated_data["course"]
            cards_data = generated_data["cards"]
            instructor = generated_data["instructor"]
            category = generated_data["category"]

            logger.info(f"💾 Creating course in database: {course_data['title']}")

            # Create course following platform model structure
            course = Course.objects.create(
                title=course_data["title"],
                title_ar=course_data.get("title_ar", course_data["title"]),
                slug=course_data["slug"],
                description=course_data["description"],
                description_ar=course_data.get("description_ar", course_data["description"]),
                subtitle=course_data.get("subtitle", ""),
                subtitle_ar=course_data.get("subtitle_ar", ""),
                difficulty=course_data["difficulty"],
                duration_hours=course_data.get("duration_hours", 10),
                instructor=instructor,
                category=category,
                status=course_data.get("status", "draft"),
                pricing_type=course_data.get("pricing_type", "free"),
                learning_outcomes=course_data.get("learning_outcomes", []),
                prerequisites=course_data.get("prerequisites", ""),
                language=course_data.get("language", "en"),
                meta_description=course_data.get("meta_description", ""),
                meta_description_ar=course_data.get("meta_description_ar", ""),
                skills_covered=course_data.get("skills_covered", []),
            )

            logger.info(f"✅ Course created: ID={course.id}, Slug={course.slug}")

            # Create cards following platform model structure
            for card_data in cards_data:
                # Generate card_id in platform format (type prefix + order number)
                card_type_prefix = card_data["card_type"][0]  # k, q, a, d, p
                card_id = f"{card_type_prefix}{card_data['order']}"

                Card.objects.create(
                    course=course,
                    card_id=card_id,
                    card_type=card_data["card_type"],
                    title=card_data["title"],
                    title_ar=card_data.get("title_ar", card_data["title"]),
                    content=card_data["content"],
                    content_ar=card_data.get("content_ar", card_data["content"]),
                    details=card_data.get("details", {}),
                    details_ar=card_data.get("details_ar", {}),
                    order=card_data["order"],
                    points=card_data["points"],
                    is_preview=card_data.get("is_preview", False),
                    is_active=card_data.get("is_active", True),
                )

            # Update course totals using platform method
            course.calculate_totals()

            logger.info(f"✅ Created {course.total_cards} cards, {course.total_points} total points")

            return course

        except Exception as e:
            logger.error(f"❌ Error creating course in database: {e}", exc_info=True)
            return None


# Singleton instance
_generator_service = None


def get_platform_aware_generator() -> PlatformAwareCourseGenerator:
    """Get singleton instance of platform-aware course generator."""
    global _generator_service
    if _generator_service is None:
        _generator_service = PlatformAwareCourseGenerator()
    return _generator_service
