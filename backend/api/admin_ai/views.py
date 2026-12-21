"""
Admin AI Chat - Central Command Interface for Course & Bundle Generation

Features:
- Natural language course/bundle plan previews (cache only; confirm is blocked by operator_policy)
- Curriculum Planner preview before any DB write
- Course quality analysis and weak-course detection
- Audit logging of all AI-initiated admin actions
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from rest_framework import status
from django.db import transaction
from django.utils import timezone
from django.contrib.admin.views.decorators import staff_member_required
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.authentication import SessionAuthentication
from api.core.authentication import SafeJWTCookieAuthentication
from api.core.permission_classes import HasPermission
import logging
import json
from services import ai_budget
from services.agent_tools.untrusted import wrap_untrusted
from . import staff_codes
from .operator_policy import (
    DISABLED_MESSAGE,
    REFUSED_MESSAGE,
    is_allowed,
    is_no_tool,
    operator_enabled,
    ToolArgumentError,
    validate_params,
)

logger = logging.getLogger(__name__)


def _audit_log(user, action: str, model_name: str, object_id: str = "",
               object_repr: str = "", changes: dict | None = None, request=None):
    """Write a row to AdminAuditLog for AI-initiated actions (best effort)."""
    try:
        _audit_log_strict(user, action, model_name, object_id, object_repr, changes, request)
    except Exception as e:
        logger.error(f"Audit log write failed: {e}")


def _audit_log_strict(user, action: str, model_name: str, object_id="",
                      object_repr: str = "", changes: dict | None = None, request=None):
    """Write an AdminAuditLog row and let any error propagate (fail closed).

    Call it inside the same transaction.atomic() block as the change it records.
    """
    from api.core.audit import record

    return record(user, action, model_name, object_id, object_repr, changes, request, strict=True)


class AdminAIChatView(APIView):
    """
    Admin AI Chat endpoint.

    POST /api/v1/admin/chat/
    {"message": "Create a course about React development"}

    Read-only (T-12a): only actions in operator_policy.READ_ONLY_ACTIONS run.
    create_course and create_bundle return a plan preview stored in the cache;
    confirm_plan / confirm_latest are refused, so no plan is written to the DB.
    """
    # EDU-SEC-15: CSRF is enforced for the session cookie (was exempt); JWT cookie as on every API.
    authentication_classes = [SafeJWTCookieAuthentication, SessionAuthentication]
    # P08 T3: staff plus the catalogue code ai_agent.use (superusers pass).
    permission_classes = [IsAdminUser, HasPermission.for_code("ai_agent.use")]

    @staticmethod
    def _agent_flag_on(user):
        """Flag ai.agent (kill switch). A read error means off: an agent must not run blind."""
        from .flags import is_enabled

        try:
            return is_enabled("ai.agent", user)
        except Exception:
            logger.exception("ai.agent flag read failed; agent chat off")
            return False

    def post(self, request):
        if not operator_enabled() or not self._agent_flag_on(request.user):
            logger.warning("Admin AI Chat blocked for user %s: operator env switch or ai.agent flag is off", request.user.id)
            return Response(
                {"response": DISABLED_MESSAGE, "success": False, "error": "operator_disabled",
                 "code": "admin_ai.operator_disabled"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        user_message = request.data.get('message', '').strip()
        conversation_history = request.data.get('conversation_history', [])

        if not user_message:
            return Response(staff_codes.with_code({"error": "Message is required"}, "error", "admin_ai.invalid_request"), status=status.HTTP_400_BAD_REQUEST)

        logger.info(f"Admin AI Chat from {request.user.email}: {user_message}")

        try:
            from . import copilot  # P26 PR1: read-only multi-step plans; None = flag off or no match

            copilot_result = copilot.handle(user_message, request.user, request)
            if copilot_result is not None:
                return Response(copilot_result, status=status.HTTP_200_OK)
            with ai_budget.for_user(request.user.id):
                result = self._process_admin_command(user_message, request.user, conversation_history, request)
            return Response(result, status=status.HTTP_200_OK)
        except Exception:
            # EDU-SEC-15: the detail goes to the log only; the page gets a fixed message.
            logger.exception("Admin AI Chat error")
            return Response(
                {"response": "Something went wrong. The error was logged.", "success": False, "error": "internal_error",
                 "code": "admin_ai.internal_error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def _process_admin_command(self, message: str, user, conversation_history: list, request=None) -> dict:
        from services.admin_ai_service import get_admin_ai_service

        ai_service = get_admin_ai_service()
        intent_result = ai_service.analyze_admin_intent(message, conversation_history)

        action = intent_result.get('action')
        params = intent_result.get('parameters', {})
        logger.info(f"Detected intent: {action} with params: {params}")

        if not is_allowed(action) and not is_no_tool(action):
            logger.warning(f"Admin AI refused tool {action!r} (not on read-only allow-list)")
            _audit_log(user, "ai_tool_refused", "AdminAI", changes={"tool": str(action)[:100]}, request=request)
            return {
                "response": REFUSED_MESSAGE.format(action=str(action)[:100]),
                "success": False,
                "action": "refused",
            }

        # EDU-SEC-15: tool arguments from the model are untrusted; keep only known keys within bounds.
        try:
            params = validate_params(action, params)
        except ToolArgumentError as exc:
            _audit_log(user, "ai_tool_bad_args", "AdminAI", changes={"tool": str(action)[:100], "error": str(exc)[:200]}, request=request)
            return {"response": f"I could not run '{action}': {exc}.", "success": False, "action": "refused"}

        if is_allowed(action):  # P08 T6: per-admin and per-tool daily caps, counted in the database
            gate = ai_budget.reserve_agent_call(user.id, action)
            if gate["ok"] is not True:
                capped = gate.get("capped")
                _audit_log(
                    user, "ai_agent_cap_stop", "AdminAI",
                    changes={"tool": str(action)[:100], "scope": capped or "unknown", "cap": gate.get("cap"), "used": gate.get("used")},
                    request=request,
                )
                return {
                    "response": ai_budget.AGENT_CAP_TEXT,
                    "success": False,
                    "action": "capped",
                    "error": "agent_cap",
                }
            if gate["warn"]:
                logger.warning("AI agent cap warning: %s", gate["warn"])
                _audit_log(user, "ai_agent_cap_warn", "AdminAI", changes={"tool": str(action)[:100], **gate["warn"]}, request=request)

        handlers = {
            'create_course': self._handle_plan_course,
            'create_bundle': self._handle_plan_bundle,
            'confirm_plan': self._handle_confirm_plan,
            'confirm_latest': self._handle_confirm_latest,
            'expand_course': self._handle_expand_course,
            'bulk_generate': self._handle_bulk_generate,
            'list_courses': self._handle_list_courses,
            'show_analytics': self._handle_show_analytics,
            'analyze_weak_courses': self._handle_analyze_weak_courses,
            'improve_course': self._handle_improve_course,
            'edit_course': self._handle_edit_course,
            'create_roadmap': self._handle_create_roadmap,
            'switch_mode': self._handle_switch_mode,
            'help': self._handle_help,
        }

        handler = handlers.get(action)
        if handler:
            if action in ('confirm_plan', 'confirm_latest'):
                return handler(params, user, request)
            elif action in ('analyze_weak_courses',):
                return handler(params, request)
            return handler(params, user, request)

        return {
            "response": intent_result.get('response', "I'm not sure how to help with that. Try 'help' for options."),
            "success": False,
            "action": "none",
        }

    # ------------------------------------------------------------------
    # PLAN preview for course creation (confirm is blocked in this version)
    # ------------------------------------------------------------------

    def _handle_plan_course(self, params: dict, user, request=None) -> dict:
        from services.curriculum_planner import plan_curriculum, plan_to_dict
        from services.admin_ai_service import get_admin_ai_service

        title = params.get('title')
        if not title:
            return {"response": "I need a course title. What course should I create?", "success": False}

        description = params.get('description', title)
        difficulty = params.get('difficulty', 'beginner')
        card_count = params.get('card_count', 30)

        try:
            plan = plan_curriculum(
                topic=title,
                description=description,
                audience="professionals",
                difficulty=difficulty,
            )
            plan_dict = plan_to_dict(plan)

            ai_service = get_admin_ai_service()
            plan_id = ai_service.store_plan(
                user_id=user.id,
                action="create_course",
                params=params,
                plan_data=plan_dict,
            )

            modules_preview = ""
            for i, m in enumerate(plan_dict['modules'], 1):
                card_types = ', '.join(f"{k}: {v}" for k, v in m['card_types'].items() if v)
                modules_preview += f"  {i}. **{m['title_en']}** ({m['card_count']} cards: {card_types})\n"

            response = f"""📋 **Course Plan Preview**

