"""
Create high-priority simulations based on USER_DEMAND_REPORT.md analysis
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain


class Command(BaseCommand):
    help = 'Create priority simulations for top 10 demand combinations'

    def _create_simulation(self, domain, ai_config, data):
        """Helper method to create a simulation with Arabic translation"""
        defaults = {
            'title': data['title'],
            'title_ar': data.get('title_ar', ''),
            'description': data['description'],
            'description_ar': data.get('description_ar', ''),
            'domain': domain,
            'difficulty': data['difficulty'],
            'experience_type': data['experience_type'],
            'interface_type': data['interface_type'],
            'time_mode': data['time_mode'],
            'estimated_minutes': data['estimated_minutes'],
            'max_score': data['max_score'],
            'passing_score': data['passing_score'],
            'xp_reward': data['xp_reward'],
            'ai_config': ai_config,
            'is_active': True
        }
        obj, created = SimulationTemplate.objects.get_or_create(
            slug=data['slug'],
            defaults=defaults
        )
        status = "Created" if created else "Already exists"
        self.stdout.write(f"      - {data['title']} ({status})")
        return obj

    def handle(self, *args, **options):
        self.stdout.write("Starting priority simulation creation...")

        # ============================================
        # 1. ENTREPRENEURSHIP DOMAIN (P0 - 10 simulations)
        # ============================================
        self.stdout.write("\n1. Creating Entrepreneurship simulations...")

        entrepreneurship_domain, _ = Domain.objects.get_or_create(
            slug='entrepreneurship',
            defaults={
                'name': 'Entrepreneurship',
                'description': 'Startup creation, business development, and venture building',
                'icon': '🚀',
                'color_hex': '#F97316'
            }
        )

        entrepreneurship_ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='entrepreneurship',
            defaults={
                'narrator_prompt': 'You are an entrepreneurship narrator. Create realistic startup scenarios with founding challenges, growth dilemmas, and strategic decisions.',
                'evaluator_prompt': 'You are an entrepreneurship expert evaluating startup decisions. Score based on market understanding (30%), business model viability (25%), execution capability (20%), team building (15%), and financial sustainability (10%).',
                'coach_prompt': 'You are an entrepreneurship mentor providing guidance on startup validation, growth strategies, and founder resilience.',
                'npc_base_prompt': 'You are a startup stakeholder (co-founder, investor, customer, advisor, employee). Express realistic startup concerns and priorities.',
                'evaluation_rubric': [
                    {'criterion': 'Market Understanding', 'weight': 30, 'description': 'Customer needs, market size, competitive landscape'},
                    {'criterion': 'Business Model Viability', 'weight': 25, 'description': 'Revenue model, unit economics, scalability'},
                    {'criterion': 'Execution Capability', 'weight': 20, 'description': 'Product development, launch timing, resource allocation'},
                    {'criterion': 'Team Building', 'weight': 15, 'description': 'Hiring, culture, leadership'},
                    {'criterion': 'Financial Sustainability', 'weight': 10, 'description': 'Funding, burn rate, runway'}
                ],
                'feedback_style': 'balanced',
                'typical_resources': ['customer_acquisition', 'burn_rate', 'revenue_growth', 'team_size', 'funding_round'],
                'typical_personas': ['co_founder', 'investor', 'customer', 'advisor', 'employee', 'partner']
            }
        )

        # Beginner
        self._create_simulation(entrepreneurship_domain, entrepreneurship_ai_config, {
            'slug': 'business-idea-validation',
            'title': 'Business Idea Validation',
            'title_ar': 'التحقق من صلاحية فكرة العمل',
            'description': 'Learn to validate business ideas through customer interviews, market research, and minimum viable product testing.',
            'description_ar': 'تعلم التحقق من صلاحية أفكار الأعمال من خلال مقابلات العملاء وأبحاث السوق واختبار المنتج الحد الأدنى القابل للتطبيق.',
            'difficulty': 'beginner',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 20,
            'max_score': 100,
            'passing_score': 60,
            'xp_reward': 180
        })

        self._create_simulation(entrepreneurship_domain, entrepreneurship_ai_config, {
            'slug': 'pitch-deck-preparation',
            'title': 'Pitch Deck Preparation',
            'title_ar': 'تحضير عرض التقديم',
            'description': 'Create compelling pitch decks that tell your startup story and attract investor interest.',
            'description_ar': 'إنشاء عروض تقديمية مقنعة تروي قصة نشاطك التجاري وتجذب اهتمام المستثمرين.',
            'difficulty': 'beginner',
            'experience_type': 'build',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 25,
            'max_score': 100,
            'passing_score': 60,
            'xp_reward': 200
        })

        self._create_simulation(entrepreneurship_domain, entrepreneurship_ai_config, {
            'slug': 'customer-interviews',
            'title': 'Customer Discovery Interviews',
            'title_ar': 'مقابلات اكتشاف العملاء',
            'description': 'Conduct effective customer interviews to uncover pain points and validate product-market fit.',
            'description_ar': 'إجراء مقابلات فعالة مع العملاء لكشف نقاط الألم والتحقق من توافق المنتج مع السوق.',
            'difficulty': 'beginner',
            'experience_type': 'conversation',
            'interface_type': 'conversation',
            'time_mode': 'relaxed',
            'estimated_minutes': 15,
            'max_score': 100,
            'passing_score': 60,
            'xp_reward': 150
        })

        # Intermediate
        self._create_simulation(entrepreneurship_domain, entrepreneurship_ai_config, {
            'slug': 'growth-hacking',
            'title': 'Growth Hacking Strategy',
            'title_ar': 'استراتيجية النمو السريع',
            'description': 'Develop and implement growth hacking strategies to acquire users and scale your startup.',
            'description_ar': 'تطوير وتنفيذ استراتيجيات النمو السريع لاكتساب المستخدمين وتوسيع نطاق نشاطك التجاري.',
            'difficulty': 'intermediate',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 25,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 250
        })

        self._create_simulation(entrepreneurship_domain, entrepreneurship_ai_config, {
            'slug': 'pricing-strategy',
            'title': 'Pricing Strategy',
            'title_ar': 'استراتيجية التسعير',
            'description': 'Develop pricing strategies that maximize revenue while maintaining customer value.',
            'description_ar': 'تطوير استراتيجيات تسعير تحقق أقصى قدر من الإيرادات مع الحفاظ على قيمة العميل.',
            'difficulty': 'intermediate',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 20,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 200
        })

        self._create_simulation(entrepreneurship_domain, entrepreneurship_ai_config, {
            'slug': 'fundraising-negotiation',
            'title': 'Fundraising Negotiation',
            'title_ar': 'مفاوضات جمع التمويل',
            'description': 'Navigate term sheets and negotiate funding terms with investors.',
            'description_ar': 'التنقل في أوراق الشروط والتفاوض على شروط التمويل مع المستثمرين.',
            'difficulty': 'intermediate',
            'experience_type': 'conversation',
            'interface_type': 'conversation',
            'time_mode': 'soft',
            'estimated_minutes': 30,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 300
        })

        # Advanced
        self._create_simulation(entrepreneurship_domain, entrepreneurship_ai_config, {
            'slug': 'exit-strategy',
            'title': 'Exit Strategy Planning',
            'title_ar': 'تخطيط استراتيجية الخروج',
            'description': 'Develop and execute exit strategies including acquisition, IPO, or merger.',
            'description_ar': 'تطوير وتنفيذ استراتيجيات الخروج بما في ذلك الاستحواذ أو الاكتتاب العام أو الدمج.',
            'difficulty': 'advanced',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 35,
            'max_score': 100,
            'passing_score': 80,
            'xp_reward': 350
        })

        self._create_simulation(entrepreneurship_domain, entrepreneurship_ai_config, {
            'slug': 'scaling-organization',
            'title': 'Scaling the Organization',
            'title_ar': 'توسيع المؤسسة',
            'description': 'Manage organizational scaling including hiring, culture preservation, and process documentation.',
            'description_ar': 'إدارة توسيع المؤسسة بما في ذلك التوظيف والحفاظ على الثقافة وتوثيق العمليات.',
            'difficulty': 'advanced',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 30,
            'max_score': 100,
            'passing_score': 80,
            'xp_reward': 300
        })

        self._create_simulation(entrepreneurship_domain, entrepreneurship_ai_config, {
            'slug': 'corporate-venturing',
            'title': 'Corporate Venturing Strategy',
            'title_ar': 'استراتيجية ريادة الأعمال المؤسسية',
            'description': 'Develop corporate venturing strategies including incubators, accelerators, and corporate venture capital.',
            'description_ar': 'تطوير استراتيجيات ريادة الأعمال المؤسسية بما في ذلك الحاضنات والمسرّعات ورأس المال الاستثماري المؤسسي.',
            'difficulty': 'advanced',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 35,
            'max_score': 100,
            'passing_score': 80,
            'xp_reward': 350
        })

        self.stdout.write(f"   ✅ Created {SimulationTemplate.objects.filter(domain=entrepreneurship_domain).count()} Entrepreneurship simulations")

        # ============================================
        # 2. UI/UX DESIGN DOMAIN (P0 - 10 simulations)
        # ============================================
        self.stdout.write("\n2. Creating UI/UX Design simulations...")

        uiux_domain, _ = Domain.objects.get_or_create(
            slug='ui-ux-design',
            defaults={
                'name': 'UI/UX Design',
                'description': 'User interface and user experience design',
                'icon': '🎨',
                'color_hex': '#EC4899'
            }
        )

        uiux_ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='ui-ux-design',
            defaults={
                'narrator_prompt': 'You are a UI/UX design narrator. Create realistic design scenarios with user research challenges, interface dilemmas, and usability testing.',
                'evaluator_prompt': 'You are a design expert evaluating design decisions. Score based on user-centered thinking (35%), visual design (25%), interaction design (20%), accessibility (10%), and design system consistency (10%).',
                'coach_prompt': 'You are a design mentor providing guidance on user research, wireframing, prototyping, and design systems.',
                'npc_base_prompt': 'You are a design stakeholder (user, product manager, developer, marketing). Express realistic design concerns and priorities.',
                'evaluation_rubric': [
                    {'criterion': 'User-Centered Thinking', 'weight': 35, 'description': 'Empathy, user research, usability testing'},
                    {'criterion': 'Visual Design', 'weight': 25, 'description': 'Typography, color, layout, visual hierarchy'},
                    {'criterion': 'Interaction Design', 'weight': 20, 'description': 'Micro-interactions, feedback, state management'},
                    {'criterion': 'Accessibility', 'weight': 10, 'description': 'WCAG compliance, screen reader support'},
                    {'criterion': 'Design System Consistency', 'weight': 10, 'description': 'Component reuse, design tokens, documentation'}
                ],
                'feedback_style': 'balanced',
                'typical_resources': ['user_satisfaction', 'task_success_rate', 'time_on_task', 'error_rate', 'design_system_health'],
                'typical_personas': ['user', 'product_manager', 'developer', 'marketing', 'stakeholder']
            }
        )

        # Beginner
        self._create_simulation(uiux_domain, uiux_ai_config, {
            'slug': 'user-research-basics',
            'title': 'User Research Basics',
            'title_ar': 'أساسيات بحث المستخدم',
            'description': 'Learn to conduct user research including interviews, surveys, and usability testing.',
            'description_ar': 'تعلم إجراء بحث المستخدم بما في ذلك المقابلات والاستبيانات واختبارات قابلية الاستخدام.',
            'difficulty': 'beginner',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 20,
            'max_score': 100,
            'passing_score': 60,
            'xp_reward': 180
        })

        self._create_simulation(uiux_domain, uiux_ai_config, {
            'slug': 'wireframing-basics',
            'title': 'Wireframing Basics',
            'title_ar': 'أساسيات التخطيط',
            'description': 'Create low-fidelity wireframes to communicate layout and structure concepts.',
            'description_ar': 'إنشاء مخططات منخفضة الدقة للتواصل مع مفاهيم التخطيط والهيكل.',
            'difficulty': 'beginner',
            'experience_type': 'build',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 25,
            'max_score': 100,
            'passing_score': 60,
            'xp_reward': 200
        })

        self._create_simulation(uiux_domain, uiux_ai_config, {
            'slug': 'color-typography',
            'title': 'Color & Typography',
            'title_ar': 'الألوان والخطوط',
            'description': 'Learn color theory and typography principles to create effective visual designs.',
            'description_ar': 'تعلم نظرية الألوان ومبادئ الخط لإنشاء تصاميم بصرية فعالة.',
            'difficulty': 'beginner',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 20,
            'max_score': 100,
            'passing_score': 60,
            'xp_reward': 180
        })

        # Intermediate
        self._create_simulation(uiux_domain, uiux_ai_config, {
            'slug': 'prototyping',
            'title': 'Interactive Prototyping',
            'title_ar': 'النماذج التفاعلية',
            'description': 'Create high-fidelity interactive prototypes to test user flows and interactions.',
            'description_ar': 'إنشاء نماذج عالية الدقة تفاعلية لاختبار تدفقات المستخدم والتفاعلات.',
            'difficulty': 'intermediate',
            'experience_type': 'build',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 30,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 280
        })

        self._create_simulation(uiux_domain, uiux_ai_config, {
            'slug': 'design-systems',
            'title': 'Design Systems',
            'title_ar': 'أنظمة التصميم',
            'description': 'Build and maintain design systems with components, tokens, and documentation.',
            'description_ar': 'بناء وصيانة أنظمة التصميم مع المكونات والرموز والتوثيق.',
            'difficulty': 'intermediate',
            'experience_type': 'build',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 35,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 300
        })

        self._create_simulation(uiux_domain, uiux_ai_config, {
            'slug': 'usability-testing',
            'title': 'Usability Testing',
            'title_ar': 'اختبار قابلية الاستخدام',
            'description': 'Plan and conduct usability testing to validate design decisions and identify issues.',
            'description_ar': 'التخطيط وإجراء اختبار قابلية الاستخدام للتحقق من قرارات التصميم وتحديد المشكلات.',
            'difficulty': 'intermediate',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 25,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 250
        })

        # Advanced
        self._create_simulation(uiux_domain, uiux_ai_config, {
            'slug': 'design-leadership',
            'title': 'Design Leadership',
            'title_ar': 'قيادة التصميم',
            'description': 'Lead design teams, establish design processes, and drive design strategy.',
            'description_ar': 'قيادة فرق التصميم ووضع عمليات التصميم وقيادة استراتيجية التصميم.',
            'difficulty': 'advanced',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 35,
            'max_score': 100,
            'passing_score': 80,
            'xp_reward': 350
        })

        self._create_simulation(uiux_domain, uiux_ai_config, {
            'slug': 'accessibility-advanced',
            'title': 'Advanced Accessibility',
            'title_ar': 'إتاحة الوصول المتقدمة',
            'description': 'Implement advanced accessibility features including ARIA patterns and screen reader support.',
            'description_ar': 'تنفيذ ميزات إتاحة الوصول المتقدمة بما في ذلك أنماط ARIA ودعم قارئات الشاشة.',
            'difficulty': 'advanced',
            'experience_type': 'build',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 30,
            'max_score': 100,
            'passing_score': 80,
            'xp_reward': 300
        })

        self._create_simulation(uiux_domain, uiux_ai_config, {
            'slug': 'design-research-strategy',
            'title': 'Design Research Strategy',
            'title_ar': 'استراتيجية بحث التصميم',
            'description': 'Develop comprehensive design research strategies to inform product decisions.',
            'description_ar': 'تطوير استراتيجيات بحث تصميم شاملة لإبلاغ قرارات المنتج.',
            'difficulty': 'advanced',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 40,
            'max_score': 100,
            'passing_score': 80,
            'xp_reward': 400
        })

        self._create_simulation(uiux_domain, uiux_ai_config, {
            'slug': 'design-critique',
            'title': 'Design Critique',
            'title_ar': 'نقد التصميم',
            'description': 'Conduct effective design critiques to improve designs and develop team skills.',
            'description_ar': 'إجراء نقد تصميم فعال لتحسين التصاميم وتطوير مهارات الفريق.',
            'difficulty': 'advanced',
            'experience_type': 'conversation',
            'interface_type': 'conversation',
            'time_mode': 'relaxed',
            'estimated_minutes': 30,
            'max_score': 100,
            'passing_score': 80,
            'xp_reward': 300
        })

        self.stdout.write(f"   ✅ Created {SimulationTemplate.objects.filter(domain=uiux_domain).count()} UI/UX Design simulations")

        # ============================================
        # 3. MARKETING - PERFORMANCE MARKETING - ADVANCED (P0 - 3 simulations)
        # ============================================
        self.stdout.write("\n3. Creating Marketing - Performance Marketing simulations...")

        marketing_domain, _ = Domain.objects.get_or_create(
            slug='marketing',
            defaults={
                'name': 'Marketing',
                'description': 'Digital marketing, branding, and growth strategies',
                'icon': '📢',
                'color_hex': '#F59E0B'
            }
        )

        marketing_ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='marketing',
            defaults={
                'narrator_prompt': 'You are a marketing narrator. Create realistic marketing scenarios with campaign challenges, budget dilemmas, and performance optimization.',
                'evaluator_prompt': 'You are a marketing expert evaluating marketing decisions. Score based on campaign effectiveness (35%), ROI optimization (25%), audience targeting (20%), content quality (15%), and channel strategy (5%).',
                'coach_prompt': 'You are a marketing mentor providing guidance on campaign strategy, performance analysis, and growth tactics.',
                'npc_base_prompt': 'You are a marketing stakeholder (CMO, sales manager, product manager, customer). Express realistic marketing concerns and priorities.',
                'evaluation_rubric': [
                    {'criterion': 'Campaign Effectiveness', 'weight': 35, 'description': 'Reach, engagement, conversion, retention'},
                    {'criterion': 'ROI Optimization', 'weight': 25, 'description': 'Cost efficiency, revenue generation, profit margin'},
                    {'criterion': 'Audience Targeting', 'weight': 20, 'description': 'Segmentation, personalization, messaging'},
                    {'criterion': 'Content Quality', 'weight': 15, 'description': 'Relevance, creativity, brand alignment'},
                    {'criterion': 'Channel Strategy', 'weight': 5, 'description': 'Channel selection, integration, optimization'}
                ],
                'feedback_style': 'balanced',
                'typical_resources': ['campaign_budget', 'conversion_rate', 'customer_acquisition_cost', 'return_on_ad_spend', 'engagement_rate'],
                'typical_personas': ['cmo', 'sales_manager', 'product_manager', 'customer', 'stakeholder']
            }
        )

        # Advanced Performance Marketing
        self._create_simulation(marketing_domain, marketing_ai_config, {
            'slug': 'performance-marketing-strategy',
            'title': 'Performance Marketing Strategy',
            'title_ar': 'استراتيجية التسويق الأداء',
            'description': 'Develop comprehensive performance marketing strategies across multiple channels.',
            'description_ar': 'تطوير استراتيجيات تسويق أداء شاملة عبر قنوات متعددة.',
            'difficulty': 'advanced',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 30,
            'max_score': 100,
            'passing_score': 80,
            'xp_reward': 300
        })

        self._create_simulation(marketing_domain, marketing_ai_config, {
            'slug': 'paid-advertising-optimization',
            'title': 'Paid Advertising Optimization',
            'title_ar': 'تحسين الإعلانات المدفوعة',
            'description': 'Optimize paid advertising campaigns across Google Ads, Meta Ads, and LinkedIn.',
            'description_ar': 'تحسين حملات الإعلانات المدفوعة عبر Google Ads وMeta Ads وLinkedIn.',
            'difficulty': 'advanced',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 35,
            'max_score': 100,
            'passing_score': 80,
            'xp_reward': 350
        })

        self._create_simulation(marketing_domain, marketing_ai_config, {
            'slug': 'marketing-attribution',
            'title': 'Marketing Attribution Analysis',
            'title_ar': 'تحليل إسناد التسويق',
            'description': 'Analyze marketing attribution to understand channel contributions and optimize budget allocation.',
            'description_ar': 'تحليل إسناد التسويق لفهم مساهمات القنوات وتحسين تخصيص الميزانية.',
            'difficulty': 'advanced',
            'experience_type': 'scenario',
            'interface_type': 'data',
            'time_mode': 'relaxed',
            'estimated_minutes': 30,
            'max_score': 100,
            'passing_score': 80,
            'xp_reward': 300
        })

        self.stdout.write(f"   ✅ Created {SimulationTemplate.objects.filter(domain=marketing_domain).count()} Marketing simulations")

        # ============================================
        # 4. PROGRAMMING - FRONTEND DEVELOPMENT - INTERMEDIATE (P1 - 3 simulations)
        # ============================================
        self.stdout.write("\n4. Creating Programming - Frontend Development simulations...")

        programming_domain, _ = Domain.objects.get_or_create(
            slug='programming',
            defaults={
                'name': 'Programming',
                'description': 'Software development and programming languages',
                'icon': '💻',
                'color_hex': '#3B82F6'
            }
        )

        programming_ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='programming',
            defaults={
                'narrator_prompt': 'You are a programming narrator. Create realistic coding scenarios with technical challenges, architecture dilemmas, and debugging.',
                'evaluator_prompt': 'You are a programming expert evaluating code decisions. Score based on code quality (35%), architecture (25%), performance (20%), maintainability (15%), and testing (5%).',
                'coach_prompt': 'You are a programming mentor providing guidance on coding best practices, architecture patterns, and debugging techniques.',
                'npc_base_prompt': 'You are a programming stakeholder (tech lead, product manager, QA engineer, junior developer). Express realistic programming concerns and priorities.',
                'evaluation_rubric': [
                    {'criterion': 'Code Quality', 'weight': 35, 'description': 'Readability, conventions, error handling'},
                    {'criterion': 'Architecture', 'weight': 25, 'description': 'Design patterns, separation of concerns, scalability'},
                    {'criterion': 'Performance', 'weight': 20, 'description': 'Efficiency, optimization, resource usage'},
                    {'criterion': 'Maintainability', 'weight': 15, 'description': 'Modularity, documentation, testing'},
                    {'criterion': 'Testing', 'weight': 5, 'description': 'Unit tests, integration tests, coverage'}
                ],
                'feedback_style': 'direct',
                'typical_resources': ['code_quality_score', 'test_coverage', 'build_time', 'runtime_performance', 'memory_usage'],
                'typical_personas': ['tech_lead', 'product_manager', 'qa_engineer', 'junior_developer', 'stakeholder']
            }
        )

        # Intermediate Frontend
        self._create_simulation(programming_domain, programming_ai_config, {
            'slug': 'react-state-management',
            'title': 'React State Management',
            'title_ar': 'إدارة حالة React',
            'description': 'Implement advanced state management patterns in React applications using Context, Redux, or Zustand.',
            'description_ar': 'تنفيذ أنماط إدارة الحالة المتقدمة في تطبيقات React باستخدام Context وRedux أو Zustand.',
            'difficulty': 'intermediate',
            'experience_type': 'debug',
            'interface_type': 'code',
            'time_mode': 'relaxed',
            'estimated_minutes': 30,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 280
        })

        self._create_simulation(programming_domain, programming_ai_config, {
            'slug': 'css-architecture',
            'title': 'CSS Architecture',
            'title_ar': 'هندسة CSS',
            'description': 'Design and implement scalable CSS architectures using methodologies like BEM, SMACSS, or CSS Modules.',
            'description_ar': 'تصميم وتنفيذ هندسات CSS قابلة للتوسع باستخدام منهجيات مثل BEM وSMACSS أو CSS Modules.',
            'difficulty': 'intermediate',
            'experience_type': 'build',
            'interface_type': 'code',
            'time_mode': 'relaxed',
            'estimated_minutes': 35,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 300
        })

        self._create_simulation(programming_domain, programming_ai_config, {
            'slug': 'frontend-performance',
            'title': 'Frontend Performance Optimization',
            'title_ar': 'تحسين أداء الواجهة الأمامية',
            'description': 'Optimize frontend performance including bundle size, rendering, and resource loading.',
            'description_ar': 'تحسين أداء الواجهة الأمامية بما في ذلك حجم الحزمة والعرض وتحميل الموارد.',
            'difficulty': 'intermediate',
            'experience_type': 'debug',
            'interface_type': 'code',
            'time_mode': 'relaxed',
            'estimated_minutes': 30,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 280
        })

        self.stdout.write(f"   ✅ Created {SimulationTemplate.objects.filter(domain=programming_domain).count()} Programming simulations")

        # ============================================
        # 5. AI/ML - PROMPT ENGINEERING - BEGINNER (P1 - 3 simulations)
        # Already has 2 simulations, adding 1 more
        # ============================================
        self.stdout.write("\n5. Creating additional AI/ML Prompt Engineering simulation...")

        ai_ml_domain = Domain.objects.get(slug='ai-ml')
        ai_ml_config = SimulationAIConfig.objects.get(domain='ai-ml')

        # Additional Beginner Prompt Engineering
        self._create_simulation(ai_ml_domain, ai_ml_config, {
            'slug': 'prompt-optimization',
            'title': 'Prompt Optimization',
            'title_ar': 'تحسين المطالبات',
            'description': 'Learn advanced prompt optimization techniques including few-shot learning, chain-of-thought, and self-consistency.',
            'description_ar': 'تعلم تقنيات متقدمة لتحسين المطالبات بما في ذلك التعلم القليل والتفكير المتسلسل والاتساق الذاتي.',
            'difficulty': 'beginner',
            'experience_type': 'scenario',
            'interface_type': 'code',
            'time_mode': 'relaxed',
            'estimated_minutes': 20,
            'max_score': 100,
            'passing_score': 60,
            'xp_reward': 200
        })

        self.stdout.write(f"   ✅ Created additional AI/ML Prompt Engineering simulation")

        # ============================================
        # 6. BUSINESS - ENTREPRENEURSHIP - BEGINNER (P1 - 3 simulations)
        # Already has 1 simulation, adding 2 more
        # ============================================
        self.stdout.write("\n6. Creating additional Business Entrepreneurship simulations...")

        business_domain = Domain.objects.get(slug='business')
        business_ai_config = SimulationAIConfig.objects.get(domain='business-strategy')

        # Additional Beginner Entrepreneurship
        self._create_simulation(business_domain, business_ai_config, {
            'slug': 'business-model-canvas',
            'title': 'Business Model Canvas',
            'title_ar': 'لوحة نموذج العمل',
            'description': 'Create and analyze business models using the Business Model Canvas framework.',
            'description_ar': 'إنشاء وتحليل نماذج الأعمال باستخدام إطار عمل Business Model Canvas.',
            'difficulty': 'beginner',
            'experience_type': 'build',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 20,
            'max_score': 100,
            'passing_score': 60,
            'xp_reward': 180
        })

        self._create_simulation(business_domain, business_ai_config, {
            'slug': 'market-sizing',
            'title': 'Market Sizing Analysis',
            'title_ar': 'تحليل حجم السوق',
            'description': 'Estimate market size using top-down, bottom-up, and value-based approaches.',
            'description_ar': 'تقدير حجم السوق باستخدام نهجات من الأعلى إلى الأسفل ومن الأسفل إلى الأعلى وقائم على القيمة.',
            'difficulty': 'beginner',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 25,
            'max_score': 100,
            'passing_score': 60,
            'xp_reward': 200
        })

        self.stdout.write(f"   ✅ Created additional Business Entrepreneurship simulations")

        # ============================================
        # 7. DATA - DATA ANALYSIS - INTERMEDIATE (P1 - 3 simulations)
        # Already has 3 simulations, adding 2 more
        # ============================================
        self.stdout.write("\n7. Creating additional Data Analysis simulations...")

        data_domain = Domain.objects.get(slug='data')
        data_ai_config = SimulationAIConfig.objects.get(domain='data-analysis')

        # Additional Intermediate Data Analysis
        self._create_simulation(data_domain, data_ai_config, {
            'slug': 'data-visualization',
            'title': 'Data Visualization',
            'title_ar': 'تصور البيانات',
            'description': 'Create effective data visualizations using tools like Tableau, Power BI, or Matplotlib.',
            'description_ar': 'إنشاء تصورات بيانات فعالة باستخدام أدوات مثل Tableau أو Power BI أو Matplotlib.',
            'difficulty': 'intermediate',
            'experience_type': 'build',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 25,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 250
        })

        self._create_simulation(data_domain, data_ai_config, {
            'slug': 'sql-analysis',
            'title': 'SQL Data Analysis',
            'title_ar': 'تحليل بيانات SQL',
            'description': 'Write complex SQL queries for data analysis including window functions, CTEs, and joins.',
            'description_ar': 'كتابة استعلامات SQL معقدة لتحليل البيانات بما في ذلك وظائف النافذة وCTEs والانضمام.',
            'difficulty': 'intermediate',
            'experience_type': 'debug',
            'interface_type': 'code',
            'time_mode': 'relaxed',
            'estimated_minutes': 30,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 280
        })

        self.stdout.write(f"   ✅ Created additional Data Analysis simulations")

        # ============================================
        # 8. CYBERSECURITY - INCIDENT RESPONSE - INTERMEDIATE (P1 - 3 simulations)
        # Already has 3 simulations, adding 2 more
        # ============================================
        self.stdout.write("\n8. Creating additional Cybersecurity Incident Response simulations...")

        security_domain = Domain.objects.get(slug='cybersecurity')
        security_ai_config = SimulationAIConfig.objects.get(domain='cybersecurity')

        # Additional Intermediate Incident Response
        self._create_simulation(security_domain, security_ai_config, {
            'slug': 'threat-intelligence',
            'title': 'Threat Intelligence Analysis',
            'title_ar': 'تحليل الاستخبارات التهديدية',
            'description': 'Analyze threat intelligence feeds and correlate them with security events.',
            'description_ar': 'تحليل تغذية الاستخبارات التهديدية وربطها بأحداث الأمان.',
            'difficulty': 'intermediate',
            'experience_type': 'scenario',
            'interface_type': 'data',
            'time_mode': 'relaxed',
            'estimated_minutes': 25,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward