from django.db import migrations

# Inline copy of the seed data, so later changes to app code cannot change this migration.
# key -> (category, subject_en, subject_ar, body_en, body_ar)
TEMPLATES = {
    "not_activated_48h": ("reminder",
        "{{ first_name }}, your first lesson is waiting", "{{ first_name }}، درسك الأول في انتظارك",
        "<p>Hi {{ first_name }}, you joined two days ago. Start your first card: <a href=\"{{ next_card_url }}\">open it</a>.</p>",
        "<p>مرحباً {{ first_name }}، انضممت قبل يومين. ابدأ بطاقتك الأولى: <a href=\"{{ next_card_url }}\">افتحها</a>.</p>"),
    "not_activated_5d": ("reminder",
        "A small first step, {{ first_name }}", "خطوة صغيرة أولى يا {{ first_name }}",
        "<p>Hi {{ first_name }}, five minutes is enough to start: <a href=\"{{ next_card_url }}\">begin here</a>.</p>",
        "<p>مرحباً {{ first_name }}، خمس دقائق تكفي للبدء: <a href=\"{{ next_card_url }}\">ابدأ من هنا</a>.</p>"),
    "inactive_7d": ("reengagement",
        "We miss you, {{ first_name }}", "اشتقنا إليك يا {{ first_name }}",
        "<p>Hi {{ first_name }}, it has been a week. Your next card is ready: <a href=\"{{ next_card_url }}\">continue</a>.</p>",
        "<p>مرحباً {{ first_name }}، مرّ أسبوع. بطاقتك التالية جاهزة: <a href=\"{{ next_card_url }}\">تابع</a>.</p>"),
    "inactive_14d": ("reengagement",
        "Pick up where you stopped", "أكمل من حيث توقفت",
        "<p>Hi {{ first_name }}, two weeks away. One card brings you back: <a href=\"{{ next_card_url }}\">continue</a>.</p>",
        "<p>مرحباً {{ first_name }}، غبت أسبوعين. بطاقة واحدة تعيدك: <a href=\"{{ next_card_url }}\">تابع</a>.</p>"),
    "streak_at_risk": ("streak_reminder",
        "Keep your {{ streak_days }}-day streak", "حافظ على سلسلة {{ streak_days }} يوماً",
        "<p>Hi {{ first_name }}, your {{ streak_days }}-day streak ends soon. One card keeps it: <a href=\"{{ next_card_url }}\">go</a>.</p>",
        "<p>مرحباً {{ first_name }}، سلسلتك البالغة {{ streak_days }} يوماً توشك على الانتهاء. بطاقة واحدة تحافظ عليها: <a href=\"{{ next_card_url }}\">انطلق</a>.</p>"),
    "weekly_digest": ("digest",
        "Your week on USAM", "أسبوعك على يوسام",
        "<p>Hi {{ first_name }}, here is your weekly summary. Open <a href=\"{{ app_url }}\">USAM</a> to see your progress.</p>",
        "<p>مرحباً {{ first_name }}، هذا ملخصك الأسبوعي. افتح <a href=\"{{ app_url }}\">يوسام</a> لترى تقدمك.</p>"),
}

# key -> (name, trigger, frequency cap in days). Template key = automation key.
AUTOMATIONS = {
    "not_activated_48h": ("Not activated 48 h", "not_activated_2d", 30),
    "not_activated_5d": ("Not activated 5 d", "not_activated_5d", 30),
    "inactive_7d": ("Inactive 7 d", "inactive_7d", 14),
    "inactive_14d": ("Inactive 14 d", "inactive_14d", 30),
    "streak_at_risk": ("Streak at risk", "streak_at_risk", 3),
    "weekly_digest": ("Weekly progress digest", "weekly", 7),
}


def seed(apps, schema_editor):
    Template = apps.get_model("notifications", "EmailTemplate")
    Automation = apps.get_model("notifications", "EmailAutomation")
    for key, (cat, s_en, s_ar, b_en, b_ar) in TEMPLATES.items():
        Template.objects.get_or_create(
            key=key, version=1,
            defaults=dict(category=cat, subject_en=s_en, subject_ar=s_ar, body_en=b_en, body_ar=b_ar),
        )
    for key, (name, trigger, cap) in AUTOMATIONS.items():
        Automation.objects.get_or_create(
            key=key,
            defaults=dict(
                name=name, trigger=trigger, template_key=key,
                category=TEMPLATES[key][0], send_mode="draft",
                enabled=False, frequency_cap_days=cap,
            ),
        )


class Migration(migrations.Migration):
    """Adds the 6 seed automations, every one OFF. Reverse keeps the rows (extend, never delete)."""

    dependencies = [("notifications", "0004_mail_templates_automations_suppression")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
