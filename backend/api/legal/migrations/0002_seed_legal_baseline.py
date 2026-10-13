"""
Seed the legal/consent baseline so the system is operational on deploy:
  - cookie categories (necessary always-on + preferences/analytics/marketing)
  - consent purposes (marketing_email optional, service_processing required)
  - draft policy placeholders for the core policies, each EN + AR, every one
    explicitly flagged requires_legal_review=True and containing
    [REQUIRES LEGAL REVIEW] / [OWNER CONFIGURATION] markers.

Idempotent (get_or_create / update_or_create). No fabricated legal entity facts.
"""

from datetime import date
from django.db import migrations


COOKIE_CATEGORIES = [
    ("necessary", "Strictly Necessary", "ضرورية تمامًا",
     "Required for the site to function (authentication, security, preferences). Always on.",
     "ضرورية لعمل الموقع (المصادقة، الأمان، التفضيلات). مفعّلة دائمًا.", True, 0),
    ("preferences", "Preferences", "التفضيلات",
     "Remember your choices such as language and theme.",
     "تتذكّر اختياراتك مثل اللغة والمظهر.", False, 1),
    ("analytics", "Analytics", "التحليلات",
     "Help us understand how the platform is used so we can improve it.",
     "تساعدنا على فهم كيفية استخدام المنصة لتحسينها.", False, 2),
    ("marketing", "Marketing", "التسويق",
     "Used to show relevant educational offers. Off unless you allow it.",
     "تُستخدم لعرض عروض تعليمية مناسبة. معطّلة ما لم تسمح بها.", False, 3),
]

CONSENT_PURPOSES = [
    ("marketing_email", "Marketing emails", "رسائل تسويقية",
     "Receive educational offers, news, and product updates.",
     "استقبال العروض التعليمية والأخبار وتحديثات المنتج.", True),
    ("ai_personalization", "AI personalization", "التخصيص بالذكاء الاصطناعي",
     "Use your learning activity to personalize AI recommendations and coaching.",
     "استخدام نشاط تعلّمك لتخصيص توصيات وإرشاد الذكاء الاصطناعي.", True),
]

# Draft policy bodies — intentionally short, honest placeholders. NOT final legal text.
LEGAL_REVIEW = "\n\n> **[REQUIRES LEGAL REVIEW]** This is a working draft, not final legal text. Entity, jurisdiction, and specific terms require configuration and professional legal review before use."
OWNER_CFG = "[OWNER CONFIGURATION REQUIRED]"

