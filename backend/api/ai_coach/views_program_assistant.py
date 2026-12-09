"""P22-A2-T4 / A3-T1 / A3-T3: the Masar staff assistant for one cohort.

POST /api/ai-coach/program-assistant/  {"cohort_id": 5, "message": "..."}

Who may ask is decided only on the server (api.programs.masar_staff.teaching_cohorts): staff, or an
instructor or assistant of that cohort. A learner gets 403, a cohort the user does not teach gets 404.
Off (default): 404 unless PROGRAMS_MASAR_CONTEXT_ENABLED, the module flag masar.staff_assistant,
masar.programs and the cohort setting staff_assistant_enabled are all on.
Stateless and read only: nothing is stored, sent or changed. Every answer is a draft for a person.
An answer that cites no listed source is replaced by a fixed "no source" text (no guessing).
"""
import logging

from django.http import Http404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.programs import flags as program_flags
from api.programs import masar_log, masar_settings, masar_staff, program_context
from services import ai_budget, ai_switches, ai_usage_log
from services.ai_service import get_ai_service

logger = logging.getLogger(__name__)

MAX_MESSAGE = 2000
MAX_TOKENS = 900

MESSAGES = {
    "masar_staff_only": ("The staff assistant is for staff and cohort instructors.", "المساعد للموظفين ومدرّبي الدفعة فقط."),
    "ai_unavailable": ("The assistant is not available right now. Please try again.", "المساعد غير متاح الآن. حاول مرة أخرى."),
    "ai_budget_reached": (
        "The AI assistant has reached its usage limit for now. Please try again later.",
        "وصل المساعد الذكي إلى حد الاستخدام مؤقتا. يرجى المحاولة مرة أخرى لاحقا.",
    ),
    "ai_switched_off": ("The AI assistant is switched off.", "المساعد الذكي متوقف."),
}


def _error(code, http_status):
    en, ar = MESSAGES[code]
    return Response({"code": code, "detail": en, "detail_en": en, "detail_ar": ar}, status=http_status)


class ProgramAssistantView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not program_flags.masar_context_enabled():
            raise Http404
        user = request.user
        # Role comes from the server only. A learner (not staff, not an instructor) never reaches the data.
        if program_context.route_role(user) == program_context.ROLE_LEARNER:
            return _error("masar_staff_only", status.HTTP_403_FORBIDDEN)

        message = request.data.get("message", "")
        cohort_id = request.data.get("cohort_id")
        if not isinstance(message, str) or not message.strip():
            return Response({"error": "message required"}, status=status.HTTP_400_BAD_REQUEST)
        if isinstance(cohort_id, bool) or not isinstance(cohort_id, int):
            return Response({"error": "cohort_id required"}, status=status.HTTP_400_BAD_REQUEST)
        message = message.strip()[:MAX_MESSAGE]

        cohort = masar_staff.teaching_cohorts(user).select_related("program").filter(pk=cohort_id).first()
        if cohort is None:
            raise Http404  # a cohort the user does not teach looks the same as one that does not exist
        if not masar_settings.staff_assistant_allowed(user, cohort):
            raise masar_settings.MasarRefused("masar_disabled", status.HTTP_403_FORBIDDEN)

        lang = getattr(getattr(user, "profile", None), "language", "en") or "en"
        no_source = masar_staff.NO_SOURCE[1 if lang.lower().startswith("ar") else 0]
        system_prompt = masar_staff.system_prompt(user, cohort, lang=lang)
        role = program_context.route_role(user)
        started_at = timezone.now()

        try:
            with ai_usage_log.program_scope(cohort.program_id, cohort.pk, role), ai_budget.for_user(user.id):
                reply = get_ai_service().generate_text(
                    prompt=message, max_tokens=MAX_TOKENS, temperature=0.3, system_prompt=system_prompt
                )
        except Exception:
            logger.warning("program assistant: AI call raised (user_id=%s)", user.id, exc_info=False)
            return _error("ai_unavailable", status.HTTP_503_SERVICE_UNAVAILABLE)

        reply = (reply or "").strip()
        if reply == ai_budget.BUDGET_REACHED_TEXT:
            return _error("ai_budget_reached", status.HTTP_429_TOO_MANY_REQUESTS)
        if reply == ai_switches.SWITCHED_OFF_TEXT:
            return _error("ai_switched_off", status.HTTP_503_SERVICE_UNAVAILABLE)
        if not reply:
            return _error("ai_unavailable", status.HTTP_503_SERVICE_UNAVAILABLE)

        reply, sources = program_context.verify_citations(reply, system_prompt)
        grounded = bool(sources)
        if not grounded:
            reply = no_source  # the model cited nothing that was listed: do not pass on a guess
        masar_log.log_call(user, "staff_assistant", role, cohort.program_id, cohort.pk, sources, started_at)
        return Response({"response": reply, "sources": sources, "grounded": grounded, "draft": True})
