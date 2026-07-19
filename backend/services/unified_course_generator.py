"""
UNIFIED COURSE GENERATION SERVICE - Production-Ready AI Course Generator
=========================================================================

This is the single source of truth for ALL course generation in E-USAM.
Consolidates all previous generation logic with strengthened quality rules.

Key Features:
- Bilingual content generation (EN/AR) with proper technical term handling
- Minimum 30 cards per course (enforced)
- Comprehensive content with no gaps
- Integration with CourseRequest workflow
- Automatic category classification
- Quality validation at every step
- Translation queue integration
- Admin approval workflow support
- Two modes: Automatic generation and Manual approval

Author: E-USAM Platform
Last Updated: 2026-07-20
"""

import logging
import json
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from django.utils.text import slugify
from django.utils import timezone
from django.db import transaction
from django.conf import settings

logger = logging.getLogger(__name__)


# ============================================================================
# CONTENT QUALITY STANDARDS (MANDATORY FOR ALL GENERATED COURSES)
# ============================================================================

CONTENT_QUALITY_RULES = """
MANDATORY CONTENT QUALITY STANDARDS:

1. COMPREHENSIVENESS:
   - Cover topic from ALL angles: theory → application → examples → edge cases → best practices
   - No topic gaps - if you start explaining X, complete X fully before moving on
   - Each module should feel like a complete mini-course on its subtopic
   - Progressive difficulty: fundamentals → intermediate → advanced → expert
   - Cross-reference related concepts appropriately

2. INFORMATION DENSITY:
   - Every card must be information-dense with practical value
   - NO filler content, NO vague statements, NO fluff
   - Each sentence should teach something new or reinforce with examples
   - Knowledge cards: 3-4 dense paragraphs (explanation + real example + why it matters)
   - Quiz cards: 4 plausible options (not obviously wrong) + detailed explanation
   - Action cards: Clear deliverables + evaluation criteria + instructor guidance

3. ACCURACY & AUTHORITY:
   - Use accurate, up-to-date, research-backed information only
   - Include real companies, real numbers, real code, real scenarios
   - When mentioning frameworks/tools, use their current version best practices
   - Reference industry standards (OWASP, ISO, IEEE, etc.) where appropriate
   - NO outdated information (e.g., don't teach Python 2, ES5 without context)

4. PRACTICAL APPLICATION:
   - Every concept must connect to real-world application
   - Include concrete examples: "Instagram uses this", "GitHub's approach is...", "React implements..."
   - Code examples must be production-quality (not toy examples)
   - Action cards must mirror actual job tasks
   - Discussion cards should surface real industry debates

5. PROGRESSIVE STRUCTURE:
   - Module 1: Fundamentals + Core Concepts
   - Module 2-3: Intermediate Applications
   - Module 4-5: Advanced Techniques
   - Module 6+: Expert Topics + Integration + Capstone
   - Each module builds on previous (but is also standalone understandable)

6. MINIMUM QUANTITY (ENFORCED):
   - Minimum 30 cards per course (ideally 32-40 for thorough coverage)
   - Minimum 5 modules (ideally 6-8)
   - Card distribution:
     * 50% Knowledge cards (k1, k2, k3...) - 15+ cards
     * 25% Quiz cards (q1, q2, q3...) - 8+ cards
     * 15% Action cards (a1, a2, a3...) - 5+ cards
     * 7% Discussion cards (d1, d2...) - 2-3 cards
     * 3% Power cards (p1) - 1 card
"""

LOCALIZATION_RULES = """
BILINGUAL CONTENT RULES (ARABIC & ENGLISH):

1. ENGLISH CONTENT:
   - Clear, professional, native-level English
   - Technical terms in English (API, SQL, HTTP, React, Docker, etc.)
   - Use industry-standard terminology
   - Code examples always in English
   - Framework/library names in English

2. ARABIC CONTENT:
   - Natural, professional Arabic (MSA - Modern Standard Arabic)
   - Keep technical terms in English when appropriate:
     * Programming: API, HTTP, REST, SQL, NoSQL, Git, Docker, Kubernetes
     * Frameworks: React, Vue, Django, Flask, TensorFlow, Kubernetes
     * Concepts with no good Arabic equivalent: "localhost", "server", "cache"
   - Translate concepts and explanations fully
   - Use Arabic numerals (۱،۲،۳) for Arabic text, Western numerals (1,2,3) for English text
   - Maintain RTL formatting in UI (handled by frontend)

3. TECHNICAL TERM PRESERVATION:
   - When a term is better understood in English globally, keep it in English
   - Example: "استخدم API للتعامل مع البيانات" (Use API to interact with data) ✅
   - NOT: "استخدم واجهة برمجة التطبيقات للتعامل مع البيانات" ❌ (unnecessarily verbose)

4. SYNCHRONIZATION:
   - Arabic and English versions must convey identical information
   - Same examples, same numbers, same code snippets
   - If English has 5 bullet points, Arabic has 5 bullet points
   - NO content drift between languages

5. FIELD-BY-FIELD TRANSLATION:
   - title → title_ar
   - description → description_ar
   - content → content_ar
   - learning_outcomes → learning_outcomes_ar (JSON array)
   - details → details_ar (JSON object with same keys)
"""

