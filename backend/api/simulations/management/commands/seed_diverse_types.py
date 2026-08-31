"""
Seed Diverse Simulation Types for Phase 3.3: Simulation Type Diversification

This command creates simulations for underused types:
- Debug Challenge (debug)
- Mission (mission/campaign)
- Case Study (case_study)
- Interactive Project (build)

Target distribution:
- Scenario: 60% (down from 90%)
- Debug: 15% (up from 5%)
- Mission: 15% (up from 3%)
- Case Study: 5% (new)
- Interactive Project: 5% (new)
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain


class Command(BaseCommand):
    help = 'Seed diverse simulation types for learning variety'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('\n🎭 Starting Simulation Type Diversification'))
        self.stdout.write('=' * 60)

        # Get or create domains
        programming_domain, _ = Domain.objects.get_or_create(
            slug='programming',
            defaults={
                'name': 'Programming',
                'description': 'Software development and coding professions',
                'icon': '💻',
                'color_hex': '#61DAFB'
            }
        )

        business_domain, _ = Domain.objects.get_or_create(
            slug='business',
            defaults={
                'name': 'Business',
                'description': 'Business management and strategy',
                'icon': '📊',
                'color_hex': '#10B981'
            }
        )

        marketing_domain, _ = Domain.objects.get_or_create(
            slug='marketing',
            defaults={
                'name': 'Marketing',
                'description': 'Digital marketing and brand management',
                'icon': '📢',
                'color_hex': '#F472B6'
            }
        )

        data_domain, _ = Domain.objects.get_or_create(
            slug='data',
            defaults={
                'name': 'Data Analysis',
                'description': 'Data science and analytics',
                'icon': '📈',
                'color_hex': '#3B82F6'
            }
        )

        # Get AI configs
        programming_ai, _ = SimulationAIConfig.objects.get_or_create(
            domain='programming',
            defaults={
                'narrator_prompt': 'You are an experienced tech lead narrator guiding the learner through coding challenges. Use a precise, technical tone.',
                'evaluator_prompt': 'You are a code quality evaluator. Score decisions based on correctness, efficiency, and maintainability.',
                'coach_prompt': 'You are a coding mentor providing guidance on algorithms and best practices.',
                'feedback_style': 'direct',
                'typical_resources': ['code_quality', 'bugs', 'deployments'],
                'typical_personas': ['tech_lead', 'product_manager']
            }
        )

        business_ai, _ = SimulationAIConfig.objects.get_or_create(
            domain='business',
            defaults={
                'narrator_prompt': 'You are a seasoned business executive narrator guiding the learner through strategic decision scenarios. Use a wise, experienced tone.',
                'evaluator_prompt': 'You are a strategic business evaluator. Score decisions based on profitability, growth, and sustainability.',
                'coach_prompt': 'You are a business coach providing guidance on strategy and operations.',
                'feedback_style': 'balanced',
                'typical_resources': ['revenue', 'customer_satisfaction', 'employee_engagement'],
                'typical_personas': ['ceo', 'finance_director']
            }
        )

        marketing_ai, _ = SimulationAIConfig.objects.get_or_create(
            domain='marketing',
            defaults={
                'narrator_prompt': 'You are an expert marketing narrator guiding the learner through campaign scenarios. Use a professional, data-driven tone.',
                'evaluator_prompt': 'You are a marketing performance evaluator. Score decisions based on ROI, engagement, and brand impact.',
                'coach_prompt': 'You are a marketing coach providing guidance on campaign strategies and tactics.',
                'feedback_style': 'balanced',
                'typical_resources': ['budget', 'engagement', 'brand_awareness'],
                'typical_personas': ['cmo', 'sales_lead']
            }
        )

        data_ai, _ = SimulationAIConfig.objects.get_or_create(
            domain='data',
            defaults={
                'narrator_prompt': 'You are a data science mentor narrator guiding the learner through data analysis scenarios. Use a clear, analytical tone.',
                'evaluator_prompt': 'You are a data analysis evaluator. Score decisions based on accuracy, insights, and actionable recommendations.',
                'coach_prompt': 'You are a data science coach providing guidance on analysis and visualization.',
                'feedback_style': 'balanced',
                'typical_resources': ['data_quality', 'analysis_time', 'insights_generated'],
                'typical_personas': ['data_science_lead', 'business_stakeholder']
            }
        )

        # Create Debug Challenge simulations
        self.stdout.write(self.style.SUCCESS('\n🔧 Creating Debug Challenge simulations...'))
        self._create_debug_simulations(programming_domain, programming_ai)
        self._create_debug_simulations(data_domain, data_ai)

        # Create Mission simulations
        self.stdout.write(self.style.SUCCESS('\n🎯 Creating Mission simulations...'))
        self._create_mission_simulations(business_domain, business_ai)
        self._create_mission_simulations(marketing_domain, marketing_ai)

        # Create Case Study simulations
        self.stdout.write(self.style.SUCCESS('\n📚 Creating Case Study simulations...'))
        self._create_case_study_simulations(business_domain, business_ai)
        self._create_case_study_simulations(programming_domain, programming_ai)

        # Create Interactive Project simulations
        self.stdout.write(self.style.SUCCESS('\n🏗️  Creating Interactive Project simulations...'))
        self._create_project_simulations(programming_domain, programming_ai)
        self._create_project_simulations(marketing_domain, marketing_ai)

        self.stdout.write(self.style.SUCCESS('\n✅ Diverse simulation types seeded successfully!'))

    def _create_debug_simulations(self, domain, ai_config):
        """Create Debug Challenge simulations"""
        # Programming Debug
        SimulationTemplate.objects.get_or_create(
            slug='debug-api-authentication-flow',
            defaults={
                'title': 'Debug: API Authentication Flow',
                'title_ar': 'تصحيح: تدفق مصادقة API',
                'description': 'An API authentication system is failing for certain users. Debug the issue by analyzing logs, testing endpoints, and identifying the root cause.',
                'description_ar': 'نظام مصادقة API يفشل لبعض المستخدمين. قم بتصحيح المشكلة عن طريق تحليل السجلات واختبار نقاط النهاية وتحديد السبب الجذري.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'debug',
                'interface_type': 'code',
                'time_mode': 'soft',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        SimulationTemplate.objects.get_or_create(
            slug='debug-database-performance',
            defaults={
                'title': 'Debug: Database Performance Issues',
                'title_ar': 'تصحيح: مشاكل أداء قاعدة البيانات',
                'description': 'A web application is experiencing slow database queries. Identify the problematic queries, analyze execution plans, and implement optimizations.',
                'description_ar': 'يواجه تطبيق ويب مشاكل في أداء قاعدة البيانات. حدد الاستعلامات المتأخرة، وحلل خطط التنفيذ، وقم بتنفيذ التحسينات.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'debug',
                'interface_type': 'code',
                'time_mode': 'soft',
                'estimated_minutes': 40,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 350,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Data Debug
        SimulationTemplate.objects.get_or_create(
            slug='debug-data-pipeline',
            defaults={
                'title': 'Debug: Data Pipeline Failure',
                'title_ar': 'تصحيح: فشل خط أنابيب البيانات',
                'description': 'A data pipeline processing customer transactions has stopped. Diagnose the issue by examining pipeline logs, checking data sources, and resolving the error.',
                'description_ar': 'توقف خط أنابيب البيانات الذي يعالج معاملات العملاء. اكتشف المشكلة عن طريق فحص سجلات خط الأنابيب، والتحقق من مصادر البيانات، وحل الخطأ.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'debug',
                'interface_type': 'data',
                'time_mode': 'soft',
                'estimated_minutes': 35,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 280,
                'ai_config': ai_config,
                'is_active': True
            }
        )

    def _create_mission_simulations(self, domain, ai_config):
        """Create Mission simulations"""
        # Business Mission
        SimulationTemplate.objects.get_or_create(
            slug='mission-quarterly-campaign',
            defaults={
                'title': 'Mission: Quarterly Marketing Campaign',
                'title_ar': 'مهمة: حملة تسويق ربع سنوية',
                'description': 'Lead a cross-functional team to deliver a successful quarterly marketing campaign. Manage resources, meet deadlines, and achieve campaign objectives.',
                'description_ar': 'قائد فريق متعدد التخصصات لتقديم حملة تسويق ربع سنوية ناجحة. أدر الموارد، وحقق المواعيد النهائية، وحقق أهداف الحملة.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'campaign',
                'interface_type': 'dashboard',
                'time_mode': 'hard',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        SimulationTemplate.objects.get_or_create(
            slug='mission-product-launch',
            defaults={
                'title': 'Mission: Product Launch',
                'title_ar': 'مهمة: إطلاق المنتج',
                'description': 'Coordinate the launch of a new product across all channels. Manage timeline, budget, and stakeholder expectations to ensure successful market entry.',
                'description_ar': 'تنسيق إطلاق منتج جديد عبر جميع القنوات. أدر الجدول الزمني والميزانية وتوقعات أصحاب المصلحة لضمان دخول ناجح للسوق.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'campaign',
                'interface_type': 'dashboard',
                'time_mode': 'hard',
                'estimated_minutes': 45,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 380,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Marketing Mission
        SimulationTemplate.objects.get_or_create(
            slug='mission-social-media-campaign',
            defaults={
                'title': 'Mission: Social Media Campaign',
                'title_ar': 'مهمة: حملة وسائل التواصل الاجتماعي',
                'description': 'Plan and execute a high-impact social media campaign. Create content, manage budget allocation, and optimize for engagement and conversions.',
                'description_ar': 'خطط ونفذ حملة وسائل التواصل الاجتماعي ذات التأثير العالي. أنشئ محتوى، وأدر تخصيص الميزانية، وقم بالتحسين لزيادة التفاعل والتحويلات.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'campaign',
                'interface_type': 'dashboard',
                'time_mode': 'soft',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 65,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )

    def _create_case_study_simulations(self, domain, ai_config):
        """Create Case Study simulations"""
        # Business Case Study
        SimulationTemplate.objects.get_or_create(
            slug='case-study-market-entry',
            defaults={
                'title': 'Case Study: Market Entry Strategy',
                'title_ar': 'دراسة حالة: استراتيجية دخول السوق',
                'description': 'Analyze a company\'s market entry strategy for a new region. Evaluate market research, competitive analysis, and recommend a go-to-market plan.',
                'description_ar': 'حلل استراتيجية دخول السوق لشركة في منطقة جديدة. قيم أبحاث السوق، وتحليل المنافسين، واقترح خطة الدخول إلى السوق.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'case_study',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 40,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 320,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        SimulationTemplate.objects.get_or_create(
            slug='case-study-merger-analysis',
            defaults={
                'title': 'Case Study: Merger & Acquisition Analysis',
                'title_ar': 'دراسة حالة: تحليل الاستحواذ والدمج',
                'description': 'Conduct a comprehensive analysis of a proposed merger. Evaluate financials, synergies, cultural fit, and potential risks.',
                'description_ar': 'قم بإجراء تحليل شامل لعملية دمج مقترحة. قيم الجوانب المالية، والتكاملات، والتوافق الثقافي، والمخاطر المحتملة.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'case_study',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 45,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 380,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Programming Case Study
        SimulationTemplate.objects.get_or_create(
            slug='case-study-system-architecture',
            defaults={
                'title': 'Case Study: Legacy System Architecture',
                'title_ar': 'دراسة حالة: معمارية نظام قديم',
                'description': 'Analyze a legacy system architecture and recommend modernization strategies. Evaluate technical debt, scalability, and migration options.',
                'description_ar': 'حلل معمارية نظام قديم واقترح استراتيجيات التحديث. قيم الديون التقنية، والقابلية للتوسع، وخيارات الهجرة.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'case_study',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 35,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 300,
                'ai_config': ai_config,
                'is_active': True
            }
        )

    def _create_project_simulations(self, domain, ai_config):
        """Create Interactive Project simulations"""
        # Programming Project
        SimulationTemplate.objects.get_or_create(
            slug='project-fullstack-app',
            defaults={
                'title': 'Interactive Project: Full-Stack Application',
                'title_ar': 'مشروع تفاعلي: تطبيق ويب كامل',
                'description': 'Build a complete full-stack application from scratch. Implement frontend, backend, and database. Deploy to production and ensure quality.',
                'description_ar': 'قم بإنشاء تطبيق ويب كامل من الصفر. نفذ الواجهة الأمامية والخلفية وقاعدة البيانات. انشر في الإنتاج وتأكد من الجودة.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'build',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 60,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 450,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        SimulationTemplate.objects.get_or_create(
            slug='project-api-design',
            defaults={
                'title': 'Interactive Project: RESTful API Design',
                'title_ar': 'مشروع تفاعلي: تصميم RESTful API',
                'description': 'Design and implement a RESTful API for a real-world use case. Include authentication, validation, error handling, and documentation.',
                'description_ar': 'صمم ونفذ API RESTful لحالة استخدام واقعية. تضمين المصادقة، والتحقق من الصحة، ومعالجة الأخطاء، والتوثيق.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'build',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 45,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 350,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Marketing Project
        SimulationTemplate.objects.get_or_create(
            slug='project-brand-identity',
            defaults={
                'title': 'Interactive Project: Brand Identity Design',
                'title_ar': 'مشروع تفاعلي: تصميم الهوية البصرية',
                'description': 'Create a comprehensive brand identity package. Develop logo, color palette, typography, and brand guidelines for a fictional company.',
                'description_ar': 'قم بإنشاء حزمة هوية بصرية شاملة. طور الشعار، ودقة الألوان، والخطوط، وإرشادات العلامة التجارية لشركة وهمية.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'build',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 40,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 320,
                'ai_config': ai_config,
                'is_active': True
            }
        )