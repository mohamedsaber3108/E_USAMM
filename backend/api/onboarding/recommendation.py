"""
AI Recommendation Engine - Generates personalized learning paths using Amazon Bedrock.
"""

import json
import logging
from typing import Optional
from services.ai_service import get_ai_service, TaskType
from services.ai_context import get_ai_context_service
from api.courses.models import Course

logger = logging.getLogger(__name__)


def get_all_courses_context() -> str:
    """Build a context string of all available courses for the AI."""
    ctx_service = get_ai_context_service()
    courses = ctx_service.get_all_courses_for_recommendation()
    return json.dumps(courses, ensure_ascii=False)


def generate_learning_path(quiz_data: dict) -> dict:
    """
    Generate a personalized learning path using AI.

    Args:
        quiz_data: User's quiz responses and derived profile

    Returns:
        {
            "title": "...",
            "title_ar": "...",
            "description": "...",
            "description_ar": "...",
            "goal_summary": "...",
            "goal_summary_ar": "...",
            "estimated_weeks": N,
            "phases": [
                {
                    "phase": 1,
                    "title": "Foundation",
                    "title_ar": "...",
                    "courses": [
                        {"course_id": N, "reason": "...", "reason_ar": "..."}
                    ]
                }
            ]
        }
    """
    courses_context = get_all_courses_context()
    ai_service = get_ai_service()

    system_prompt = """You are an expert educational advisor for the E-USAM learning platform.
Your role is to create personalized learning paths from the platform's available courses ONLY.

Rules:
1. ONLY recommend courses that exist in the provided course list (use exact course IDs).
2. Sequence courses logically: fundamentals first, then intermediate, then advanced.
3. Consider the user's skill level, goals, time commitment, and preferences.
4. Group courses into 2-4 phases (Foundation, Core Skills, Advanced, Specialization).
5. Each phase should have 2-5 courses.
6. Provide justification for each course recommendation.
7. Be realistic about time estimates based on user's available hours.
8. Output valid JSON only."""

    prompt = f"""Based on the following user profile, create a personalized learning path.

USER PROFILE:
- Skill Level: {quiz_data.get('skill_level', 'beginner')}
- Experience: {quiz_data.get('experience_type', 'none')}
- Primary Goal: {quiz_data.get('primary_goal', 'skill_upgrade')}
- Domain Interest: {quiz_data.get('selected_domain', 'general')}
- Hours/Week: {quiz_data.get('hours_per_week', 5)}
- Learning Pace: {quiz_data.get('learning_pace', 'self_paced')}
- Learning Style: {quiz_data.get('preferred_style', 'mixed')}
- Specific Interests: {json.dumps(quiz_data.get('specific_interests', []))}
- Domain-Specific Answers: {json.dumps(quiz_data.get('domain_answers', {}))}

AVAILABLE COURSES (ONLY recommend from this list using exact IDs):
{courses_context}

Generate a personalized learning path. Output ONLY valid JSON:
{{
    "title": "Path title in English",
    "title_ar": "عنوان المسار بالعربية",
    "description": "Brief path description",
    "description_ar": "وصف مختصر",
    "goal_summary": "Summary of the user's goal and how this path achieves it",
    "goal_summary_ar": "ملخص هدف المستخدم",
    "estimated_weeks": <number>,
    "phases": [
        {{
            "phase": 1,
            "title": "Phase title",
            "title_ar": "عنوان المرحلة",
            "courses": [
                {{"course_id": <exact_id_from_list>, "reason": "Why this course", "reason_ar": "سبب التوصية"}}
            ]
        }}
    ]
}}"""

    try:
        response = ai_service._call_api(
            prompt=prompt,
            task_type=TaskType.PATH_RECOMMENDATION,
            max_tokens=4000,
            temperature=0.2,
            system_prompt=system_prompt,
        )

        # Parse JSON
        if "```json" in response:
            response = response.split("```json")[1].split("```")[0]
        elif "```" in response:
            response = response.split("```")[1].split("```")[0]

        start = response.find("{")
        end = response.rfind("}") + 1
        if start >= 0 and end > start:
            path_data = json.loads(response[start:end])
        else:
            raise ValueError("No JSON found in response")

        # Validate course IDs exist
        valid_ids = set(Course.objects.filter(status="published").values_list("id", flat=True))
        for phase in path_data.get("phases", []):
            phase["courses"] = [
                c for c in phase.get("courses", [])
                if c.get("course_id") in valid_ids
            ]

        return path_data

    except Exception as e:
        logger.error(f"Learning path generation failed: {e}")
        # Fallback: return a basic path based on domain
        return _generate_fallback_path(quiz_data)