CARD_TYPE_SPECIFICATIONS = """
CARD TYPE DETAILED SPECIFICATIONS:

1. KNOWLEDGE CARDS (k1, k2, k3...):
   Structure:
   {
     "card_id": "k1",
     "card_type": "knowledge",
     "title": "Clear, Specific Title (5-10 words)",
     "title_ar": "عنوان واضح ومحدد",
     "content": "Hook paragraph (2-3 sentences that grab attention)",
     "content_ar": "فقرة جذابة تشد الانتباه",
     "details": {
       "explanation": "3-4 dense paragraphs explaining the concept thoroughly. Include: what it is, how it works, when to use it, common patterns.",
       "example": "Real-world example with specifics: Company names (Google, Netflix), actual numbers, real code snippets, production scenarios. Minimum 4-5 sentences.",
       "whyItMatters": "Professional relevance - why this matters for their career, what problems it solves, what happens if you don't know this. 2-3 sentences.",
       "commonMistakes": "[Optional] Top 2-3 mistakes beginners make with this concept.",
       "bestPractices": "[Optional] 2-3 industry best practices."
     },
     "details_ar": {
       // Same structure, Arabic content
     },
     "points": 10,
     "order": 1,
     "is_preview": true  // Only for k1
   }

2. QUIZ CARDS (q1, q2, q3...):
   Structure:
   {
     "card_id": "q1",
     "card_type": "quiz",
     "title": "Clear Question Title",
     "title_ar": "عنوان السؤال",
     "content": "The actual question (clear, unambiguous)",
     "content_ar": "السؤال الفعلي",
     "details": {
       "options": [
         "Option A - must be plausible (not obviously wrong)",
         "Option B - correct answer",
         "Option C - common misconception",
         "Option D - plausible alternative"
       ],
       "correctAnswer": 1,  // 0-indexed (B in this case)
       "explanation": "2-3 sentences: Why B is correct, why A/C/D are wrong. Reference specific concepts from knowledge cards.",
       "wrongAnswerExplanations": [
         "Why A is wrong: ...",
         "Why C is wrong: ...",
         "Why D is wrong: ..."
       ]
     },
     "details_ar": {
       // Same structure, Arabic content
     },
     "points": 15,
     "order": 5
   }

   Quiz Quality Rules:
   - All 4 options must be plausible to someone who half-understands the topic
   - Avoid "All of the above" or "None of the above" (lazy design)
   - Test understanding, not memorization
   - Reference specific concepts from earlier cards

3. ACTION CARDS (a1, a2, a3...):
   Structure:
   {
     "card_id": "a1",
     "card_type": "action",
     "title": "Clear Exercise Title",
     "title_ar": "عنوان التمرين",
     "content": "Exercise description (what to build/do)",
     "content_ar": "وصف التمرين",
     "details": {
       "timeLimit": "20 minutes",
       "instructions": [
         "Step 1: Specific instruction",
         "Step 2: Specific instruction",
         "Step 3: ...",
         "Step 4: ..."
       ],
       "expectedOutput": "Detailed description of what the final deliverable should look like. Be specific: 'A function that...', 'A table with columns...', 'A mockup showing...'",
       "evaluationCriteria": [
         "Criterion 1: Does it...",
         "Criterion 2: Does it...",
         "Criterion 3: ..."
       ],
       "instructorTip": "Guidance for learners: common mistakes to avoid, which concepts to review, hints without giving away the answer.",
       "starterCode": "[Optional] Starter code template if applicable"
     },
     "details_ar": {
       // Same structure, Arabic content
     },
     "points": 20,  // or 25 for complex exercises
     "order": 10
   }

   Action Card Quality Rules:
   - Must be completable with concepts taught so far
   - Clear success criteria (learner knows when they're done)
   - Realistic time limits (test with yourself)
   - Mirrors real job tasks

4. DISCUSSION CARDS (d1, d2...):
   Structure:
   {
     "card_id": "d1",
     "card_type": "discussion",
     "title": "Discussion Topic",
     "title_ar": "موضوع المناقشة",
     "content": "Open-ended question or scenario",
     "content_ar": "سؤال مفتوح أو سيناريو",
     "details": {
       "prompt": "Main discussion prompt (3-4 sentences setting up the debate/reflection)",
       "discussionPoints": [
         "Point 1 to consider",
         "Point 2 to consider",
         "Point 3 to consider"
       ],
       "evaluationCriteria": [
         "Quality response demonstrates...",
         "Response shows understanding of...",
         "Response considers..."
       ]
     },
     "details_ar": {
       // Same structure, Arabic content
     },
     "points": 15,
     "order": 15
   }

   Discussion Card Quality Rules:
   - Should surface real industry debates (tabs vs spaces, monolith vs microservices, etc.)
   - No single "correct" answer
   - Encourages critical thinking
   - Connects to real-world decisions

5. POWER CARDS (p1):
   Structure:
   {
     "card_id": "p1",
     "card_type": "power",
     "title": "Challenge/Review Activity",
     "title_ar": "تحدي أو نشاط مراجعة",
     "content": "Description of the peer review/challenge activity",
     "content_ar": "وصف نشاط المراجعة أو التحدي",
     "details": {
       "usageRule": "How/when to use this card: 'Post your work and receive feedback from 3 peers'",
       "learningEffect": "What educational benefit this provides: 'Defending your decisions forces deeper understanding'",
       "instructions": [
         "Step 1: ...",
         "Step 2: ...",
         "Step 3: ..."
       ]
     },
     "details_ar": {
       // Same structure, Arabic content
     },
     "points": 0,  // Power cards give no XP, they're meta-learning
     "order": 32
   }

   Power Card Quality Rules:
   - Typically the final card in a course
   - Encourages peer interaction
   - Meta-learning (learning about learning)
   - Optional but valuable
"""


