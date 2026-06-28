"""
Onboarding Quiz Questions - Adaptive question set.
Questions adapt based on previous answers.
"""

# Base questions (always asked)
BASE_QUESTIONS = [
    {
        "id": "experience_level",
        "question": "What best describes your current experience?",
        "question_ar": "ما أفضل وصف لخبرتك الحالية؟",
        "type": "single_choice",
        "options": [
            {"value": "none", "label": "Complete beginner - I'm starting from scratch", "label_ar": "مبتدئ تماماً - أبدأ من الصفر"},
            {"value": "self_taught", "label": "Self-taught - I've learned some things on my own", "label_ar": "تعلم ذاتي - تعلمت بعض الأشياء بمفردي"},
            {"value": "academic", "label": "Academic - I studied this in school/university", "label_ar": "أكاديمي - درست هذا في الجامعة"},
            {"value": "professional", "label": "Professional - I work in this field", "label_ar": "محترف - أعمل في هذا المجال"},
        ],
    },
    {
        "id": "primary_goal",
        "question": "What's your main goal?",
        "question_ar": "ما هدفك الرئيسي؟",
        "type": "single_choice",
        "options": [
            {"value": "career_change", "label": "Change my career entirely", "label_ar": "تغيير مسيرتي المهنية بالكامل"},
            {"value": "skill_upgrade", "label": "Upgrade skills in my current field", "label_ar": "تطوير مهاراتي في مجالي الحالي"},
            {"value": "freelancing", "label": "Start freelancing", "label_ar": "البدء بالعمل الحر"},
            {"value": "startup", "label": "Build a startup or product", "label_ar": "بناء شركة ناشئة أو منتج"},
            {"value": "hobby", "label": "Personal interest and growth", "label_ar": "اهتمام شخصي ونمو ذاتي"},
            {"value": "certification", "label": "Get certified in a specific skill", "label_ar": "الحصول على شهادة في مهارة محددة"},
        ],
    },
    {
        "id": "domain_interest",
        "question": "Which area interests you most?",
        "question_ar": "أي مجال يثير اهتمامك أكثر؟",
        "type": "single_choice",
        "options": [
            {"value": "programming", "label": "Programming & Web Development", "label_ar": "البرمجة وتطوير الويب"},
            {"value": "data", "label": "Data Science & AI", "label_ar": "علم البيانات والذكاء الاصطناعي"},
            {"value": "design", "label": "Design (UI/UX, Graphics)", "label_ar": "التصميم (واجهات المستخدم، الجرافيك)"},
            {"value": "marketing", "label": "Digital Marketing & Content", "label_ar": "التسويق الرقمي والمحتوى"},
            {"value": "business", "label": "Business & Entrepreneurship", "label_ar": "الأعمال وريادة الأعمال"},
            {"value": "soft_skills", "label": "Soft Skills & Leadership", "label_ar": "المهارات الشخصية والقيادة"},
            {"value": "freelancing", "label": "Freelancing & Career Growth", "label_ar": "العمل الحر والنمو المهني"},
        ],
    },
    {
        "id": "hours_per_week",
        "question": "How many hours per week can you dedicate to learning?",
        "question_ar": "كم ساعة أسبوعياً يمكنك تخصيصها للتعلم؟",
        "type": "single_choice",
        "options": [
            {"value": "2", "label": "1-3 hours (casual pace)", "label_ar": "١-٣ ساعات (وتيرة مريحة)"},
            {"value": "5", "label": "4-7 hours (steady pace)", "label_ar": "٤-٧ ساعات (وتيرة ثابتة)"},
            {"value": "10", "label": "8-14 hours (dedicated)", "label_ar": "٨-١٤ ساعة (متفرغ)"},
            {"value": "20", "label": "15+ hours (intensive)", "label_ar": "١٥+ ساعة (مكثف)"},
        ],
    },
    {
        "id": "learning_style",
        "question": "How do you learn best?",
        "question_ar": "كيف تتعلم بشكل أفضل؟",
        "type": "single_choice",
        "options": [
            {"value": "hands_on", "label": "Hands-on practice and projects", "label_ar": "التطبيق العملي والمشاريع"},
            {"value": "reading", "label": "Reading and structured content", "label_ar": "القراءة والمحتوى المنظم"},
            {"value": "video", "label": "Video tutorials and demonstrations", "label_ar": "الفيديوهات والعروض التوضيحية"},
            {"value": "mixed", "label": "Mix of everything", "label_ar": "مزيج من كل شيء"},
        ],
    },
    {
        "id": "pace",
        "question": "What learning pace suits you?",
        "question_ar": "ما وتيرة التعلم المناسبة لك؟",
        "type": "single_choice",
        "options": [
            {"value": "self_paced", "label": "Self-paced - I want flexibility", "label_ar": "ذاتي - أريد المرونة"},
            {"value": "structured", "label": "Structured - Give me a clear schedule", "label_ar": "منظم - أعطني جدول واضح"},
            {"value": "intensive", "label": "Intensive - I want to learn fast", "label_ar": "مكثف - أريد التعلم بسرعة"},
        ],
    },
]

