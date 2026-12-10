"""Practice v2 learner endpoints (P14 T6; ADR-P14-002, -003, -005).

Every view: sign-in required, 404 when PRACTICE_V2_ENABLED is off (checked
before sign-in, so a switched-off feature looks absent), throttle scope
``practice_v2``. Grading is deterministic (services.practice_graders). The
answer key never leaves the server.
"""

import logging
import re
import uuid

from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from api.courses.serializers import get_lang
from services import entitlements
from services.gamification_service import get_gamification_service
from services.practice_generator import GeneratorError, generate_instance
from services.practice_rating import record_attempt as record_rating
from services.practice_graders import (
    GraderSpecError,
    grade_code_trace,
    grade_mcq_param,
    grade_multi_select,
    grade_numeric_calc,
)
from services.practice_sql_expr import SqlTemplateError, grade_expression, grade_sql_query
from services.practice_sql_runner import RunnerBusy, RunnerFault
from services.practice_visuals import grade_design_critique

from .flags import practice_v2_enabled
from .hooks import after_graded_attempt
from .models import ItemInstance, ItemTemplate, PracticeAttemptV2
from .serializers_v2 import InstanceSerializer, TemplateListSerializer, render_text

logger = logging.getLogger(__name__)

STATE_PREFIX = "state:"
_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
_SEED_MOD = 2 ** 62  # ItemInstance.seed is a BigIntegerField
MAX_TIME_MS = 3_600_000
BAD_SUBMISSION_KEYS = ("bad_shape", "empty", "too_large")

MESSAGES = {
    "correct": ("Correct.", "إجابة صحيحة."),
    "incorrect": ("Not correct. Try again.", "الإجابة غير صحيحة. حاول مرة أخرى."),
    "partial": ("Partly right.", "إجابة صحيحة جزئيًا."),
    "unit_wrong": ("The number is right. Check the unit.", "الرقم صحيح. راجع الوحدة."),
    "sql_error": ("Your query did not run. Check the SQL.", "لم يعمل الاستعلام. راجع جملة SQL."),
    "sql_timeout": (
        "Your query took too long and was stopped. Try a simpler query.",
        "استغرق استعلامك وقتًا طويلًا فتم إيقافه. جرّب استعلامًا أبسط.",
    ),
    "sql_too_big": (
        "Your query gives too much data. Select fewer or smaller columns.",
        "استعلامك يعيد بيانات أكثر من اللازم. اختر أعمدة أقل أو أصغر.",
    ),
    "sql_columns": (
        "The query runs, but it returns the wrong number of columns.",
        "الاستعلام يعمل لكنه يعيد عددًا خاطئًا من الأعمدة.",
    ),
    "sql_too_many_rows": (
        "The query runs, but it returns too many rows. Check your conditions.",
        "الاستعلام يعمل لكنه يعيد صفوفًا أكثر من اللازم. راجع شروطك.",
    ),
    "sql_too_few_rows": (
        "The query runs, but it returns too few rows. Check your conditions.",
        "الاستعلام يعمل لكنه يعيد صفوفًا أقل من اللازم. راجع شروطك.",
    ),
    "sql_values": (
        "The number of rows is right, but some values are wrong.",
        "عدد الصفوف صحيح لكن بعض القيم خاطئة.",
    ),
    "sql_row": (
        "The number of rows is right, but row {row} of your result is wrong.",
        "عدد الصفوف صحيح لكن الصف {row} من نتيجتك خاطئ.",
    ),
    "sql_order": (
        "The rows are right, but they are in the wrong order.",
        "الصفوف صحيحة لكن ترتيبها خاطئ.",
    ),
    "bad_expression": (
        "We could not read your expression. Use the letters in the question, numbers, + - * / ^ and brackets.",
        "تعذّرت قراءة تعبيرك. استخدم الحروف الواردة في السؤال والأرقام و + - * / ^ والأقواس.",
    ),
}