**Title:** {wrap_untrusted(title, 'course', 300)}
**Difficulty:** {difficulty}
**Total Cards:** {plan_dict['computed_card_count']}
**Rationale:** {plan_dict['rationale']}

**Modules:**
{modules_preview}
**Learning Objectives:**
{chr(10).join(f'- {obj}' for obj in plan_dict['learning_objectives'][:5])}

⚠️ **Preview only. Nothing has been saved.** This plan cannot be confirmed in this version, so no course will be made from it."""

            _audit_log(user, "ai_plan_course", "Course", changes={"title": title, "plan_id": plan_id}, request=request)

            return {
                "response": response,
                "success": True,
                "action": "plan_preview",
                "plan_id": plan_id,
                "plan": plan_dict,
            }

        except Exception as e:
            logger.error(f"Curriculum planning error: {e}", exc_info=True)
            logger.exception("Admin AI handler failed")
            return {"response": "Error planning course. The error was logged.", "success": False, "error": "internal_error"}

    # ------------------------------------------------------------------
    # PLAN preview for bundle creation (confirm is blocked in this version)
    # ------------------------------------------------------------------

    def _handle_plan_bundle(self, params: dict, user, request=None) -> dict:
        from services.admin_ai_service import get_admin_ai_service

        title = params.get('title')
        if not title:
            return {"response": "I need a bundle title. What bundle should I create?", "success": False}

        description = params.get('description', title)
        course_count = params.get('course_count', 3)
        difficulty = params.get('difficulty', 'intermediate')

        try:
            ai_service = get_admin_ai_service()
            course_suggestions = ai_service.suggest_bundle_courses(
                bundle_title=title,
                bundle_description=description,
                course_count=course_count,
                difficulty=difficulty,
            )

            plan_data = {
                "bundle_title": title,
                "description": description,
                "difficulty": difficulty,
                "courses": course_suggestions,
            }

            plan_id = ai_service.store_plan(
                user_id=user.id,
                action="create_bundle",
                params=params,
                plan_data=plan_data,
            )

            courses_preview = ""
            for i, c in enumerate(course_suggestions, 1):
                courses_preview += f"  {i}. **{wrap_untrusted(c['title'], 'course', 300)}** — {wrap_untrusted(c.get('description', ''), 'course', 500)}\n"

            response = f"""📋 **Bundle Plan Preview**

