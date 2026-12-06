"""
18+ only (owner ruling 2026-12-06): add the adults-only clause to the Terms.

Published or current versions are never edited. For each language this adds ONE
new DRAFT Terms version. Its body is the latest PUBLISHED Terms body (or, when
nothing is published yet, the latest non-retired draft) plus the
18+ clause. The owner reviews it with counsel and publishes it from the admin.

Idempotent. If a language has no Terms version yet, nothing is created for it.
Reverse is a no-op: a leftover draft is harmless and nothing is deleted.
"""

from django.db import migrations

# 18 characters; PolicyVersion.version allows 20, so it fits.
VERSION = "1.1.0-draft-18plus"
# Same as api.legal.models.PUBLIC_STATUSES (not imported: migrations stay frozen).
PUBLIC_STATUSES = ("published", "current")

CLAUSE = {
    "en": (
        "\n\n## Age requirement\n\n"
        "The service is for adults aged 18 or older only. By creating an account you "
        "confirm that you are at least 18 years old. Accounts of people under 18 are "
        "not permitted and may be closed."
    ),
    "ar": (
        "\n\n## شرط السن\n\n"
        "الخدمة مخصصة للبالغين الذين تبلغ أعمارهم 18 عامًا أو أكثر فقط. "
        "بإنشاء حساب فإنك تؤكد أن عمرك 18 عامًا على الأقل. "
        "لا يُسمح بحسابات من هم دون 18 عامًا، ويجوز إغلاقها."
    ),
}


def add_clause(apps, schema_editor):
    Policy = apps.get_model("legal", "Policy")
    PolicyVersion = apps.get_model("legal", "PolicyVersion")
    policy = Policy.objects.filter(policy_type="terms").first()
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
        # Published text first. Only when nothing is published yet (the seeded
        # drafts) fall back to the latest non-retired draft; there is no public
        # text to diverge from.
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
                summary="Adds the 18+ only clause (owner ruling 2026-12-06).",
                status="draft",
                effective_date=None,
                material_change=True,
                requires_reacceptance=False,
                release_group=f"terms-{VERSION}",
                requires_legal_review=True,
            ),
        )


class Migration(migrations.Migration):

    dependencies = [("legal", "0005_seed_remaining_policies_and_payment_security")]

    operations = [migrations.RunPython(add_clause, migrations.RunPython.noop)]
