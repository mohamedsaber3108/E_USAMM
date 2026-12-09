"""P19-A5-T2: program mail templates, EN and AR, in the P20 template registry.

They are plain EmailTemplate rows (key prefix "program_"), so the P20 renderer,
its slot allow-list and its escaping apply. Seeding never changes an existing
row, so an owner edit survives. Wording is a draft: the owner approves the text.
Nothing here sends mail and no automation is created (that is P19-A5-T3).
"""
from api.notifications import mail_templates as P20

CATEGORY = "program"

TEMPLATES = {
    "program_cohort_welcome": (
        "Welcome to {{ program_title }}", "مرحباً بك في {{ program_title }}",
        "<p>Hi {{ first_name }}, you are in {{ cohort_name }} of {{ program_title }}. Open <a href=\"{{ app_url }}\">USAM</a> to see your schedule.</p>",
        "<p>مرحباً {{ first_name }}، أنت الآن في {{ cohort_name }} ضمن {{ program_title }}. افتح <a href=\"{{ app_url }}\">يوسام</a> لترى جدولك.</p>",
    ),
    "program_session_reminder": (
        "Reminder: {{ session_title }}", "تذكير: {{ session_title }}",
        "<p>Hi {{ first_name }}, {{ session_title }} starts {{ session_time }}. Join here: <a href=\"{{ join_url }}\">join</a>.</p>",
        "<p>مرحباً {{ first_name }}، تبدأ {{ session_title }} {{ session_time }}. انضم من هنا: <a href=\"{{ join_url }}\">انضمام</a>.</p>",
    ),
    "program_session_missed": (
        "We missed you at {{ session_title }}", "افتقدناك في {{ session_title }}",
        "<p>Hi {{ first_name }}, you were not at {{ session_title }} of {{ cohort_name }}. Your materials are in <a href=\"{{ app_url }}\">USAM</a>.</p>",
        "<p>مرحباً {{ first_name }}، لم تحضر {{ session_title }} من {{ cohort_name }}. موادك متاحة في <a href=\"{{ app_url }}\">يوسام</a>.</p>",
    ),
    "program_material_released": (
        "New material: {{ material_title }}", "مادة جديدة: {{ material_title }}",
        "<p>Hi {{ first_name }}, {{ material_title }} is now open for {{ cohort_name }}: <a href=\"{{ app_url }}\">view it</a>.</p>",
        "<p>مرحباً {{ first_name }}، أصبحت {{ material_title }} متاحة لـ {{ cohort_name }}: <a href=\"{{ app_url }}\">اعرضها</a>.</p>",
    ),
    # P19-A5-T3 additions.
    "program_invited_reminder": (
        "Your seat in {{ program_title }} is waiting", "مقعدك في {{ program_title }} بانتظارك",
        "<p>Hi {{ first_name }}, you are invited to {{ cohort_name }} of {{ program_title }}. Accept here: <a href=\"{{ app_url }}\">USAM</a>.</p>",
        "<p>مرحباً {{ first_name }}، تمت دعوتك إلى {{ cohort_name }} ضمن {{ program_title }}. اقبل الدعوة من هنا: <a href=\"{{ app_url }}\">يوسام</a>.</p>",
    ),
    "program_session_tomorrow": (
        "Tomorrow: {{ session_title }}", "غداً: {{ session_title }}",
        "<p>Hi {{ first_name }}, {{ session_title }} starts {{ session_time }}. Join: <a href=\"{{ join_url }}\">join</a>. Add it to your calendar: <a href=\"{{ ics_url }}\">calendar file</a>.</p>",
        "<p>مرحباً {{ first_name }}، تبدأ {{ session_title }} {{ session_time }}. انضم: <a href=\"{{ join_url }}\">انضمام</a>. أضفها إلى تقويمك: <a href=\"{{ ics_url }}\">ملف التقويم</a>.</p>",
    ),
    "program_survey": (
        "How was {{ session_title }}?", "كيف كانت {{ session_title }}؟",
        "<p>Hi {{ first_name }}, thank you for joining {{ session_title }}. Tell us how it went in one minute: <a href=\"{{ app_url }}\">open USAM</a>.</p>",
        "<p>مرحباً {{ first_name }}، شكراً لحضورك {{ session_title }}. أخبرنا برأيك في دقيقة: <a href=\"{{ app_url }}\">افتح يوسام</a>.</p>",
    ),
    "program_certificate_issued": (
        "Your certificate for {{ program_title }}", "شهادتك في {{ program_title }}",
        "<p>Congratulations {{ first_name }}. Your certificate for {{ program_title }} is ready in <a href=\"{{ app_url }}\">USAM</a>.</p>",
        "<p>تهانينا يا {{ first_name }}. شهادتك في {{ program_title }} جاهزة في <a href=\"{{ app_url }}\">يوسام</a>.</p>",
    ),
    "program_inactive": (
        "We miss you in {{ cohort_name }}", "اشتقنا إليك في {{ cohort_name }}",
        "<p>Hi {{ first_name }}, it has been a week. Come back to {{ program_title }}: <a href=\"{{ app_url }}\">continue</a>.</p>",
        "<p>مرحباً {{ first_name }}، مرّ أسبوع. عد إلى {{ program_title }}: <a href=\"{{ app_url }}\">تابع</a>.</p>",
    ),
    "program_cohort_complete": (
        "You finished {{ program_title }}", "أنهيت {{ program_title }}",
        "<p>Well done {{ first_name }}. {{ cohort_name }} of {{ program_title }} is complete. See your result in <a href=\"{{ app_url }}\">USAM</a>.</p>",
        "<p>أحسنت يا {{ first_name }}. اكتمل {{ cohort_name }} ضمن {{ program_title }}. شاهد نتيجتك في <a href=\"{{ app_url }}\">يوسام</a>.</p>",
    ),
}

# Sample values for staff preview. Never real user data.
SAMPLE_CONTEXT = {
    "first_name": "Sara", "program_title": "Data Analytics Diploma", "cohort_name": "Cohort 1",
    "session_title": "Session 3", "session_time": "tomorrow at 18:00", "join_url": "https://example.com/join",
    "material_title": "Week 3 slides", "ics_url": "https://example.com/session.ics", "app_url": "https://example.com/app",
}


def seed(template_model):
    """Create the program templates (version 1). Idempotent. Returns the number created."""
    created = 0
    for key, (s_en, s_ar, b_en, b_ar) in TEMPLATES.items():
        tpl, was_new = template_model.objects.get_or_create(
            key=key, version=1,
            defaults=dict(category=CATEGORY, subject_en=s_en, subject_ar=s_ar, body_en=b_en, body_ar=b_ar),
        )
        created += was_new
    return created


def preview(key, lang, context=None):
    """(subject, html, text) of the newest active version, filled with sample values. None if missing."""
    tpl = P20.latest(key)
    if tpl is None or not key.startswith("program_"):
        return None
    return P20.render(tpl, lang, {**SAMPLE_CONTEXT, **(context or {})})