**Bundle:** {wrap_untrusted(title, 'course', 300)}
**Difficulty:** {difficulty}
**Courses ({len(course_suggestions)}):**
{courses_preview}
⚠️ **Preview only. Nothing has been saved.** This plan cannot be confirmed in this version, so no courses or bundle will be made from it."""

            _audit_log(user, "ai_plan_bundle", "CourseBundle", changes={"title": title, "plan_id": plan_id}, request=request)

            return {
                "response": response,
                "success": True,
                "action": "plan_preview",
                "plan_id": plan_id,
                "plan": plan_data,
            }

        except Exception as e:
            logger.error(f"Bundle planning error: {e}", exc_info=True)
            logger.exception("Admin AI handler failed")
            return {"response": "Error planning bundle. The error was logged.", "success": False, "error": "internal_error"}

    # ------------------------------------------------------------------
    # Confirm & execute a stored plan
    # ------------------------------------------------------------------

    def _handle_confirm_plan(self, params: dict, user, request=None) -> dict:
        from services.admin_ai_service import get_admin_ai_service

        plan_id = params.get('plan_id')
        ai_service = get_admin_ai_service()
        plan = ai_service.get_plan(plan_id)

        if not plan:
            return {"response": f"Plan `{plan_id}` not found or expired. Please create a new plan.", "success": False}
        if plan['user_id'] != user.id:
            return {"response": "You can only confirm your own plans.", "success": False}

        return self._execute_plan(plan, user, request)

    def _handle_confirm_latest(self, params: dict, user, request=None) -> dict:
        from services.admin_ai_service import get_admin_ai_service

        ai_service = get_admin_ai_service()
        plan = ai_service.get_latest_plan(user.id)

        if not plan:
            return {"response": "No pending plan to confirm. Please create a course or bundle first.", "success": False}

        return self._execute_plan(plan, user, request)

    def _execute_plan(self, plan: dict, user, request=None) -> dict:
        from services.admin_ai_service import get_admin_ai_service

        action = plan['action']
        plan_id = plan['plan_id']

        if action == 'create_course':
            result = self._execute_course_plan(plan, user, request)
        elif action == 'create_bundle':
            result = self._execute_bundle_plan(plan, user, request)
        else:
            return {"response": f"Unknown plan action: {action}", "success": False}

        get_admin_ai_service().clear_plan(plan_id)
        return result

    def _execute_course_plan(self, plan: dict, user, request=None) -> dict:
        from services.enhanced_course_generator import get_enhanced_generator
        from services.admin_settings_service import get_admin_settings_service

        params = plan['params']
        title = params.get('title', '')
        description = params.get('description', title)
        difficulty = params.get('difficulty', 'beginner')
        card_count = max(params.get('card_count', 30), 30)

        try:
            generator = get_enhanced_generator()
            settings_service = get_admin_settings_service()

            generated_data = generator.generate_course(
                title=title,
                description=description,
                instructor_email=user.email,
                difficulty=difficulty,
                target_card_count=card_count,
            )

            course = generator.create_course_in_database(generated_data)

            publish_mode = settings_service.get_publish_mode()
            if publish_mode == "auto" and course.status == "draft":
                from services.quality_assurance_service import PublishBlocked, ensure_publishable
                try:
                    ensure_publishable(course)
                except PublishBlocked as blocked:
                    publish_note = "Draft — quality gate blocked auto-publish: " + "; ".join(map(str, blocked.blocking_issues))
                else:
                    course.status = "published"
                    course.save()
                    publish_note = "Auto-published (Auto mode)"
            else:
                publish_note = "Draft — review before publishing"

            _audit_log(
                user, "ai_create_course", "Course",
                object_id=str(course.id),
                object_repr=course.title,
                changes={"plan_id": plan['plan_id'], "cards": course.total_cards, "status": course.status},
                request=request,
            )

            response = f"""✅ **Course Created Successfully!**

**Title:** {course.title}
**Title (Arabic):** {course.title_ar}
**Cards:** {course.total_cards} cards
**Points:** {course.total_points}
**Category:** {course.category.name if course.category else 'N/A'}
**Difficulty:** {course.difficulty}
**Status:** {course.status} — {publish_note}

