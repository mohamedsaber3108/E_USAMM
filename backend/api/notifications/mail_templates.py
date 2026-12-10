"""Email templates with EN and AR text and a restricted renderer (P20-A3-T2).

The renderer only fills {{ name }} slots from a fixed list. It runs no code, no
filters and no lookups. Every value is HTML-escaped. An unknown slot is an error,
never a blank or a leak.
"""

import re

from django.core.exceptions import ValidationError
from django.utils.html import escape, strip_tags

SLOT = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")
ANY_BRACES = re.compile(r"\{\{(.*?)\}\}", re.S)
ALLOWED_SLOTS = frozenset({
    "first_name", "streak_days", "next_card_url", "app_url",
    # P19-A5-T2: program mail. Plain text values only, escaped like the others.
    "program_title", "cohort_name", "session_title", "session_time", "join_url", "material_title",
    "ics_url",  # P19-A5-T5: link to the session calendar file
})


def check_text(text):
    """Raise ValidationError when text has any {{ ... }} that is not an allowed plain slot."""
    bad = sorted({m.strip() for m in ANY_BRACES.findall(text or "") if m.strip() not in ALLOWED_SLOTS})
    if bad:
        raise ValidationError(f"Unknown template slot(s): {', '.join(bad)}")


def render_text(text, context, escape_values=True):
    check_text(text)
    fix = escape if escape_values else (lambda v: v)
    return SLOT.sub(lambda m: fix(str(context.get(m.group(1), ""))), text or "")


def validate_template(tpl):
    """Both languages must exist, and every slot must be allowed."""
    for name in ("subject_en", "subject_ar", "body_en", "body_ar"):
        if not (getattr(tpl, name) or "").strip():
            raise ValidationError(f"{name} is empty: EN and AR are both required.")
        check_text(getattr(tpl, name))


def render(tpl, lang, context):
    """Return (subject, html, text) for 'en' or 'ar'. Unknown language falls back to en."""
    lang = "ar" if lang == "ar" else "en"
    # A subject is a plain-text header: no HTML escaping, but CR/LF are removed (header injection).
    subject = re.sub(r"[\r\n]+", " ", render_text(getattr(tpl, f"subject_{lang}"), context, escape_values=False))
    html = render_text(getattr(tpl, f"body_{lang}"), context)
    return subject[:200], html, strip_tags(html)


def latest(key):
    """Newest active version of a template, or None."""
    from .models import EmailTemplate

    return EmailTemplate.objects.filter(key=key, is_active=True).order_by("-version").first()


# Seed templates. Wording is a draft: the owner approves the final text.
SEED_TEMPLATES = {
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
    # P20-A3-T5: remaining automations. Same rules: OFF, draft mode, owner approves the wording.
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
SEED_AUTOMATIONS = {
    "inactive_3d": ("Inactive 3 d", "inactive_3d", 14),
    "near_completion": ("Near completion", "near_completion", 14),
    "course_completed_certificate": ("Course completed, certificate", "completed_no_certificate", 30),
    "at_risk_high": ("At risk (high score)", "at_risk_high", 14),
    "not_activated_48h": ("Not activated 48 h", "not_activated_2d", 30),
    "not_activated_5d": ("Not activated 5 d", "not_activated_5d", 30),
    "inactive_7d": ("Inactive 7 d", "inactive_7d", 14),
    "inactive_14d": ("Inactive 14 d", "inactive_14d", 30),
    "streak_at_risk": ("Streak at risk", "streak_at_risk", 3),
    "weekly_digest": ("Weekly progress digest", "weekly", 7),
}


def seed(template_model, automation_model):
    """Create the seed templates and the 6 automations. Idempotent. Every automation is OFF.

    An existing row is never changed, so an owner edit or an ON switch survives a re-run.
    """
    for key, (cat, s_en, s_ar, b_en, b_ar) in SEED_TEMPLATES.items():
        template_model.objects.get_or_create(
            key=key, version=1,
            defaults=dict(category=cat, subject_en=s_en, subject_ar=s_ar, body_en=b_en, body_ar=b_ar),
        )
    for key, (name, trigger, cap) in SEED_AUTOMATIONS.items():
        automation_model.objects.get_or_create(
            key=key,
            defaults=dict(
                name=name, trigger=trigger, template_key=key,
                category=SEED_TEMPLATES[key][0], send_mode="draft",
                enabled=False, frequency_cap_days=cap,
            ),
        )
