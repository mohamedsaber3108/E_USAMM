"""
Learning-record retention (owner ruling 2026-12-06): add the 400-day clause to the
Privacy Policy.

Published or current versions are never edited. For each language this adds ONE
new DRAFT Privacy Policy version. Its body is the latest PUBLISHED Privacy body
(or, when nothing is published yet, the latest non-retired draft) plus the
retention clause. The owner publishes it from the Legal admin.

Idempotent. If a language has no Privacy version yet, nothing is created for it.
Reverse is a no-op: a leftover draft is harmless and nothing is deleted.
"""

from django.db import migrations

# 18 characters; PolicyVersion.version allows 20, so it fits.
VERSION = "1.1.0-draft-ret400"
# Same as api.legal.models.PUBLIC_STATUSES (not imported: migrations stay frozen).
PUBLIC_STATUSES = ("published", "current")

CLAUSE = {
    "en": (
        "\n\n## How long we keep learning activity records\n\n"
        "We keep your learning activity records (the record of what you attempted, "
        "answered, completed or reviewed) for 400 days. After 400 days they are "
        "deleted or anonymized."
    ),
    "ar": (
        "\n\n## مدة الاحتفاظ بسجلات النشاط التعليمي\n\n"
        "نحتفظ بسجلات نشاطك التعليمي (سجل ما حاولته أو أجبت عنه أو أكملته أو راجعته) "
        "لمدة 400 يوم. بعد 400 يوم يتم حذفها أو إخفاء هوية صاحبها."
    ),
}


def add_clause(apps, schema_editor):
    Policy = apps.get_model("legal", "Policy")
    PolicyVersion = apps.get_model("legal", "PolicyVersion")
    policy = Policy.objects.filter(policy_type="privacy").first()
    if policy is None:
        return
    for lang, clause in CLAUSE.items():
        rows = (
            PolicyVersion.objects.filter(
                policy=policy, language=lang, jurisdiction="default", audience="all"
            )
            .exclude(version=VERSION)
            .order_by("-effective_date", "-id")
        )
        base = rows.filter(status__in=PUBLIC_STATUSES).first() or rows.exclude(status="retired").first()
        if base is None:
            continue
        PolicyVersion.objects.get_or_create(
            policy=policy,
            language=lang,
            jurisdiction="default",
            audience="all",
            version=VERSION,
            defaults=dict(
                title=base.title,
                body=base.body + clause,
                summary="Adds the 400-day learning record retention clause (owner ruling 2026-12-06).",
                status="draft",
                effective_date=None,
                material_change=True,
                requires_reacceptance=False,
                release_group=f"privacy-{VERSION}",
                requires_legal_review=True,
            ),
        )


class Migration(migrations.Migration):

    dependencies = [("legal", "0006_terms_18plus_draft")]

    operations = [migrations.RunPython(add_clause, migrations.RunPython.noop)]