**Admin URL:** /admin/courses/course/{course.id}/change/
**Public URL:** /courses/{course.slug}/"""

            return {
                "response": response,
                "success": True,
                "action": "course_created",
                "course": {
                    "id": course.id,
                    "title": course.title,
                    "title_ar": course.title_ar,
                    "slug": course.slug,
                    "total_cards": course.total_cards,
                    "total_points": course.total_points,
                    "difficulty": course.difficulty,
                    "status": course.status,
                },
            }

        except Exception as e:
            logger.error(f"Course creation error: {e}", exc_info=True)
            logger.exception("Admin AI handler failed")
            return {"response": "Error creating course. The error was logged.", "success": False, "error": "internal_error"}

    def _execute_bundle_plan(self, plan: dict, user, request=None) -> dict:
        from services.enhanced_course_generator import get_enhanced_generator
        from api.courses.models import CourseBundle

        params = plan['params']
        plan_data = plan['plan_data']
        title = plan_data.get('bundle_title', params.get('title', ''))
        description = plan_data.get('description', '')
        difficulty = plan_data.get('difficulty', 'intermediate')
        course_suggestions = plan_data.get('courses', [])

        try:
            generator = get_enhanced_generator()
            created_courses = []
            response_text = f"🎯 **Creating Bundle: {title}**\n\n"

            for idx, course_info in enumerate(course_suggestions, 1):
                try:
                    generated_data = generator.generate_course(
                        title=course_info['title'],
                        description=course_info.get('description', ''),
                        instructor_email=user.email,
                        difficulty=difficulty,
                        target_card_count=30,
                    )
                    course = generator.create_course_in_database(generated_data)
                    if course:
                        created_courses.append(course)
                        response_text += f"  {idx}. ✅ {course.title} ({course.total_cards} cards)\n"
                    else:
                        response_text += f"  {idx}. ❌ Failed: {course_info['title']}\n"
                except Exception as e:
                    logger.error(f"Error creating bundle course {course_info.get('title')}: {e}")
                    logger.exception("Admin AI bulk item failed")
                    response_text += f"  {idx}. ❌ Error (logged)\n"

            if not created_courses:
                return {"response": "❌ No courses created. Bundle creation failed.", "success": False}

            bundle = CourseBundle.objects.create(
                title=title,
                title_ar=params.get('title_ar', title),
                description=description,
                description_ar=params.get('description_ar', description),
                user=None,
                is_official=True,
                domain=params.get('domain', ''),
                skill_level=difficulty,
                estimated_hours=sum(c.duration_hours for c in created_courses),
                is_active=True,
            )
            bundle.courses.set(created_courses)

            _audit_log(
                user, "ai_create_bundle", "CourseBundle",
                object_id=str(bundle.id),
                object_repr=bundle.title,
                changes={"plan_id": plan['plan_id'], "courses": len(created_courses)},
                request=request,
            )

            response_text += f"""
✅ **Bundle Created!**
**Title:** {bundle.title}
**Courses:** {len(created_courses)}
**Total Cards:** {sum(c.total_cards for c in created_courses)}"""

            return {
                "response": response_text,
                "success": True,
                "action": "bundle_created",
                "bundle": {
                    "id": bundle.id,
                    "title": bundle.title,
                    "courses": [{"id": c.id, "title": c.title, "cards": c.total_cards} for c in created_courses],
                },
            }

        except Exception as e:
            logger.error(f"Bundle creation error: {e}", exc_info=True)
            logger.exception("Admin AI handler failed")
            return {"response": "Error creating bundle. The error was logged.", "success": False, "error": "internal_error"}

    # ------------------------------------------------------------------
    # Analyze weak courses (uses existing analytics_service)
    # ------------------------------------------------------------------

    def _handle_analyze_weak_courses(self, params: dict, request=None) -> dict:
        from services.analytics_service import get_analytics_service
        from api.courses.models import CourseEnrollment
        from django.db.models import Count, Q

        try:
            analytics = get_analytics_service()
            course_stats = analytics.get_course_statistics()
            engagement = analytics.get_engagement_metrics()

            enrollments = (
                CourseEnrollment.objects
                .values('course_id', 'course__title')
                .annotate(
                    total=Count('id'),
                    completed=Count('id', filter=Q(status='completed')),
                )
                .filter(total__gte=3)
                .order_by('total')
            )

            weak = []
            for e in enrollments[:20]:
                rate = (e['completed'] / e['total'] * 100) if e['total'] else 0
                if rate < 40:
                    weak.append({
                        'id': e['course_id'],
                        'title': e['course__title'],
                        'enrolled': e['total'],
                        'completed': e['completed'],
                        'completion_rate': round(rate, 1),
                    })

            weak.sort(key=lambda x: x['completion_rate'])

            if not weak:
                response = "✅ **No critically weak courses found.** All courses with 3+ enrollments have >40% completion rate."
            else:
                response = f"📊 **Weak Courses Analysis** ({len(weak)} courses with <40% completion)\n\n"
                for i, c in enumerate(weak[:10], 1):
                    response += f"  {i}. **{c['title']}** (ID {c['id']}) — {c['completion_rate']}% completion ({c['completed']}/{c['enrolled']})\n"
                response += f"\n**Platform Engagement Score:** {engagement.get('engagement_score', 'N/A')}/100"
                response += "\n\nUse **\"improve course {ID}\"** to get actionable quality recommendations for a specific course."

            return {"response": response, "success": True, "action": "analyze_weak_courses", "weak_courses": weak[:10]}

        except Exception as e:
            logger.error(f"Weak courses analysis error: {e}", exc_info=True)
            logger.exception("Admin AI handler failed")
            return {"response": "Error analyzing courses. The error was logged.", "success": False, "error": "internal_error"}

    # ------------------------------------------------------------------
    # Improve course (uses existing quality_assurance_service)
    # ------------------------------------------------------------------

    def _handle_improve_course(self, params: dict, user, request=None) -> dict:
        from api.courses.models import Course
        from services.quality_assurance_service import get_quality_assurance_service

        course_id = params.get('course_id')
        if not course_id:
            return {"response": "I need a course ID. Example: 'improve course 73'", "success": False}

        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return {"response": f"Course {course_id} not found.", "success": False}

        try:
            qa = get_quality_assurance_service()
            score = qa.calculate_quality_score(course)

            recommendations = score.recommendations if hasattr(score, 'recommendations') else []
            details = score.details if hasattr(score, 'details') else {}

            response = f"""🔍 **Quality Report: {wrap_untrusted(course.title, 'course', 300)}** (ID {course.id})

