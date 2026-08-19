"""
Enhanced Platform-Aware AI Course Generator with Amazon Nova Lite

CRITICAL REQUIREMENTS:
1. Uses Amazon Nova Lite with enhanced prompts for quality output
2. Generates COMPLETE bilingual content (every field in EN + AR)
3. Maintains EXACT design consistency with existing platform courses
4. Includes charts, diagrams, tables in card details when appropriate
5. Academic accuracy, comprehensive content, varied engaging wording
6. Minimum 30 cards with intelligent distribution

Author: E-USAM Platform Team
Version: 3.0 - Enhanced with Amazon Nova Lite
"""

import logging
import json
from typing import Dict, List, Optional
from django.utils.text import slugify
from django.utils import timezone

logger = logging.getLogger(__name__)


class EnhancedCourseGenerator:
    """
    Enhanced course generator using Amazon Nova Lite with enhanced prompts.

    This generator creates courses that are INDISTINGUISHABLE from manually-created
    platform courses in terms of design, structure, and content quality.

    Uses Amazon Nova Lite via AWS Bedrock with:
    - Enhanced prompts for highest quality
    - Complete bilingual content generation
    - Design consistency with existing courses
    - Intelligent fallback mechanisms
    """

    # Platform card type distribution
    CARD_DISTRIBUTION = {
        "knowledge": 0.45,  # 45% - Educational content
        "quiz": 0.30,       # 30% - Multiple choice questions
        "action": 0.15,     # 15% - Hands-on exercises
        "discussion": 0.08, # 8% - Reflection prompts
        "power": 0.02,      # 2% - Game mechanics
    }

    MINIMUM_CARDS = 30
    MINIMUM_LEARNING_OUTCOMES = 5

    # Amazon Nova Lite configuration for course generation (AWS Bedrock)
    # Note: Nova Pro requires inference profile, using Nova Lite for reliability
    NOVA_MODEL = "amazon.nova-lite-v1:0"
    AWS_REGION = "us-east-2"  # Your configured region
    MAX_TOKENS = 8000  # Higher for comprehensive content
    TEMPERATURE = 0.8  # Higher creativity for varied content

    def __init__(self):
        """Initialize with enhanced AI client."""
        self._bedrock_client = None

    def _get_bedrock_client(self):
        """Get AWS Bedrock client configured for Amazon Nova Lite."""
        if self._bedrock_client is None:
            import os
            import boto3
            from botocore.config import Config

            # Configure for us-east-2 (your configured region)
            config = Config(
                retries={"max_attempts": 3, "mode": "adaptive"},
                connect_timeout=10,
                read_timeout=120,  # Longer timeout for comprehensive content
            )

            self._bedrock_client = boto3.client(
                "bedrock-runtime",
                aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
                aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"),
                region_name=self.AWS_REGION,
                config=config,
            )
        return self._bedrock_client

    def generate_course(
        self,
        title: str,
        description: str,
        instructor_email: str = "admin@usamif.com",
        difficulty: str = "beginner",
        language: str = "en",
        target_card_count: int = 30,
        domain=None,
        source_ids: List[int] = None,
    ) -> Dict:
        """
        Generate a complete platform-native course using Amazon Nova Pro.

        This method creates courses that match the exact design and structure
        of existing platform courses, ensuring perfect consistency.

        Optional knowledge-powered enhancements:
        - domain: Domain object for loading quality standards
        - source_ids: Specific KnowledgeSource IDs to cite in generation
        """
        logger.info(f"🚀 Enhanced Generator (Nova Pro): {title}")
        logger.info(f"📊 Target: {target_card_count} cards, {difficulty} level")

        # Validate and adjust parameters
        target_card_count = max(target_card_count, self.MINIMUM_CARDS)

        # Load knowledge context if available
        self._source_context = ""
        self._source_ids_used = []
        try:
            from services.knowledge_service import get_knowledge_service
            ks = get_knowledge_service()

            if source_ids:
                from api.knowledge.models import KnowledgeSource
                sources = KnowledgeSource.objects.filter(id__in=source_ids, is_active=True)
                source_list = [
                    {"id": s.id, "title": s.title, "type": s.source_type,
                     "authors": s.authors, "credibility": s.credibility,
                     "url": s.url, "key_topics": s.key_topics}
                    for s in sources
                ]
            else:
                source_list = ks.get_sources_for_topic(title, domain=domain)

            if source_list:
                self._source_context = ks.build_source_context(source_list)
                self._source_ids_used = [s["id"] for s in source_list]
                logger.info(f"📚 Knowledge context: {len(source_list)} sources loaded")
        except Exception as e:
            logger.debug(f"Knowledge service not available: {e}")

        # Determine category and duration
        category = self._determine_category(title, description)
        duration_hours = self._estimate_duration(target_card_count, difficulty)

        logger.info(f"📁 Category: {category.name if category else 'General'}")
        logger.info(f"⏱️  Duration: {duration_hours} hours")

        # Generate complete bilingual course using Nova Pro
        course_data = self._generate_complete_course_content(
            title=title,
            description=description,
            category=category,
            difficulty=difficulty,
            duration_hours=duration_hours,
            target_card_count=target_card_count,
            language=language,
        )

        # Get instructor
        instructor = self._get_instructor(instructor_email)

        return {
            "course": course_data["metadata"],
            "cards": course_data["cards"],
            "instructor": instructor,
            "category": category,
        }

    def _generate_complete_course_content(
        self,
        title: str,
        description: str,
        category,
        difficulty: str,
        duration_hours: int,
        target_card_count: int,
        language: str,
    ) -> Dict:
        """
        Generate complete course content in ONE CALL using Nova Pro.

        This ensures consistency across all content and maintains the exact
        design standards of the platform.
        """
        bedrock = self._get_bedrock_client()

        # Calculate exact card distribution
        distribution = self._calculate_distribution(target_card_count)

        system_prompt = """You are an elite educational content architect for E-USAM learning platform.

CRITICAL REQUIREMENTS:
1. **ACADEMIC ACCURACY** - All content must be scientifically accurate, comprehensive, and genuinely educational
2. **COMPLETE BILINGUAL** - Every field must be in BOTH English AND Arabic (Modern Standard Arabic - فصحى)
3. **DESIGN CONSISTENCY** - Match the exact structure and quality of existing platform courses
4. **VARIED WORDING** - Use engaging, varied language throughout; avoid repetition
5. **RICH VISUAL ELEMENTS** - Include structured visual data (charts, diagrams, tables, timelines, flowcharts, comparisons) whenever they enhance learning
6. **COMPREHENSIVE** - Each card must be information-dense with real educational value

VISUAL ELEMENT TYPES & WHEN TO USE:
- **Charts** (bar, line, pie): For data comparisons, trends, statistics, distributions
- **Tables**: For structured comparisons, specifications, feature matrices
- **Timelines**: For historical events, project phases, learning sequences
- **Flowcharts**: For processes, algorithms, decision trees, workflows
- **Diagrams**: For architecture, relationships, hierarchies, structures
- **Comparisons**: For side-by-side feature/option analysis
- **Infographics**: For multi-faceted concept visualization

Use visual elements in 40-60% of knowledge cards and 20-30% of action cards when they genuinely enhance understanding.

PLATFORM CARD TYPES:
- **Knowledge Cards**: Educational content with theory, examples, best practices, diagrams
- **Quiz Cards**: Multiple choice (4 options) with detailed explanations for correct AND wrong answers
- **Action Cards**: Hands-on exercises with clear deliverables and evaluation criteria
- **Discussion Cards**: Critical thinking prompts with discussion goals
- **Power Cards**: Game mechanics that enhance learning

CONTENT QUALITY STANDARDS:
✅ Scientific accuracy and research-backed information
✅ Progressive difficulty curve across cards
✅ Real-world examples and practical applications
✅ Varied sentence structures and engaging writing
✅ Charts/diagrams described textually when beneficial
✅ No filler content or generic statements
✅ Technical terms in English even in Arabic text

Return ONLY valid JSON (no markdown code blocks)."""

        # Inject knowledge sources into prompt if available
        source_instruction = ""
        if getattr(self, '_source_context', ''):
            source_instruction = f"""

**EVIDENCE-BASED CONTENT REQUIREMENT:**
Ground your content in the following verified sources. Cite source numbers [1], [2], etc. in knowledge cards where applicable.
{self._source_context}
"""

        prompt = f"""Create a complete, professional course for E-USAM platform:

**COURSE DETAILS:**
- Title: {title}
- Description: {description}
- Category: {category.name if category else 'General'}
- Difficulty: {difficulty}
- Duration: {duration_hours} hours
- Primary Language: {language}
{source_instruction}

**REQUIRED OUTPUT:**

Generate EXACTLY {target_card_count} cards with this distribution:
- {distribution['knowledge']} Knowledge cards
- {distribution['quiz']} Quiz cards
- {distribution['action']} Action cards
- {distribution['discussion']} Discussion cards
- {distribution['power']} Power cards

**JSON STRUCTURE:**

{{
  "metadata": {{
    "title": "{title}",
    "title_ar": "عنوان الدورة بالعربية (accurate translation)",
    "description": "Comprehensive 200-300 word professional description in English...",
    "description_ar": "وصف شامل 200-300 كلمة بالعربية...",
    "subtitle": "Engaging one-sentence summary (under 60 chars)",
    "subtitle_ar": "ملخص جذاب في جملة واحدة",
    "learning_outcomes": [
      "Specific, measurable outcome 1",
      "Specific, measurable outcome 2",
      "... (5-8 outcomes total)"
    ],
    "learning_outcomes_ar": [
      "نتيجة تعليمية محددة وقابلة للقياس 1",
      "... (same count as English)"
    ],
    "prerequisites": "Clear 2-3 sentence prerequisite description",
    "prerequisites_ar": "وصف المتطلبات المسبقة بوضوح",
    "skills_covered": ["skill1", "skill2", "skill3", "skill4", "skill5"],
    "meta_description": "SEO-friendly 150-160 char description",
    "meta_description_ar": "وصف محسن لمحركات البحث 150-160 حرف"
  }},
  "cards": [
    {{
      "card_type": "knowledge",
      "title_en": "Clear, descriptive title",
      "title_ar": "عنوان واضح ووصفي",
      "content_en": "Comprehensive educational content (300-500 words). Include theory, real-world examples, and practical applications. Use varied language and engaging writing...",
      "content_ar": "محتوى تعليمي شامل (300-500 كلمة). يتضمن النظرية والأمثلة الواقعية والتطبيقات العملية...",
      "details": {{
        "explanation": "Deep dive into the concept",
        "example": "Practical real-world example",
        "whyItMatters": "Real-world relevance and importance",
        "keyTakeaways": ["point 1", "point 2", "point 3"],
        "visualElements": {{
          "type": "chart|diagram|table|timeline|flowchart|comparison|infographic",
          "title": "Visual element title",
          "description": "What this visual represents",
          "data": {{
            "For chart: labels": ["label1", "label2"], "values": [10, 20],
            "For table: headers": ["col1", "col2"], "rows": [["val1", "val2"]],
            "For timeline: events": [{{"date": "2020", "event": "description"}}],
            "For flowchart: steps": [{{"id": "1", "label": "Step", "next": "2"}}],
            "For comparison: items": [{{"name": "A", "pros": ["p1"], "cons": ["c1"]}}]
          }}
        }}
      }},
      "details_ar": {{
        "explanation": "شرح معمق للمفهوم",
        "example": "مثال عملي من الواقع",
        "whyItMatters": "الأهمية والصلة بالواقع",
        "keyTakeaways": ["نقطة 1", "نقطة 2", "نقطة 3"],
        "visualElements": {{
          "type": "نفس النوع",
          "title": "عنوان العنصر المرئي",
          "description": "ما يمثله هذا المرئي",
          "data": "نفس البيانات بالعربية"
        }}
      }},
      "points": 15
    }},
    {{
      "card_type": "quiz",
      "title_en": "Quiz: Topic Name",
      "title_ar": "اختبار: اسم الموضوع",
      "content_en": "Clear, unambiguous question?",
      "content_ar": "سؤال واضح لا لبس فيه؟",
      "details": {{
        "options": [
          "Option A - plausible distractor",
          "Option B - correct answer",
          "Option C - common misconception",
          "Option D - another distractor"
        ],
        "correctAnswer": 1,
        "explanation": "Detailed explanation of why B is correct, covering the underlying concept",
        "wrongAnswerExplanations": [
          "Why A is incorrect - explain the misconception",
          "Why C is incorrect - clarify the confusion",
          "Why D is incorrect - address common error"
        ]
      }},
      "details_ar": {{
        "options": [
          "الخيار أ - مشتت معقول",
          "الخيار ب - الإجابة الصحيحة",
          "الخيار ج - مفهوم خاطئ شائع",
          "الخيار د - مشتت آخر"
        ],
        "correctAnswer": 1,
        "explanation": "شرح مفصل لماذا ب صحيح",
        "wrongAnswerExplanations": [
          "لماذا أ خطأ - شرح المفهوم الخاطئ",
          "لماذا ج خطأ - توضيح الالتباس",
          "لماذا د خطأ - معالجة الخطأ الشائع"
        ]
      }},
      "points": 20
    }},
    {{
      "card_type": "action",
      "title_en": "Practice: Hands-on Exercise",
      "title_ar": "تطبيق: تمرين عملي",
      "content_en": "Clear step-by-step instructions for hands-on exercise (200-300 words)...",
      "content_ar": "تعليمات واضحة خطوة بخطوة للتمرين العملي (200-300 كلمة)...",
      "details": {{
        "timeLimit": "25 minutes",
        "instructions": [
          "Step 1: Clear first action",
          "Step 2: Next action with specifics",
          "Step 3: Final action"
        ],
        "expectedOutput": "Specific deliverable description",
        "evaluationCriteria": [
          "Criterion 1: What to check",
          "Criterion 2: Quality standard",
          "Criterion 3: Completeness metric"
        ],
        "instructorTip": "Helpful tip for success",
        "commonMistakes": ["Mistake 1 to avoid", "Mistake 2 to avoid"]
      }},
      "details_ar": {{
        "timeLimit": "25 دقيقة",
        "instructions": [
          "الخطوة 1: إجراء أول واضح",
          "الخطوة 2: إجراء تالي بالتفاصيل",
          "الخطوة 3: الإجراء النهائي"
        ],
        "expectedOutput": "وصف المخرج المحدد",
        "evaluationCriteria": [
          "المعيار 1: ما يجب فحصه",
          "المعيار 2: معيار الجودة",
          "المعيار 3: مقياس الاكتمال"
        ],
        "instructorTip": "نصيحة مفيدة للنجاح",
        "commonMistakes": ["خطأ 1 يجب تجنبه", "خطأ 2 يجب تجنبه"]
      }},
      "points": 25
    }},
    {{
      "card_type": "discussion",
      "title_en": "Reflect: Critical Thinking Topic",
      "title_ar": "تأمل: موضوع التفكير النقدي",
      "content_en": "Thought-provoking question or scenario that encourages deep reflection (150-200 words)...",
      "content_ar": "سؤال أو سيناريو يثير التفكير ويشجع على التأمل العميق (150-200 كلمة)...",
      "details": {{
        "discussionGoal": "What students should gain from reflection",
        "followUp": "Next steps after reflection",
        "guidingQuestions": ["Question 1", "Question 2", "Question 3"]
      }},
      "details_ar": {{
        "discussionGoal": "ما يجب أن يكتسبه الطلاب من التأمل",
        "followUp": "الخطوات التالية بعد التأمل",
        "guidingQuestions": ["سؤال 1", "سؤال 2", "سؤال 3"]
      }},
      "points": 10
    }},
    {{
      "card_type": "power",
      "title_en": "Power Boost: Skill Enhancement",
      "title_ar": "قوة إضافية: تعزيز المهارة",
      "content_en": "Special learning boost description (50-100 words)...",
      "content_ar": "وصف القوة التعليمية الإضافية (50-100 كلمة)...",
      "details": {{
        "usageRule": "How and when this power can be used",
        "learningEffect": "What benefit it provides",
        "duration": "How long the effect lasts"
      }},
      "details_ar": {{
        "usageRule": "كيف ومتى يمكن استخدام هذه القوة",
        "learningEffect": "الفائدة التي توفرها",
        "duration": "مدة استمرار التأثير"
      }},
      "points": 5
    }}
  ]
}}

**CRITICAL QUALITY REQUIREMENTS:**
1. All content must be academically accurate and comprehensive
2. Use varied, engaging wording - avoid repetition
3. Include visual aid descriptions (charts, diagrams, tables) where helpful
4. Each card must provide genuine educational value
5. Arabic must be Modern Standard Arabic (فصحى) with proper grammar
6. Keep technical terms in English even in Arabic text
7. Progressive difficulty across cards
8. Real-world examples and practical applications

Generate the COMPLETE course now."""

        try:
            import time as _time
            logger.info("🤖 Calling Amazon Nova Lite with enhanced prompts...")
            _gen_start = _time.time()

            # Call Amazon Nova Lite via AWS Bedrock Converse API
            response_obj = bedrock.converse(
                modelId=self.NOVA_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": [{"text": prompt}]
                    }
                ],
                system=[{"text": system_prompt}],
                inferenceConfig={
                    "maxTokens": self.MAX_TOKENS,
                    "temperature": self.TEMPERATURE,
                    "topP": 0.9,
                }
            )

            self._last_generation_time_ms = int((_time.time() - _gen_start) * 1000)

            # Extract response text
            response = response_obj["output"]["message"]["content"][0]["text"]

            if not response:
                logger.warning("Amazon Nova Lite returned empty response, using fallback")
                return self._generate_fallback_content(title, description, difficulty, target_card_count, duration_hours, category)

            # Parse JSON response
            try:
                course_data = json.loads(response)

                if not course_data.get("metadata") or not course_data.get("cards"):
                    logger.warning("Amazon Nova Lite response missing required fields, using fallback")
                    return self._generate_fallback_content(title, description, difficulty, target_card_count, duration_hours, category)

                # Validate and enhance the response
                course_data = self._validate_and_enhance_course_data(
                    course_data, title, difficulty, duration_hours, target_card_count
                )

                logger.info(f"✅ Amazon Nova Lite generated {len(course_data['cards'])} cards")
                return course_data

            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse Amazon Nova Lite JSON response: {e}")
                return self._generate_fallback_content(title, description, difficulty, target_card_count, duration_hours, category)

        except Exception as e:
            logger.error(f"Error calling Amazon Nova Lite: {e}")
            return self._generate_fallback_content(title, description, difficulty, target_card_count, duration_hours, category)

    def _validate_and_enhance_course_data(
        self,
        course_data: Dict,
        title: str,
        difficulty: str,
        duration_hours: int,
        target_card_count: int,
    ) -> Dict:
        """Validate and enhance AI-generated course data to ensure platform standards."""

        metadata = course_data["metadata"]
        cards = course_data["cards"]

        # Ensure metadata has all required fields
        metadata.setdefault("title", title)
        metadata.setdefault("title_ar", title)
        metadata.setdefault("slug", slugify(title))
        metadata.setdefault("difficulty", difficulty)
        metadata.setdefault("duration_hours", duration_hours)
        metadata.setdefault("pricing_type", "free")
        metadata.setdefault("status", "draft")
        metadata.setdefault("language", "en")

        # Validate learning outcomes count
        if len(metadata.get("learning_outcomes", [])) < self.MINIMUM_LEARNING_OUTCOMES:
            logger.warning(f"Only {len(metadata.get('learning_outcomes', []))} outcomes, padding")
            while len(metadata.get("learning_outcomes", [])) < self.MINIMUM_LEARNING_OUTCOMES:
                metadata["learning_outcomes"].append(f"Master key concepts of {title}")
                metadata.setdefault("learning_outcomes_ar", []).append(f"إتقان المفاهيم الأساسية لـ {title}")

        # Validate card count
        if len(cards) < target_card_count:
            logger.warning(f"Only {len(cards)} cards generated, padding to {target_card_count}")
            cards = self._pad_cards(cards, target_card_count, title)
        elif len(cards) > target_card_count:
            cards = cards[:target_card_count]

        # Add platform-specific fields to each card
        for idx, card in enumerate(cards):
            card["order"] = idx + 1
            card["is_preview"] = idx < 3
            card["is_active"] = True

            # Ensure all required fields exist
            card.setdefault("title", card.get("title_en", f"Card {idx + 1}"))
            card.setdefault("title_ar", card.get("title_ar", f"البطاقة {idx + 1}"))
            card.setdefault("content", card.get("content_en", ""))
            card.setdefault("content_ar", card.get("content_ar", ""))
            card.setdefault("details", {})
            card.setdefault("details_ar", {})
            card.setdefault("points", self._get_default_points(card.get("card_type", "knowledge")))

        course_data["cards"] = cards
        course_data["metadata"] = metadata

        return course_data

    def _get_default_points(self, card_type: str) -> int:
        """Get default points for a card type."""
        points_map = {
            "knowledge": 15,
            "quiz": 20,
            "action": 25,
            "discussion": 10,
            "power": 5,
        }
        return points_map.get(card_type, 15)

    def _calculate_distribution(self, total_cards: int) -> Dict[str, int]:
        """Calculate exact number of each card type."""
        distribution = {}
        remaining = total_cards

        for card_type, percentage in self.CARD_DISTRIBUTION.items():
            if card_type == "power":
                distribution[card_type] = remaining
            else:
                count = int(total_cards * percentage)
                distribution[card_type] = count
                remaining -= count

        return distribution

    def _pad_cards(self, cards: List[Dict], target: int, title: str) -> List[Dict]:
        """Pad card list to reach target count."""
        current_count = len(cards)
        needed = target - current_count

        for i in range(needed):
            cards.append({
                "card_type": "knowledge",
                "title_en": f"{title} - Additional Concept {current_count + i + 1}",
                "title_ar": f"{title} - مفهوم إضافي {current_count + i + 1}",
                "content_en": f"Additional educational content about {title}.",
                "content_ar": f"محتوى تعليمي إضافي عن {title}.",
                "details": {"explanation": "Core concept explanation"},
                "details_ar": {"explanation": "شرح المفهوم الأساسي"},
                "points": 15
            })

        return cards

    def _generate_fallback_content(
        self,
        title: str,
        description: str,
        difficulty: str,
        target_card_count: int,
        duration_hours: int,
        category,
    ) -> Dict:
        """Generate high-quality fallback content if Nova Pro fails."""
        logger.info(f"⚠️  Using enhanced fallback for {target_card_count} cards")

        distribution = self._calculate_distribution(target_card_count)

        metadata = {
            "title": title,
            "title_ar": title,
            "slug": slugify(title),
            "description": description,
            "description_ar": description,
            "subtitle": f"Master {title}",
            "subtitle_ar": f"إتقان {title}",
            "difficulty": difficulty,
            "duration_hours": duration_hours,
            "pricing_type": "free",
            "status": "draft",
            "language": "en",
            "learning_outcomes": [
                f"Understand core concepts of {title}",
                f"Apply {title} principles in practice",
                f"Master fundamental skills",
                f"Build real-world projects",
                f"Demonstrate proficiency"
            ],
            "learning_outcomes_ar": [
                f"فهم المفاهيم الأساسية لـ {title}",
                f"تطبيق مبادئ {title} في الممارسة",
                f"إتقان المهارات الأساسية",
                f"بناء مشاريع واقعية",
                f"إظهار الكفاءة"
            ],
            "prerequisites": "Basic knowledge of the subject area",
            "prerequisites_ar": "معرفة أساسية بالموضوع",
            "skills_covered": [title.split()[0], "Problem Solving", "Practical Application"],
            "meta_description": description[:160],
            "meta_description_ar": description[:160],
        }

        cards = []
        card_order = 1

        # Generate knowledge cards
        for i in range(distribution["knowledge"]):
            cards.append({
                "card_type": "knowledge",
                "order": card_order,
                "title": f"{title} - Concept {i + 1}",
                "title_ar": f"{title} - المفهوم {i + 1}",
                "content": f"Core educational content about {title}. {description}",
                "content_ar": f"محتوى تعليمي أساسي عن {title}",
                "details": {
                    "explanation": f"Detailed explanation of concept {i + 1}",
                    "example": "Practical real-world example",
                    "whyItMatters": "Relevance to real-world applications",
                    "keyTakeaways": ["Key point 1", "Key point 2", "Key point 3"]
                },
                "details_ar": {
                    "explanation": f"شرح مفصل للمفهوم {i + 1}",
                    "example": "مثال عملي من الواقع",
                    "whyItMatters": "الصلة بالتطبيقات الواقعية",
                    "keyTakeaways": ["نقطة أساسية 1", "نقطة أساسية 2", "نقطة أساسية 3"]
                },
                "points": 15,
                "is_preview": card_order <= 3,
                "is_active": True,
            })
            card_order += 1

        # Generate quiz cards
        for i in range(distribution["quiz"]):
            cards.append({
                "card_type": "quiz",
                "order": card_order,
                "title": f"Quiz: {title} Question {i + 1}",
                "title_ar": f"اختبار: {title} السؤال {i + 1}",
                "content": f"Test your knowledge of {title}. Which statement is correct?",
                "content_ar": f"اختبر معرفتك بـ {title}. أي عبارة صحيحة؟",
                "details": {
                    "options": ["Option A", "Option B - Correct", "Option C", "Option D"],
                    "correctAnswer": 1,
                    "explanation": "Option B is correct because it accurately describes the concept",
                    "wrongAnswerExplanations": [
                        "Option A is incorrect due to...",
                        "Option C misses the key point...",
                        "Option D confuses the concept with..."
                    ]
                },
                "details_ar": {
                    "options": ["الخيار أ", "الخيار ب - صحيح", "الخيار ج", "الخيار د"],
                    "correctAnswer": 1,
                    "explanation": "الخيار ب صحيح لأنه يصف المفهوم بدقة",
                    "wrongAnswerExplanations": [
                        "الخيار أ خطأ بسبب...",
                        "الخيار ج يفتقد النقطة الأساسية...",
                        "الخيار د يخلط المفهوم مع..."
                    ]
                },
                "points": 20,
                "is_preview": False,
                "is_active": True,
            })
            card_order += 1

        # Generate action cards
        for i in range(distribution["action"]):
            cards.append({
                "card_type": "action",
                "order": card_order,
                "title": f"Practice: {title} Exercise {i + 1}",
                "title_ar": f"تطبيق: {title} التمرين {i + 1}",
                "content": f"Complete this hands-on exercise to practice {title}.",
                "content_ar": f"أكمل هذا التمرين العملي لممارسة {title}.",
                "details": {
                    "timeLimit": "25 minutes",
                    "instructions": [
                        "Step 1: Begin with preparation",
                        "Step 2: Execute the main task",
                        "Step 3: Verify and document results"
                    ],
                    "expectedOutput": "Complete working solution",
                    "evaluationCriteria": [
                        "Correctness of implementation",
                        "Code quality and structure",
                        "Documentation completeness"
                    ],
                    "instructorTip": "Take time to plan before implementing"
                },
                "details_ar": {
                    "timeLimit": "25 دقيقة",
                    "instructions": [
                        "الخطوة 1: ابدأ بالتحضير",
                        "الخطوة 2: نفذ المهمة الرئيسية",
                        "الخطوة 3: تحقق ووثق النتائج"
                    ],
                    "expectedOutput": "حل عملي كامل",
                    "evaluationCriteria": [
                        "صحة التنفيذ",
                        "جودة وبنية الكود",
                        "اكتمال التوثيق"
                    ],
                    "instructorTip": "خذ وقتك للتخطيط قبل التنفيذ"
                },
                "points": 25,
                "is_preview": False,
                "is_active": True,
            })
            card_order += 1

        # Generate discussion cards
        for i in range(distribution["discussion"]):
            cards.append({
                "card_type": "discussion",
                "order": card_order,
                "title": f"Reflect: {title} Insight {i + 1}",
                "title_ar": f"تأمل: {title} رؤية {i + 1}",
                "content": f"Reflect on what you've learned about {title} and its applications.",
                "content_ar": f"تأمل فيما تعلمته عن {title} وتطبيقاته.",
                "details": {
                    "discussionGoal": "Develop critical thinking about the topic",
                    "followUp": "Apply insights to real-world scenarios",
                    "guidingQuestions": [
                        "How does this apply to your work?",
                        "What challenges might you face?",
                        "How would you explain this to others?"
                    ]
                },
                "details_ar": {
                    "discussionGoal": "تطوير التفكير النقدي حول الموضوع",
                    "followUp": "تطبيق الرؤى على سيناريوهات واقعية",
                    "guidingQuestions": [
                        "كيف ينطبق هذا على عملك؟",
                        "ما التحديات التي قد تواجهها؟",
                        "كيف تشرح هذا للآخرين؟"
                    ]
                },
                "points": 10,
                "is_preview": False,
                "is_active": True,
            })
            card_order += 1

        # Generate power cards
        for i in range(distribution["power"]):
            cards.append({
                "card_type": "power",
                "order": card_order,
                "title": f"Power Boost: {title} Mastery",
                "title_ar": f"قوة إضافية: إتقان {title}",
                "content": f"Unlock enhanced learning for {title}!",
                "content_ar": f"افتح التعلم المعزز لـ {title}!",
                "details": {
                    "usageRule": "Activate before starting a challenging exercise",
                    "learningEffect": "Double points on next completed card",
                    "duration": "One card"
                },
                "details_ar": {
                    "usageRule": "فعّل قبل بدء تمرين صعب",
                    "learningEffect": "نقاط مضاعفة على البطاقة التالية المكتملة",
                    "duration": "بطاقة واحدة"
                },
                "points": 5,
                "is_preview": False,
                "is_active": True,
            })
            card_order += 1

        return {
            "metadata": metadata,
            "cards": cards,
        }

    def _determine_category(self, title: str, description: str):
        """Determine best category using platform keywords."""
        from api.courses.models import CourseCategory

        title_lower = title.lower()
        desc_lower = description.lower()

        keywords = {
            "programming": ["python", "java", "javascript", "code", "programming", "software", "web", "app", "react", "node"],
            "business": ["business", "marketing", "management", "finance", "entrepreneurship", "startup", "sales"],
            "design": ["design", "ui", "ux", "graphic", "photoshop", "figma", "illustrator"],
            "data": ["data", "analytics", "statistics", "machine learning", "ai", "artificial intelligence", "data science"],
            "cybersecurity": ["security", "cyber", "hacking", "network", "penetration", "ethical"],
        }

        for category_slug, words in keywords.items():
            if any(word in title_lower or word in desc_lower for word in words):
                category = CourseCategory.objects.filter(slug__icontains=category_slug).first()
                if category:
                    return category

        return CourseCategory.objects.filter(is_active=True).first()

    def _estimate_duration(self, card_count: int, difficulty: str) -> int:
        """Estimate course duration based on cards and difficulty."""
        base_minutes = card_count * 10

        if difficulty == "advanced":
            base_minutes = int(base_minutes * 1.5)
        elif difficulty == "intermediate":
            base_minutes = int(base_minutes * 1.2)

        return max(1, base_minutes // 60)

    def _get_instructor(self, instructor_email: str):
        """Get instructor user."""
        from django.contrib.auth import get_user_model
        User = get_user_model()

        try:
            return User.objects.get(email=instructor_email)
        except User.DoesNotExist:
            return User.objects.filter(is_superuser=True).first()

    def create_course_in_database(self, generated_data: Dict) -> Optional["Course"]:
        """Create course and cards in database with exact platform structure."""
        from api.courses.models import Course, Card

        try:
            course_data = generated_data["course"]
            cards_data = generated_data["cards"]
            instructor = generated_data["instructor"]
            category = generated_data["category"]

            logger.info(f"💾 Creating course: {course_data['title']}")

            # Create course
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

            logger.info(f"✅ Course created: ID={course.id}")

            # Create cards
            for card_data in cards_data:
                card_type_prefix = card_data["card_type"][0]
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

            course.calculate_totals()

            logger.info(f"✅ Created {course.total_cards} cards, {course.total_points} total points")

            # --- Knowledge Infrastructure Hooks ---
            try:
                from services.knowledge_service import get_knowledge_service
                ks = get_knowledge_service()

                # Auto-cite sources used during generation
                source_ids_used = getattr(self, '_source_ids_used', [])
                for source_id in source_ids_used:
                    ks.create_citation(
                        source_id=source_id,
                        content_object=course,
                        citation_context="Used as reference during AI generation",
                    )
                if source_ids_used:
                    logger.info(f"📚 Auto-cited {len(source_ids_used)} sources")

                # Log generation audit
                generation_time = getattr(self, '_last_generation_time_ms', 0)
                ks.log_generation(
                    content_object=course,
                    model_id=self.NOVA_MODEL,
                    temperature=self.TEMPERATURE,
                    max_tokens=self.MAX_TOKENS,
                    generation_time_ms=generation_time,
                    metadata={
                        "title": course.title,
                        "card_count": course.total_cards,
                        "source_ids": source_ids_used,
                    },
                )
                logger.info(f"📝 Generation audit logged")
            except Exception as audit_err:
                logger.debug(f"Knowledge hooks skipped: {audit_err}")

            return course

        except Exception as e:
            logger.error(f"❌ Error creating course: {e}", exc_info=True)
            return None


# Singleton
_enhanced_generator = None


def get_enhanced_generator() -> EnhancedCourseGenerator:
    """Get singleton instance of enhanced course generator."""
    global _enhanced_generator
    if _enhanced_generator is None:
        _enhanced_generator = EnhancedCourseGenerator()
    return _enhanced_generator