def _generate_fallback_path(quiz_data: dict) -> dict:
    """Generate a simple fallback path without AI.

    When no domain-matched courses exist, creates a CourseRequest to
    trigger the generation pipeline (manual or automatic per settings).
    Still returns random courses as a stopgap so the learner gets
    *something* while their request is fulfilled.
    """
    domain = quiz_data.get("selected_domain", "")
    skill_level = quiz_data.get("skill_level", "beginner")

    domain_categories = {
        "programming": ["web-development", "technology"],
        "data": ["data-science", "technology"],
        "design": ["design", "ui-ux-design"],
        "marketing": ["digital-marketing"],
        "business": ["business", "entrepreneurship"],
        "soft_skills": ["soft-skills", "communication", "leadership"],
        "freelancing": ["freelancing-career-path"],
    }

    categories = domain_categories.get(domain, [])
    courses = Course.objects.filter(
        status="published", is_internal=False, category__slug__in=categories
    ).order_by("difficulty", "id")[:10]

    if not courses:
        _create_course_request_for_gap(quiz_data, domain, skill_level)
        courses = Course.objects.filter(status="published", is_internal=False).order_by("?")[:6]

    phases = [{
        "phase": 1,
        "title": "Getting Started",
        "title_ar": "البداية",
        "courses": [
            {"course_id": c.id, "reason": f"Recommended for {skill_level} learners", "reason_ar": "موصى به"}
            for c in courses
        ],
    }]

    return {
        "title": f"{domain.replace('_', ' ').title()} Learning Path",
        "title_ar": "مسار التعلم",
        "description": "A curated path based on your interests",
        "description_ar": "مسار مصمم بناءً على اهتماماتك",
        "goal_summary": f"Build skills in {domain.replace('_', ' ')}",
        "goal_summary_ar": "بناء المهارات",
        "estimated_weeks": len(courses) * 2,
        "phases": phases,
    }


def _create_course_request_for_gap(quiz_data: dict, domain: str, skill_level: str):
    """Create a CourseRequest when the recommendation engine has no matching courses.

    Deduplicates by checking for an existing open request in the same domain.
    The signal handler in courses/signals.py will auto-approve and queue
    generation if PlatformSettings.course_generation_mode == 'automatic'.
    """
    from api.courses.models import CourseRequest, CourseCategory

    domain_label = domain.replace("_", " ").title() or "General"
    title = f"{domain_label} — {skill_level.title()} Learning Path"

    existing = CourseRequest.find_similar_request(title)
    if existing:
        existing.increment_demand()
        logger.info(
            f"Incremented demand on CourseRequest #{existing.id} "
            f"(now {existing.demand_count})"
        )
        return

    category = CourseCategory.objects.filter(
        slug__in=(
            {
                "programming": ["web-development", "technology"],
                "data": ["data-science", "technology"],
                "design": ["design", "ui-ux-design"],
                "marketing": ["digital-marketing"],
                "business": ["business", "entrepreneurship"],
            }.get(domain, [])
        )
    ).first()

    interests = quiz_data.get("specific_interests", [])
    objectives = quiz_data.get("domain_answers", {})

    CourseRequest.objects.create(
        title=title,
        category=category,
        difficulty=skill_level or "beginner",
        learning_objectives=interests[:10] if interests else [f"Learn {domain_label} fundamentals"],
        reason=f"No published courses matched domain '{domain}' during onboarding recommendation.",
        conversation_context={
            "source": "recommendation_fallback",
            "quiz_data_summary": {
                "domain": domain,
                "skill_level": skill_level,
                "goal": quiz_data.get("primary_goal", ""),
                "interests": interests[:5],
            },
        },
        priority="medium",
    )
    logger.info(f"Created CourseRequest for gap: '{title}'")