**Overall Score:** {score.total}/100 {"✅ PASSED" if score.passed else "❌ BELOW THRESHOLD"}

**Breakdown:**
- Completeness: {score.completeness}/40
- Balance: {score.balance}/30
- Translation: {score.translations}/30

"""
            if recommendations:
                response += "**Recommendations:**\n"
                for r in recommendations[:8]:
                    response += f"- {r}\n"
            else:
                response += "No specific recommendations — course meets quality standards."

            _audit_log(user, "ai_quality_check", "Course", object_id=str(course.id),
                       object_repr=course.title, changes={"score": score.total}, request=request)

            return {
                "response": response,
                "success": True,
                "action": "improve_course",
                "quality_score": {
                    "total": score.total,
                    "completeness": score.completeness,
                    "balance": score.balance,
                    "translations": score.translations,
                    "passed": score.passed,
                    "recommendations": recommendations,
                },
            }

        except Exception as e:
            logger.error(f"Quality analysis error: {e}", exc_info=True)
            logger.exception("Admin AI handler failed")
            return {"response": "Error analyzing course quality. The error was logged.", "success": False, "error": "internal_error"}

    # ------------------------------------------------------------------
    # Existing handlers (expand, list, analytics, edit, roadmap, mode, help)
    # ------------------------------------------------------------------

    def _handle_expand_course(self, params: dict, user, request=None) -> dict:
        from api.courses.models import Course, Card
        from django.db.models import Max
        from services.enhanced_course_generator import get_enhanced_generator

        course_id = params.get('course_id')
        if not course_id:
            return {"response": "I need a course ID. Which course should I expand?", "success": False}

        try:
            course = Course.objects.get(id=course_id)
            current_cards = course.total_cards

            if current_cards >= 30:
                return {
                    "response": f"✅ **{course.title}** already has {current_cards} cards (30+ required).",
                    "success": True, "action": "no_action_needed",
                }

            cards_needed = 30 - current_cards
            generator = get_enhanced_generator()

            additional_cards = generator._generate_fallback_content(
                title=course.title,
                description=course.description,
                difficulty=course.difficulty,
                target_card_count=cards_needed,
                duration_hours=course.duration_hours,
                category=course.category,
            )

            max_order = course.cards.aggregate(max_order=Max('order'))['max_order'] or 0

            for idx, card_data in enumerate(additional_cards['cards'], 1):
                card_type_prefix = card_data["card_type"][0]
                card_order = max_order + idx
                Card.objects.create(
                    course=course,
                    card_id=f"{card_type_prefix}{card_order}",
                    card_type=card_data["card_type"],
                    title=card_data["title"],
                    title_ar=card_data.get("title_ar", card_data["title"]),
                    content=card_data["content"],
                    content_ar=card_data.get("content_ar", card_data["content"]),
                    details=card_data.get("details", {}),
                    details_ar=card_data.get("details_ar", {}),
                    order=card_order,
                    points=card_data["points"],
                    is_preview=False,
                    is_active=True,
                )

            course.calculate_totals()
            course.refresh_from_db()

            _audit_log(user, "ai_expand_course", "Course", object_id=str(course.id),
                       object_repr=course.title, changes={"cards_added": cards_needed}, request=request)

            return {
                "response": f"✅ **Expanded:** {course.title} now has {course.total_cards} cards (was {current_cards}).",
                "success": True, "action": "course_expanded",
                "course": {"id": course.id, "title": course.title, "old_cards": current_cards, "new_cards": course.total_cards},
            }

        except Course.DoesNotExist:
            return {"response": f"Course {course_id} not found.", "success": False}
        except Exception as e:
            logger.error(f"Course expansion error: {e}", exc_info=True)
            logger.exception("Admin AI handler failed")
            return {"response": "Error expanding course. The error was logged.", "success": False, "error": "internal_error"}

    def _handle_bulk_generate(self, params: dict, user, request=None) -> dict:
        return {
            "response": "Bulk generation is available via bundle creation. Try: 'create a bundle about {topic} with {N} courses'.",
            "success": False, "action": "not_implemented",
        }

    def _handle_list_courses(self, params: dict, user=None, request=None) -> dict:
        from api.courses.models import Course

        courses = Course.objects.all().order_by('-created_at')[:10]
        response = f"📚 **Recent Courses ({courses.count()}):**\n\n"
        for course in courses:
            response += f"**{course.id}.** {course.title} ({course.total_cards} cards, {course.status})\n"

        return {
            "response": response, "success": True, "action": "list_courses",
            "courses": [{"id": c.id, "title": c.title, "cards": c.total_cards, "status": c.status} for c in courses],
        }

    def _handle_show_analytics(self, params: dict, user=None, request=None) -> dict:
        from services.analytics_service import get_analytics_service

        try:
            analytics = get_analytics_service()
            overview = analytics.get_platform_overview()
            course_stats = analytics.get_course_statistics()
            engagement = analytics.get_engagement_metrics()

            response = f"""📊 **Platform Analytics**

**Users:** {overview['users']['total']:,} total, {overview['users']['active_7_days']:,} active (7d)
**Courses:** {overview['courses']['total']:,} total, {overview['courses']['published']:,} published
**Enrollments:** {overview['enrollments']['total']:,} total, {overview['enrollments']['completion_rate']}% completion
**Engagement Score:** {engagement.get('engagement_score', 'N/A')}/100

**Top Courses by Enrollment:**"""

            for c in course_stats.get('top_by_enrollment', [])[:5]:
                response += f"\n  - {c['title']} ({c['enrollments']} enrolled, {c['rating']}/5.0)"

            return {"response": response, "success": True, "action": "show_analytics", "data": overview}

        except Exception:
            logger.exception("Admin AI handler failed")
            return {"response": "Error retrieving analytics. The error was logged.", "success": False, "error": "internal_error"}

    def _handle_edit_course(self, params: dict, user, request=None) -> dict:
        course_id = params.get('course_id')
        if not course_id:
            return {"response": "I need a course ID. Example: 'edit course 73'", "success": False}
        return {
            "response": f"Course editing via AI coming soon. Edit manually at: /admin/courses/course/{course_id}/change/",
            "success": False, "action": "not_implemented",
        }

    def _handle_create_roadmap(self, params: dict, user, request=None) -> dict:
        from services.roadmap_service import get_roadmap_service

        topic = params.get('topic')
        if not topic:
            return {"response": "I need a topic. Example: 'create a roadmap for data science'", "success": False}

        try:
            roadmap_service = get_roadmap_service()
            roadmap = roadmap_service.create_roadmap(topic=topic, difficulty="beginner", auto_generate=False)

            response = f"🗺️ **Learning Roadmap: {topic}**\n\n"
            response += f"**Existing Courses:** {len(roadmap['existing_courses'])}\n"
            response += f"**Gaps Identified:** {len(roadmap['gaps'])}\n"

            for idx, item in enumerate(roadmap['sequence'][:8], 1):
                marker = "✅" if item['type'] == 'existing' else "📝"
                response += f"{idx}. {marker} {item['title']}\n"

            response += f"\n**Estimated Hours:** {roadmap['total_hours']}"

            return {"response": response, "success": True, "action": "roadmap_created", "roadmap": roadmap}

        except Exception as e:
            logger.error(f"Roadmap creation error: {e}", exc_info=True)
            logger.exception("Admin AI handler failed")
            return {"response": "Error creating roadmap. The error was logged.", "success": False, "error": "internal_error"}

    def _handle_switch_mode(self, params: dict, user, request=None) -> dict:
        from services.admin_settings_service import get_admin_settings_service

        mode = params.get('mode')
        if not mode:
            return {"response": "Which mode? Say 'switch to auto mode' or 'switch to manual mode'", "success": False}

        try:
            settings_service = get_admin_settings_service()
            settings_service.set_publish_mode(mode)

            _audit_log(user, "ai_switch_mode", "Settings", changes={"publish_mode": mode}, request=request)

            if mode == "auto":
                return {"response": "✅ Switched to **Auto** mode. New courses publish immediately.", "success": True, "action": "mode_switched", "mode": mode}
            return {"response": "✅ Switched to **Manual** mode. New courses saved as draft.", "success": True, "action": "mode_switched", "mode": mode}

        except Exception:
            logger.exception("Admin AI handler failed")
            return {"response": "Error switching mode. The error was logged.", "success": False, "error": "internal_error"}

    def _handle_help(self, params=None, user=None, request=None) -> dict:
        response = """🤖 **Admin AI Chat Help**

**Course plan preview (preview only, cannot be confirmed in this version):**
- "Create a course about React development" → shows a plan, saves nothing

