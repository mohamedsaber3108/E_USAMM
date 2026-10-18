"""
Complete the policy set (spec §11) WITHOUT rebuilding the legal system.

1. Seed draft placeholders for the 6 POLICY_TYPES that had no rows yet:
   data_retention, security, third_party, intl_transfers, business_terms,
   government_terms. Each EN + AR, status='draft', requires_legal_review=True,
   with explicit [OWNER CONFIGURATION REQUIRED] / [REQUIRES LEGAL REVIEW]
   markers. They are NOT public until an owner publishes approved text.

2. Add the owner-provided payment-security clause (Arabic + English) to the
   Payment Terms and Security policy bodies, with placeholders for the site /
   company name and URL. No fabricated entity facts.

Idempotent (update_or_create). Non-destructive on reverse (removes only the
rows this migration seeds, matched by version tag).
"""

from datetime import date
from django.db import migrations


LEGAL_REVIEW = (
    "\n\n> **[REQUIRES LEGAL REVIEW]** This is a working draft, not final legal "
    "text. Entity, jurisdiction, and specific terms require configuration and "
    "professional legal review before use."
)
OWNER_CFG = "[OWNER CONFIGURATION REQUIRED]"

# Owner-provided payment-security clause (verbatim Arabic + English equivalent).
# Placeholders are intentionally left for owner/legal configuration.
PAYMENT_SECURITY_EN = (
    f"\n\n## Payment Information Security\n\n"
    f"{OWNER_CFG} (site / company name) is committed to protecting the privacy "
    f"and security of your financial and personal information. This policy "
    f"explains how we collect, use, and protect your payment data when you make "
    f"transactions on our website {OWNER_CFG} (site URL).\n\n"
    f"We do not store your full card details on our servers; card data is "
    f"handled by our configured payment provider through a secure, tokenized / "
    f"hosted flow. Specific provider, processing locations, and retention of "
    f"transaction records: {OWNER_CFG} (REQUIRES PAYMENT PROVIDER CONFIRMATION)."
)
PAYMENT_SECURITY_AR = (
    f"\n\n## أمان معلومات الدفع\n\n"
    f"تلتزم {OWNER_CFG} (اسم موقعك / اسم شركتك) بحماية خصوصية وأمان معلوماتك "
    f"المالية والشخصية. توضح هذه السياسة كيف نقوم بجمع واستخدام وحماية بيانات "
    f"الدفع الخاصة بك عند إجراء المعاملات على موقعنا {OWNER_CFG} (رابط موقعك).\n\n"
    f"نحن لا نخزّن تفاصيل بطاقتك كاملة على خوادمنا؛ وتُعالَج بيانات البطاقة عبر "
    f"مزوّد الدفع المُهيّأ من خلال تدفّق آمن ومُرمَّز/مُستضاف. المزوّد المحدّد "
    f"وأماكن المعالجة ومدة الاحتفاظ بسجلات المعاملات: {OWNER_CFG} "
    f"(تتطلّب تأكيدًا من مزوّد الدفع)."
)

