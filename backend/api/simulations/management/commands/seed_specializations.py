from django.core.management.base import BaseCommand
from api.simulations.models import DomainSpecialization
from api.courses.models import Domain

class Command(BaseCommand):
    help = 'Seed domain specializations for all domains'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Seeding Domain Specializations...'))

        specializations_data = {
            'marketing': [
                {
                    'name': 'Performance Marketing',
                    'name_ar': 'التسويق الأدائي',
                    'description': 'Paid advertising, conversion optimization, ROI analysis, and growth metrics',
                    'description_ar': 'الإعلانات المدفوعة، تحسين التحويل، تحليل العائد على الاستثمار، ومقاييس النمو',
                    'icon': 'TrendingUp',
                    'color_hex': '#10B981'
                },
                {
                    'name': 'Content Marketing',
                    'name_ar': 'تسويق المحتوى',
                    'description': 'Blogging, SEO, copywriting, content strategy, and storytelling',
                    'description_ar': 'التدوين، تحسين محركات البحث، كتابة المحتوى، استراتيجية المحتوى، وسرد القصص',
                    'icon': 'FileText',
                    'color_hex': '#3B82F6'
                },
                {
                    'name': 'Social Media Marketing',
                    'name_ar': 'التسويق عبر وسائل التواصل',
                    'description': 'Community management, influencer partnerships, and platform strategy',
                    'description_ar': 'إدارة المجتمع، شراكات المؤثرين، واستراتيجية المنصات',
                    'icon': 'Users',
                    'color_hex': '#8B5CF6'
                },
                {
                    'name': 'Email Marketing',
                    'name_ar': 'التسويق عبر البريد الإلكتروني',
                    'description': 'Email automation, segmentation, campaigns, and list building',
                    'description_ar': 'أتمتة البريد الإلكتروني، التقسيم، الحملات، وبناء القوائم',
                    'icon': 'Mail',
                    'color_hex': '#EF4444'
                },
                {
                    'name': 'Brand Strategy',
                    'name_ar': 'استراتيجية العلامة التجارية',
                    'description': 'Brand positioning, messaging, identity, and competitive differentiation',
                    'description_ar': 'تحديد موقع العلامة التجارية، الرسائل، الهوية، والتميز التنافسي',
                    'icon': 'Award',
                    'color_hex': '#F59E0B'
                },
                {
                    'name': 'Marketing Analytics',
                    'name_ar': 'تحليلات التسويق',
                    'description': 'Attribution modeling, dashboard creation, reporting, and KPI tracking',
                    'description_ar': 'نمذجة الإسناد، إنشاء لوحات المعلومات، التقارير، وتتبع مؤشرات الأداء',
                    'icon': 'BarChart',
                    'color_hex': '#06B6D4'
                },
                {
                    'name': 'Growth Marketing',
                    'name_ar': 'تسويق النمو',
                    'description': 'Growth hacking, viral loops, retention strategies, and experiments',
                    'description_ar': 'اختراق النمو، حلقات الانتشار، استراتيجيات الاحتفاظ، والتجارب',
                    'icon': 'Rocket',
                    'color_hex': '#EC4899'
                },
            ],
            'ai-ml': [
                {
                    'name': 'Prompt Engineering',
                    'name_ar': 'هندسة الأوامر',
                    'description': 'LLM optimization, chain-of-thought prompting, and few-shot learning',
                    'description_ar': 'تحسين نماذج اللغة، الأوامر المتسلسلة، والتعلم القليل',
                    'icon': 'MessageSquare',
                    'color_hex': '#8B5CF6'
                },
                {
                    'name': 'Model Training',
                    'name_ar': 'تدريب النماذج',
                    'description': 'Fine-tuning, dataset preparation, hyperparameter optimization',
                    'description_ar': 'الضبط الدقيق، إعداد مجموعات البيانات، تحسين المعاملات',
                    'icon': 'Cpu',
                    'color_hex': '#3B82F6'
                },
                {
                    'name': 'MLOps',
                    'name_ar': 'عمليات التعلم الآلي',
                    'description': 'Model deployment, monitoring, CI/CD for ML, and infrastructure',
                    'description_ar': 'نشر النماذج، المراقبة، التكامل المستمر للتعلم الآلي، والبنية التحتية',
                    'icon': 'Server',
                    'color_hex': '#10B981'
                },
                {
                    'name': 'Computer Vision',
                    'name_ar': 'رؤية الكمبيوتر',
                    'description': 'Image recognition, object detection, segmentation, and tracking',
                    'description_ar': 'التعرف على الصور، اكتشاف الأشياء، التقسيم، والتتبع',
                    'icon': 'Eye',
                    'color_hex': '#F59E0B'
                },
                {
                    'name': 'Natural Language Processing',
                    'name_ar': 'معالجة اللغة الطبيعية',
                    'description': 'Text classification, sentiment analysis, NER, and text generation',
                    'description_ar': 'تصنيف النصوص، تحليل المشاعر، استخلاص الكيانات، وتوليد النصوص',
                    'icon': 'Type',
                    'color_hex': '#06B6D4'
                },
            ],
            'programming': [
                {
                    'name': 'Backend Development',
                    'name_ar': 'تطوير الخلفية',
                    'description': 'API design, database architecture, authentication, and server optimization',
                    'description_ar': 'تصميم واجهات برمجة التطبيقات، بنية قواعد البيانات، المصادقة، وتحسين الخوادم',
                    'icon': 'Server',
                    'color_hex': '#10B981'
                },
                {
                    'name': 'Frontend Development',
                    'name_ar': 'تطوير الواجهات',
                    'description': 'React, Vue, state management, UI components, and responsive design',
                    'description_ar': 'React، Vue، إدارة الحالة، مكونات واجهة المستخدم، والتصميم المتجاوب',
                    'icon': 'Layout',
                    'color_hex': '#3B82F6'
                },
                {
                    'name': 'DevOps',
                    'name_ar': 'عمليات التطوير',
                    'description': 'CI/CD, containerization, infrastructure as code, and monitoring',
                    'description_ar': 'التكامل والنشر المستمر، الحاويات، البنية التحتية كرمز، والمراقبة',
                    'icon': 'GitBranch',
                    'color_hex': '#8B5CF6'
                },
                {
                    'name': 'Mobile Development',
                    'name_ar': 'تطوير الجوال',
                    'description': 'iOS, Android, React Native, Flutter, and cross-platform development',
                    'description_ar': 'iOS، Android، React Native، Flutter، والتطوير متعدد المنصات',
                    'icon': 'Smartphone',
                    'color_hex': '#EC4899'
                },
                {
                    'name': 'Full-Stack Engineering',
                    'name_ar': 'الهندسة الكاملة',
                    'description': 'End-to-end feature development, system design, and architecture',
                    'description_ar': 'تطوير الميزات من البداية إلى النهاية، تصميم النظام، والبنية المعمارية',
                    'icon': 'Code',
                    'color_hex': '#F59E0B'
                },
            ],
            'data': [
                {
                    'name': 'Data Analysis',
                    'name_ar': 'تحليل البيانات',
                    'description': 'SQL, Python, data visualization, and exploratory analysis',
                    'description_ar': 'SQL، Python، تصور البيانات، والتحليل الاستكشافي',
                    'icon': 'BarChart',
                    'color_hex': '#3B82F6'
                },
                {
                    'name': 'Business Intelligence',
                    'name_ar': 'ذكاء الأعمال',
                    'description': 'Dashboard creation, reporting, KPI tracking, and metric definition',
                    'description_ar': 'إنشاء لوحات المعلومات، التقارير، تتبع مؤشرات الأداء، وتعريف المقاييس',
                    'icon': 'TrendingUp',
                    'color_hex': '#10B981'
                },
                {
                    'name': 'Data Engineering',
                    'name_ar': 'هندسة البيانات',
                    'description': 'ETL pipelines, data warehousing, big data, and data quality',
                    'description_ar': 'خطوط ETL، تخزين البيانات، البيانات الضخمة، وجودة البيانات',
                    'icon': 'Database',
                    'color_hex': '#8B5CF6'
                },
                {
                    'name': 'Data Science',
                    'name_ar': 'علم البيانات',
                    'description': 'Statistical modeling, machine learning, predictions, and experiments',
                    'description_ar': 'النمذجة الإحصائية، التعلم الآلي، التنبؤات، والتجارب',
                    'icon': 'Brain',
                    'color_hex': '#EC4899'
                },
                {
                    'name': 'Data Storytelling',
                    'name_ar': 'سرد قصص البيانات',
                    'description': 'Narrative creation, presentation skills, insight communication',
                    'description_ar': 'إنشاء الروايات، مهارات العرض، وتوصيل الرؤى',
                    'icon': 'MessageCircle',
                    'color_hex': '#F59E0B'
                },
            ],
            'cybersecurity': [
                {
                    'name': 'Incident Response',
                    'name_ar': 'الاستجابة للحوادث',
                    'description': 'Breach containment, forensic analysis, recovery, and post-mortem',
                    'description_ar': 'احتواء الاختراقات، التحليل الجنائي، الاسترداد، وما بعد الحادث',
                    'icon': 'Shield',
                    'color_hex': '#EF4444'
                },
                {
                    'name': 'Penetration Testing',
                    'name_ar': 'اختبار الاختراق',
                    'description': 'Vulnerability discovery, exploitation, ethical hacking, and reporting',
                    'description_ar': 'اكتشاف الثغرات، الاستغلال، القرصنة الأخلاقية، وإعداد التقارير',
                    'icon': 'Key',
                    'color_hex': '#8B5CF6'
                },
                {
                    'name': 'Security Audit',
                    'name_ar': 'التدقيق الأمني',
                    'description': 'Code review, architecture assessment, compliance verification',
                    'description_ar': 'مراجعة الكود، تقييم البنية، والتحقق من الامتثال',
                    'icon': 'FileCheck',
                    'color_hex': '#3B82F6'
                },
                {
                    'name': 'Threat Hunting',
                    'name_ar': 'اصطياد التهديدات',
                    'description': 'Proactive detection, investigation, threat intelligence, and analysis',
                    'description_ar': 'الكشف الاستباقي، التحقيق، معلومات التهديدات، والتحليل',
                    'icon': 'Search',
                    'color_hex': '#10B981'
                },
                {
                    'name': 'Compliance & Governance',
                    'name_ar': 'الامتثال والحوكمة',
                    'description': 'GDPR, SOC 2, ISO 27001, security policies, and risk management',
                    'description_ar': 'GDPR، SOC 2، ISO 27001، السياسات الأمنية، وإدارة المخاطر',
                    'icon': 'FileText',
                    'color_hex': '#F59E0B'
                },
            ],
            'soft-skills': [
                {
                    'name': 'Leadership',
                    'name_ar': 'القيادة',
                    'description': 'Team management, vision setting, delegation, and mentorship',
                    'description_ar': 'إدارة الفريق، وضع الرؤية، التفويض، والإرشاد',
                    'icon': 'Users',
                    'color_hex': '#8B5CF6'
                },
                {
                    'name': 'Negotiation',
                    'name_ar': 'التفاوض',
                    'description': 'Contract negotiation, salary discussions, conflict resolution, win-win',
                    'description_ar': 'التفاوض على العقود، مناقشات الرواتب، حل النزاعات، والمنفعة المتبادلة',
                    'icon': 'Handshake',
                    'color_hex': '#10B981'
                },
                {
                    'name': 'Communication',
                    'name_ar': 'التواصل',
                    'description': 'Presentations, technical writing, persuasion, and active listening',
                    'description_ar': 'العروض التقديمية، الكتابة التقنية، الإقناع، والاستماع الفعال',
                    'icon': 'MessageSquare',
                    'color_hex': '#3B82F6'
                },
                {
                    'name': 'Conflict Resolution',
                    'name_ar': 'حل النزاعات',
                    'description': 'Mediation, de-escalation, team dynamics, and difficult conversations',
                    'description_ar': 'الوساطة، التهدئة، ديناميكيات الفريق، والمحادثات الصعبة',
                    'icon': 'UserCheck',
                    'color_hex': '#EF4444'
                },
                {
                    'name': 'Time Management',
                    'name_ar': 'إدارة الوقت',
                    'description': 'Prioritization, deep work, boundaries, and productivity systems',
                    'description_ar': 'تحديد الأولويات، العمل العميق، الحدود، وأنظمة الإنتاجية',
                    'icon': 'Clock',
                    'color_hex': '#F59E0B'
                },
                {
                    'name': 'Emotional Intelligence',
                    'name_ar': 'الذكاء العاطفي',
                    'description': 'Self-awareness, empathy, social skills, and relationship management',
                    'description_ar': 'الوعي الذاتي، التعاطف، المهارات الاجتماعية، وإدارة العلاقات',
                    'icon': 'Heart',
                    'color_hex': '#EC4899'
                },
            ],
            'business': [
                {
                    'name': 'Strategy Consulting',
                    'name_ar': 'الاستشارات الاستراتيجية',
                    'description': 'Case interviews, business frameworks, problem solving, market analysis',
                    'description_ar': 'مقابلات الحالة، أطر العمل التجارية، حل المشكلات، وتحليل السوق',
                    'icon': 'Briefcase',
                    'color_hex': '#3B82F6'
                },
                {
                    'name': 'Entrepreneurship',
                    'name_ar': 'ريادة الأعمال',
                    'description': 'Startup creation, fundraising, pivoting, and growth strategies',
                    'description_ar': 'إنشاء الشركات الناشئة، جمع التمويل، التحول، واستراتيجيات النمو',
                    'icon': 'Rocket',
                    'color_hex': '#EC4899'
                },
                {
                    'name': 'Operations Management',
                    'name_ar': 'إدارة العمليات',
                    'description': 'Process optimization, supply chain, efficiency, and quality control',
                    'description_ar': 'تحسين العمليات، سلسلة التوريد، الكفاءة، ومراقبة الجودة',
                    'icon': 'Settings',
                    'color_hex': '#10B981'
                },
                {
                    'name': 'Financial Planning',
                    'name_ar': 'التخطيط المالي',
                    'description': 'Budgeting, forecasting, investment analysis, and financial modeling',
                    'description_ar': 'إعداد الموازنة، التنبؤ، تحليل الاستثمار، والنمذجة المالية',
                    'icon': 'DollarSign',
                    'color_hex': '#F59E0B'
                },
                {
                    'name': 'Business Development',
                    'name_ar': 'تطوير الأعمال',
                    'description': 'Partnership creation, sales strategy, deal negotiation, market expansion',
                    'description_ar': 'إنشاء الشراكات، استراتيجية المبيعات، التفاوض على الصفقات، وتوسيع السوق',
                    'icon': 'TrendingUp',
                    'color_hex': '#8B5CF6'
                },
            ],
            'design': [
                {
                    'name': 'User Research',
                    'name_ar': 'بحث المستخدم',
                    'description': 'User interviews, surveys, personas, journey mapping, and usability testing',
                    'description_ar': 'مقابلات المستخدمين، الاستطلاعات، الشخصيات، رسم خرائط الرحلة، واختبار سهولة الاستخدام',
                    'icon': 'Users',
                    'color_hex': '#3B82F6'
                },
                {
                    'name': 'Interaction Design',
                    'name_ar': 'تصميم التفاعل',
                    'description': 'User flows, wireframes, prototypes, micro-interactions, and animations',
                    'description_ar': 'تدفقات المستخدم، الإطارات السلكية، النماذج الأولية، التفاعلات الصغيرة، والرسوم المتحركة',
                    'icon': 'MousePointer',
                    'color_hex': '#8B5CF6'
                },
                {
                    'name': 'Visual Design',
                    'name_ar': 'التصميم البصري',
                    'description': 'UI design, branding, design systems, typography, and color theory',
                    'description_ar': 'تصميم واجهة المستخدم، العلامة التجارية، أنظمة التصميم، الطباعة، ونظرية الألوان',
                    'icon': 'Palette',
                    'color_hex': '#EC4899'
                },
                {
                    'name': 'Usability Testing',
                    'name_ar': 'اختبار سهولة الاستخدام',
                    'description': 'A/B testing, user testing, heatmaps, analytics, and optimization',
                    'description_ar': 'اختبار A/B، اختبار المستخدم، خرائط الحرارة، التحليلات، والتحسين',
                    'icon': 'Target',
                    'color_hex': '#10B981'
                },
                {
                    'name': 'Accessibility',
                    'name_ar': 'إمكانية الوصول',
                    'description': 'WCAG standards, inclusive design, screen reader optimization, and compliance',
                    'description_ar': 'معايير WCAG، التصميم الشامل، تحسين قارئ الشاشة، والامتثال',
                    'icon': 'Eye',
                    'color_hex': '#F59E0B'
                },
            ],
            'product': [
                {
                    'name': 'Product Discovery',
                    'name_ar': 'اكتشاف المنتج',
                    'description': 'User needs research, market analysis, opportunity assessment, validation',
                    'description_ar': 'بحث احتياجات المستخدم، تحليل السوق، تقييم الفرص، والتحقق',
                    'icon': 'Compass',
                    'color_hex': '#3B82F6'
                },
                {
                    'name': 'Prioritization',
                    'name_ar': 'تحديد الأولويات',
                    'description': 'ICE, RICE, Kano model, roadmap planning, and trade-off analysis',
                    'description_ar': 'ICE، RICE، نموذج كانو، تخطيط خارطة الطريق، وتحليل المقايضات',
                    'icon': 'List',
                    'color_hex': '#10B981'
                },
                {
                    'name': 'Feature Specification',
                    'name_ar': 'مواصفات الميزة',
                    'description': 'PRDs, user stories, acceptance criteria, requirements documentation',
                    'description_ar': 'وثائق متطلبات المنتج، قصص المستخدم، معايير القبول، وتوثيق المتطلبات',
                    'icon': 'FileText',
                    'color_hex': '#8B5CF6'
                },
                {
                    'name': 'Stakeholder Management',
                    'name_ar': 'إدارة أصحاب المصلحة',
                    'description': 'Communication, alignment, buy-in, expectation management, and influence',
                    'description_ar': 'التواصل، المواءمة، الموافقة، إدارة التوقعات، والتأثير',
                    'icon': 'Users',
                    'color_hex': '#EC4899'
                },
                {
                    'name': 'Product Analytics',
                    'name_ar': 'تحليلات المنتج',
                    'description': 'Funnel analysis, cohort analysis, product KPIs, metrics definition',
                    'description_ar': 'تحليل القمع، تحليل الفوج، مؤشرات أداء المنتج، وتعريف المقاييس',
                    'icon': 'BarChart',
                    'color_hex': '#F59E0B'
                },
            ],
            'marketing': [
                {
                    'name': 'SEO & SEM',
                    'name_ar': 'تحسين محركات البحث والتسويق عبر محركات البحث',
                    'description': 'Search engine optimization, paid search marketing, keyword research, SERP analysis',
                    'description_ar': 'تحسين محركات البحث، التسويق المدفوع عبر البحث، بحث الكلمات المفتاحية، وتحليل نتائج البحث',
                    'icon': 'Search',
                    'color_hex': '#8B5CF6'
                },
            ],
            'programming': [
                {
                    'name': 'Cloud Architecture',
                    'name_ar': 'هندسة السحابة',
                    'description': 'Cloud infrastructure design, AWS/Azure/GCP, serverless, microservices, scalability',
                    'description_ar': 'تصميم البنية التحتية السحابية، AWS/Azure/GCP، بدون خادم، الخدمات الميكروية، وقابلية التوسع',
                    'icon': 'Cloud',
                    'color_hex': '#06B6D4'
                },
            ],
        }

        created_count = 0
        updated_count = 0

        for domain_slug, specializations in specializations_data.items():
            try:
                domain = Domain.objects.get(slug=domain_slug)
                self.stdout.write(f"\n{domain.name} ({domain_slug}):")

                for i, spec_data in enumerate(specializations):
                    slug = f"{domain_slug}-{spec_data['name'].lower().replace(' ', '-').replace('&', 'and')}"

                    spec, created = DomainSpecialization.objects.update_or_create(
                        domain=domain,
                        slug=slug,
                        defaults={
                            'name': spec_data['name'],
                            'name_ar': spec_data.get('name_ar', ''),
                            'description': spec_data['description'],
                            'description_ar': spec_data.get('description_ar', ''),
                            'icon': spec_data.get('icon', 'Tag'),
                            'color_hex': spec_data.get('color_hex', '#3B82F6'),
                            'display_order': i,
                            'is_active': True,
                        }
                    )

                    if created:
                        self.stdout.write(self.style.SUCCESS(f"  ✓ Created: {spec.name}"))
                        created_count += 1
                    else:
                        self.stdout.write(f"  → Updated: {spec.name}")
                        updated_count += 1

            except Domain.DoesNotExist:
                self.stdout.write(
                    self.style.WARNING(f"\n⚠ Domain '{domain_slug}' not found. Skipping.")
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"\n{'='*60}\n"
                f"✅ Specialization seeding complete!\n"
                f"   Created: {created_count}\n"
                f"   Updated: {updated_count}\n"
                f"   Total: {created_count + updated_count}\n"
                f"{'='*60}"
            )
        )
