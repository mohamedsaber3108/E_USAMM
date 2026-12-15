"""P19-A9-T3 / P19-A6-T5 staff API under /api/v1/programs/admin/.

cohorts/<id>/certificate-rule/          GET, PUT {min_attendance_percent, require_assignments, require_exam, require_approval}
cohorts/<id>/certificates/preview/      GET  who is eligible (writes nothing)
cohorts/<id>/certificates/approve/      POST {user_ids: [..]}  batch approval, step-up MFA, audited, never for yourself
certificates/<id>/revoke/               POST {reason}          audited
certificates/overview/                  GET  all programs and the sponsor aggregate

Order of answers: anonymous 401, non-staff 403, staff with PROGRAMS_CERT_RULES_ENABLED off 404.
No email is sent. Every change writes an audit row.
"""
from django.db import transaction
from django.http import Http404
from rest_framework import status as http
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record
from api.users import staff_mfa

from . import cert_rules
from .flags import cert_rules_enabled
from .models import Cohort, ProgramCertificate
from .models_certrules import CertificateRule


class StaffCertView(APIView):
    permission_classes = [IsAdminUser]

    def check_permissions(self, request):
        super().check_permissions(request)
        if not cert_rules_enabled():
            raise Http404

    def handle_exception(self, exc):
        if isinstance(exc, cert_rules.CertError):
            return Response(
                {"code": exc.code, "detail": exc.detail, "detail_en": exc.detail, "detail_ar": exc.detail_ar},
                status=exc.status,
            )
        return super().handle_exception(exc)


def _cohort(pk):
    cohort = Cohort.objects.filter(pk=pk).first()
    if cohort is None:
        raise Http404
    return cohort


def _bad(field):
    return cert_rules.CertError("invalid_field", f"Invalid value for {field}.", f"قيمة غير صالحة: {field}")


class CohortRuleView(StaffCertView):
    def get(self, request, cohort_id):
        rule = CertificateRule.objects.filter(cohort_id=_cohort(cohort_id).pk).first()
        return Response({"rule": cert_rules.rule_data(rule) if rule else None})

    def put(self, request, cohort_id):
        cohort = _cohort(cohort_id)
        body = request.data if isinstance(request.data, dict) else {}
        pct = body.get("min_attendance_percent", 0)
        if isinstance(pct, bool) or not isinstance(pct, int) or not 0 <= pct <= 100:
            raise _bad("min_attendance_percent")
        flags = {}
        for name, default in (("require_assignments", False), ("require_exam", False), ("require_approval", True)):
            value = body.get(name, default)
            if not isinstance(value, bool):
                raise _bad(name)
            flags[name] = value
        with transaction.atomic():
            rule, _ = CertificateRule.objects.update_or_create(
                cohort=cohort, defaults={"min_attendance_percent": pct, **flags}
            )
            record(request.user, "certificate_rule_set", "CertificateRule", object_id=rule.pk,
                   changes=cert_rules.rule_data(rule), request=request)
        return Response({"rule": cert_rules.rule_data(rule)})


class CohortPreviewView(StaffCertView):
    def get(self, request, cohort_id):
        return Response(cert_rules.preview(_cohort(cohort_id)))


class CohortApproveView(StaffCertView):
    def post(self, request, cohort_id):
        cohort = _cohort(cohort_id)
        # Same step-up the other staff approval paths use (a no-op while ADMIN_MFA_REQUIRED is off).
        staff_mfa.require_recent_mfa(request, minutes=staff_mfa.STEP_UP_MINUTES)
        body = request.data if isinstance(request.data, dict) else {}
        ids = body.get("user_ids")
        if (
            not isinstance(ids, list) or not ids or len(ids) > cert_rules.MAX_BATCH
            or any(isinstance(i, bool) or not isinstance(i, int) for i in ids)
        ):
            raise _bad("user_ids")
        ids = list(dict.fromkeys(ids))
        with transaction.atomic():
            issued, skipped = cert_rules.approve(cohort, ids, request.user)
            record(request.user, "certificate_batch_approved", "Cohort", object_id=cohort.pk,
                   changes={"issued_user_ids": issued, "skipped": len(skipped)}, request=request)
        return Response({"issued": issued, "skipped": skipped}, status=http.HTTP_200_OK)


class CertificateRevokeView(StaffCertView):
    def post(self, request, pk):
        cert = ProgramCertificate.objects.filter(pk=pk).first()
        if cert is None:
            raise Http404
        body = request.data if isinstance(request.data, dict) else {}
        with transaction.atomic():
            changed = cert_rules.revoke(cert, body.get("reason"))
            if changed:
                record(request.user, "certificate_revoked", "ProgramCertificate", object_id=cert.pk,
                       changes={"reason": cert.revoked_reason}, request=request)
        return Response({"revoked": True, "changed": changed})


class CertificateOverviewView(StaffCertView):
    def get(self, request):
        return Response(cert_rules.overview())