# (type, slug, requires_acceptance, en_title, ar_title, en_body, ar_body)
NEW_POLICIES = [
    ("data_retention", "data-retention", False,
     "Data Retention & Deletion", "الاحتفاظ بالبيانات وحذفها",
     "How long we keep each category of data, deletion triggers, and legal "
     "exceptions. Specific retention periods: " + OWNER_CFG +
     " (REQUIRES LEGAL REVIEW; do not assume a required period)." + LEGAL_REVIEW,
     "المدة التي نحتفظ خلالها بكل فئة من البيانات، ومُحفّزات الحذف، "
     "والاستثناءات القانونية. مدد الاحتفاظ المحددة: " + OWNER_CFG +
     " (تتطلّب مراجعة قانونية؛ لا تفترض مدة إلزامية)." + LEGAL_REVIEW),

    ("security", "security", False,
     "Security & Data Protection", "الأمان وحماية البيانات",
     "The organizational and technical measures used to protect your data "
     "(access control, encryption in transit, secrets management, audit "
     "logging). We do not claim to be \"100% secure\"." +
     PAYMENT_SECURITY_EN + LEGAL_REVIEW,
     "التدابير التنظيمية والتقنية المستخدمة لحماية بياناتك (التحكم في الوصول، "
     "التشفير أثناء النقل، إدارة الأسرار، سجلّات التدقيق). نحن لا ندّعي أننا "
     "\"آمنون بنسبة 100%\"." +
     PAYMENT_SECURITY_AR + LEGAL_REVIEW),

    ("third_party", "third-party", False,
     "Third-Party Services", "خدمات الأطراف الثالثة",
     "The third-party processors/subprocessors that may process platform or "
     "user data (hosting, email, AI, payments). See the processor list for "
     "details. DPA/contract status: " + OWNER_CFG + "." + LEGAL_REVIEW,
     "معالِجو/معالِجو الباطن من الأطراف الثالثة الذين قد يعالجون بيانات المنصة "
     "أو المستخدمين (الاستضافة، البريد، الذكاء الاصطناعي، المدفوعات). راجع قائمة "
     "المعالِجين للتفاصيل. حالة اتفاقية معالجة البيانات/العقد: " + OWNER_CFG + "." + LEGAL_REVIEW),

    ("intl_transfers", "international-transfers", False,
     "International Data Transfers", "عمليات نقل البيانات الدولية",
     "Where your data is stored and processed, including backups and AI/email/"
     "payment processing locations, and the safeguards applied. Transfer "
     "mechanisms: " + OWNER_CFG + " (REQUIRES LEGAL REVIEW)." + LEGAL_REVIEW,
     "أين تُخزَّن بياناتك وتُعالَج، بما في ذلك النسخ الاحتياطية وأماكن معالجة "
     "الذكاء الاصطناعي/البريد/الدفع، والضمانات المطبّقة. آليات النقل: " +
     OWNER_CFG + " (تتطلّب مراجعة قانونية)." + LEGAL_REVIEW),

    ("business_terms", "business-terms", True,
     "Business / Employer Terms", "شروط الأعمال / جهات العمل",
     "Additional terms for organization/business workspaces: authority to bind "
     "the organization, invited users, employee learning data, manager "
     "visibility, billing, and ownership of custom content. Governing contract "
     "precedence: " + OWNER_CFG + "." + LEGAL_REVIEW,
     "شروط إضافية لمساحات عمل المؤسسات/الأعمال: صلاحية إلزام المؤسسة، "
     "والمستخدمون المدعوّون، وبيانات تعلّم الموظفين، ورؤية المدير، والفوترة، "
     "وملكية المحتوى المخصّص. أسبقية العقد الحاكم: " + OWNER_CFG + "." + LEGAL_REVIEW),

    ("government_terms", "government-terms", True,
     "Government / Institution Terms", "شروط الجهات الحكومية / المؤسسات",
     "Additional terms for government/institution workspaces: authorized "
     "administrators, cohort/user data, reporting, data residency/processing "
     "requirements, and institutional contract precedence: " + OWNER_CFG + "." + LEGAL_REVIEW,
     "شروط إضافية لمساحات عمل الجهات الحكومية/المؤسسات: المسؤولون المخوّلون، "
     "وبيانات المجموعات/المستخدمين، والتقارير، ومتطلّبات إقامة/معالجة البيانات، "
     "وأسبقية العقد المؤسسي: " + OWNER_CFG + "." + LEGAL_REVIEW),
]

VERSION_TAG = "1.0.0-draft"


def seed(apps, schema_editor):
    Policy = apps.get_model("legal", "Policy")
    PolicyVersion = apps.get_model("legal", "PolicyVersion")
    today = date.today()

    # 1) Seed the 6 previously-unseeded policy types as drafts.
    for ptype, slug, requires_acceptance, en_title, ar_title, en_body, ar_body in NEW_POLICIES:
        policy, _ = Policy.objects.update_or_create(
            policy_type=ptype,
            defaults=dict(slug=slug, requires_acceptance=requires_acceptance, is_active=True),
        )
        group = f"{ptype}-{VERSION_TAG}"
        for lang, title, body in [("en", en_title, en_body), ("ar", ar_title, ar_body)]:
            PolicyVersion.objects.update_or_create(
                policy=policy, language=lang, jurisdiction="default", audience="all",
                version=VERSION_TAG,
                defaults=dict(
                    title=title, body=body, status="draft", effective_date=today,
                    material_change=False, requires_reacceptance=False,
                    release_group=group, requires_legal_review=True,
                ),
            )

    # 2) Append the owner payment-security clause to the existing Payment Terms
    #    draft body (both languages), if that draft exists and doesn't already
    #    contain the clause. Non-destructive append.
    try:
        pay = Policy.objects.get(policy_type="payment_terms")
    except Policy.DoesNotExist:
        pay = None
    if pay:
        for lang, clause in [("en", PAYMENT_SECURITY_EN), ("ar", PAYMENT_SECURITY_AR)]:
            pv = pay.versions.filter(language=lang, version=VERSION_TAG).first()
            if pv and "Payment Information Security" not in pv.body and "أمان معلومات الدفع" not in pv.body:
                pv.body = pv.body + clause
                pv.save(update_fields=["body"])


def unseed(apps, schema_editor):
    # Remove only the policy versions this migration seeds (by type + version).
    Policy = apps.get_model("legal", "Policy")
    PolicyVersion = apps.get_model("legal", "PolicyVersion")
    types = [p[0] for p in NEW_POLICIES]
    PolicyVersion.objects.filter(
        policy__policy_type__in=types, version=VERSION_TAG
    ).delete()
    # Leave the Payment Terms body append in place on reverse (harmless draft text).


class Migration(migrations.Migration):

    dependencies = [("legal", "0004_alter_policyversion_status")]

    operations = [migrations.RunPython(seed, unseed)]
