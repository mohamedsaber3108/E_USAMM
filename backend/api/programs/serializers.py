"""Learner-facing program output. Public fields only (no completion rules
internals, no certificate template, no draft data)."""
from rest_framework import serializers

from .models import Program, ProgramCertificate, ProgramEnrollment


def _lang(request):
    return (request.query_params.get("lang") or request.headers.get("Accept-Language") or "en")[:5]


def certificate_payload(cert):
    """Public shape of a certificate. A revoked one is not shown as earned."""
    if cert is None or cert.is_revoked:
        return None
    return {
        "verification_code": cert.verification_code,
        "issued_at": cert.issued_at,
        "verify_path": f"/certificates/verify/{cert.verification_code}",
    }


class _CertificateField(serializers.Field):
    def __init__(self, **kwargs):
        super().__init__(source="*", read_only=True, **kwargs)

    def to_representation(self, enrollment):
        # Views that list many enrollments set _certificate to avoid one query each.
        if hasattr(enrollment, "_certificate"):
            return certificate_payload(enrollment._certificate)
        cert = ProgramCertificate.objects.filter(
            user_id=enrollment.user_id, program_id=enrollment.program_id, cohort_id=enrollment.cohort_id
        ).first()
        return certificate_payload(cert)


class EnrollmentSerializer(serializers.ModelSerializer):
    certificate = _CertificateField()

    class Meta:
        model = ProgramEnrollment
        fields = ["status", "progress_percentage", "enrolled_at", "completed_at", "certificate"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # P19-A9-T3: the key exists only while a rule holds the certificate back (flag off: unchanged shape).
        from .cert_rules import hold_for

        hold = hold_for(instance)
        if hold:
            data["certificate_hold"] = hold
        return data


class ProgramListSerializer(serializers.ModelSerializer):
    title = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()
    item_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Program
        fields = [
            "slug", "kind", "title", "title_en", "title_ar", "description", "outcomes",
            "level", "duration_hours", "access_mode", "item_count",
        ]

    def get_title(self, obj):
        return obj.title_for(_lang(self.context["request"]))

    def get_description(self, obj):
        if _lang(self.context["request"]).lower().startswith("ar") and obj.description_ar:
            return obj.description_ar
        return obj.description_en


class MyProgramSerializer(serializers.ModelSerializer):
    program = ProgramListSerializer(read_only=True)
    certificate = _CertificateField()

    class Meta:
        model = ProgramEnrollment
        fields = ["program", "status", "progress_percentage", "enrolled_at", "completed_at", "certificate"]


def item_payload(row):
    it = row["item"]
    if it.course_id:
        ref = {"type": "course", "slug": it.course.slug, "title": it.course.title}
    else:
        ref = {"type": "simulation", "slug": it.simulation_template.slug, "title": it.simulation_template.title}
    return {
        "order": it.order,
        "required": it.required,
        "capstone": it.is_capstone,
        "status": row["status"],
        "locked": row["locked"],
        **ref,
    }