**Bundle plan preview (preview only):**
- "Create a web development bundle with 5 courses" → shows a plan, saves nothing

**Course Quality:**
- "Analyze weak courses" → find underperforming courses
- "Improve course 73" → get actionable quality report

**Management:**
- "Expand course 73" (ensure 30+ cards)
- "List recent courses"
- "Show analytics" / "platform stats"

**Other:**
- "Create roadmap for data science"
- "Switch to auto/manual mode"
"""
        return {"response": response, "success": True, "action": "help"}


class CopilotExecuteToolView(APIView):
    """
    POST /api/v1/admin/copilot/execute/
    
    Execute a write tool with confirmation and audit.
    Item: E (P26 copilot: execute tools endpoint)
    Flag: ADMIN_COPILOT_WRITE_ENABLED (default OFF)
    """
    authentication_classes = [SafeJWTCookieAuthentication, SessionAuthentication]
    permission_classes = [HasPermission.for_code("ai_agent.use")]
    
    def post(self, request):
        from . import copilot_execute
        
        if not copilot_execute.enabled():
            return Response(
                {"success": False, "error": "Write tools are disabled", "code": "copilot_write_disabled"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        
        tool_name = request.data.get("tool")
        args = request.data.get("args", {})
        confirmation_token = request.data.get("confirmation_token")
        expected_token = request.data.get("expected_token")
        
        if not tool_name:
            return Response(
                {"success": False, "error": "Tool name is required", "code": "copilot_missing_tool"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        result = copilot_execute.execute_tool(
            tool_name=tool_name,
            args=args,
            user=request.user,
            request=request,
            confirmation_token=confirmation_token,
            expected_token=expected_token,
        )
        
        if result["success"]:
            return Response(result, status=status.HTTP_200_OK)
        else:
            return Response(result, status=status.HTTP_400_BAD_REQUEST)


class CopilotAllowedToolsView(APIView):
    """
    GET /api/v1/admin/copilot/tools/
    
    List allowed write tools for the copilot.
    """
    authentication_classes = [SafeJWTCookieAuthentication, SessionAuthentication]
    permission_classes = [HasPermission.for_code("ai_agent.use")]
    
    def get(self, request):
        from . import copilot_execute
        
        return Response({
            "allowed_tools": list(copilot_execute.ALLOWED_WRITE_TOOLS.keys()),
            "descriptions": copilot_execute.ALLOWED_WRITE_TOOLS,
        })


@method_decorator(staff_member_required, name='dispatch')
@method_decorator(ensure_csrf_cookie, name='dispatch')
class AdminDashboardView(View):
    """Serve the Admin AI Chat dashboard page."""

    def get(self, request):
        from django.shortcuts import render
        return render(request, 'admin_ai/chat.html', {'user': request.user})


class AdminAnalyticsView(APIView):
    """
    GET /api/v1/admin/analytics/
    """
    permission_classes = [IsAdminUser]

    def get(self, request):
        from services.analytics_service import get_analytics_service

        try:
            analytics = get_analytics_service()
            analytics_type = request.query_params.get('type', 'overview')

            if analytics_type == 'overview':
                data = analytics.get_platform_overview()
            elif analytics_type == 'courses':
                data = analytics.get_course_statistics()
            elif analytics_type == 'ai':
                data = analytics.get_ai_generation_stats()
            elif analytics_type == 'engagement':
                data = analytics.get_engagement_metrics()
            elif analytics_type == 'all':
                data = {
                    'overview': analytics.get_platform_overview(),
                    'courses': analytics.get_course_statistics(),
                    'ai': analytics.get_ai_generation_stats(),
                    'engagement': analytics.get_engagement_metrics(),
                }
            else:
                return Response(staff_codes.with_code({"error": f"Unknown analytics type: {analytics_type}"}, "error", "admin_ai.invalid_request"), status=status.HTTP_400_BAD_REQUEST)

            return Response(data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Analytics error: {e}", exc_info=True)
            logger.exception("Admin analytics failed")
            return Response({"error": "internal_error", "code": "admin_ai.internal_error"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AdminUsersView(APIView):
    """GET /api/v1/admin/users/"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        from django.contrib.auth import get_user_model
        from api.courses.models import CourseEnrollment
        from django.db.models import Q

        User = get_user_model()
        # Bad or huge page values fall back to the defaults (page 1, 20 rows); page size is capped at 100.
        from api.users import bulk as users_bulk
        page = users_bulk.ascii_number(request.query_params.get('page', '1'), 1, 1000000) or 1
        page_size = users_bulk.ascii_number(request.query_params.get('page_size', '20'), 1, 10**9) or 20
        page_size = min(page_size, 100)
        search = request.query_params.get('search', '').strip()

        qs = User.objects.select_related('profile').all().order_by('-date_joined')
        # P06-S2-T06 fix r1: without users.pii.reveal the email and names are masked here too, and a
        # search matches only a whole email (a count by prefix would leak the address).
        from api.access.masking import mask_email, mask_name
        from api.core.permission_catalogue import has_catalogue_permission
        # r2: masking ships OFF. Only while ADMIN_ACCESS_ENABLED is on does it apply; off = as on main.
        from api.access.views import enabled as access_enabled
        masking_on = access_enabled()
        reveal = (not masking_on) or has_catalogue_permission(request.user, 'users.pii.reveal')
        if search:
            if reveal:
                qs = qs.filter(Q(email__icontains=search) | Q(first_name__icontains=search) | Q(last_name__icontains=search))
            else:
                qs = qs.filter(email__iexact=search)

        # P24-A2: tag filter and tag names, only while USERS_BULK_ENABLED is on (default off).
        with_tags = users_bulk.enabled()
        tag = request.query_params.get('tag', '').strip()
        if with_tags and tag:
            tag_id = users_bulk.ascii_number(tag, 1, users_bulk.MAX_ID)
            if tag_id is None:
                return Response(staff_codes.with_code({'error': 'tag must be a tag id (a whole number, 1 to 2147483647)'}, "error", "admin_ai.invalid_request"), status=status.HTTP_400_BAD_REQUEST)
            qs = qs.filter(tag_links__tag_id=tag_id)
        if with_tags:
            try:
                qs = users_bulk.filter_users(qs, request.query_params)
            except users_bulk.BulkRefused as exc:
                return Response(staff_codes.with_code({'error': str(exc)}, "error", "admin_ai.invalid_request"), status=status.HTTP_400_BAD_REQUEST)

        total = qs.count()
        start = (page - 1) * page_size
        users = list(qs[start:start + page_size])
        tags = users_bulk._tags_by_user([u.pk for u in users]) if with_tags else {}

        results = []
        for u in users:
            profile = getattr(u, 'profile', None)
            completed = CourseEnrollment.objects.filter(user=u, status='completed').count()
            results.append({
                'id': u.id,
                'email': u.email if reveal else mask_email(u.email),
                'first_name': u.first_name if reveal else mask_name(u.first_name, ''),
                'last_name': u.last_name if reveal else mask_name(u.last_name, ''),
                **({'pii_masked': not reveal} if masking_on else {}),
                'is_active': u.is_active, 'is_staff': u.is_staff,
                'date_joined': u.date_joined.isoformat(),
                'last_login': u.last_login.isoformat() if u.last_login else None,
                'total_xp': profile.total_xp if profile else 0,
                'current_level': profile.current_level if profile else 1,
                'courses_completed': completed,
                **({'tags': sorted(tags.get(u.pk, []))} if with_tags else {}),
            })

        return Response({
            'results': results, 'count': total, 'page': page,
            'page_size': page_size, 'total_pages': (total + page_size - 1) // page_size,
        })


