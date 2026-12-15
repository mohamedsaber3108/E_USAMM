"""Learner API for programs. Everything answers 404 while the flag is off."""
import re

from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.views import APIView

import re

from api.core.throttles import ClientIPScopedThrottle, ProgramEnrollThrottle

from api.courses.models import CertificateTemplate
from api.simulations.models import SimulationCertificate

from . import services
from .cohort_scope import joinable_cohort, scope_to_user_cohorts, seats_left, user_cohort_ids
from .flags import cohorts_enabled, programs_enabled
from .models import Cohort, CohortMember, Program, ProgramCertificate, ProgramEnrollment, ProgramItem
from .sessions import link_payload, safe_http_url
from .signup import SignupError, check_adult
from .serializers import (
    _lang,
    certificate_payload,
    EnrollmentSerializer,
    MyProgramSerializer,
    ProgramListSerializer,
    item_payload,
)


class FlagGatedView(APIView):
    def initial(self, request, *args, **kwargs):
        # Auth and permissions first, so anonymous writes get 401 and a method the
        # view does not have gets 405, whatever the flag says.
        super().initial(request, *args, **kwargs)
        if hasattr(self, request.method.lower()) and not programs_enabled():
            raise Http404


def _published():
    return Program.objects.filter(status=Program.STATUS_PUBLISHED)


class ProgramListView(FlagGatedView):
    permission_classes = [AllowAny]

    def get(self, request):
        qs = _published().annotate(item_count=Count("items")).order_by("title_en")
        data = ProgramListSerializer(qs, many=True, context={"request": request}).data
        return Response({"results": data})


