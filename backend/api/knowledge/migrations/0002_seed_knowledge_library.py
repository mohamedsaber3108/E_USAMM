"""
Seed the Knowledge Library with comprehensive open-source references,
source tags, collections per domain, and quality standards.
"""

from django.db import migrations


def seed_knowledge_library(apps, schema_editor):
    SourceTag = apps.get_model("knowledge", "SourceTag")
    SourceCollection = apps.get_model("knowledge", "SourceCollection")
    KnowledgeSource = apps.get_model("knowledge", "KnowledgeSource")
    QualityStandard = apps.get_model("knowledge", "QualityStandard")
    Domain = apps.get_model("courses", "Domain")

    # =========================================================================
    # 1. SOURCE TAGS
    # =========================================================================
    tags_data = [
        ("python", "Python", "بايثون"),
        ("javascript", "JavaScript", "جافاسكريبت"),
        ("machine-learning", "Machine Learning", "تعلم الآلة"),
        ("deep-learning", "Deep Learning", "التعلم العميق"),
        ("data-science", "Data Science", "علم البيانات"),
        ("web-development", "Web Development", "تطوير الويب"),
        ("cloud-computing", "Cloud Computing", "الحوسبة السحابية"),
        ("devops", "DevOps", "ديف أوبس"),
        ("cybersecurity", "Cybersecurity", "الأمن السيبراني"),
        ("blockchain", "Blockchain", "بلوكتشين"),
        ("mobile-development", "Mobile Development", "تطوير التطبيقات"),
        ("databases", "Databases", "قواعد البيانات"),
        ("algorithms", "Algorithms", "الخوارزميات"),
        ("ux-design", "UX Design", "تصميم تجربة المستخدم"),
        ("ui-design", "UI Design", "تصميم واجهة المستخدم"),
        ("digital-marketing", "Digital Marketing", "التسويق الرقمي"),
        ("seo", "SEO", "تحسين محركات البحث"),
        ("content-marketing", "Content Marketing", "تسويق المحتوى"),
        ("leadership", "Leadership", "القيادة"),
        ("communication", "Communication", "التواصل"),
        ("project-management", "Project Management", "إدارة المشاريع"),
        ("agile", "Agile", "أجايل"),
        ("startup", "Startup", "الشركات الناشئة"),
        ("finance", "Finance", "المالية"),
        ("productivity", "Productivity", "الإنتاجية"),
        ("ai-ethics", "AI Ethics", "أخلاقيات الذكاء الاصطناعي"),
        ("nlp", "NLP", "معالجة اللغة الطبيعية"),
        ("computer-vision", "Computer Vision", "الرؤية الحاسوبية"),
        ("api-design", "API Design", "تصميم واجهات البرمجة"),
        ("testing", "Testing", "الاختبار"),
        ("open-source", "Open Source", "مصدر مفتوح"),
        ("freelancing", "Freelancing", "العمل الحر"),
        ("personal-development", "Personal Development", "التطوير الشخصي"),
    ]

    tag_objects = {}
    for slug, name, name_ar in tags_data:
        tag, _ = SourceTag.objects.get_or_create(
            slug=slug, defaults={"name": name, "name_ar": name_ar}
        )
        tag_objects[slug] = tag

    # =========================================================================
    # 2. SOURCE COLLECTIONS (one per domain)
    # =========================================================================
    collections_data = {
        "ai-ml": ("AI & Machine Learning", "الذكاء الاصطناعي وتعلم الآلة", "Authoritative sources for AI, ML, deep learning, and neural networks"),
        "programming": ("Programming & Software Engineering", "البرمجة وهندسة البرمجيات", "Core programming references, language docs, and software engineering best practices"),
        "business": ("Business & Management", "الأعمال والإدارة", "Business strategy, management, operations, and organizational behavior"),
        "marketing": ("Marketing & Growth", "التسويق والنمو", "Digital marketing, SEO, analytics, growth hacking, and brand strategy"),
        "design": ("Design & UX", "التصميم وتجربة المستخدم", "UI/UX design, graphic design, design systems, and user research"),
        "data": ("Data Science & Analytics", "علم البيانات والتحليلات", "Statistics, data analysis, visualization, big data, and data engineering"),
        "cybersecurity": ("Cybersecurity & InfoSec", "الأمن السيبراني", "Network security, ethical hacking, cryptography, and compliance"),
        "soft-skills": ("Soft Skills & Communication", "المهارات الناعمة والتواصل", "Leadership, communication, teamwork, emotional intelligence"),
        "productivity": ("Productivity & Tools", "الإنتاجية والأدوات", "Time management, workflow optimization, productivity frameworks"),
        "entrepreneurship": ("Entrepreneurship & Startups", "ريادة الأعمال", "Startup methodology, fundraising, product-market fit, scaling"),
        "freelancing": ("Freelancing & Remote Work", "العمل الحر والعمل عن بعد", "Client management, pricing, proposals, remote collaboration"),
        "personal-dev": ("Personal Development", "التطوير الشخصي", "Growth mindset, habits, goal setting, career development"),
    }

    collection_objects = {}
    for domain_slug, (title, title_ar, desc) in collections_data.items():
        domain = Domain.objects.filter(slug=domain_slug).first()
        col, _ = SourceCollection.objects.get_or_create(
            slug=f"col-{domain_slug}",
            defaults={
                "title": title,
                "title_ar": title_ar,
                "description": desc,
                "domain": domain,
                "is_active": True,
            },
        )
        collection_objects[domain_slug] = col

    # =========================================================================
    # 3. KNOWLEDGE SOURCES — Comprehensive Library
    # =========================================================================
    sources_data = [
        # --- AI & MACHINE LEARNING ---
        {
            "title": "Deep Learning (Goodfellow, Bengio, Courville)",
            "title_ar": "التعلم العميق",
            "source_type": "book",
            "credibility": 5,
            "authors": "Ian Goodfellow, Yoshua Bengio, Aaron Courville",
            "publisher": "MIT Press",
            "isbn_doi": "978-0262035613",
            "url": "https://www.deeplearningbook.org/",
            "description": "The definitive textbook on deep learning, covering mathematical foundations, modern practical methods, and research perspectives.",
            "key_topics": ["deep-learning", "neural-networks", "machine-learning", "optimization", "generative-models"],
            "collection": "ai-ml",
            "tags": ["deep-learning", "machine-learning"],
        },
        {
            "title": "Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow",
            "title_ar": "تعلم الآلة العملي",
            "source_type": "book",
            "credibility": 4,
            "authors": "Aurelien Geron",
            "publisher": "O'Reilly Media",
            "isbn_doi": "978-1098125974",
            "url": "https://github.com/ageron/handson-ml3",
            "description": "Practical guide to ML with Python. Covers classification, regression, neural networks, and deployment.",
            "key_topics": ["machine-learning", "scikit-learn", "tensorflow", "keras", "python"],
            "collection": "ai-ml",
            "tags": ["machine-learning", "python"],
        },
        {
            "title": "Stanford CS229: Machine Learning (Andrew Ng)",
            "title_ar": "كورس ستانفورد في تعلم الآلة",
            "source_type": "course",
            "credibility": 5,
            "authors": "Andrew Ng",
            "publisher": "Stanford University",
            "url": "https://cs229.stanford.edu/",
            "description": "Stanford's flagship ML course covering supervised learning, unsupervised learning, and reinforcement learning.",
            "key_topics": ["machine-learning", "supervised-learning", "unsupervised-learning", "deep-learning"],
            "collection": "ai-ml",
            "tags": ["machine-learning"],
        },
        {
            "title": "Attention Is All You Need (Transformer Paper)",
            "title_ar": "الانتباه هو كل ما تحتاجه",
            "source_type": "paper",
            "credibility": 5,
            "authors": "Vaswani, Shazeer, Parmar, et al.",
            "publisher": "Google Brain / NeurIPS 2017",
            "isbn_doi": "10.48550/arXiv.1706.03762",
            "url": "https://arxiv.org/abs/1706.03762",
            "description": "The foundational paper introducing the Transformer architecture that powers GPT, BERT, and modern LLMs.",
            "key_topics": ["transformers", "attention-mechanism", "nlp", "deep-learning"],
            "collection": "ai-ml",
            "tags": ["deep-learning", "nlp"],
        },
        {
            "title": "PyTorch Documentation",
            "title_ar": "توثيق باي تورش",
            "source_type": "documentation",
            "credibility": 5,
            "authors": "Meta AI",
            "publisher": "PyTorch Foundation",
            "url": "https://pytorch.org/docs/stable/",
            "description": "Official PyTorch documentation — tensors, autograd, neural network modules, and deployment.",
            "key_topics": ["pytorch", "deep-learning", "neural-networks", "python"],
            "collection": "ai-ml",
            "tags": ["deep-learning", "python", "open-source"],
        },
        {
            "title": "Hugging Face Transformers Library",
            "title_ar": "مكتبة هجينج فيس للمحولات",
            "source_type": "documentation",
            "credibility": 4,
            "authors": "Hugging Face",
            "publisher": "Hugging Face",
            "url": "https://huggingface.co/docs/transformers",
            "description": "State-of-the-art NLP library. Pre-trained models for text classification, generation, translation, and more.",
            "key_topics": ["nlp", "transformers", "bert", "gpt", "text-generation"],
            "collection": "ai-ml",
            "tags": ["nlp", "deep-learning", "open-source"],
        },
        {
            "title": "AI Ethics Guidelines (EU HLEG)",
            "title_ar": "إرشادات أخلاقيات الذكاء الاصطناعي",
            "source_type": "standard",
            "credibility": 5,
            "authors": "EU High-Level Expert Group on AI",
            "publisher": "European Commission",
            "url": "https://digital-strategy.ec.europa.eu/en/library/ethics-guidelines-trustworthy-ai",
            "description": "Official EU ethics guidelines for trustworthy AI: human agency, robustness, privacy, transparency, fairness.",
            "key_topics": ["ai-ethics", "fairness", "transparency", "responsible-ai"],
            "collection": "ai-ml",
            "tags": ["ai-ethics"],
        },

        # --- PROGRAMMING ---
        {
            "title": "Clean Code: A Handbook of Agile Software Craftsmanship",
            "title_ar": "الكود النظيف",
            "source_type": "book",
            "credibility": 4,
            "authors": "Robert C. Martin",
            "publisher": "Prentice Hall",
            "isbn_doi": "978-0132350884",
            "url": "",
            "description": "Principles, patterns, and practices of writing clean, readable, maintainable code.",
            "key_topics": ["clean-code", "refactoring", "software-design", "best-practices"],
            "collection": "programming",
            "tags": ["algorithms"],
        },
        {
            "title": "Design Patterns: Elements of Reusable Object-Oriented Software",
            "title_ar": "أنماط التصميم",
            "source_type": "book",
            "credibility": 5,
            "authors": "Gamma, Helm, Johnson, Vlissides (Gang of Four)",
            "publisher": "Addison-Wesley",
            "isbn_doi": "978-0201633610",
            "url": "",
            "description": "The foundational design patterns catalog: creational, structural, and behavioral patterns.",
            "key_topics": ["design-patterns", "oop", "software-architecture", "reusability"],
            "collection": "programming",
            "tags": ["algorithms"],
        },
        {
            "title": "Python Official Documentation",
            "title_ar": "التوثيق الرسمي لبايثون",
            "source_type": "documentation",
            "credibility": 5,
            "authors": "Python Software Foundation",
            "publisher": "PSF",
            "url": "https://docs.python.org/3/",
            "description": "Official Python 3 documentation — language reference, standard library, tutorials.",
            "key_topics": ["python", "stdlib", "language-reference"],
            "collection": "programming",
            "tags": ["python", "open-source"],
        },
        {
            "title": "MDN Web Docs (Mozilla)",
            "title_ar": "توثيقات MDN للويب",
            "source_type": "documentation",
            "credibility": 5,
            "authors": "Mozilla Contributors",
            "publisher": "Mozilla Foundation",
            "url": "https://developer.mozilla.org/",
            "description": "The definitive reference for HTML, CSS, JavaScript, and Web APIs.",
            "key_topics": ["html", "css", "javascript", "web-apis", "accessibility"],
            "collection": "programming",
            "tags": ["javascript", "web-development", "open-source"],
        },
        {
            "title": "The Pragmatic Programmer",
            "title_ar": "المبرمج البراغماتي",
            "source_type": "book",
            "credibility": 4,
            "authors": "David Thomas, Andrew Hunt",
            "publisher": "Addison-Wesley",
            "isbn_doi": "978-0135957059",
            "url": "",
            "description": "Classic software development guide covering DRY, orthogonality, tracer bullets, and pragmatic philosophy.",
            "key_topics": ["software-engineering", "best-practices", "career", "craftsmanship"],
            "collection": "programming",
            "tags": ["algorithms"],
        },
        {
            "title": "React Official Documentation",
            "title_ar": "التوثيق الرسمي لريأكت",
            "source_type": "documentation",
            "credibility": 5,
            "authors": "Meta (Facebook)",
            "publisher": "Meta Open Source",
            "url": "https://react.dev/",
            "description": "Official React docs — components, hooks, state management, server components.",
            "key_topics": ["react", "frontend", "components", "hooks", "state-management"],
            "collection": "programming",
            "tags": ["javascript", "web-development", "open-source"],
        },
        {
            "title": "Django Documentation",
            "title_ar": "توثيق جانغو",
            "source_type": "documentation",
            "credibility": 5,
            "authors": "Django Software Foundation",
            "publisher": "DSF",
            "url": "https://docs.djangoproject.com/",
            "description": "Official Django framework docs — models, views, templates, REST framework, deployment.",
            "key_topics": ["django", "python", "web-framework", "orm", "rest-api"],
            "collection": "programming",
            "tags": ["python", "web-development", "open-source"],
        },
        {
            "title": "Introduction to Algorithms (CLRS)",
            "title_ar": "مقدمة في الخوارزميات",
            "source_type": "book",
            "credibility": 5,
            "authors": "Cormen, Leiserson, Rivest, Stein",
            "publisher": "MIT Press",
            "isbn_doi": "978-0262046305",
            "url": "",
            "description": "The gold standard algorithms textbook: sorting, graphs, dynamic programming, NP-completeness.",
            "key_topics": ["algorithms", "data-structures", "complexity", "graph-theory", "dynamic-programming"],
            "collection": "programming",
            "tags": ["algorithms"],
        },

        # --- DATA SCIENCE ---
        {
            "title": "Python for Data Analysis",
            "title_ar": "بايثون لتحليل البيانات",
            "source_type": "book",
            "credibility": 4,
            "authors": "Wes McKinney",
            "publisher": "O'Reilly Media",
            "isbn_doi": "978-1098104030",
            "url": "https://wesmckinney.com/book/",
            "description": "Pandas creator's guide to data wrangling, cleaning, visualization, and time series analysis.",
            "key_topics": ["pandas", "numpy", "data-analysis", "python", "visualization"],
            "collection": "data",
            "tags": ["data-science", "python"],
        },
        {
            "title": "Statistics Done Wrong",
            "title_ar": "الإحصاء بطريقة خاطئة",
            "source_type": "book",
            "credibility": 4,
            "authors": "Alex Reinhart",
            "publisher": "No Starch Press",
            "isbn_doi": "978-1593276201",
            "url": "https://www.statisticsdonewrong.com/",
            "description": "Common statistical mistakes in research: p-hacking, base rate fallacy, overfitting, and how to avoid them.",
            "key_topics": ["statistics", "p-values", "research-methods", "data-analysis"],
            "collection": "data",
            "tags": ["data-science"],
        },
        {
            "title": "Apache Spark Documentation",
            "title_ar": "توثيق أباتشي سبارك",
            "source_type": "documentation",
            "credibility": 5,
            "authors": "Apache Foundation",
            "publisher": "Apache",
            "url": "https://spark.apache.org/docs/latest/",
            "description": "Big data processing engine — RDDs, DataFrames, Spark SQL, MLlib, streaming.",
            "key_topics": ["big-data", "spark", "distributed-computing", "etl", "data-engineering"],
            "collection": "data",
            "tags": ["data-science", "open-source"],
        },

        # --- CYBERSECURITY ---
        {
            "title": "OWASP Top 10",
            "title_ar": "أهم 10 ثغرات OWASP",
            "source_type": "standard",
            "credibility": 5,
            "authors": "OWASP Foundation",
            "publisher": "OWASP",
            "url": "https://owasp.org/www-project-top-ten/",
            "description": "The most critical web application security risks: injection, broken auth, XSS, SSRF, etc.",
            "key_topics": ["web-security", "vulnerabilities", "injection", "xss", "authentication"],
            "collection": "cybersecurity",
            "tags": ["cybersecurity", "web-development"],
        },
        {
            "title": "NIST Cybersecurity Framework",
            "title_ar": "إطار NIST للأمن السيبراني",
            "source_type": "standard",
            "credibility": 5,
            "authors": "National Institute of Standards and Technology",
            "publisher": "NIST",
            "url": "https://www.nist.gov/cyberframework",
            "description": "Industry-standard framework: Identify, Protect, Detect, Respond, Recover.",
            "key_topics": ["security-framework", "risk-management", "compliance", "incident-response"],
            "collection": "cybersecurity",
            "tags": ["cybersecurity"],
        },
        {
            "title": "The Web Application Hacker's Handbook",
            "title_ar": "دليل مخترق تطبيقات الويب",
            "source_type": "book",
            "credibility": 4,
            "authors": "Dafydd Stuttard, Marcus Pinto",
            "publisher": "Wiley",
            "isbn_doi": "978-1118026472",
            "url": "",
            "description": "Comprehensive guide to finding and exploiting web application vulnerabilities.",
            "key_topics": ["penetration-testing", "web-security", "burp-suite", "exploitation"],
            "collection": "cybersecurity",
            "tags": ["cybersecurity"],
        },

        # --- DESIGN ---
        {
            "title": "Don't Make Me Think",
            "title_ar": "لا تجعلني أفكر",
            "source_type": "book",
            "credibility": 4,
            "authors": "Steve Krug",
            "publisher": "New Riders",
            "isbn_doi": "978-0321965516",
            "url": "",
            "description": "Classic UX book on web usability — intuitive navigation, visual hierarchy, and user testing.",
            "key_topics": ["usability", "web-design", "user-testing", "navigation"],
            "collection": "design",
            "tags": ["ux-design"],
        },
        {
            "title": "Material Design Guidelines (Google)",
            "title_ar": "إرشادات تصميم ماتيريال",
            "source_type": "standard",
            "credibility": 5,
            "authors": "Google",
            "publisher": "Google",
            "url": "https://m3.material.io/",
            "description": "Google's design system — components, tokens, typography, color, motion, and accessibility.",
            "key_topics": ["material-design", "design-system", "components", "accessibility"],
            "collection": "design",
            "tags": ["ui-design", "ux-design"],
        },
        {
            "title": "Nielsen Norman Group Research Articles",
            "title_ar": "مقالات مجموعة نيلسن نورمان",
            "source_type": "article",
            "credibility": 5,
            "authors": "Jakob Nielsen, Don Norman, et al.",
            "publisher": "Nielsen Norman Group",
            "url": "https://www.nngroup.com/articles/",
            "description": "Evidence-based UX research: heuristics, user testing methodologies, interaction patterns.",
            "key_topics": ["ux-research", "heuristics", "user-testing", "interaction-design"],
            "collection": "design",
            "tags": ["ux-design"],
        },

        # --- MARKETING ---
        {
            "title": "Google Search Central Documentation",
            "title_ar": "توثيق مركز بحث جوجل",
            "source_type": "documentation",
            "credibility": 5,
            "authors": "Google",
            "publisher": "Google",
            "url": "https://developers.google.com/search/docs",
            "description": "Official SEO documentation — crawling, indexing, structured data, Core Web Vitals.",
            "key_topics": ["seo", "search-engine", "structured-data", "core-web-vitals"],
            "collection": "marketing",
            "tags": ["seo", "digital-marketing"],
        },
        {
            "title": "HubSpot Marketing Blog & Academy",
            "title_ar": "مدونة وأكاديمية هاب سبوت",
            "source_type": "article",
            "credibility": 4,
            "authors": "HubSpot Team",
            "publisher": "HubSpot",
            "url": "https://blog.hubspot.com/marketing",
            "description": "Inbound marketing, content strategy, email marketing, social media, and marketing automation.",
            "key_topics": ["inbound-marketing", "content-strategy", "email-marketing", "automation"],
            "collection": "marketing",
            "tags": ["digital-marketing", "content-marketing"],
        },
        {
            "title": "Google Analytics Documentation",
            "title_ar": "توثيق جوجل أناليتكس",
            "source_type": "documentation",
            "credibility": 5,
            "authors": "Google",
            "publisher": "Google",
            "url": "https://developers.google.com/analytics",
            "description": "Web analytics — GA4 setup, events, conversions, audiences, reporting APIs.",
            "key_topics": ["analytics", "ga4", "conversion-tracking", "reporting"],
            "collection": "marketing",
            "tags": ["digital-marketing"],
        },

        # --- BUSINESS ---
        {
            "title": "The Lean Startup",
            "title_ar": "الشركة الناشئة الرشيقة",
            "source_type": "book",
            "credibility": 4,
            "authors": "Eric Ries",
            "publisher": "Crown Business",
            "isbn_doi": "978-0307887894",
            "url": "",
            "description": "Build-Measure-Learn methodology, MVPs, validated learning, and pivot strategies.",
            "key_topics": ["lean-startup", "mvp", "validated-learning", "pivot", "innovation"],
            "collection": "entrepreneurship",
            "tags": ["startup"],
        },
        {
            "title": "Harvard Business Review",
            "title_ar": "هارفارد بزنس ريفيو",
            "source_type": "article",
            "credibility": 5,
            "authors": "Various",
            "publisher": "Harvard Business Publishing",
            "url": "https://hbr.org/",
            "description": "Premier business publication — strategy, leadership, innovation, operations, and management research.",
            "key_topics": ["strategy", "leadership", "management", "innovation", "operations"],
            "collection": "business",
            "tags": ["leadership", "project-management"],
        },
        {
            "title": "Business Model Generation",
            "title_ar": "توليد نماذج الأعمال",
            "source_type": "book",
            "credibility": 4,
            "authors": "Alexander Osterwalder, Yves Pigneur",
            "publisher": "Wiley",
            "isbn_doi": "978-0470876411",
            "url": "",
            "description": "Business Model Canvas framework — value propositions, customer segments, revenue streams.",
            "key_topics": ["business-model", "canvas", "value-proposition", "strategy"],
            "collection": "business",
            "tags": ["startup", "finance"],
        },

        # --- SOFT SKILLS ---
        {
            "title": "Crucial Conversations",
            "title_ar": "المحادثات الحاسمة",
            "source_type": "book",
            "credibility": 4,
            "authors": "Patterson, Grenny, McMillan, Switzler",
            "publisher": "McGraw-Hill",
            "isbn_doi": "978-1260474183",
            "url": "",
            "description": "Tools for handling high-stakes conversations — mutual purpose, safety, and dialogue skills.",
            "key_topics": ["communication", "difficult-conversations", "conflict-resolution", "influence"],
            "collection": "soft-skills",
            "tags": ["communication", "leadership"],
        },
        {
            "title": "Emotional Intelligence 2.0",
            "title_ar": "الذكاء العاطفي 2.0",
            "source_type": "book",
            "credibility": 4,
            "authors": "Travis Bradberry, Jean Greaves",
            "publisher": "TalentSmart",
            "isbn_doi": "978-0974320625",
            "url": "",
            "description": "Practical EQ framework — self-awareness, self-management, social awareness, relationship management.",
            "key_topics": ["emotional-intelligence", "self-awareness", "empathy", "social-skills"],
            "collection": "soft-skills",
            "tags": ["communication", "personal-development"],
        },

        # --- PRODUCTIVITY ---
        {
            "title": "Getting Things Done (GTD)",
            "title_ar": "إنجاز المهام",
            "source_type": "book",
            "credibility": 4,
            "authors": "David Allen",
            "publisher": "Penguin",
            "isbn_doi": "978-0143126560",
            "url": "",
            "description": "The GTD methodology — capture, clarify, organize, reflect, engage. Stress-free productivity system.",
            "key_topics": ["gtd", "time-management", "task-management", "workflow", "organization"],
            "collection": "productivity",
            "tags": ["productivity"],
        },
        {
            "title": "Atomic Habits",
            "title_ar": "العادات الذرية",
            "source_type": "book",
            "credibility": 4,
            "authors": "James Clear",
            "publisher": "Avery",
            "isbn_doi": "978-0735211292",
            "url": "https://jamesclear.com/atomic-habits",
            "description": "Evidence-based habit formation: cue, craving, response, reward. 1% improvements compound.",
            "key_topics": ["habits", "behavior-change", "compound-growth", "systems-thinking"],
            "collection": "productivity",
            "tags": ["productivity", "personal-development"],
        },

        # --- ENTREPRENEURSHIP ---
        {
            "title": "Zero to One",
            "title_ar": "من صفر إلى واحد",
            "source_type": "book",
            "credibility": 4,
            "authors": "Peter Thiel, Blake Masters",
            "publisher": "Crown Business",
            "isbn_doi": "978-0804139298",
            "url": "",
            "description": "Contrarian startup thinking — monopoly vs competition, definite optimism, and building the future.",
            "key_topics": ["startups", "monopoly", "innovation", "venture-capital", "competition"],
            "collection": "entrepreneurship",
            "tags": ["startup", "finance"],
        },
        {
            "title": "Y Combinator Startup School",
            "title_ar": "مدرسة الشركات الناشئة Y Combinator",
            "source_type": "course",
            "credibility": 5,
            "authors": "Y Combinator Partners",
            "publisher": "Y Combinator",
            "url": "https://www.startupschool.org/",
            "description": "Free startup education — idea validation, MVP building, fundraising, growth, and hiring.",
            "key_topics": ["startup", "fundraising", "growth", "mvp", "product-market-fit"],
            "collection": "entrepreneurship",
            "tags": ["startup"],
        },

        # --- FREELANCING ---
        {
            "title": "The Freelancer's Bible",
            "title_ar": "كتاب المستقل المقدس",
            "source_type": "book",
            "credibility": 3,
            "authors": "Sara Horowitz",
            "publisher": "Workman Publishing",
            "isbn_doi": "978-0761164883",
            "url": "",
            "description": "Complete guide to freelancing — finding clients, pricing, contracts, taxes, and building a business.",
            "key_topics": ["freelancing", "client-management", "pricing", "contracts", "business"],
            "collection": "freelancing",
            "tags": ["freelancing"],
        },

        # --- PERSONAL DEVELOPMENT ---
        {
            "title": "Mindset: The New Psychology of Success",
            "title_ar": "العقلية: علم النفس الجديد للنجاح",
            "source_type": "book",
            "credibility": 4,
            "authors": "Carol S. Dweck",
            "publisher": "Ballantine Books",
            "isbn_doi": "978-0345472328",
            "url": "",
            "description": "Fixed vs growth mindset research — how beliefs about ability shape achievement and resilience.",
            "key_topics": ["growth-mindset", "psychology", "motivation", "learning", "resilience"],
            "collection": "personal-dev",
            "tags": ["personal-development"],
        },

        # --- CLOUD & DEVOPS ---
        {
            "title": "AWS Well-Architected Framework",
            "title_ar": "إطار AWS المهندس بشكل جيد",
            "source_type": "standard",
            "credibility": 5,
            "authors": "Amazon Web Services",
            "publisher": "AWS",
            "url": "https://aws.amazon.com/architecture/well-architected/",
            "description": "Cloud architecture best practices — operational excellence, security, reliability, performance, cost.",
            "key_topics": ["aws", "cloud-architecture", "scalability", "security", "cost-optimization"],
            "collection": "programming",
            "tags": ["cloud-computing", "devops"],
        },
        {
            "title": "Kubernetes Documentation",
            "title_ar": "توثيق كوبرنيتيس",
            "source_type": "documentation",
            "credibility": 5,
            "authors": "CNCF",
            "publisher": "Cloud Native Computing Foundation",
            "url": "https://kubernetes.io/docs/",
            "description": "Container orchestration — pods, services, deployments, scaling, and cluster management.",
            "key_topics": ["kubernetes", "containers", "orchestration", "microservices", "devops"],
            "collection": "programming",
            "tags": ["devops", "cloud-computing", "open-source"],
        },
        {
            "title": "Git Official Documentation",
            "title_ar": "التوثيق الرسمي لجيت",
            "source_type": "documentation",
            "credibility": 5,
            "authors": "Git Community",
            "publisher": "Git SCM",
            "url": "https://git-scm.com/doc",
            "description": "Version control fundamentals — branching, merging, rebasing, workflows, and internals.",
            "key_topics": ["git", "version-control", "branching", "collaboration"],
            "collection": "programming",
            "tags": ["devops", "open-source"],
        },
    ]

    for src_data in sources_data:
        tags_list = src_data.pop("tags", [])
        collection_key = src_data.pop("collection", None)

        src_data["collection"] = collection_objects.get(collection_key)
        src_data["is_active"] = True
        src_data["language"] = "en"

        source, created = KnowledgeSource.objects.get_or_create(
            title=src_data["title"],
            defaults=src_data,
        )
        if created and tags_list:
            tag_ids = [tag_objects[t].id for t in tags_list if t in tag_objects]
            if tag_ids:
                source.tags.set(tag_ids)

    # =========================================================================
    # 4. QUALITY STANDARDS (per domain)
    # =========================================================================
    standards_data = {
        "ai-ml": {"min_sources": 5, "min_score": 75, "min_cards": 35, "min_outcomes": 6, "peer_review": True, "max_temp": 0.7},
        "programming": {"min_sources": 4, "min_score": 70, "min_cards": 30, "min_outcomes": 5, "peer_review": False, "max_temp": 0.8},
        "business": {"min_sources": 3, "min_score": 70, "min_cards": 25, "min_outcomes": 5, "peer_review": False, "max_temp": 0.8},
        "marketing": {"min_sources": 3, "min_score": 70, "min_cards": 25, "min_outcomes": 5, "peer_review": False, "max_temp": 0.8},
        "design": {"min_sources": 3, "min_score": 70, "min_cards": 25, "min_outcomes": 5, "peer_review": False, "max_temp": 0.8},
        "data": {"min_sources": 5, "min_score": 75, "min_cards": 30, "min_outcomes": 6, "peer_review": True, "max_temp": 0.7},
        "cybersecurity": {"min_sources": 5, "min_score": 80, "min_cards": 30, "min_outcomes": 6, "peer_review": True, "max_temp": 0.6},
        "soft-skills": {"min_sources": 2, "min_score": 65, "min_cards": 20, "min_outcomes": 4, "peer_review": False, "max_temp": 0.85},
        "productivity": {"min_sources": 2, "min_score": 65, "min_cards": 20, "min_outcomes": 4, "peer_review": False, "max_temp": 0.85},
        "entrepreneurship": {"min_sources": 3, "min_score": 70, "min_cards": 25, "min_outcomes": 5, "peer_review": False, "max_temp": 0.8},
        "freelancing": {"min_sources": 2, "min_score": 65, "min_cards": 20, "min_outcomes": 4, "peer_review": False, "max_temp": 0.85},
        "personal-dev": {"min_sources": 2, "min_score": 65, "min_cards": 20, "min_outcomes": 4, "peer_review": False, "max_temp": 0.85},
    }

    for domain_slug, std in standards_data.items():
        domain = Domain.objects.filter(slug=domain_slug).first()
        if domain:
            QualityStandard.objects.get_or_create(
                domain=domain,
                defaults={
                    "min_sources_per_course": std["min_sources"],
                    "min_sources_per_card": 0,
                    "min_quality_score": std["min_score"],
                    "min_cards_per_course": std["min_cards"],
                    "min_learning_outcomes": std["min_outcomes"],
                    "require_peer_review": std["peer_review"],
                    "max_ai_temperature": std["max_temp"],
                },
            )


def reverse_seed(apps, schema_editor):
    # Don't delete on reverse — data is valuable
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("knowledge", "0001_initial"),
        ("courses", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_knowledge_library, reverse_seed),
    ]
