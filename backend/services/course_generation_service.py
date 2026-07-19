"""
Course Generation Service - AI-powered comprehensive course generation.

DEPRECATED: This service is replaced by unified_course_generator.py
This file now acts as a compatibility wrapper.

For new code, use:
    from services.unified_course_generator import UnifiedCourseGenerator, generate_course_from_request

Handles the complete workflow from CourseRequest to published Course with
modules, lessons, and cards. Uses multiple AI calls for comprehensive content.
"""

import logging
import json
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from django.utils.text import slugify
from django.utils import timezone
from django.db import transaction

logger = logging.getLogger(__name__)

# Import unified generator
from services.unified_course_generator import (
    UnifiedCourseGenerator,
    CourseGenerationRequest as UnifiedRequest,
    generate_course_from_request as unified_generate
)


@dataclass
class CourseRequest:
    """Data class for course generation request parameters"""
    title: str
    title_ar: str
    difficulty: str
    duration_hours: int
    category_id: Optional[int]
    learning_objectives: List[str]
    target_audience: str
    required_skills: List[str]
    industry: str
    reason: str
    conversation_context: dict
    request_id: int


class CourseGenerationService:
    """
    Service for generating complete courses from CourseRequests.
    
    Workflow:
    1. Generate course metadata (title, description, objectives, skills)
    2. Generate module/chapter structure with lesson outlines
    3. For each module, generate cards (knowledge, quiz, action, discussion)
    4. Create Django model instances
    5. Queue translation for bilingual content
    """
    
    # System prompt for content quality
    CONTENT_QUALITY_PROMPT = """You are an expert course content generator for E-USAM educational platform.

CONTENT QUALITY RULES (MANDATORY):
- Cover the topic scientifically and comprehensively from all angles
- Use accurate, up-to-date, research-backed information only
- Every card must be information-dense with practical value
- Follow a logical, scientifically structured content progression
- NO filler content, NO vague statements, NO fluff
- Each concept must be complete and self-contained
- Cover: theory → application → examples → common mistakes → best practices
- Include real-world scenarios and case studies when relevant
- Ensure progressive difficulty within each module
- Cross-reference related concepts appropriately

FORMATTING RULES:
- Use clear, structured layout: headers, numbered lists, bullet points
- Each paragraph max 3-4 sentences
- Keep technical terms in English when appropriate (API, SQL, etc.)
- Use proper punctuation and grammar
- Be concise but thorough

Return ONLY valid JSON. No markdown code blocks, no explanations."""

    def __init__(self):
        from services.ai_service import get_ai_service, TaskType
        self.ai = get_ai_service()
        self.TaskType = TaskType
    
    def generate_full_course(self, course_request) -> dict:
        """
        Generate a complete course from a CourseRequest.

        COMPATIBILITY WRAPPER - Delegates to UnifiedCourseGenerator.

        Args:
            course_request: CourseRequest model instance or CourseRequest dataclass

        Returns:
            dict with success status and course details
        """
        from api.courses.models import CourseRequest as CourseRequestModel

        # If it's a model instance, use the unified generator directly
        if isinstance(course_request, CourseRequestModel):
            logger.info(f"[WRAPPER] Delegating to UnifiedCourseGenerator for: {course_request.title}")
            return unified_generate(course_request.id)

        # If it's already a dataclass, convert to UnifiedRequest
        logger.info(f"[WRAPPER] Converting dataclass and delegating to UnifiedCourseGenerator")

        # Convert old CourseRequest dataclass to new UnifiedRequest
        unified_request = UnifiedRequest(
            title=course_request.title,
            title_ar=getattr(course_request, 'title_ar', ''),
            difficulty=course_request.difficulty,
            duration_hours=course_request.duration_hours,
            category_id=course_request.category_id,
            learning_objectives=course_request.learning_objectives,
            learning_objectives_ar=[],
            target_audience=course_request.target_audience,
            target_audience_ar='',
            required_skills=course_request.required_skills,
            required_skills_ar=[],
            industry=course_request.industry,
            reason=course_request.reason,
            conversation_context=course_request.conversation_context,
            request_id=getattr(course_request, 'request_id', None),
            auto_mode=True
        )

        generator = UnifiedCourseGenerator()
        return generator.generate_full_course(unified_request)

    # All other methods below are now deprecated and unused
    # Kept for backwards compatibility only

    def _auto_classify_course_DEPRECATED(self, request):
        """DEPRECATED: Use UnifiedCourseGenerator._auto_classify_course"""
        logger.warning("Using deprecated _auto_classify_course method")
        # Original implementation kept for reference
        try:
            pass  # Step 0: Auto-classify if no category assigned
            if not request_data.category_id:
                classification = self._auto_classify_course(request_data)
                if classification:
                    request_data.category_id = classification.get("category_id")
                    if not request_data.difficulty or request_data.difficulty == "beginner":
                        request_data.difficulty = classification.get("difficulty", request_data.difficulty)
                    if not request_data.duration_hours or request_data.duration_hours == 8:
                        request_data.duration_hours = classification.get("duration_hours", request_data.duration_hours)
                    # Update the request object too
                    if request_obj and classification.get("category_id"):
                        from api.courses.models import CourseCategory as CC
                        cat = CC.objects.filter(id=classification["category_id"]).first()
                        if cat:
                            request_obj.category = cat
                            request_obj.save(update_fields=["category"])

            # Step 1: Generate course metadata
            course_metadata = self._generate_course_metadata(request_data)
            
            if not course_metadata:
                logger.error("Failed to generate course metadata")
                return {"success": False, "error": "Failed to generate course metadata"}
            
            # Step 2: Generate module structure
            modules_structure = self._generate_module_structure(request_data, course_metadata)
            
            if not modules_structure:
                logger.error("Failed to generate module structure")
                return {"success": False, "error": "Failed to generate module structure"}
            
            # Step 3: Create course and all content in transaction
            with transaction.atomic():
                course = self._create_course_instance(
                    course_metadata, 
                    request_data,
                    request_obj
                )
                
                # Step 4: Create modules and generate cards for each
                total_cards = 0
                for mod_idx, mod_data in enumerate(modules_structure, start=1):
                    module = self._create_module(course, mod_data, mod_idx)
                    
                    # Generate cards for this module
                    cards = self._generate_module_cards(
                        module_title=mod_data.get("title", ""),
                        module_content=mod_data.get("content", ""),
                        difficulty=request_data.difficulty,
                        module_num=mod_idx,
                        course_context=course_metadata
                    )
                    
                    # Create lesson and cards
                    lesson = self._create_lesson(module, mod_data, mod_idx)
                    for card_idx, card_data in enumerate(cards):
                        self._create_card(course, card_data, total_cards + card_idx)
                    
                    total_cards += len(cards)
                
                # Update course totals
                course.total_cards = total_cards
                course.total_points = total_cards * 10
                course.save(update_fields=["total_cards", "total_points"])
                
                # Step 5: Link back to request
                if request_obj:
                    request_obj.mark_generated(course)
                
                logger.info(
                    f"Course generation complete: '{course.title}' (#{course.id}) "
                    f"with {len(modules_structure)} modules and {total_cards} cards"
                )
                
                # Step 6: Queue translation
                self._queue_translation(course)
                
                return {
                    "success": True,
                    "course_id": course.id,
                    "course_slug": course.slug,
                    "title": course.title,
                    "modules_count": len(modules_structure),
                    "cards_count": total_cards,
                }
                
        except Exception as e:
            logger.exception(f"Course generation failed: {e}")
            return {"success": False, "error": str(e)}
    
    def _auto_classify_course(self, request: CourseRequest) -> Optional[dict]:
        """
        Auto-classify course into the best category, domain, difficulty, and duration.
        Uses AI to determine classification from existing taxonomy.
        """
        from api.courses.models import CourseCategory, Domain

        # Build taxonomy context
        domains = Domain.objects.filter(active=True).values_list("id", "name", "slug")
        categories = CourseCategory.objects.filter(is_active=True).select_related("domain", "parent")

        domain_list = "\n".join(f"  ID={d[0]}: {d[1]} (slug: {d[2]})" for d in domains)
        category_list = "\n".join(
            f"  ID={c.id}: {c.name} (domain: {c.domain.name if c.domain else 'None'}, parent: {c.parent.name if c.parent else 'Root'})"
            for c in categories[:50]
        )

        prompt = f"""Classify this course into the best-fitting category from our taxonomy.

COURSE TITLE: {request.title}
INDUSTRY: {request.industry or 'General'}
TARGET AUDIENCE: {request.target_audience or 'General learners'}
LEARNING OBJECTIVES: {json.dumps(request.learning_objectives[:5] if request.learning_objectives else [], ensure_ascii=False)}

AVAILABLE DOMAINS:
{domain_list}

AVAILABLE CATEGORIES:
{category_list}

Based on the course topic, determine:
1. The best-matching category ID from the list above
2. The appropriate difficulty level
3. Estimated duration in hours

Return ONLY valid JSON:
{{
    "category_id": <integer ID from list above>,
    "domain_id": <integer ID from list above>,
    "difficulty": "beginner" | "intermediate" | "advanced",
    "duration_hours": <integer between 4 and 40>,
    "reasoning": "Brief explanation of why this classification was chosen"
}}"""

        response = self.ai._call_api(
            prompt=prompt,
            task_type=self.TaskType.COURSE_GENERATION,
            max_tokens=500,
            temperature=0.3,
            system_prompt="You are a course classification expert. Analyze the course topic and assign it to the most appropriate category from the provided taxonomy. Be precise and accurate. Return ONLY valid JSON.",
        )

        result = self.ai._parse_json_response(response)

        if not result or not isinstance(result, dict):
            logger.warning("Auto-classification failed, using defaults")
            return None

        # Validate category_id exists
        cat_id = result.get("category_id")
        if cat_id and not CourseCategory.objects.filter(id=cat_id, is_active=True).exists():
            # Fallback to first category
            fallback = CourseCategory.objects.filter(is_active=True).first()
            result["category_id"] = fallback.id if fallback else None

        logger.info(f"Auto-classified '{request.title}' → category_id={result.get('category_id')}, difficulty={result.get('difficulty')}, duration={result.get('duration_hours')}h")
        return result

    def _generate_course_metadata(self, request: CourseRequest) -> Optional[dict]:
        """
        Call 1: Generate course metadata (title, description, objectives, skills, prerequisites)
        """
        objectives_str = "\n".join(f"- {obj}" for obj in request.learning_objectives) if request.learning_objectives else ""
        skills_str = ", ".join(request.required_skills) if request.required_skills else ""
        
        prompt = f"""Generate comprehensive course metadata for:

TOPIC: {request.title}
DIFFICULTY: {request.difficulty}
DURATION: {request.duration_hours} hours
INDUSTRY: {request.industry or 'General'}
TARGET AUDIENCE: {request.target_audience or 'General learners'}
REQUESTED OBJECTIVES: {objectives_str}
PREREQUISITE SKILLS: {skills_str}
REASON FOR REQUEST: {request.reason}

Generate a complete course with:
1. Bilingual title (English and Arabic)
2. Bilingual description (comprehensive, 3-5 paragraphs)
3. Learning outcomes (5-8 specific, measurable outcomes)
4. Skills covered (5-10 skills)
5. Prerequisites (what learners should know before)
6. Target audience description

Return ONLY valid JSON:
{{
    "title_en": "Course title in English",
    "title_ar": "عنوان الدورة بالعربية",
    "subtitle_en": "Brief tagline",
    "subtitle_ar": "العنوان الفرعي",
    "description_en": "Comprehensive description paragraph 1...\n\nParagraph 2...\n\nParagraph 3...",
    "description_ar": "وصف شامل بالعربية...",
    "learning_outcomes_en": ["outcome 1", "outcome 2", "outcome 3"],
    "learning_outcomes_ar": ["النتيجة 1", "النتيجة 2", "النتيجة 3"],
    "skills_covered": ["skill 1", "skill 2", "skill 3"],
    "prerequisites_en": "What learners need to know before",
    "prerequisites_ar": "المتطلبات المسبقة",
    "target_audience_en": "Who this course is for",
    "target_audience_ar": "لمن هذه الدورة"
}}"""

        response = self.ai._call_api(
            prompt=prompt,
            task_type=self.TaskType.COURSE_GENERATION,
            max_tokens=4000,
            temperature=0.7,
            system_prompt=self.CONTENT_QUALITY_PROMPT,
        )
        
        return self.ai._parse_json_response(response)
    
    def _generate_module_structure(self, request: CourseRequest, metadata: dict) -> Optional[List[dict]]:
        """
        Call 2: Generate module/chapter structure with lesson outlines
        """
        duration = request.duration_hours
        num_modules = min(max(duration // 2, 3), 10)  # 3-10 modules based on duration
        
        prompt = f"""Create a detailed module structure for this course:

TITLE: {metadata.get('title_en', request.title)}
DESCRIPTION: {metadata.get('description_en', '')[:500]}
DIFFICULTY: {request.difficulty}
DURATION: {duration} hours
LEARNING OUTCOMES: {json.dumps(metadata.get('learning_outcomes_en', []), ensure_ascii=False)}
SKILLS: {json.dumps(metadata.get('skills_covered', []), ensure_ascii=False)}

Create exactly {num_modules} modules. Each module should:
- Cover a distinct topic/theme
- Build progressively on previous modules
- Include 2-4 lessons
- Have clear learning objectives

Return ONLY valid JSON array:
[
    {{
        "title_en": "Module title",
        "title_ar": "عنوان الوحدة",
        "description_en": "What this module covers",
        "description_ar": "ما تغطيه هذه الوحدة",
        "objectives": ["objective 1", "objective 2"],
        "estimated_hours": 2,
        "lessons": [
            {{
                "title_en": "Lesson title",
                "title_ar": "عنوان الدرس",
                "type": "cards",
                "estimated_min": 30
            }}
        ]
    }}
]"""

        response = self.ai._call_api(
            prompt=prompt,
            task_type=self.TaskType.COURSE_GENERATION,
            max_tokens=6000,
            temperature=0.7,
            system_prompt=self.CONTENT_QUALITY_PROMPT,
        )
        
        result = self.ai._parse_json_response(response)
        
        if isinstance(result, list):
            return result
        elif isinstance(result, dict) and 'modules' in result:
            return result['modules']
        
        return None
    
    def _generate_module_cards(
        self, 
        module_title: str, 
        module_content: str, 
        difficulty: str,
        module_num: int,
        course_context: dict
    ) -> List[dict]:
        """
        Call 3+: Generate cards for a specific module
        """
        return self.generate_card_content(
            card_type="mixed",
            topic=module_title,
            difficulty=difficulty,
            module_context={
                "module_number": module_num,
                "module_content": module_content,
                "course_title": course_context.get("title_en", ""),
                "course_outcomes": course_context.get("learning_outcomes_en", []),
            }
        )
    
    def generate_card_content(
        self, 
        card_type: str, 
        topic: str, 
        difficulty: str, 
        module_context: dict
    ) -> List[dict]:
        """
        Generate individual card content based on type.
        
        Args:
            card_type: "knowledge", "quiz", "action", "discussion", or "mixed"
            topic: The topic/subject for the cards
            difficulty: "beginner", "intermediate", or "advanced"
            module_context: Context about the module and course
        
        Returns:
            List of card dictionaries
        """
        course_title = module_context.get("course_title", "")
        module_num = module_context.get("module_number", 1)
        course_outcomes = module_context.get("course_outcomes", [])
        
        # Determine card mix based on type
        if card_type == "mixed":
            card_spec = """
Create exactly 6 cards with this mix:
- 3 knowledge cards (educational content with theory, examples, best practices)
- 1 quiz card (multiple choice with 4 options)
- 1 action card (practical hands-on exercise)
- 1 discussion card (reflection prompt)"""
        else:
            card_spec = f"Create exactly 3 {card_type} cards."
        
        prompt = f"""Generate learning cards for this module:

COURSE: {course_title}
MODULE {module_num}: {topic}
DIFFICULTY: {difficulty}
COURSE OUTCOMES: {json.dumps(course_outcomes[:5], ensure_ascii=False)}

{card_spec}

CARD TYPE SPECIFICATIONS:

KNOWLEDGE CARDS:
- Information-dense, structured content
- Include: explanation, real-world example, why it matters
- Use bullet points and numbered lists
- Cover: theory → application → common mistakes → best practices

QUIZ CARDS:
- Clear, unambiguous question
- 4 plausible options (only one correct)
- Explanation for why correct answer is right
- Explanation for why wrong answers are wrong

ACTION CARDS:
- Clear, step-by-step instructions
- Time estimate (10-30 minutes)
- Expected output/deliverable
- Evaluation rubric or self-check criteria

DISCUSSION CARDS:
- Thought-provoking prompt
- Discussion points to consider
- Evaluation criteria for responses

Return ONLY valid JSON array:
[
    {{
        "card_type": "knowledge",
        "title_en": "Card title",
        "title_ar": "عنوان البطاقة",
        "content_en": "Main content in English (structured with headers and bullets)",
        "content_ar": "المحتوى الرئيسي بالعربية...",
        "details": {{
            "explanation": "Deeper explanation",
            "example": "Real-world example",
            "whyItMatters": "Why this is important",
            "commonMistakes": "What to avoid",
            "bestPractices": "How to do it right"
        }},
        "details_ar": {{
            "explanation": "شرح أعمق",
            "example": "مثال من الواقع",
            "whyItMatters": "لماذا هذا مهم",
            "commonMistakes": "ما يجب تجنبه",
            "bestPractices": "كيفية القيام بذلك بشكل صحيح"
        }},
        "points": 10
    }},
    {{
        "card_type": "quiz",
        "title_en": "Quiz: Topic",
        "title_ar": "اختبار: الموضوع",
        "content_en": "Question text?",
        "content_ar": "نص السؤال؟",
        "details": {{
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correctAnswer": 0,
            "explanation": "Why this is correct",
            "wrongAnswerExplanations": ["Why A is wrong", "Why B is wrong", "Why C is wrong"]
        }},
        "details_ar": {{
            "options": ["الخيار أ", "الخيار ب", "الخيار ج", "الخيار د"],
            "correctAnswer": 0,
            "explanation": "لماذا هذه الإجابة صحيحة",
            "wrongAnswerExplanations": ["لماذا أ خطأ", "لماذا ب خطأ", "لماذا ج خطأ"]
        }},
        "points": 15
    }},
    {{
        "card_type": "action",
        "title_en": "Practice: Topic",
        "title_ar": "تطبيق: الموضوع",
        "content_en": "Step-by-step instructions for the exercise",
        "content_ar": "تعليمات خطوة بخطوة...",
        "details": {{
            "timeLimit": "20 minutes",
            "instructions": ["Step 1", "Step 2", "Step 3"],
            "expectedOutput": "What the learner should produce",
            "evaluationCriteria": ["Criterion 1", "Criterion 2"],
            "instructorTip": "How to evaluate"
        }},
        "details_ar": {{
            "timeLimit": "20 دقيقة",
            "instructions": ["الخطوة 1", "الخطوة 2", "الخطوة 3"],
            "expectedOutput": "المخرج المتوقع",
            "evaluationCriteria": ["المعيار 1", "المعيار 2"],
            "instructorTip": "كيفية التقييم"
        }},
        "points": 20
    }},
    {{
        "card_type": "discussion",
        "title_en": "Discuss: Topic",
        "title_ar": "ناقش: الموضوع",
        "content_en": "Thought-provoking discussion prompt",
        "content_ar": "سؤال للنقاش...",
        "details": {{
            "prompt": "Main discussion question",
            "discussionPoints": ["Point 1 to consider", "Point 2 to consider"],
            "evaluationCriteria": ["Criterion 1", "Criterion 2"]
        }},
        "details_ar": {{
            "prompt": "سؤال النقاش الرئيسي",
            "discussionPoints": ["النقطة 1", "النقطة 2"],
            "evaluationCriteria": ["المعيار 1", "المعيار 2"]
        }},
        "points": 15
    }}
]"""

        response = self.ai._call_api(
            prompt=prompt,
            task_type=self.TaskType.COURSE_GENERATION,
            max_tokens=6000,
            temperature=0.7,
            system_prompt=self.CONTENT_QUALITY_PROMPT,
        )
        
        cards = self.ai._parse_json_response(response)
        
        if not cards or not isinstance(cards, list):
            # Fallback: create minimal knowledge card
            return [self._create_fallback_card(topic, module_num)]
        
        return cards[:8]  # Max 8 cards per module
    
    def _create_fallback_card(self, topic: str, module_num: int) -> dict:
        """Create a minimal fallback card if AI generation fails"""
        return {
            "card_type": "knowledge",
            "title_en": f"{topic} - Overview",
            "title_ar": f"{topic} - نظرة عامة",
            "content_en": f"Content covering {topic}",
            "content_ar": f"محتوى يغطي {topic}",
            "details": {},
            "details_ar": {},
            "points": 10,
        }
    
    def _create_course_instance(self, metadata: dict, request: CourseRequest, request_obj) -> 'Course':
        """Create the Course Django model instance"""
        from api.courses.models import Course, CourseCategory
        from api.users.models import User
        
        # Get instructor (admin who triggered, or first staff user)
        instructor = None
        if request_obj and request_obj.requested_by:
            instructor = request_obj.requested_by
        if not instructor:
            instructor = User.objects.filter(is_staff=True).first()
        if not instructor:
            instructor = User.objects.first()
        
        # Generate unique slug
        title_en = metadata.get("title_en") or request.title
        base_slug = slugify(title_en)
        slug = base_slug
        counter = 1
        while Course.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        
        # Get category
        category = None
        if request.category_id:
            category = CourseCategory.objects.filter(id=request.category_id).first()
        if not category:
            category = CourseCategory.objects.first()
        
        course = Course.objects.create(
            title=metadata.get("title_en", request.title)[:200],
            title_ar=metadata.get("title_ar", request.title_ar)[:200],
            slug=slug,
            subtitle=metadata.get("subtitle_en", "")[:300],
            subtitle_ar=metadata.get("subtitle_ar", "")[:300],
            description=metadata.get("description_en", ""),
            description_ar=metadata.get("description_ar", ""),
            category=category,
            difficulty=request.difficulty,
            duration_hours=request.duration_hours,
            learning_outcomes=metadata.get("learning_outcomes_en", []),
            what_you_learn=metadata.get("learning_outcomes_en", []),
            what_you_learn_ar=metadata.get("learning_outcomes_ar", []),
            skills_covered=metadata.get("skills_covered", []),
            prerequisites=metadata.get("prerequisites_en", ""),
            instructor=instructor,
            pricing_type="free",
            status="draft",  # Draft until approved
            language="ar",
            has_ai_tutor=True,
            has_discussions=True,
            has_assignments=True,
        )
        
        return course
    
    def _create_module(self, course: 'Course', mod_data: dict, position: int) -> 'CourseModule':
        """Create a CourseModule instance"""
        from api.courses.models import CourseModule
        
        return CourseModule.objects.create(
            course=course,
            title=mod_data.get("title_en", f"Module {position}")[:200],
            title_ar=mod_data.get("title_ar", "")[:200],
            description=mod_data.get("description_en", "")[:500],
            description_ar=mod_data.get("description_ar", "")[:500],
            position=position,
            xp_reward=50,
        )
    
    def _create_lesson(self, module: 'CourseModule', mod_data: dict, position: int) -> 'Lesson':
        """Create a Lesson instance"""
        from api.courses.models import Lesson
        
        lessons = mod_data.get("lessons", [])
        lesson_data = lessons[0] if lessons else {}
        
        return Lesson.objects.create(
            module=module,
            title=mod_data.get("title_en", f"Lesson {position}")[:200],
            title_ar=mod_data.get("title_ar", "")[:200],
            lesson_type="cards",
            position=position,
            estimated_min=mod_data.get("estimated_hours", 1) * 60,
        )
    
    def _create_card(self, course: 'Course', card_data: dict, order: int) -> 'Card':
        """Create a Card instance"""
        from api.courses.models import Card
        
        card_type = card_data.get("card_type", "knowledge")
        
        return Card.objects.create(
            course=course,
            card_id=f"{card_type[0]}{order + 1}",
            card_type=card_type,
            title=card_data.get("title_en", "Untitled")[:200],
            title_ar=card_data.get("title_ar", "")[:200],
            content=card_data.get("content_en", ""),
            content_ar=card_data.get("content_ar", ""),
            details=card_data.get("details", {}),
            details_ar=card_data.get("details_ar", {}),
            points=card_data.get("points", 10),
            order=order,
            is_active=True,
        )
    
    def _queue_translation(self, course: 'Course'):
        """Queue translation for the course"""
        try:
            from api.translation.engine import translate_course_async
            translate_course_async(course.id, triggered_by="course_generation")
            logger.info(f"Translation queued for course #{course.id}")
        except Exception as e:
            logger.warning(f"Translation queue failed: {e}")


# Singleton instance
_service = None

def get_course_generation_service() -> CourseGenerationService:
    """Get or create the CourseGenerationService singleton"""
    global _service
    if _service is None:
        _service = CourseGenerationService()
    return _service