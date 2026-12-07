"""P15-S2-T06: read-only checklist to run BEFORE KB_PUBLIC_LIBRARY_ENABLED is turned on.

It never changes the flag and never writes data. The owner flips the flag by hand
after every check passes.
"""

from django.conf import settings

from .models import KnowledgeSource


def run_checks():
    """Return {"flag_enabled", "ready", "checks": [{id, ok, count, detail}]}."""
    active = KnowledgeSource.objects.filter(is_active=True)
    shown = active.filter(visibility__in=("citable", "public"))
    not_classed = active.exclude(visibility__in=("citable", "public"))

    def check(cid, bad_qs, detail, must_be_positive=False):
        count = bad_qs.count()
        ok = count > 0 if must_be_positive else count == 0
        return {"id": cid, "ok": ok, "count": count, "detail": detail}

    checks = [
        check(
            "has_citable_sources", shown,
            "At least one active source is citable or public.", must_be_positive=True,
        ),
        check(
            "internal_sources_would_list", not_classed,
            "Active sources still marked internal. The public list shows every active "
            "source, so mark each one citable/public or inactive first.",
        ),
        check(
            "rights_unreviewed", shown.filter(rights_reviewed_at__isnull=True),
            "Citable or public sources with no rights review.",
        ),
        check(
            "revoked", shown.filter(ingestion_revoked_at__isnull=False),
            "Citable or public sources whose ingestion was revoked.",
        ),
        check(
            "missing_license", shown.filter(license=""),
            "Citable or public sources with no license text.",
        ),
    ]
    return {
        "flag_enabled": bool(getattr(settings, "KB_PUBLIC_LIBRARY_ENABLED", False)),
        "ready": all(c["ok"] for c in checks),
        "checks": checks,
    }