RUNNER_TEXT = {
    "runner_busy": (
        "The checker is busy. Try again in a few seconds. Your answer was not counted.",
        "أداة التصحيح مشغولة. حاول مرة أخرى بعد ثوانٍ. لم تُحتسب إجابتك.",
    ),
    "runner_unavailable": (
        "The checker is not available right now. Try again later. Your answer was not counted.",
        "أداة التصحيح غير متاحة الآن. حاول لاحقًا. لم تُحتسب إجابتك.",
    ),
    "template_query_failed": (
        "This question's own query failed to run, so it could not be checked. We will fix it. Your answer was not counted.",
        "تعذّر تشغيل استعلام هذا السؤال فلم يمكن تصحيحه. سنصلحه. لم تُحتسب إجابتك.",
    ),
}


def _runner_error(request, code, http_status, retry_after=None):
    """Error body with the code and the text in both languages (``message`` follows the request language)."""
    en, ar = RUNNER_TEXT[code]
    res = Response(
        {"code": code, "message": ar if get_lang({"request": request}) == "ar" else en, "detail_en": en, "detail_ar": ar},
        status=http_status,
    )
    if retry_after:
        res["Retry-After"] = str(retry_after)
    return res


class PracticeV2Throttle(UserRateThrottle):
    """Per-user limit so a script cannot spin instances. Rate: DEFAULT_THROTTLE_RATES['practice_v2']."""
    scope = "practice_v2"


