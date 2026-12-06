"""
Course Generation Background Tasks

Handles async generation of full courses from CourseRequests.
Workflow: CourseRequest (approved) → AI generates outline → Creates Course + Modules + Cards

Uses the CourseGenerationService for comprehensive content generation with:
- Multiple AI calls for rich metadata
- Module structure with lesson outlines
- Cards for each module (knowledge, quiz, action, discussion)
- Automatic translation queue
"""

import logging
from django.utils import timezone
from django.utils.text import slugify
from django.db.models import Q, Count

logger = logging.getLogger(__name__)

# Track concurrent generation tasks
_active_generations = 0


def get_active_generation_count() -> int:
    """Get the current count of active generation tasks"""
    global _active_generations
    return _active_generations


def generate_course_from_request(course_request_id: int, admin_user_id: int = None):
    """
    Generate a full course from an approved CourseRequest.

    This task uses the CourseGenerationService for comprehensive content generation:
    - Call 1: Course metadata (title, description, objectives, skills, prerequisites)
    - Call 2: Module/chapter structure with lesson outlines
    - Call 3+: For each module, generate cards (knowledge, quiz, action, discussion types)

    Args:
        course_request_id: ID of the CourseRequest to generate from
        admin_user_id: ID of admin user who triggered generation (used as instructor)
    
    Returns:
        dict with success status and course details
    """
    from api.courses.models import CourseRequest
    from api.core.models import PlatformSettings
    
    global _active_generations

    # Check rate limit
    settings = PlatformSettings.load()
    max_concurrent = settings.max_concurrent_generations
    
    if _active_generations >= max_concurrent:
        logger.warning(
            f"Rate limit reached: {_active_generations} active generations "
            f"(max: {max_concurrent}). Requeuing request #{course_request_id}"
        )
        # Requeue the task for later
        import django_rq
        queue = django_rq.get_queue("default")
        queue.enqueue_in(
            60,  # Retry in 60 seconds
            generate_course_from_request,
            course_request_id,
            admin_user_id
        )
        return {"success": False, "error": "Rate limited - requeued", "retry": True}

    _active_generations += 1
    
    try:
        # Get the request
        try:
            request = CourseRequest.objects.get(id=course_request_id)
        except CourseRequest.DoesNotExist:
            logger.error(f"CourseRequest #{course_request_id} not found")
            return {"success": False, "error": "CourseRequest not found"}

        # Validate status
        if request.status not in ("approved", "generating"):
            logger.warning(f"CourseRequest #{course_request_id} status is {request.status}, skipping")
            return {"success": False, "error": f"Invalid status: {request.status}"}

        # Mark as generating
        request.start_generation()
        logger.info(f"Starting course generation for request #{course_request_id}: {request.title}")

        # Use the Enhanced Course Generator
        from services.enhanced_course_generator import get_enhanced_generator
        generator = get_enhanced_generator()

        # Generate course from request
        generated_data = generator.generate_course(
            title=request.title,
            description=request.conversation_context.get('user_message', '') or request.title,
            difficulty=request.difficulty or 'beginner',
            target_card_count=30,
        )

        # Create in database
        course = generator.create_course_in_database(generated_data)

        if course:
            # Link to request
            request.mark_generated(course)

            result = {
                "success": True,
                "course_id": course.id,
                "title": course.title,
                "modules_count": 0,  # Enhanced generator doesn't use modules
                "cards_count": course.total_cards,
            }
        else:
            result = {
                "success": False,
                "error": "Failed to create course in database"
            }

        if result.get("success"):
            logger.info(
                f"Course generation succeeded: Course #{result.get('course_id')} "
                f"with {result.get('modules_count')} modules and {result.get('cards_count')} cards"
            )
            
            # Check if auto-publish is enabled
            if settings.auto_publish:
                course_id = result.get("course_id")
                if course_id:
                    publish_result = publish_generated_course(course_id)
                    if publish_result.get("success"):
                        logger.info(f"Auto-published course #{course_id}")
                        result["auto_published"] = True
            
            # Notify admin of successful generation
            _notify_admin_generation_complete(request, result)
        else:
            # Mark request as failed
            request.status = "approved"  # Reset to approved so it can be retried
            request.admin_notes = f"{request.admin_notes}\nGeneration failed: {result.get('error')}"
            request.save(update_fields=["status", "admin_notes"])
            
            logger.error(f"Course generation failed for request #{course_request_id}: {result.get('error')}")
            
            # Notify admin of failure
            _notify_admin_generation_failed(request, result.get("error"))

        return result

    except Exception as e:
        logger.exception(f"Course generation task failed: {e}")
        
        # Try to update request status
        try:
            request = CourseRequest.objects.get(id=course_request_id)
            request.status = "approved"
            request.admin_notes = f"{request.admin_notes}\nGeneration error: {str(e)}"
            request.save(update_fields=["status", "admin_notes"])
        except Exception:
            logger.warning(
                "Could not reset CourseRequest #%s status after generation failure",
                course_request_id,
                exc_info=True,
            )
        
        return {"success": False, "error": str(e)}
    
    finally:
        _active_generations = max(0, _active_generations - 1)