class AdminUserDetailView(APIView):
    """PATCH /api/v1/admin/users/<id>/"""
    permission_classes = [IsAdminUser]

    def get_permissions(self):
        # Changing is_staff / is_active is superuser-only.
        if self.request.method == 'PATCH':
            return [HasPermission.for_code("users.user.set_status")()]
        return super().get_permissions()

    def patch(self, request, user_id):
        from django.contrib.auth import get_user_model
        User = get_user_model()

        try:
            target = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(staff_codes.with_code({'error': 'User not found'}, "error", "admin_ai.invalid_request"), status=status.HTTP_404_NOT_FOUND)

        if target == request.user:
            return Response(staff_codes.with_code({'error': 'Cannot modify your own account'}, "error", "admin_ai.invalid_request"), status=status.HTTP_400_BAD_REQUEST)

        allowed_fields = ('is_active', 'is_staff')
        changes = {}
        parsed = {}
        for field in allowed_fields:
            if field in request.data:
                raw = request.data[field]
                if isinstance(raw, bool):
                    parsed[field] = raw
                elif isinstance(raw, str) and raw.lower() in ('true', 'false'):
                    parsed[field] = raw.lower() == 'true'
                else:
                    return Response({'error': f'{field} must be true or false',
                                     'code': 'admin_ai.field_not_boolean'},
                                    status=status.HTTP_400_BAD_REQUEST)
        for field, new in parsed.items():
            changes[field] = {'from': getattr(target, field), 'to': new}
            setattr(target, field, new)

        # Fail closed: the change and its audit row commit together. If the audit
        # write fails, the exception rolls the change back and the client gets 500.
        with transaction.atomic():
            target.save(update_fields=list(parsed))
            if changes:
                _audit_log_strict(request.user, 'update', 'User', target.id,
                                  target.email or '', changes, request)

        return Response({'id': target.id, 'email': target.email, 'is_active': target.is_active, 'is_staff': target.is_staff})


class AdminUserStatsView(APIView):
    """GET /api/v1/admin/users/stats/"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        from django.contrib.auth import get_user_model
        from django.utils import timezone as tz
        from datetime import timedelta

        User = get_user_model()
        now = tz.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_ago = now - timedelta(days=7)

        return Response({
            'total_users': User.objects.count(),
            'active_today': User.objects.filter(last_login__gte=today_start).count(),
            'new_this_week': User.objects.filter(date_joined__gte=week_ago).count(),
            'staff_count': User.objects.filter(is_staff=True).count(),
        })