class V2View(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [PracticeV2Throttle]

    def initial(self, request, *args, **kwargs):
        if not practice_v2_enabled():
            raise Http404
        super().initial(request, *args, **kwargs)

    # TODO(ADR-P14-005): entitlement seam. ``practice.items_per_day`` (consume on next/) and
    # ``practice.families`` must be checked here once the entitlements service has a non-enforcing
    # check. Today it only has has/value/remaining, which deny unknown keys, so calling it would
    # lock learners out. Free-tier default equals today: unlimited.

    def ctx(self):
        return {"request": self.request}

    def own_instance(self, pk):
        return get_object_or_404(
            ItemInstance.objects.select_related("template"),
            pk=pk, user=self.request.user, template__visibility="learner",
        )


def _state_row(user, instance):
    """The per-instance row that holds hints used and the reveal flag. Lock it inside a transaction."""
    row, _ = PracticeAttemptV2.objects.get_or_create(
        user=user, idempotency_key=STATE_PREFIX + str(instance.pk), defaults={"instance": instance},
    )
    return PracticeAttemptV2.objects.select_for_update().get(pk=row.pk)


def _is_done(user, instance):
    return PracticeAttemptV2.objects.filter(
        user=user, instance=instance,
    ).filter(correct=True).exists() or PracticeAttemptV2.objects.filter(
        user=user, instance=instance, revealed_solution=True,
    ).exists()


def _worked(instance, request):
    tpl = instance.template
    text = tpl.worked_solution_ar if (get_lang({"request": request}) == "ar" and tpl.worked_solution_ar) else tpl.worked_solution
    return render_text(text, instance.params)


class TemplateListView(V2View):
    """GET /api/v1/practice/v2/templates/: published templates, no key fields."""

    def get(self, request):
        qs = ItemTemplate.objects.filter(status="published", visibility="learner").order_by("code")
        return Response(TemplateListSerializer(qs, many=True, context=self.ctx()).data)


class NextView(V2View):
    """POST /api/v1/practice/v2/next/ {template: code}: the open instance, or a new one."""

    def post(self, request):
        code = request.data.get("template") if isinstance(request.data, dict) else None
        if not isinstance(code, str) or not code or len(code) > 80:
            return Response({"code": "template_required"}, status=status.HTTP_400_BAD_REQUEST)
        tpl = get_object_or_404(ItemTemplate, code=code, status="published", visibility="learner")
        user = request.user
        with transaction.atomic():
            last = ItemInstance.objects.filter(user=user, template=tpl).order_by("-attempt_no").first()
            if last is not None and not _is_done(user, last):
                return Response(InstanceSerializer(last, context=self.ctx()).data)
            attempt_no = last.attempt_no + 1 if last else 1
            schema = tpl.param_schema
            constraints = []
            if isinstance(schema, dict):
                constraints = schema.get("constraints") or []
                schema = schema.get("params")
            try:
                gen = generate_instance(
                    template_id=tpl.pk, user_id=user.pk, attempt_no=attempt_no,
                    param_schema=schema, constraints=constraints, stem=tpl.stem, stem_ar=tpl.stem_ar or tpl.stem,
                )
            except GeneratorError:
                logger.exception("practice v2: template %s cannot generate", tpl.code)
                return Response({"code": "template_invalid"}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
            spec = tpl.answer_spec if isinstance(tpl.answer_spec, dict) else {}
            try:
                with transaction.atomic():
                    inst = ItemInstance.objects.create(
                        template=tpl, user=user, attempt_no=attempt_no, seed=gen["seed"] % _SEED_MOD,
                        params=gen["params"], stem=gen["stem"], stem_ar=gen["stem_ar"], answer_key=dict(spec),
                    )
            except IntegrityError:  # two calls raced: return the winner's instance
                inst = ItemInstance.objects.get(user=user, template=tpl, attempt_no=attempt_no)
        inst = ItemInstance.objects.select_related("template").get(pk=inst.pk)
        try:
            data = InstanceSerializer(inst, context=self.ctx()).data
        except GraderSpecError:
            logger.exception("practice v2: template %s has a bad answer spec", tpl.code)
            return Response({"code": "template_invalid"}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        return Response(data, status=status.HTTP_201_CREATED)


DAILY_HISTORY_ROWS = 300


def _daily_size():
    try:
        return max(1, min(int(getattr(settings, "PRACTICE_DAILY_DRILL_SIZE", 5)), 20))
    except (TypeError, ValueError):
        return 5


def _window():
    try:
        return max(0, min(int(getattr(settings, "PRACTICE_NO_REPEAT_WINDOW", 5)), 50))
    except (TypeError, ValueError):
        return 5


class DailyDrillView(V2View):
    """GET /api/v1/practice/v2/daily/: today's adaptive drill (ADR-P14-004, no new table).

    The list is picked from results BEFORE today (UTC), so it does not change
    while the learner works through it. ``done`` marks templates answered
    correctly today. Size: setting PRACTICE_DAILY_DRILL_SIZE (default 5).
    """

    @staticmethod
    def rating_predictions(user, templates):
        """{code: chance of success} from Elo ratings. Empty when off or the learner has none."""
        from services.practice_rating import (
            adaptive_enabled, learner_rating_for, predicted_success, start_rating,
        )

        from .models import ItemStats, LearnerSkillRating

        if not adaptive_enabled():
            return {}
        mine = dict(LearnerSkillRating.objects.filter(user=user).values_list("concept_id", "rating"))
        if not mine:
            return {}
        items = dict(ItemStats.objects.filter(template__in=templates).values_list("template_id", "rating"))
        out = {}
        for t in templates:
            lr = learner_rating_for(mine, [c.pk for c in t.concepts.all()])
            if lr is not None:
                out[t.code] = predicted_success(lr, items.get(t.pk, start_rating()))
        return out

    @staticmethod
    def reason_of(template, by_template, by_family, predicted):
        from services.practice_selector import predict, reason_for

        p, known = predict(by_template.get(template.code, []), by_family.get(template.family, []))
        return reason_for(predicted.get(template.code, p), known)

    def get(self, request):
        from datetime import datetime, time, timezone as dt_tz

        from django.utils import timezone

        from services.practice_selector import select

        user = request.user
        now = timezone.now().astimezone(dt_tz.utc)
        start = datetime.combine(now.date(), time.min, tzinfo=dt_tz.utc)

        past = list(
            PracticeAttemptV2.objects.filter(user=user, created_at__lt=start)
            .order_by("-created_at")
            .values("instance_id", "instance__template__code", "instance__template__family", "correct",
                    "revealed_solution", "idempotency_key", "created_at")[:DAILY_HISTORY_ROWS]
        )
        attempted = {r["instance_id"] for r in past if not r["idempotency_key"].startswith(STATE_PREFIX)}
        by_template, by_family, last_seen, order = {}, {}, {}, []
        for r in past:  # newest first
            if r["idempotency_key"].startswith(STATE_PREFIX):
                if not r["revealed_solution"] or r["instance_id"] in attempted:
                    continue  # no reveal, or the attempt rows already say it
                hit = 0
            else:
                hit = 1 if (r["correct"] and not r["revealed_solution"]) else 0
            code, fam = r["instance__template__code"], r["instance__template__family"]
            by_template.setdefault(code, []).append(hit)
            by_family.setdefault(fam, []).append(hit)
            last_seen.setdefault(code, r["created_at"].timestamp())
            if code not in order:
                order.append(code)

        templates = list(ItemTemplate.objects.filter(status="published", visibility="learner").prefetch_related("concepts").order_by("code"))
        candidates = [{
            "code": t.code, "family": t.family, "concepts": {c.pk for c in t.concepts.all()},
            "last_seen": last_seen.get(t.code),
        } for t in templates]
        predicted = self.rating_predictions(user, templates)
        size = _daily_size()

        # Templates answered correctly today stay in the list (first), so the list does not
        # shuffle under the learner while ratings move. The rest is picked for the open slots.
        info = {t.code: t for t in templates}
        done_codes = []
        for code in (
            PracticeAttemptV2.objects.filter(user=user, created_at__gte=start, correct=True)
            .order_by("created_at").values_list("instance__template__code", flat=True)
        ):
            if code in info and code not in done_codes:
                done_codes.append(code)
        done_codes = done_codes[:size]
        done_set = set(done_codes)
        base = select(
            candidates, by_template, by_family, order[:_window()], size, "%s|%s" % (user.pk, now.date()),
            predicted=predicted,
        )
        reasons = {p["code"]: p["reason"] for p in base}
        picks = [
            {"code": c, "reason": reasons.get(c) or self.reason_of(info[c], by_template, by_family, predicted)}
            for c in done_codes
        ]
        picks += [p for p in base if p["code"] not in done_set][: size - len(done_codes)]
        items = []
        for p in picks:
            t = info[p["code"]]
            items.append({
                "code": t.code, "family": t.family, "estimated_seconds": t.estimated_seconds,
                "title": (t.title_ar if get_lang(self.ctx()) == "ar" and t.title_ar else t.title),
                "reason": p["reason"], "done": t.code in done_set,
            })
        return Response({
            "date": now.date().isoformat(), "size": size,
            "completed": sum(1 for i in items if i["done"]), "items": items,
        })


HISTORY_LIMIT = 50


class HistoryView(V2View):
    """GET /api/v1/practice/v2/history/: own legacy and v2 attempts, newest first (P14 T12).

    One list shape with a ``source`` field ("legacy" or "v2"). The legacy
    /practice/history/ URL is unchanged. State rows (key ``state:``) hold no
    answer and are skipped. No answer key, solution or AI text is returned.
    """

    def get(self, request):
        from .models import PracticeAttempt

        ar = get_lang({"request": request}) == "ar"
        rows = []
        legacy = PracticeAttempt.objects.filter(user=request.user).select_related("problem")[:HISTORY_LIMIT]
        for a in legacy:
            p = a.problem
            rows.append({
                "source": "legacy", "id": a.pk, "created_at": a.created_at,
                "title": (p.title_ar if ar and p.title_ar else p.title), "ref_id": p.pk,
                "score": a.score, "correct": bool(a.passed), "xp_awarded": a.xp_awarded,
            })
        v2 = (
            PracticeAttemptV2.objects.filter(user=request.user)
            .exclude(idempotency_key__startswith=STATE_PREFIX)
            .select_related("instance__template")[:HISTORY_LIMIT]
        )
        for a in v2:
            t = a.instance.template
            rows.append({
                "source": "v2", "id": a.pk, "created_at": a.created_at,
                "title": (t.title_ar if ar and t.title_ar else t.title), "ref_id": a.instance_id,
                "score": a.score, "correct": a.correct, "xp_awarded": a.xp_awarded,
            })
        rows.sort(key=lambda r: (r["created_at"], r["id"]), reverse=True)
        for r in rows:
            r["created_at"] = r["created_at"].isoformat()
        return Response(rows[:HISTORY_LIMIT])


class InstanceDetailView(V2View):
    """GET /api/v1/practice/v2/instances/<id>/: own instance only."""

    def get(self, request, pk):
        inst = self.own_instance(pk)
        try:
            return Response(InstanceSerializer(inst, context=self.ctx()).data)
        except GraderSpecError:
            logger.exception("practice v2: instance %s has a bad answer spec", pk)
            return Response({"code": "template_invalid"}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)


class AttemptView(V2View):
    """POST /api/v1/practice/v2/instances/<id>/attempt/ {submission, confidence?, time_spent_ms?}.

    Header ``Idempotency-Key``: a replay returns the stored result and pays no second XP.
    """

    def post(self, request, pk):
        inst = self.own_instance(pk)
        user = request.user
        key = request.headers.get("Idempotency-Key") or uuid.uuid4().hex
        if not _KEY_RE.match(key):
            return Response({"code": "bad_idempotency_key"}, status=status.HTTP_400_BAD_REQUEST)

        existing = PracticeAttemptV2.objects.filter(user=user, idempotency_key=key).first()
        if existing is not None:
            return self.replay(existing, inst)

        data = request.data if isinstance(request.data, dict) else {}
        submission = data.get("submission")
        if not isinstance(submission, dict):
            return Response({"code": "bad_shape"}, status=status.HTTP_400_BAD_REQUEST)
        confidence = data.get("confidence")
        if confidence is not None and (
            isinstance(confidence, bool) or not isinstance(confidence, int) or not 1 <= confidence <= 4
        ):
            return Response({"code": "bad_confidence"}, status=status.HTTP_400_BAD_REQUEST)
        spent = data.get("time_spent_ms", 0)
        if isinstance(spent, bool) or not isinstance(spent, int) or not 0 <= spent <= MAX_TIME_MS:
            return Response({"code": "bad_time"}, status=status.HTTP_400_BAD_REQUEST)

        # P13B-S2-T04: one item = one instance, counted once however many attempts follow (same key replays free).
        # Flag entitlements.enforce off (default) does nothing; on, 402 when the daily limit is used up.
        entitlements.enforce(
            user, "practice.items_per_day", units=1, idempotency_key=f"practice-v2:{user.pk}:{inst.pk}"
        )

        family = inst.template.family
        spec = inst.answer_key or {}
        try:
            if family in ("mcq_param", "diagnosis_logs"):
                res = grade_mcq_param(spec, inst.params, inst.seed, submission)
            elif family == "multi_select":
                res = grade_multi_select(spec, submission)
            elif family in ("numeric_calc", "chart_read"):
                res = grade_numeric_calc(spec, inst.params, submission)
            elif family == "design_critique":
                res = grade_design_critique(spec, submission)
            elif family == "code_trace":
                res = grade_code_trace(spec, inst.params, submission)
            elif family == "sql_query":
                res = grade_sql_query(spec, submission)
            elif family == "expression":
                res = grade_expression(spec, inst.params, submission, inst.seed)
            else:
                return Response({"code": "unsupported_family"}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except SqlTemplateError:  # the author's own query failed: say so, not "bad spec"; nothing is saved
            logger.exception("practice v2: instance %s: the template's SQL does not run", inst.pk)
            return _runner_error(request, "template_query_failed", status.HTTP_422_UNPROCESSABLE_ENTITY)
        except GraderSpecError:
            logger.exception("practice v2: instance %s has a bad answer spec", inst.pk)
            return Response({"code": "template_invalid"}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except RunnerBusy:  # all runner slots are taken: nothing ran, nothing is saved
            return _runner_error(request, "runner_busy", status.HTTP_503_SERVICE_UNAVAILABLE, retry_after=2)
        except RunnerFault:  # the SQL child could not start or died before it ran: not the learner's fault, nothing is saved
            logger.exception("practice v2: SQL runner failed for instance %s", inst.pk)
            return _runner_error(request, "runner_unavailable", status.HTTP_503_SERVICE_UNAVAILABLE, retry_after=10)
        if res["feedback_key"] in BAD_SUBMISSION_KEYS:
            return Response({"code": res["feedback_key"]}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with transaction.atomic():
                state = _state_row(user, inst)
                first_pass = res["correct"] and not state.revealed_solution and not PracticeAttemptV2.objects.filter(
                    user=user, instance=inst, correct=True,
                ).exists()
                xp = self.award(user, inst, state.hints_used) if first_pass else 0
                en, ar = MESSAGES.get(res["feedback_key"], ("", ""))
                row = res["per_part"].get("first_diff_row")
                if row is not None:  # sql_query with an ordered spec: say which row differs
                    en, ar = en.replace("{row}", str(row)), ar.replace("{row}", str(row))
                payload = {
                    "correct": res["correct"],
                    "score": res["score"],
                    "per_part": res["per_part"],
                    "feedback_key": res["feedback_key"],
                    "message": ar if get_lang(self.ctx()) == "ar" else en,
                    "hints_used": state.hints_used,
                    "revealed": state.revealed_solution,
                    "xp_awarded": xp,
                }
                if res["correct"] or state.revealed_solution:
                    payload["worked_solution"] = _worked(inst, request)
                attempt = PracticeAttemptV2.objects.create(
                    user=user, instance=inst, submission=submission, results=payload, score=res["score"],
                    correct=res["correct"], hints_used=state.hints_used, time_spent_ms=spent,
                    confidence=confidence, idempotency_key=key, revealed_solution=state.revealed_solution,
                    xp_awarded=xp,
                )
                # Elo (plan T13): the first attempt of an instance only. The state row is locked above,
                # so two attempts at once cannot both see themselves as the first.
                if not PracticeAttemptV2.objects.filter(user=user, instance=inst).exclude(
                    idempotency_key__startswith=STATE_PREFIX,
                ).exclude(pk=attempt.pk).exists():
                    try:
                        with transaction.atomic():
                            record_rating(user, inst.template, bool(res["correct"] and not state.revealed_solution))
                    except Exception:  # a rating fault must never break grading
                        logger.exception("practice v2: rating update failed")
                # P14 T14 seam: mastery (weight 0.3) and learning event; off by default, never raises.
                after_graded_attempt(user, attempt, inst)
        except IntegrityError:  # same key sent twice at once: the other request won
            existing = PracticeAttemptV2.objects.filter(user=user, idempotency_key=key).first()
            if existing is None:
                raise
            return self.replay(existing, inst)
        payload["attempt_id"] = attempt.pk
        return Response(payload, status=status.HTTP_201_CREATED)

    def replay(self, existing, inst):
        if existing.instance_id != inst.pk:
            return Response({"code": "idempotency_key_reused"}, status=status.HTTP_409_CONFLICT)
        return Response({**existing.results, "attempt_id": existing.pk}, status=status.HTTP_200_OK)

    @staticmethod
    def award(user, inst, hints_used):
        """XP once per instance (ADR-P14-005): base minus 25 percent per hint, floor 1."""
        base = getattr(settings, "PRACTICE_V2_XP_BASE", 10)
        amount = max(1, round(base * (1 - 0.25 * min(hints_used, 3))))
        try:
            with transaction.atomic():
                result = get_gamification_service().award_xp(
                    user=user, source="practice_item", amount=amount, source_id=inst.pk,
                    source_type="practice_instance", description=f"Practice: {inst.template.code}",
                )
            return int(result.get("xp_awarded", 0))
        except Exception:  # gamification must never break grading
            logger.exception("practice v2: XP award failed")
            return 0


class HintView(V2View):
    """POST /api/v1/practice/v2/instances/<id>/hint/: the next hint. Each one counts against XP."""

    def post(self, request, pk):
        inst = self.own_instance(pk)
        hints = inst.template.hints if isinstance(inst.template.hints, list) else []
        with transaction.atomic():
            state = _state_row(request.user, inst)
            if state.hints_used >= len(hints):
                return Response({"code": "no_more_hints"}, status=status.HTTP_409_CONFLICT)
            raw = hints[state.hints_used]
            if isinstance(raw, dict):
                ar = get_lang(self.ctx()) == "ar"
                raw = (raw.get("text_ar") if ar else None) or raw.get("text") or ""
            state.hints_used += 1
            state.save(update_fields=["hints_used", "updated_at"])
        return Response({
            "hint": render_text(str(raw), inst.params),
            "hint_no": state.hints_used,
            "hints_left": len(hints) - state.hints_used,
        })


class RevealView(V2View):
    """POST /api/v1/practice/v2/instances/<id>/reveal/: the worked solution. Later passes pay zero XP."""

    def post(self, request, pk):
        inst = self.own_instance(pk)
        with transaction.atomic():
            state = _state_row(request.user, inst)
            if not state.revealed_solution:
                state.revealed_solution = True
                state.save(update_fields=["revealed_solution", "updated_at"])
        return Response({"revealed": True, "worked_solution": _worked(inst, request)})