def _notify_admin_generation_complete(request, result):
    """Notify admin that course generation completed successfully"""
    from api.core.models import AdminAuditLog
    
    try:
        AdminAuditLog.objects.create(
            user=request.requested_by,
            action="course_generated",
            model_name="CourseRequest",
            object_id=str(request.id),
            object_repr=f"Course generated: {result.get('title', request.title)}",
            changes={
                "course_id": result.get("course_id"),
                "modules_count": result.get("modules_count"),
                "cards_count": result.get("cards_count"),
            }
        )
    except Exception as e:
        logger.warning(f"Failed to create admin notification: {e}")


def _notify_admin_generation_failed(request, error):
    """Notify admin that course generation failed"""
    from api.core.models import AdminAuditLog
    
    try:
        AdminAuditLog.objects.create(
            user=request.requested_by,
            action="course_generation_failed",
            model_name="CourseRequest",
            object_id=str(request.id),
            object_repr=f"Generation failed: {request.title}",
            changes={"error": error}
        )
    except Exception as e:
        logger.warning(f"Failed to create admin notification: {e}")


def _generate_cards_for_module(ai, module_data: dict, difficulty: str, module_num: int) -> list:
    """
    Generate a set of cards for a module using AI.
    Returns a mix of knowledge, quiz, and action cards.
    """
    module_title = module_data.get("title_en") or module_data.get("title", "")
    module_content = module_data.get("content", "")

    prompt = f"""Generate learning cards for this module:
Module: {module_title}
Content: {module_content}
Difficulty: {difficulty}

Create exactly 5 cards:
- 3 knowledge cards (educational content)
- 1 quiz card (multiple choice question)
- 1 action card (practical exercise)

Return ONLY valid JSON array:
[
  {{
    "card_type": "knowledge",
    "title": "Card title (English)",
    "title_ar": "عنوان البطاقة (Arabic)",
    "content": "Main content in Arabic (فصحى)",
    "content_ar": "Same as content since primary language is Arabic",
    "details": {{"explanation": "Deeper explanation", "example": "A practical example", "whyItMatters": "Why this is important"}},
    "details_ar": {{"explanation": "شرح أعمق", "example": "مثال عملي", "whyItMatters": "لماذا هذا مهم"}},
    "points": 10
  }},
  {{
    "card_type": "quiz",
    "title": "Quiz title",
    "title_ar": "عنوان الاختبار",
    "content": "Question text in Arabic",
    "content_ar": "Question text in Arabic",
    "details": {{"options": ["Option A", "Option B", "Option C", "Option D"], "correctAnswer": 0, "explanation": "Why this is correct"}},
    "details_ar": {{"options": ["خيار أ", "خيار ب", "خيار ج", "خيار د"], "correctAnswer": 0, "explanation": "لماذا هذه الإجابة صحيحة"}},
    "points": 15
  }},
  {{
    "card_type": "action",
    "title": "Action title",
    "title_ar": "عنوان النشاط",
    "content": "Exercise instructions in Arabic",
    "content_ar": "Exercise instructions in Arabic",
    "details": {{"timeLimit": "15 min", "expectedOutput": "What to produce", "instructorTip": "How to evaluate"}},
    "details_ar": {{"timeLimit": "15 دقيقة", "expectedOutput": "المخرج المتوقع", "instructorTip": "كيفية التقييم"}},
    "points": 20
  }}
]"""

    from services.ai_service import TaskType

    response = ai._call_api(
        prompt,
        task_type=TaskType.COURSE_GENERATION,
        max_tokens=4000,
        system_prompt="You are a course card generator for E-USAM. Generate high-quality, bilingual learning cards. Return ONLY valid JSON array.",
    )

    cards = ai._parse_json_response(response)

    if not cards or not isinstance(cards, list):
        # Fallback: create minimal cards
        return [
            {
                "card_type": "knowledge",
                "title": f"{module_title} - Overview",
                "title_ar": "",
                "content": module_content or f"Content for {module_title}",
                "content_ar": "",
                "details": {},
                "details_ar": {},
                "points": 10,
            }
        ]

    return cards[:7]


def _trigger_translation_if_needed(course):
    """Enqueue translation if the course needs bilingual content"""
    try:
        from api.translation.engine import translate_course_async
        translate_course_async(course.id, triggered_by="course_generation")
        logger.info(f"Translation enqueued for course #{course.id}")
    except Exception as e:
        logger.debug(f"Translation not enqueued (may not be configured): {e}")