class ProgramDetailView(FlagGatedView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        try:
            program = _published().get(slug=slug)
        except Program.DoesNotExist:
            raise Http404
        enrollment = None
        if request.user.is_authenticated:
            enrollment = ProgramEnrollment.objects.filter(user=request.user, program=program).first()
            if enrollment and enrollment.status != ProgramEnrollment.STATUS_DROPPED:
                services.recompute(enrollment)  # ADR-P10-003: fresh state on read
        items = list(
            ProgramItem.objects.filter(program=program)
            .select_related("program", "course", "simulation_template")
            .order_by("order", "id")
        )
        rows = services.item_states(enrollment, items)
        program.item_count = len(items)
        body = ProgramListSerializer(program, context={"request": request}).data
        body["items"] = [item_payload(r) for r in rows]
        body["enrollment"] = EnrollmentSerializer(enrollment).data if enrollment else None
        return Response(body)


class ProgramEnrollView(FlagGatedView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, ProgramEnrollThrottle]

    def post(self, request, slug):
        try:
            program = _published().get(slug=slug)
        except Program.DoesNotExist:
            raise Http404
        if program.access_mode != Program.ACCESS_FREE:
            # ADR-P10-006: nothing is sold in slice 1.
            return Response(
                {"code": "purchase_required", "detail": "This program must be purchased."},
                status=status.HTTP_402_PAYMENT_REQUIRED,
            )
        # Same 18+ gate as the signup API, for every program enrolment (with or without a cohort).
        try:
            check_adult(request.user, request.data.get("confirm_18"))
        except SignupError as exc:
            return Response({"code": exc.code, "detail": exc.detail}, status=exc.http)
        # P19-A1-T4: an optional cohort, read only while the cohorts flag is on.
        cohort = None
        if cohorts_enabled() and request.data.get("cohort") not in (None, ""):
            cohort = joinable_cohort(program, request.data.get("cohort"))
            # P19-A4: only "open" cohorts take direct enrolment. The others use the signup API.
            if cohort is None or cohort.signup_mode != Cohort.SIGNUP_OPEN:
                return Response(
                    {"code": "cohort_unavailable", "detail": "This cohort is not open for signup."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        created = False
        try:
            with transaction.atomic():
                if cohort is not None:
                    # Lock the cohort row so two learners cannot take the last seat.
                    cohort = Cohort.objects.select_for_update().get(pk=cohort.pk)
                    existing = ProgramEnrollment.objects.filter(user=request.user, program=program, cohort=cohort).first()
                    left = seats_left(cohort)
                    # A waitlist ahead of this learner keeps the seat for the queue.
                    queued = cohort.signups.filter(status="waitlisted").exists()
                    if (existing is None or existing.status == ProgramEnrollment.STATUS_DROPPED) and (left == 0 or queued):
                        return Response(
                            {"code": "cohort_full", "detail": "This cohort is full."},
                            status=status.HTTP_409_CONFLICT,
                        )
                enrollment, created = ProgramEnrollment.objects.get_or_create(
                    user=request.user, program=program, cohort=cohort
                )
                if cohort is not None:
                    CohortMember.objects.get_or_create(
                        cohort=cohort, user=request.user, role=CohortMember.ROLE_LEARNER
                    )
        except IntegrityError:
            enrollment = ProgramEnrollment.objects.get(user=request.user, program=program, cohort=cohort)
        if enrollment.status == ProgramEnrollment.STATUS_DROPPED:
            enrollment.status = ProgramEnrollment.STATUS_ACTIVE
            enrollment.save(update_fields=["status"])
        services.recompute(enrollment)
        return Response(
            EnrollmentSerializer(enrollment).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ProgramSessionsView(FlagGatedView):
    """Published sessions of a published program. Links and join URL go to enrolled learners only."""

    permission_classes = [AllowAny]

    def get(self, request, slug):
        try:
            program = _published().get(slug=slug)
        except Program.DoesNotExist:
            raise Http404
        enrolled_any = (
            request.user.is_authenticated
            and ProgramEnrollment.objects.filter(user=request.user, program=program)
            .exclude(status=ProgramEnrollment.STATUS_DROPPED)
            .exists()
        )
        lang = _lang(request)
        results = []
        # P19-A1-T4: a learner never sees another cohort's sessions or join links.
        sessions = scope_to_user_cohorts(program.sessions.filter(is_published=True), request.user, program=program)
        # Links: shared sessions need any live enrolment. A cohort session needs
        # an active enrolment in, or a staff role on, THAT cohort only.
        own_cohorts = user_cohort_ids(request.user, program) if cohorts_enabled() else set()
        for s in sessions:
            enrolled = bool(enrolled_any) if s.cohort_id is None else s.cohort_id in own_cohorts
            row = {
                "order": s.order,
                "title": s.title_for(lang),
                "description": s.description_for(lang),
                "starts_at": s.starts_at,
                "duration_minutes": s.duration_minutes,
                "links_visible": bool(enrolled),
                "mode": s.mode,
                "location": s.location,
            }
            if enrolled:
                row["join_url"] = safe_http_url(s.join_url)
                row["recording_url"] = safe_http_url(s.recording_url)
                row["prework"] = link_payload(s.prework_links, lang)
                row["materials"] = link_payload(s.materials, lang)
            results.append(row)
        return Response({"results": results})


class MyProgramsView(FlagGatedView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        enrollments = list(
            ProgramEnrollment.objects.filter(user=request.user)
            .exclude(status=ProgramEnrollment.STATUS_DROPPED)
            .select_related("program")
            .annotate(item_count=Count("program__items"))
        )
        for e in enrollments:
            services.recompute(e)  # issues the certificate once, when complete
            e.program.item_count = e.item_count
        # One query for all certificates (after recompute, so new ones are included).
        certs = {
            (c.program_id, c.cohort_id): c
            for c in ProgramCertificate.objects.filter(user=request.user, program_id__in=[e.program_id for e in enrollments])
        }
        for e in enrollments:
            e._certificate = certs.get((e.program_id, e.cohort_id))
        data = MyProgramSerializer(enrollments, many=True, context={"request": request}).data
        return Response({"results": data})


class MyCertificatesView(FlagGatedView):
    """The learner's own program certificates (valid ones), for the /certificates page."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = (
            ProgramCertificate.objects.filter(user=request.user, is_revoked=False)
            .select_related("program")
            .order_by("-issued_at")
        )
        lang = _lang(request)
        results = [
            {
                "kind": "program",
                "program_slug": c.program.slug,
                "program_title": c.program.title_for(lang),
                **certificate_payload(c),
            }
            for c in rows
        ]
        # P10-S2-T15: simulation-verified certificates join the same list.
        # program_title carries the rule name so older clients still render it.
        sims = (
            SimulationCertificate.objects.filter(user=request.user, revoked_at__isnull=True)
            .select_related("rule")
            .order_by("-issued_at")
        )
        results += [
            {
                "kind": "simulation",
                "program_slug": None,
                "program_title": c.rule.name,
                "verification_code": c.verification_code,
                "issued_at": c.issued_at,
                "verify_path": f"/certificates/verify/{c.verification_code}",
            }
            for c in sims
        ]
        results.sort(key=lambda r: r["issued_at"], reverse=True)
        return Response({"results": results})


class CertificateVerifyThrottle(ClientIPScopedThrottle):
    """P19-A9-T5: the only public certificate route. Per client address, so codes cannot be tried in bulk."""

    scope = "certificate_verify"
    fallback_rate = "30/min"


_CODE_RE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")

_VERIFY_TEXT = {
    "valid": ("Certificate is valid", "الشهادة صالحة"),
    "revoked": ("Certificate has been revoked", "تم إلغاء هذه الشهادة"),
    "unknown": ("This certificate ID does not exist in our records", "رقم الشهادة غير موجود في سجلاتنا"),
}


def _verify_msg(kind):
    """message stays English for older clients; message_en and message_ar are the keys to show."""
    en, ar = _VERIFY_TEXT[kind]
    return {"message": en, "message_en": en, "message_ar": ar}


class CertificateVerifyView(FlagGatedView):
    """Public check of a certificate by its code (64 random hex characters).

    Shows only: the name as printed, the program, the date, and the status (valid or revoked).
    A revoked certificate answers 200 with status "revoked". A code that is not in the right
    shape or not found answers 404 without a database search for the first case.
    """

    permission_classes = [AllowAny]
    throttle_classes = list(api_settings.DEFAULT_THROTTLE_CLASSES) + [CertificateVerifyThrottle]

    def get(self, request, code):
        if not _CODE_RE.match(code):
            return Response(
                {"valid": False, "verified": False, "status": "unknown", **_verify_msg("unknown")},
                status=status.HTTP_404_NOT_FOUND,
            )
        cert = (
            ProgramCertificate.objects.filter(verification_code=code)
            .select_related("program", "user")
            .first()
        )
        if cert is None:
            sim = (
                SimulationCertificate.objects.filter(verification_code=code)
                .select_related("rule", "user")
                .first()
            )
            if sim is not None:
                valid = sim.revoked_at is None
                # P05 T17: look from the newest approved template with layout_kind "simulation".
                tpl = (
                    CertificateTemplate.objects.filter(
                        layout_kind=CertificateTemplate.LAYOUT_SIMULATION,
                        is_active=True,
                        status=CertificateTemplate.STATUS_APPROVED,
                    )
                    .order_by("-is_default", "-pk")
                    .first()
                )
                accent = tpl.primary_color if tpl and re.fullmatch(r"#[0-9A-Fa-f]{6}", tpl.primary_color or "") else None
                return Response(
                    {
                        "valid": valid,
                        "verified": valid,
                        "status": "valid" if valid else "revoked",
                        **_verify_msg("valid" if valid else "revoked"),
                        "certificate": {
                            "kind": "simulation",
                            "program_title": sim.rule.name,
                            "program_kind": "simulation",
                            "recipient_name": f"{sim.user.first_name} {sim.user.last_name}".strip(),
                            "issued_at": sim.issued_at,
                            "verification_code": sim.verification_code,
                            "accent_color": accent,
                        },
                    }
                )
        if cert is None:
            return Response(
                {"valid": False, "verified": False, "status": "unknown", **_verify_msg("unknown")},
                status=status.HTTP_404_NOT_FOUND,
            )
        full_name = f"{cert.user.first_name} {cert.user.last_name}".strip()
        return Response(
            {
                "valid": cert.is_valid,
                "verified": cert.is_valid,
                "status": "valid" if cert.is_valid else "revoked",
                **_verify_msg("valid" if cert.is_valid else "revoked"),
                "certificate": {
                    "kind": "program",
                    "program_title": cert.program.title_for(_lang(request)),
                    "program_kind": cert.program.kind,
                    "recipient_name": full_name,
                    "issued_at": cert.issued_at,
                    "verification_code": cert.verification_code,
                },
            }
        )
