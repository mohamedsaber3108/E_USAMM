"""
Quiz Questions Data

Structured quiz questions for onboarding new users.
Supports adaptive questions based on domain selection.
"""


def get_quiz_questions(domain=None):
    """
    Returns quiz questions, optionally filtered by domain.

    Args:
        domain: Optional domain to get domain-specific questions

    Returns:
        List of question objects
    """
    # Base questions (shown to all users)
    base_questions = [
        {
            "id": "skill_level",
            "question": "What's your current skill level?",
            "question_ar": "ما هو مستواك الحالي؟",
            "type": "single_choice",
            "options": [
                {
                    "value": "beginner",
                    "label": "Beginner - Just starting out",
                    "label_ar": "مبتدئ - أبدأ من الصفر"
                },
                {
                    "value": "intermediate",
                    "label": "Intermediate - Some experience",
                    "label_ar": "متوسط - لدي بعض الخبرة"
                },
                {
                    "value": "advanced",
                    "label": "Advanced - Experienced professional",
                    "label_ar": "متقدم - محترف ذو خبرة"
                }
            ]
        },
        {
            "id": "experience",
            "question": "How did you gain your experience?",
            "question_ar": "كيف اكتسبت خبرتك؟",
            "type": "single_choice",
            "options": [
                {
                    "value": "none",
                    "label": "No prior experience",
                    "label_ar": "لا توجد خبرة سابقة"
                },
                {
                    "value": "self_taught",
                    "label": "Self-taught / Online learning",
                    "label_ar": "تعلم ذاتي / تعلم عبر الإنترنت"
                },
                {
                    "value": "academic",
                    "label": "University / Bootcamp",
                    "label_ar": "جامعة / معسكر تدريبي"
                },
                {
                    "value": "professional",
                    "label": "Professional work experience",
                    "label_ar": "خبرة عملية مهنية"
                }
            ]
        },
        {
            "id": "domain_interest",
            "question": "Which field interests you most?",
            "question_ar": "أي مجال يثير اهتمامك أكثر؟",
            "type": "single_choice",
            "options": [
                {
                    "value": "programming",
                    "label": "Programming & Software Development",
                    "label_ar": "البرمجة وتطوير البرمجيات"
                },
                {
                    "value": "data_science",
                    "label": "Data Science & AI",
                    "label_ar": "علم البيانات والذكاء الاصطناعي"
                },
                {
                    "value": "web_development",
                    "label": "Web Development",
                    "label_ar": "تطوير الويب"
                },
                {
                    "value": "mobile",
                    "label": "Mobile App Development",
                    "label_ar": "تطوير تطبيقات الجوال"
                },
                {
                    "value": "cybersecurity",
                    "label": "Cybersecurity",
                    "label_ar": "الأمن السيبراني"
                },
                {
                    "value": "cloud",
                    "label": "Cloud Computing & DevOps",
                    "label_ar": "الحوسبة السحابية وDevOps"
                },
                {
                    "value": "business",
                    "label": "Business & Marketing",
                    "label_ar": "الأعمال والتسويق"
                },
                {
                    "value": "design",
                    "label": "UI/UX Design",
                    "label_ar": "تصميم واجهات المستخدم"
                }
            ]
        },
        {
            "id": "goal",
            "question": "What's your main learning goal?",
            "question_ar": "ما هو هدفك الرئيسي من التعلم؟",
            "type": "single_choice",
            "options": [
                {
                    "value": "career_change",
                    "label": "Change my career path",
                    "label_ar": "تغيير مساري المهني"
                },
                {
                    "value": "skill_upgrade",
                    "label": "Upgrade my current skills",
                    "label_ar": "تطوير مهاراتي الحالية"
                },
                {
                    "value": "hobby",
                    "label": "Learn as a hobby",
                    "label_ar": "التعلم كهواية"
                },
                {
                    "value": "certification",
                    "label": "Get certified",
                    "label_ar": "الحصول على شهادة"
                },
                {
                    "value": "freelancing",
                    "label": "Start freelancing",
                    "label_ar": "بدء العمل الحر"
                },
                {
                    "value": "startup",
                    "label": "Build my own product",
                    "label_ar": "بناء منتجي الخاص"
                }
            ]
        },
        {
            "id": "hours_per_week",
            "question": "How many hours per week can you dedicate?",
            "question_ar": "كم ساعة أسبوعياً يمكنك تخصيصها؟",
            "type": "single_choice",
            "options": [
                {
                    "value": "3",
                    "label": "1-3 hours (casual pace)",
                    "label_ar": "1-3 ساعات (وتيرة هادئة)"
                },
                {
                    "value": "7",
                    "label": "5-7 hours (moderate pace)",
                    "label_ar": "5-7 ساعات (وتيرة معتدلة)"
                },
                {
                    "value": "15",
                    "label": "10-15 hours (intensive)",
                    "label_ar": "10-15 ساعة (مكثف)"
                },
                {
                    "value": "25",
                    "label": "20+ hours (full-time)",
                    "label_ar": "20+ ساعة (بدوام كامل)"
                }
            ]
        },
        {
            "id": "learning_style",
            "question": "How do you prefer to learn?",
            "question_ar": "كيف تفضل التعلم؟",
            "type": "single_choice",
            "options": [
                {
                    "value": "hands_on",
                    "label": "Hands-on projects & practice",
                    "label_ar": "مشاريع عملية وممارسة"
                },
                {
                    "value": "video",
                    "label": "Video lectures",
                    "label_ar": "محاضرات فيديو"
                },
                {
                    "value": "reading",
                    "label": "Reading & documentation",
                    "label_ar": "القراءة والتوثيق"
                },
                {
                    "value": "mixed",
                    "label": "Mix of everything",
                    "label_ar": "مزيج من كل شيء"
                }
            ]
        },
        {
            "id": "learning_pace",
            "question": "What learning pace suits you best?",
            "question_ar": "ما هي وتيرة التعلم المناسبة لك؟",
            "type": "single_choice",
            "options": [
                {
                    "value": "self_paced",
                    "label": "Self-paced - Learn at my own speed",
                    "label_ar": "وتيرة ذاتية - أتعلم بسرعتي الخاصة"
                },
                {
                    "value": "structured",
                    "label": "Structured - Follow a schedule",
                    "label_ar": "منظمة - أتبع جدول زمني"
                },
                {
                    "value": "intensive",
                    "label": "Intensive - Fast-track bootcamp style",
                    "label_ar": "مكثفة - نمط معسكر تدريبي سريع"
                }
            ]
        }
    ]

    # Domain-specific follow-up questions
    domain_questions = {
        "programming": [
            {
                "id": "specific_interests",
                "question": "Which programming areas interest you?",
                "question_ar": "ما هي مجالات البرمجة التي تهمك؟",
                "type": "multi_choice",
                "options": [
                    {"value": "python", "label": "Python", "label_ar": "بايثون"},
                    {"value": "javascript", "label": "JavaScript", "label_ar": "جافا سكريبت"},
                    {"value": "java", "label": "Java", "label_ar": "جافا"},
                    {"value": "cpp", "label": "C++", "label_ar": "سي ++"},
                    {"value": "algorithms", "label": "Algorithms & Data Structures", "label_ar": "الخوارزميات وهياكل البيانات"}
                ]
            }
        ],
        "web_development": [
            {
                "id": "specific_interests",
                "question": "What aspect of web development?",
                "question_ar": "ما جانب تطوير الويب؟",
                "type": "multi_choice",
                "options": [
                    {"value": "frontend", "label": "Frontend (React, Vue)", "label_ar": "الواجهة الأمامية (React, Vue)"},
                    {"value": "backend", "label": "Backend (Node, Django)", "label_ar": "الواجهة الخلفية (Node, Django)"},
                    {"value": "fullstack", "label": "Full-Stack", "label_ar": "Full-Stack"},
                    {"value": "ui", "label": "UI/UX", "label_ar": "واجهة المستخدم"}
                ]
            }
        ],
        "data_science": [
            {
                "id": "specific_interests",
                "question": "Which data science topics?",
                "question_ar": "ما مواضيع علم البيانات؟",
                "type": "multi_choice",
                "options": [
                    {"value": "ml", "label": "Machine Learning", "label_ar": "التعلم الآلي"},
                    {"value": "dl", "label": "Deep Learning", "label_ar": "التعلم العميق"},
                    {"value": "nlp", "label": "Natural Language Processing", "label_ar": "معالجة اللغة الطبيعية"},
                    {"value": "cv", "label": "Computer Vision", "label_ar": "رؤية الحاسوب"},
                    {"value": "analytics", "label": "Data Analytics", "label_ar": "تحليل البيانات"}
                ]
            }
        ]
    }

    questions = base_questions.copy()

    # Add domain-specific questions if domain provided
    if domain and domain in domain_questions:
        questions.extend(domain_questions[domain])

    return questions