@dataclass
class CourseGenerationRequest:
    """Standardized request object for course generation"""
    title: str
    title_ar: str
    difficulty: str  # beginner/intermediate/advanced
    duration_hours: int
    category_id: Optional[int]
    learning_objectives: List[str]
    learning_objectives_ar: List[str]
    target_audience: str
    target_audience_ar: str
    required_skills: List[str]
    required_skills_ar: List[str]
    industry: str
    reason: str
    conversation_context: dict
    request_id: Optional[int] = None
    auto_mode: bool = True  # Automatic generation or manual approval


class UnifiedCourseGenerator:
    """
    Unified Course Generation Service - Single source of truth for AI course generation.

    Handles:
    - Full course generation from CourseRequest
    - Bilingual content (EN/AR) with proper technical term handling
    - Quality validation (minimum 30 cards, comprehensive coverage)
    - Automatic category classification
    - Translation queue integration
    - Admin approval workflow
    """

    def __init__(self):
        """Initialize with AI service"""
        from services.ai_service import get_ai_service, TaskType
        self.ai = get_ai_service()
        self.TaskType = TaskType

        # Quality thresholds
        self.MIN_CARDS = 30
        self.TARGET_CARDS = 35
        self.MIN_MODULES = 5
        self.TARGET_MODULES = 7

        # Card distribution targets
        self.CARD_DISTRIBUTION = {
            "knowledge": 0.50,  # 50%
            "quiz": 0.25,       # 25%
            "action": 0.15,     # 15%
            "discussion": 0.07, # 7%
            "power": 0.03       # 3%
        }

    def generate_full_course(self, request: CourseGenerationRequest) -> dict:
        """
        Main entry point for course generation.

        Workflow:
        1. Auto-classify course if no category assigned
        2. Generate course metadata (title, description, learning outcomes)
        3. Generate module structure (5-8 modules with lesson outlines)
        4. For each module, generate cards (knowledge, quiz, action, discussion)
        5. Create Django models (Course, CourseModule, Lesson, Card)
        6. Validate quality (minimum cards, content density)
        7. Queue translation jobs
        8. Link to CourseRequest if provided

        Args:
            request: CourseGenerationRequest with all required fields

        Returns:
            dict with success status and course details
        """
        logger.info(f"🚀 Starting full course generation: '{request.title}'")

        try:
            # Step 0: Auto-classify if needed
            if not request.category_id:
                request = self._auto_classify_course(request)

            # Step 1: Generate metadata
            logger.info("📝 Step 1: Generating course metadata...")
            metadata = self._generate_course_metadata(request)
            if not metadata:
                return {"success": False, "error": "Failed to generate metadata"}

            # Step 2: Generate module structure
            logger.info("📚 Step 2: Generating module structure...")
            modules = self._generate_module_structure(request, metadata)
            if not modules or len(modules) < self.MIN_MODULES:
                return {"success": False, "error": f"Generated only {len(modules) if modules else 0} modules, minimum is {self.MIN_MODULES}"}

            # Step 3: Generate cards for each module
            logger.info(f"🎴 Step 3: Generating cards for {len(modules)} modules...")
            all_cards = []
            for idx, module in enumerate(modules, start=1):
                logger.info(f"  Module {idx}/{len(modules)}: {module.get('title', 'Untitled')}")
                cards = self._generate_module_cards(
                    module_data=module,
                    module_num=idx,
                    total_modules=len(modules),
                    difficulty=request.difficulty,
                    course_context=metadata
                )
                if not cards:
                    logger.warning(f"  ⚠️ No cards generated for module {idx}")
                    continue
                all_cards.extend(cards)
                logger.info(f"  ✅ Generated {len(cards)} cards for module {idx}")

            # Step 4: Validate minimum card count
            if len(all_cards) < self.MIN_CARDS:
                return {
                    "success": False,
                    "error": f"Generated only {len(all_cards)} cards, minimum is {self.MIN_CARDS}"
                }

            # Step 5: Validate card distribution
            if not self._validate_card_distribution(all_cards):
                logger.warning("⚠️ Card distribution doesn't match targets, but proceeding...")

            # Step 6: Create Django models in transaction
            logger.info("💾 Step 4: Creating Django models...")
            with transaction.atomic():
                course = self._create_course_models(
                    metadata=metadata,
                    request=request,
                    modules=modules,
                    all_cards=all_cards
                )

            # Step 7: Queue translation
            logger.info("🌐 Step 5: Queueing translation jobs...")
            self._queue_translation(course)

            # Step 8: Link to CourseRequest
            if request.request_id:
                self._link_to_request(request.request_id, course)

            logger.info(f"✅ Course generation complete: '{course.title}' (#{course.id}) with {len(all_cards)} cards")

            return {
                "success": True,
                "course_id": course.id,
                "course_slug": course.slug,
                "title": course.title,
                "title_ar": course.title_ar,
                "modules_count": len(modules),
                "cards_count": len(all_cards),
                "status": course.status
            }

        except Exception as e:
            logger.exception(f"❌ Course generation failed: {e}")
            return {"success": False, "error": str(e)}

    def _auto_classify_course(self, request: CourseGenerationRequest) -> CourseGenerationRequest:
        """
        Auto-classify course into appropriate category, domain, difficulty, and duration.
        Uses AI with full taxonomy context.
        """
        from api.courses.models import CourseCategory, Domain

        logger.info("🔍 Auto-classifying course...")

        # Get taxonomy
        domains = list(Domain.objects.filter(active=True).values("id", "name", "slug", "description"))
        categories = list(CourseCategory.objects.filter(is_active=True).select_related("domain", "parent").values(
            "id", "name", "slug", "domain__name", "parent__name"
        ))

        prompt = f"""Classify this course into the best-fitting category from E-USAM's taxonomy.

COURSE DETAILS:
Title: {request.title}
Title (AR): {request.title_ar}
Industry: {request.industry or 'General'}
Target Audience: {request.target_audience}
Learning Objectives: {json.dumps(request.learning_objectives[:5], ensure_ascii=False)}
Required Skills: {json.dumps(request.required_skills, ensure_ascii=False)}
Reason for Request: {request.reason}

AVAILABLE DOMAINS:
{json.dumps(domains, indent=2, ensure_ascii=False)}

AVAILABLE CATEGORIES:
{json.dumps(categories[:50], indent=2, ensure_ascii=False)}

Analyze the course topic and determine:
1. Best-matching category ID from the list
2. Appropriate difficulty level (beginner/intermediate/advanced)
3. Estimated duration in hours (realistic for comprehensive coverage)

Return ONLY valid JSON:
{{
    "category_id": <integer>,
    "domain_id": <integer>,
    "difficulty": "beginner" | "intermediate" | "advanced",
    "duration_hours": <integer 6-40>,
    "reasoning": "Brief explanation"
}}"""

        response = self.ai._call_api(
            prompt=prompt,
            task_type=self.TaskType.COURSE_GENERATION,
            max_tokens=500,
            temperature=0.3,
            system_prompt="You are a course classification expert. Return ONLY valid JSON."
        )

        result = self.ai._parse_json_response(response)

        if result and isinstance(result, dict):
            request.category_id = result.get("category_id")
            request.difficulty = result.get("difficulty", request.difficulty)
            request.duration_hours = result.get("duration_hours", request.duration_hours)
            logger.info(f"✅ Auto-classified: category_id={request.category_id}, difficulty={request.difficulty}, duration={request.duration_hours}h")
        else:
            logger.warning("⚠️ Auto-classification failed, using defaults")
            # Fallback to first active category
            fallback = CourseCategory.objects.filter(is_active=True).first()
            if fallback:
                request.category_id = fallback.id

        return request

    def _generate_course_metadata(self, request: CourseGenerationRequest) -> Optional[dict]:
        """
        Generate comprehensive bilingual course metadata.

        Returns metadata dict with all required fields for Course model.
        """
        logger.info("Generating course metadata...")

        prompt = f"""Generate comprehensive BILINGUAL course metadata for E-USAM platform.

{CONTENT_QUALITY_RULES}

{LOCALIZATION_RULES}

COURSE DETAILS:
Title: {request.title}
Title (AR): {request.title_ar}
Difficulty: {request.difficulty}
Duration: {request.duration_hours} hours
Industry: {request.industry}
Target Audience: {request.target_audience}
Learning Objectives: {json.dumps(request.learning_objectives, ensure_ascii=False)}
Required Skills: {json.dumps(request.required_skills, ensure_ascii=False)}

Generate COMPLETE metadata with:
1. Bilingual title (professional, engaging) - if request.title is already good, keep it or improve slightly
2. Bilingual subtitle (one-line value proposition)
3. Bilingual description (3-5 dense paragraphs: what course covers, who it's for, what you'll build, career value)
4. Learning outcomes (6-8 specific, measurable outcomes) - BILINGUAL
5. Skills covered (8-12 skills) - BILINGUAL
6. Prerequisites (what to know before starting) - BILINGUAL
7. What you'll learn (5-7 key takeaways) - BILINGUAL

Remember: Keep technical terms in English in Arabic content when appropriate.

Return ONLY valid JSON:
{{
    "title": "...",
    "title_ar": "...",
    "slug": "url-friendly-slug",
    "subtitle": "...",
    "subtitle_ar": "...",
    "description": "3-5 dense paragraphs...",
    "description_ar": "3-5 dense paragraphs...",
    "learning_outcomes": ["Outcome 1", "Outcome 2", ...],
    "learning_outcomes_ar": ["النتيجة ۱", "النتيجة ۲", ...],
    "skills_covered": ["Skill 1", "Skill 2", ...],
    "skills_covered_ar": ["المهارة ۱", "المهارة ۲", ...],
    "prerequisites": ["Prerequisite 1", "Prerequisite 2", ...],
    "prerequisites_ar": ["المتطلب ۱", "المتطلب ۲", ...],
    "what_you_learn": ["Key takeaway 1", ...],
    "what_you_learn_ar": ["النقطة الرئيسية ۱", ...]
}}"""

        response = self.ai._call_api(
            prompt=prompt,
            task_type=self.TaskType.COURSE_GENERATION,
            max_tokens=3000,
            temperature=0.7,
            system_prompt=CONTENT_QUALITY_RULES + "\n" + LOCALIZATION_RULES
        )

        metadata = self.ai._parse_json_response(response)

        if not metadata or not isinstance(metadata, dict):
            logger.error("Failed to parse metadata JSON")
            return None

        # Validate required fields
        required = ["title", "title_ar", "slug", "description", "description_ar", "learning_outcomes", "learning_outcomes_ar"]
        missing = [f for f in required if not metadata.get(f)]
        if missing:
            logger.error(f"Missing required metadata fields: {missing}")
            return None

        logger.info(f"✅ Metadata generated: {metadata.get('title')}")
        return metadata

    def _generate_module_structure(self, request: CourseGenerationRequest, metadata: dict) -> Optional[List[dict]]:
        """
        Generate module/chapter structure for the course.

        Returns list of module dicts with title, description, lesson outlines.
        """
        logger.info("Generating module structure...")

        prompt = f"""Generate a comprehensive module structure for this E-USAM course.

{CONTENT_QUALITY_RULES}

{LOCALIZATION_RULES}

COURSE METADATA:
Title: {metadata['title']}
Difficulty: {request.difficulty}
Duration: {request.duration_hours} hours
Learning Outcomes: {json.dumps(metadata['learning_outcomes'][:5], ensure_ascii=False)}
Skills: {json.dumps(metadata.get('skills_covered', [])[:8], ensure_ascii=False)}

Generate {self.TARGET_MODULES} modules (minimum {self.MIN_MODULES}) with:
- Progressive difficulty (Module 1 = fundamentals, Module N = advanced/integration)
- Each module = 1-2 hours of learning (adjust based on total duration)
- BILINGUAL titles and descriptions
- Logical topic progression (each builds on previous)
- Comprehensive coverage (no topic gaps)

Each module should outline 2-4 key lessons/topics to be covered.

Return ONLY valid JSON:
{{
    "modules": [
        {{
            "position": 1,
            "title": "Module 1 Title",
            "title_ar": "عنوان الوحدة ۱",
            "description": "What this module covers (2-3 sentences)",
            "description_ar": "ما تغطيه هذه الوحدة",
            "lesson_outlines": [
                "Lesson topic 1",
                "Lesson topic 2",
                "Lesson topic 3"
            ],
            "lesson_outlines_ar": ["موضوع الدرس ۱", "موضوع الدرس ۲", "موضوع الدرس ۳"],
            "estimated_minutes": 90
        }},
        // ... more modules (minimum {self.MIN_MODULES}, target {self.TARGET_MODULES})
    ]
}}"""

        response = self.ai._call_api(
            prompt=prompt,
            task_type=self.TaskType.COURSE_GENERATION,
            max_tokens=3000,
            temperature=0.7,
            system_prompt=CONTENT_QUALITY_RULES + "\n" + LOCALIZATION_RULES
        )

        result = self.ai._parse_json_response(response)

        if not result or not isinstance(result, dict) or "modules" not in result:
            logger.error("Failed to parse module structure JSON")
            return None

        modules = result["modules"]

        if len(modules) < self.MIN_MODULES:
            logger.warning(f"Generated only {len(modules)} modules, minimum is {self.MIN_MODULES}")
            return None

        logger.info(f"✅ Module structure generated: {len(modules)} modules")
        return modules

    def _generate_module_cards(
        self,
        module_data: dict,
        module_num: int,
        total_modules: int,
        difficulty: str,
        course_context: dict
    ) -> List[dict]:
        """
        Generate cards for a specific module.

        Returns list of card dicts with all required fields.
        """
        # Calculate target cards for this module
        target_cards_per_module = self.TARGET_CARDS // total_modules
        if module_num == 1:
            target_cards_per_module += 2  # First module gets slightly more (intro)
        elif module_num == total_modules:
            target_cards_per_module += 1  # Last module gets power card

        prompt = f"""Generate comprehensive cards for this module in E-USAM course.

{CONTENT_QUALITY_RULES}

{LOCALIZATION_RULES}

{CARD_TYPE_SPECIFICATIONS}

COURSE CONTEXT:
Title: {course_context['title']}
Difficulty: {difficulty}
Module {module_num}/{total_modules}: {module_data['title']}
Module Description: {module_data['description']}
Lesson Topics: {json.dumps(module_data.get('lesson_outlines', []), ensure_ascii=False)}

Generate approximately {target_cards_per_module} cards for this module with distribution:
- Knowledge cards (50%): {int(target_cards_per_module * 0.5)} cards - Deep explanations
- Quiz cards (25%): {int(target_cards_per_module * 0.25)} cards - Test understanding
- Action cards (15%): {int(target_cards_per_module * 0.15)} cards - Practical exercises
- Discussion cards (7%): 1-2 cards - Reflection/debate
- Power card (only if last module): 1 card

Card ID format: k{module_num}-1, k{module_num}-2, q{module_num}-1, a{module_num}-1, etc.

CRITICAL REQUIREMENTS:
- Each knowledge card: detailed explanation (3-4 paragraphs) + real example + why it matters
- Each quiz card: 4 plausible options + detailed explanation why each is right/wrong
- Each action card: clear deliverable + step-by-step instructions + evaluation criteria
- All cards: BILINGUAL (title, content, details)
- Technical terms in English preserved in Arabic content
- Progressive difficulty within module
- No topic gaps

Return ONLY valid JSON array:
[
    {{
        "card_id": "k{module_num}-1",
        "card_type": "knowledge",
        "title": "...",
        "title_ar": "...",
        "content": "...",
        "content_ar": "...",
        "details": {{...}},
        "details_ar": {{...}},
        "points": 10,
        "order": 1,
        "is_preview": {json.dumps(module_num == 1)}
    }},
    // ... more cards ({target_cards_per_module} total)
]"""

        response = self.ai._call_api(
            prompt=prompt,
            task_type=self.TaskType.COURSE_GENERATION,
            max_tokens=8000,  # Large context for comprehensive cards
            temperature=0.7,
            system_prompt=CONTENT_QUALITY_RULES + "\n" + LOCALIZATION_RULES + "\n" + CARD_TYPE_SPECIFICATIONS
        )

        cards = self.ai._parse_json_response(response)

        if not cards or not isinstance(cards, list):
            logger.error(f"Failed to parse cards JSON for module {module_num}")
            return []

        logger.info(f"  Generated {len(cards)} cards for module {module_num}")
        return cards

    def _validate_card_distribution(self, cards: List[dict]) -> bool:
        """Validate that card distribution matches targets"""
        card_types = {}
        for card in cards:
            card_type = card.get("card_type")
            card_types[card_type] = card_types.get(card_type, 0) + 1

        total = len(cards)
        actual_dist = {k: v/total for k, v in card_types.items()}

        logger.info(f"Card distribution: {json.dumps(actual_dist, indent=2)}")
        logger.info(f"Target distribution: {json.dumps(self.CARD_DISTRIBUTION, indent=2)}")

        # Allow 10% variance
        for card_type, target_pct in self.CARD_DISTRIBUTION.items():
            actual_pct = actual_dist.get(card_type, 0)
            if abs(actual_pct - target_pct) > 0.15:  # 15% tolerance
                logger.warning(f"⚠️ {card_type} distribution off: {actual_pct:.1%} vs {target_pct:.1%} target")
                return False

        return True

    def _create_course_models(
        self,
        metadata: dict,
        request: CourseGenerationRequest,
        modules: List[dict],
        all_cards: List[dict]
    ):
        """Create Django model instances in transaction"""
        from api.courses.models import Course, CourseModule, Lesson, Card, CourseCategory
        from api.users.models import User

        logger.info("Creating Django models...")

        # Get instructor (first superuser or first user)
        instructor = User.objects.filter(is_superuser=True).first() or User.objects.first()
        if not instructor:
            raise ValueError("No users found in database")

        # Get category
        category = None
        if request.category_id:
            category = CourseCategory.objects.filter(id=request.category_id, is_active=True).first()
        if not category:
            category = CourseCategory.objects.filter(is_active=True).first()

        # Create course
        course = Course.objects.create(
            title=metadata["title"],
            title_ar=metadata["title_ar"],
            slug=metadata.get("slug") or slugify(metadata["title"]),
            subtitle=metadata.get("subtitle", ""),
            subtitle_ar=metadata.get("subtitle_ar", ""),
            description=metadata["description"],
            description_ar=metadata["description_ar"],
            category=category,
            difficulty=request.difficulty,
            duration_hours=request.duration_hours,
            instructor=instructor,
            pricing_type="one_time",
            price=49.00,  # Default price
            status="draft",  # Requires admin review before publish
            language="en",
            age_group="18+",
            learning_outcomes=metadata.get("learning_outcomes", []),
            what_you_learn=metadata.get("what_you_learn", []),
            what_you_learn_ar=metadata.get("what_you_learn_ar", []),
            skills_covered=metadata.get("skills_covered", []),
            prerequisites=metadata.get("prerequisites", ""),
            total_cards=len(all_cards),
            total_points=sum(c.get("points", 10) for c in all_cards),
            published_at=timezone.now() if request.auto_mode else None,
            has_ai_tutor=True,
            has_certificates=True
        )

        logger.info(f"✅ Created Course: {course.title} (#{course.id})")

        # Create modules and cards
        card_global_order = 1
        for mod_idx, mod_data in enumerate(modules, start=1):
            module = CourseModule.objects.create(
                course=course,
                title=mod_data["title"],
                title_ar=mod_data["title_ar"],
                description=mod_data.get("description", ""),
                description_ar=mod_data.get("description_ar", ""),
                position=mod_idx,
                xp_reward=50,
                active=True
            )

            # Create lesson (one per module for simplicity)
            lesson = Lesson.objects.create(
                module=module,
                title=mod_data["title"],
                title_ar=mod_data["title_ar"],
                lesson_type="cards",
                position=1,
                estimated_min=mod_data.get("estimated_minutes", 60),
                xp_reward=30,
                active=True
            )

            # Create cards for this module
            module_cards = [c for c in all_cards if c.get("card_id", "").startswith(f"k{mod_idx}-") or
                                                      c.get("card_id", "").startswith(f"q{mod_idx}-") or
                                                      c.get("card_id", "").startswith(f"a{mod_idx}-") or
                                                      c.get("card_id", "").startswith(f"d{mod_idx}-") or
                                                      c.get("card_id", "").startswith(f"p{mod_idx}-")]

            for card_data in module_cards:
                Card.objects.create(
                    course=course,
                    card_id=card_data.get("card_id", f"c{card_global_order}"),
                    card_type=card_data.get("card_type", "knowledge"),
                    title=card_data.get("title", ""),
                    title_ar=card_data.get("title_ar", ""),
                    content=card_data.get("content", ""),
                    content_ar=card_data.get("content_ar", ""),
                    details=card_data.get("details", {}),
                    details_ar=card_data.get("details_ar", {}),
                    points=card_data.get("points", 10),
                    order=card_global_order,
                    is_preview=card_data.get("is_preview", False),
                    is_active=True
                )
                card_global_order += 1

        logger.info(f"✅ Created {len(modules)} modules and {len(all_cards)} cards")
        return course

    def _queue_translation(self, course):
        """Queue translation jobs for course content"""
        from api.translation.models import TranslationJob

        # Create translation job
        TranslationJob.objects.create(
            content_type="course",
            object_id=course.id,
            source_language="en",
            target_language="ar",
            status="pending"
        )

        logger.info(f"✅ Queued translation job for course #{course.id}")

    def _link_to_request(self, request_id: int, course):
        """Link generated course to CourseRequest"""
        from api.courses.models import CourseRequest

        try:
            course_request = CourseRequest.objects.get(id=request_id)
            course_request.mark_generated(course)
            logger.info(f"✅ Linked course to CourseRequest #{request_id}")
        except CourseRequest.DoesNotExist:
            logger.warning(f"CourseRequest #{request_id} not found")


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def generate_course_from_request(course_request_id: int) -> dict:
    """
    Generate course from CourseRequest ID.

    Usage:
        from services.unified_course_generator import generate_course_from_request
        result = generate_course_from_request(123)
    """
    from api.courses.models import CourseRequest

    try:
        course_request = CourseRequest.objects.get(id=course_request_id)
    except CourseRequest.DoesNotExist:
        return {"success": False, "error": f"CourseRequest #{course_request_id} not found"}

    # Convert to standardized request
    request = CourseGenerationRequest(
        title=course_request.title,
        title_ar=course_request.title_ar or "",
        difficulty=course_request.difficulty or "beginner",
        duration_hours=8,  # Default
        category_id=course_request.category_id,
        learning_objectives=course_request.learning_objectives or [],
        learning_objectives_ar=[],  # Will be generated
        target_audience=course_request.target_audience or "",
        target_audience_ar="",  # Will be generated
        required_skills=course_request.required_skills or [],
        required_skills_ar=[],  # Will be generated
        industry=course_request.industry or "",
        reason=course_request.reason,
        conversation_context=course_request.conversation_context or {},
        request_id=course_request.id,
        auto_mode=course_request.auto_approved
    )

    generator = UnifiedCourseGenerator()
    return generator.generate_full_course(request)


def generate_course_from_topic(topic: str, requirements: str = "", category_slug: str = None) -> dict:
    """
    Generate course from simple topic string (for admin/CLI usage).

    Usage:
        from services.unified_course_generator import generate_course_from_topic
        result = generate_course_from_topic("Cybersecurity Fundamentals", "Focus on OWASP Top 10")
    """
    from api.courses.models import CourseCategory

    # Get category ID
    category_id = None
    if category_slug:
        category = CourseCategory.objects.filter(slug=category_slug, is_active=True).first()
        if category:
            category_id = category.id

    # Create request
    request = CourseGenerationRequest(
        title=topic,
        title_ar="",  # Will be generated
        difficulty="intermediate",  # Will be auto-classified
        duration_hours=12,  # Will be auto-classified
        category_id=category_id,
        learning_objectives=[],  # Will be generated
        learning_objectives_ar=[],
        target_audience="General learners",
        target_audience_ar="المتعلمون العامون",
        required_skills=[],
        required_skills_ar=[],
        industry="Technology",
        reason=requirements or f"Admin-requested course on {topic}",
        conversation_context={},
        request_id=None,
        auto_mode=True
    )

    generator = UnifiedCourseGenerator()
    return generator.generate_full_course(request)
