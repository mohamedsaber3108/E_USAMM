from django.db import migrations

# Inline copy of the 4 new seeds, so later changes to app code cannot change this migration.
# key -> (category, subject_en, subject_ar, body_en, body_ar)
TEMPLATES = {
    "inactive_3d": ("reengagement",
        "Your next card is ready, {{ first_name }}", "بطاقتك التالية جاهزة يا {{ first_name }}",
        "<p>Hi {{ first_name }}, it has been a few days. A short card keeps you moving: <a href=\"{{ next_card_url }}\">continue</a>.</p>",
        "<p>مرحباً {{ first_name }}، مرّت بضعة أيام. بطاقة قصيرة تبقيك في الطريق: <a href=\"{{ next_card_url }}\">تابع</a>.</p>"),
    "near_completion": ("reminder",
        "You are almost there, {{ first_name }}", "اقتربت من النهاية يا {{ first_name }}",
        "<p>Hi {{ first_name }}, you are close to finishing your course. Finish it here: <a href=\"{{ next_card_url }}\">open</a>.</p>",
        "<p>مرحباً {{ first_name }}، اقتربت من إنهاء دورتك. أكملها من هنا: <a href=\"{{ next_card_url }}\">افتح</a>.</p>"),
    "course_completed_certificate": ("reminder",
        "Your course is complete, {{ first_name }}", "أنهيت دورتك يا {{ first_name }}",
        "<p>Hi {{ first_name }}, well done on finishing. Your certificate is not issued yet. Check it on your dashboard: <a href=\"{{ next_card_url }}\">open</a>.</p>",
        "<p>مرحباً {{ first_name }}، أحسنت على الإنهاء. لم تصدر شهادتك بعد. تابعها من لوحتك: <a href=\"{{ next_card_url }}\">افتح</a>.</p>"),
    "at_risk_high": ("reengagement",
        "We are here to help, {{ first_name }}", "نحن هنا لمساعدتك يا {{ first_name }}",
        "<p>Hi {{ first_name }}, we noticed you may be stuck. Pick up where you stopped, or reply to this mail: <a href=\"{{ next_card_url }}\">continue</a>.</p>",
        "<p>مرحباً {{ first_name }}، لاحظنا أنك قد تكون متعثراً. أكمل من حيث توقفت أو رد على هذه الرسالة: <a href=\"{{ next_card_url }}\">تابع</a>.</p>"),
}

# key -> (name, trigger, frequency cap in days). Template key = automation key.
AUTOMATIONS = {
    "inactive_3d": ("Inactive 3 d", "inactive_3d", 14),
    "near_completion": ("Near completion", "near_completion", 14),
    "course_completed_certificate": ("Course completed, certificate", "completed_no_certificate", 30),
    "at_risk_high": ("At risk (high score)", "at_risk_high", 14),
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
    """P20-A3-T5: adds 4 automations, every one OFF, mode draft. Reverse keeps the rows (extend, never delete)."""

    dependencies = [("notifications", "0006_emailtemplate_ai_draft")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