# Domain-specific questions (shown based on domain_interest answer)
DOMAIN_QUESTIONS = {
    "programming": [
        {
            "id": "prog_experience",
            "question": "Which programming languages have you used? (select all that apply)",
            "question_ar": "ما لغات البرمجة التي استخدمتها؟ (اختر كل ما ينطبق)",
            "type": "multi_choice",
            "options": [
                {"value": "none", "label": "None yet", "label_ar": "لا شيء بعد"},
                {"value": "python", "label": "Python", "label_ar": "Python"},
                {"value": "javascript", "label": "JavaScript/TypeScript", "label_ar": "JavaScript/TypeScript"},
                {"value": "java", "label": "Java/C#", "label_ar": "Java/C#"},
                {"value": "html_css", "label": "HTML/CSS", "label_ar": "HTML/CSS"},
                {"value": "sql", "label": "SQL", "label_ar": "SQL"},
                {"value": "other", "label": "Other", "label_ar": "أخرى"},
            ],
        },
        {
            "id": "prog_goal",
            "question": "What do you want to build?",
            "question_ar": "ماذا تريد أن تبني؟",
            "type": "single_choice",
            "options": [
                {"value": "web_frontend", "label": "Websites and web apps (Frontend)", "label_ar": "مواقع وتطبيقات ويب (واجهة أمامية)"},
                {"value": "web_backend", "label": "Server-side applications (Backend)", "label_ar": "تطبيقات الخادم (خلفية)"},
                {"value": "fullstack", "label": "Full-stack web development", "label_ar": "تطوير ويب متكامل"},
                {"value": "mobile", "label": "Mobile apps", "label_ar": "تطبيقات الجوال"},
                {"value": "automation", "label": "Scripts and automation", "label_ar": "أتمتة ونصوص برمجية"},
                {"value": "general", "label": "Not sure yet, just want to learn", "label_ar": "لست متأكداً بعد"},
            ],
        },
    ],
    "data": [
        {
            "id": "data_experience",
            "question": "What's your math/statistics background?",
            "question_ar": "ما خلفيتك في الرياضيات/الإحصاء؟",
            "type": "single_choice",
            "options": [
                {"value": "none", "label": "Basic math only", "label_ar": "رياضيات أساسية فقط"},
                {"value": "some", "label": "Some statistics or college math", "label_ar": "بعض الإحصاء أو رياضيات جامعية"},
                {"value": "strong", "label": "Strong math/stats background", "label_ar": "خلفية قوية في الرياضيات"},
            ],
        },
        {
            "id": "data_goal",
            "question": "What area of data interests you?",
            "question_ar": "ما مجال البيانات الذي يهمك؟",
            "type": "single_choice",
            "options": [
                {"value": "analysis", "label": "Data Analysis & Visualization", "label_ar": "تحليل البيانات والتصور"},
                {"value": "ml", "label": "Machine Learning & AI", "label_ar": "التعلم الآلي والذكاء الاصطناعي"},
                {"value": "engineering", "label": "Data Engineering & Pipelines", "label_ar": "هندسة البيانات"},
                {"value": "general", "label": "All of the above", "label_ar": "كل ما سبق"},
            ],
        },
    ],
    "marketing": [
        {
            "id": "mkt_experience",
            "question": "Do you have any marketing experience?",
            "question_ar": "هل لديك خبرة في التسويق؟",
            "type": "single_choice",
            "options": [
                {"value": "none", "label": "No, completely new to marketing", "label_ar": "لا، جديد تماماً على التسويق"},
                {"value": "social", "label": "I manage social media (personal/small business)", "label_ar": "أدير وسائل التواصل الاجتماعي"},
                {"value": "professional", "label": "I work in marketing", "label_ar": "أعمل في التسويق"},
            ],
        },
        {
            "id": "mkt_focus",
            "question": "What marketing area interests you most?",
            "question_ar": "ما مجال التسويق الذي يهمك أكثر؟",
            "type": "single_choice",
            "options": [
                {"value": "social", "label": "Social Media Marketing", "label_ar": "التسويق عبر وسائل التواصل"},
                {"value": "content", "label": "Content Marketing & SEO", "label_ar": "التسويق بالمحتوى وSEO"},
                {"value": "email", "label": "Email Marketing & Automation", "label_ar": "التسويق بالبريد الإلكتروني"},
                {"value": "video", "label": "Video Marketing", "label_ar": "التسويق بالفيديو"},
                {"value": "all", "label": "Full digital marketing", "label_ar": "التسويق الرقمي الشامل"},
            ],
        },
    ],
    "business": [
        {
            "id": "biz_stage",
            "question": "Where are you in your business journey?",
            "question_ar": "أين أنت في رحلتك التجارية؟",
            "type": "single_choice",
            "options": [
                {"value": "idea", "label": "I have an idea but haven't started", "label_ar": "لدي فكرة لكن لم أبدأ"},
                {"value": "early", "label": "Early stage - building my first product", "label_ar": "مرحلة مبكرة - أبني منتجي الأول"},
                {"value": "growing", "label": "Growing - have customers, want to scale", "label_ar": "نمو - لدي عملاء وأريد التوسع"},
                {"value": "corporate", "label": "Corporate - want better business skills", "label_ar": "شركات - أريد مهارات أعمال أفضل"},
            ],
        },
    ],
    "design": [
        {
            "id": "design_tools",
            "question": "Which design tools have you used?",
            "question_ar": "ما أدوات التصميم التي استخدمتها؟",
            "type": "multi_choice",
            "options": [
                {"value": "none", "label": "None yet", "label_ar": "لا شيء بعد"},
                {"value": "figma", "label": "Figma", "label_ar": "Figma"},
                {"value": "photoshop", "label": "Photoshop/Illustrator", "label_ar": "Photoshop/Illustrator"},
                {"value": "canva", "label": "Canva", "label_ar": "Canva"},
                {"value": "sketch", "label": "Sketch/XD", "label_ar": "Sketch/XD"},
            ],
        },
        {
            "id": "design_focus",
            "question": "What type of design interests you?",
            "question_ar": "ما نوع التصميم الذي يهمك؟",
            "type": "single_choice",
            "options": [
                {"value": "ui", "label": "UI Design (interfaces and visuals)", "label_ar": "تصميم واجهات المستخدم"},
                {"value": "ux", "label": "UX Design (research and user flows)", "label_ar": "تصميم تجربة المستخدم"},
                {"value": "brand", "label": "Brand & Identity Design", "label_ar": "تصميم العلامة التجارية"},
                {"value": "all", "label": "All of the above", "label_ar": "كل ما سبق"},
            ],
        },
    ],
    "soft_skills": [
        {
            "id": "soft_focus",
            "question": "What soft skills do you want to develop?",
            "question_ar": "ما المهارات الشخصية التي تريد تطويرها؟",
            "type": "multi_choice",
            "options": [
                {"value": "communication", "label": "Communication & Presentation", "label_ar": "التواصل والعروض التقديمية"},
                {"value": "leadership", "label": "Leadership & Management", "label_ar": "القيادة والإدارة"},
                {"value": "negotiation", "label": "Negotiation & Sales", "label_ar": "التفاوض والمبيعات"},
                {"value": "time", "label": "Time Management & Productivity", "label_ar": "إدارة الوقت والإنتاجية"},
                {"value": "emotional", "label": "Emotional Intelligence", "label_ar": "الذكاء العاطفي"},
            ],
        },
    ],
    "freelancing": [
        {
            "id": "freelance_skill",
            "question": "What skill do you want to freelance with?",
            "question_ar": "ما المهارة التي تريد العمل الحر بها؟",
            "type": "single_choice",
            "options": [
                {"value": "programming", "label": "Programming & Development", "label_ar": "البرمجة والتطوير"},
                {"value": "design", "label": "Design", "label_ar": "التصميم"},
                {"value": "writing", "label": "Writing & Content", "label_ar": "الكتابة والمحتوى"},
                {"value": "marketing", "label": "Marketing", "label_ar": "التسويق"},
                {"value": "undecided", "label": "Not sure yet", "label_ar": "لست متأكداً بعد"},
            ],
        },
    ],
}

# Final question (always asked last)
FINAL_QUESTIONS = [
    {
        "id": "specific_topics",
        "question": "Any specific topics you'd like to learn? (optional)",
        "question_ar": "هل هناك مواضيع محددة تريد تعلمها؟ (اختياري)",
        "type": "text",
        "placeholder": "e.g., React, machine learning, public speaking...",
        "placeholder_ar": "مثل: React، التعلم الآلي، الخطابة...",
    },
]


def get_questions_for_user(responses: dict = None) -> list:
    """Return adaptive questions based on previous responses."""
    questions = list(BASE_QUESTIONS)

    if responses:
        domain = responses.get("domain_interest", "")
        if domain in DOMAIN_QUESTIONS:
            questions.extend(DOMAIN_QUESTIONS[domain])

    questions.extend(FINAL_QUESTIONS)
    return questions