def publish_generated_course(course_id: int):
    """
    Publish a generated course (set status from draft to published).
    Called after admin review or auto-approval.
    """
    from api.courses.models import Course, CourseRequest

    try:
        course = Course.objects.get(id=course_id)
        from services.quality_assurance_service import PublishBlocked, ensure_publishable
        try:
            ensure_publishable(course)
        except PublishBlocked as blocked:
            logger.warning(f"Course #{course_id} not published, quality gate: {blocked.blocking_issues}")
            return {"success": False, "course_id": course_id, "error": "quality gate blocked publishing",
                    "blocking_issues": blocked.blocking_issues}
        course.status = "published"
        course.published_at = timezone.now()
        course.save(update_fields=["status", "published_at"])

        # Update linked CourseRequest
        CourseRequest.objects.filter(
            generated_course=course, status="generated"
        ).update(status="published")

        logger.info(f"Course #{course_id} published: {course.title}")
        return {"success": True, "course_id": course_id}

    except Course.DoesNotExist:
        return {"success": False, "error": "Course not found"}


def batch_generate_courses(request_ids: list, admin_user_id: int = None):
    """
    Generate multiple courses from a list of approved CourseRequest IDs.
    Used by admin bulk action and scheduled expansion.
    """
    results = []
    for req_id in request_ids:
        result = generate_course_from_request(req_id, admin_user_id)
        results.append({"request_id": req_id, **result})
    return results


def scheduled_course_expansion():
    """
    Scheduled task for continuous course expansion.
    Runs daily via django-crontab.

    Strategy:
    1. Check if auto-expansion is enabled
    2. Auto-approve high-demand pending requests (demand_count >= threshold)
    3. Generate topic-based courses if below daily target
    4. Generate courses for all approved requests
    """
    from api.courses.models import CourseRequest, CourseCategory
    from api.core.models import PlatformSettings

    settings = PlatformSettings.load()

    logger.info("Starting scheduled course expansion...")

    # Step 1: Auto-approve high-demand requests
    threshold = settings.auto_generate_threshold
    high_demand = CourseRequest.objects.filter(
        status="pending", demand_count__gte=threshold
    )
    auto_approved_count = 0
    for req in high_demand:
        req.approve(auto=True)
        auto_approved_count += 1

    if auto_approved_count:
        logger.info(f"Auto-approved {auto_approved_count} high-demand requests")

    # Step 2: If auto-expansion is enabled, create topic-based requests for underserved categories
    expansion_created = 0
    if settings.auto_expansion_enabled:
        daily_target = max(settings.weekly_course_target // 7, 1)
        industries = settings.expansion_industries or []

        categories_with_few_courses = (
            CourseCategory.objects.annotate(
                course_count=Count("courses", filter=Q(courses__status="published"))
            )
            .filter(course_count__lt=5)
            .order_by("course_count")[:daily_target]
        )

        difficulties = ["beginner", "intermediate", "advanced"]
        diff_weights = settings.expansion_difficulties or []
        if not diff_weights:
            diff_weights = [
                {"level": "beginner", "pct": 30},
                {"level": "intermediate", "pct": 50},
                {"level": "advanced", "pct": 20},
            ]

        for cat in categories_with_few_courses:
            if expansion_created >= daily_target:
                break

            difficulty = difficulties[expansion_created % len(difficulties)]
            industry = industries[expansion_created % len(industries)] if industries else ""

            existing = CourseRequest.objects.filter(
                category=cat, status__in=["pending", "approved", "generating"]
            ).exists()
            if existing:
                continue

            CourseRequest.objects.create(
                title=f"{cat.name} - Comprehensive Guide",
                title_ar=f"{getattr(cat, 'name_ar', cat.name)} - دليل شامل",
                category=cat,
                industry=industry,
                difficulty=difficulty,
                reason="Auto-expansion: category has fewer than 5 published courses",
                status="approved",
                priority="low",
                auto_approved=True,
                approved_at=timezone.now(),
            )
            expansion_created += 1

        if expansion_created:
            logger.info(f"Created {expansion_created} expansion requests for underserved categories")

    # Step 3: Generate courses for approved requests (limit per run)
    max_per_run = min(settings.max_concurrent_generations * 3, 10)
    approved = CourseRequest.objects.filter(status="approved").order_by(
        "-priority", "-demand_count"
    )[:max_per_run]

    generated_count = 0
    for req in approved:
        result = generate_course_from_request(req.id)
        if result.get("success"):
            generated_count += 1

    logger.info(
        f"Scheduled expansion complete: {auto_approved_count} auto-approved, "
        f"{expansion_created} expansion topics created, "
        f"{generated_count} courses generated"
    )

    return {
        "auto_approved": auto_approved_count,
        "expansion_created": expansion_created,
        "generated": generated_count,
    }


def auto_publish_quality_courses():
    """
    Auto-publish generated courses that meet quality criteria:
    - Has at least 3 modules
    - Has at least 15 cards
    - Has bilingual content (Arabic fields populated)

    Runs daily after generation task.
    """
    from api.courses.models import Course

    drafts = Course.objects.filter(status="draft", total_cards__gte=15)
    published_count = 0

    for course in drafts:
        modules_count = course.modules.count()
        if modules_count >= 3 and course.title_ar:
            if publish_generated_course(course.id).get("success"):
                published_count += 1

    if published_count:
        logger.info(f"Auto-published {published_count} quality courses")

    return {"published": published_count}