POLICIES = [
    # (type, slug, requires_acceptance, en_title, ar_title, en_body, ar_body)
    ("terms", "terms", True, "Terms of Service", "شروط الخدمة",
     f"These Terms govern your use of the USAM learning platform operated by {OWNER_CFG} (legal entity). "
     f"By using the platform you agree to these Terms. Governing law: {OWNER_CFG}." + LEGAL_REVIEW,
     f"تحكم هذه الشروط استخدامك لمنصة يوسام التعليمية التي يُشغّلها {OWNER_CFG} (الكيان القانوني). "
     f"باستخدامك المنصة فإنك توافق على هذه الشروط. القانون الحاكم: {OWNER_CFG}." + LEGAL_REVIEW),
    ("privacy", "privacy", False, "Privacy Policy", "سياسة الخصوصية",
     f"This Privacy Policy explains what personal data USAM collects (account, learning activity, "
     f"payment-related data processed by our payment provider), why, and your rights. "
     f"Data controller: {OWNER_CFG}. Privacy contact: {OWNER_CFG}." + LEGAL_REVIEW,
     f"توضّح سياسة الخصوصية البيانات الشخصية التي تجمعها يوسام (الحساب، نشاط التعلّم، "
     f"بيانات الدفع التي يعالجها مزوّد الدفع)، ولماذا، وحقوقك. "
     f"المتحكّم بالبيانات: {OWNER_CFG}. جهة التواصل للخصوصية: {OWNER_CFG}." + LEGAL_REVIEW),
    ("cookies", "cookies", False, "Cookie Policy", "سياسة ملفات تعريف الارتباط",
     "This Cookie Policy describes the cookies and similar technologies we use and how you can "
     "control them through your cookie preferences." + LEGAL_REVIEW,
     "تصف هذه السياسة ملفات تعريف الارتباط والتقنيات المشابهة التي نستخدمها وكيف يمكنك التحكّم بها "
     "عبر تفضيلات ملفات تعريف الارتباط." + LEGAL_REVIEW),
    ("refund", "refund", False, "Refund & Cancellation Policy", "سياسة الاسترداد والإلغاء",
     f"Refund eligibility, time windows, and processing for courses, bundles, and subscriptions. "
     f"Refund windows and conditions: {OWNER_CFG} (REQUIRES BUSINESS/LEGAL CONFIGURATION)." + LEGAL_REVIEW,
     f"أهلية الاسترداد والمدد الزمنية ومعالجته للدورات والحزم والاشتراكات. "
     f"مدد وشروط الاسترداد: {OWNER_CFG} (تتطلّب إعدادًا تجاريًا/قانونيًا)." + LEGAL_REVIEW),
    ("payment_terms", "payment-terms", False, "Payment Terms", "شروط الدفع",
     f"Prices are shown in EGP (base currency). Payments are processed securely by our configured "
     f"payment provider ({OWNER_CFG}); USAM does not store your full card details." + LEGAL_REVIEW,
     f"تُعرض الأسعار بالجنيه المصري (العملة الأساسية). تُعالَج المدفوعات بأمان عبر مزوّد الدفع المُهيّأ "
     f"({OWNER_CFG})؛ ولا تخزّن يوسام تفاصيل بطاقتك كاملة." + LEGAL_REVIEW),
    ("ai_data", "ai-data-use", False, "AI & Data Use", "استخدام الذكاء الاصطناعي والبيانات",
     "How Masar and other AI features process your inputs and learning activity to provide "
     "coaching, evaluation, and recommendations. AI does not make high-impact account or payment "
     "decisions autonomously." + LEGAL_REVIEW,
     "كيف تعالج مسار وميزات الذكاء الاصطناعي الأخرى مدخلاتك ونشاط تعلّمك لتقديم الإرشاد والتقييم "
     "والتوصيات. لا يتخذ الذكاء الاصطناعي قرارات عالية التأثير على الحساب أو الدفع بشكل مستقل." + LEGAL_REVIEW),
    ("acceptable_use", "acceptable-use", False, "Acceptable Use Policy", "سياسة الاستخدام المقبول",
     "Rules for acceptable behavior on the platform, including prohibited conduct and content." + LEGAL_REVIEW,
     "قواعد السلوك المقبول على المنصة، بما في ذلك السلوك والمحتوى المحظور." + LEGAL_REVIEW),
]


def seed(apps, schema_editor):
    CookieCategory = apps.get_model("legal", "CookieCategory")
    ConsentPurpose = apps.get_model("legal", "ConsentPurpose")
    Policy = apps.get_model("legal", "Policy")
    PolicyVersion = apps.get_model("legal", "PolicyVersion")

    for code, name, name_ar, desc, desc_ar, always_on, order in COOKIE_CATEGORIES:
        CookieCategory.objects.update_or_create(
            code=code,
            defaults=dict(name=name, name_ar=name_ar, description=desc,
                          description_ar=desc_ar, always_on=always_on, display_order=order),
        )

    for code, name, name_ar, desc, desc_ar, optional in CONSENT_PURPOSES:
        ConsentPurpose.objects.update_or_create(
            code=code,
            defaults=dict(name=name, name_ar=name_ar, description=desc,
                          description_ar=desc_ar, optional=optional, is_active=True),
        )

    today = date.today()
    for ptype, slug, requires_acceptance, en_title, ar_title, en_body, ar_body in POLICIES:
        policy, _ = Policy.objects.update_or_create(
            policy_type=ptype,
            defaults=dict(slug=slug, requires_acceptance=requires_acceptance, is_active=True),
        )
        group = f"{ptype}-1.0.0-draft"
        for lang, title, body in [("en", en_title, en_body), ("ar", ar_title, ar_body)]:
            PolicyVersion.objects.update_or_create(
                policy=policy, language=lang, jurisdiction="default", audience="all", version="1.0.0-draft",
                defaults=dict(
                    title=title, body=body, status="current", effective_date=today,
                    material_change=False, requires_reacceptance=False,
                    release_group=group, requires_legal_review=True,
                ),
            )


def unseed(apps, schema_editor):
    # Non-destructive on rollback for safety; drop only the seeded draft versions.
    PolicyVersion = apps.get_model("legal", "PolicyVersion")
    PolicyVersion.objects.filter(version="1.0.0-draft").delete()


class Migration(migrations.Migration):

    dependencies = [("legal", "0001_initial")]

    operations = [migrations.RunPython(seed, unseed)]
