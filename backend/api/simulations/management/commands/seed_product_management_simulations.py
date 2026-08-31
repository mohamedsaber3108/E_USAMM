"""
Seed Product Management simulations for:
- Product Discovery
- Prioritization
- Feature Spec
- Stakeholder Management
- Analytics & Metrics
- Agile Execution
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain

class Command(BaseCommand):
    help = 'Seed Product Management domain simulations'
    
    def handle(self, *args, **options):
        # Get or create Product Management domain
        product_domain, _ = Domain.objects.get_or_create(
            slug='product-management',
            defaults={
                'name': 'Product Management',
                'name_ar': 'إدارة المنتجات',
                'description': 'Product strategy, roadmaps, and delivery',
                'icon': '📦',
                'color_hex': '#8B5CF6'
            }
        )
        
        # Create Product Management AI Config
        ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='product-management',
            defaults={
                'narrator_prompt': 'You are a product management narrator. Create realistic product scenarios with discovery challenges, prioritization dilemmas, and stakeholder dynamics.',
                'evaluator_prompt': 'You are a product management expert evaluating decisions. Score based on user-centric thinking (30%), strategic alignment (25%), prioritization effectiveness (20%), stakeholder management (15%), and execution quality (10%).',
                'coach_prompt': 'You are a product management mentor providing guidance on discovery, prioritization, and product strategy.',
                'npc_base_prompt': 'You are a product stakeholder (user, engineer, marketer, executive, customer support). Express realistic product concerns and priorities.',
                'evaluation_rubric': [
                    {'criterion': 'User-Centric Thinking', 'weight': 30, 'description': 'Empathy, user research, usability'},
                    {'criterion': 'Strategic Alignment', 'weight': 25, 'description': 'Vision, roadmap, business goals'},
                    {'criterion': 'Prioritization Effectiveness', 'weight': 20, 'description': 'Framework application, trade-offs, impact'},
                    {'criterion': 'Stakeholder Management', 'weight': 15, 'description': 'Communication, alignment, buy-in'},
                    {'criterion': 'Execution Quality', 'weight': 10, 'description': 'Delivery, quality, timeline'}
                ],
                'feedback_style': 'balanced',
                'typical_resources': ['user_satisfaction', 'feature_adoption', 'stakeholder_alignment', 'roadmap_health', 'team_velocity'],
                'typical_personas': ['user', 'engineer', 'marketer', 'executive', 'customer_support', 'sales']
            }
        )
        
        # Seed Product Discovery Simulations
        self._seed_product_discovery(product_domain, ai_config)
        self._seed_prioritization(product_domain, ai_config)
        self._seed_feature_spec(product_domain, ai_config)
        self._seed_stakeholder_management(product_domain, ai_config)
        self._seed_analytics_metrics(product_domain, ai_config)
        
        self.stdout.write(self.style.SUCCESS('Product Management simulations seeded successfully'))
    
    def _seed_product_discovery(self, domain, ai_config):
        """Seed Product Discovery simulations"""
        # Beginner: User Interviews
        SimulationTemplate.objects.get_or_create(
            slug='user-interviews',
            defaults={
                'title': 'User Interviewing',
                'title_ar': 'مقابلات المستخدمين',
                'description': 'Learn to conduct effective user interviews to uncover needs and validate assumptions.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 15,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Market Research
        SimulationTemplate.objects.get_or_create(
            slug='market-research',
            defaults={
                'title': 'Market Research Analysis',
                'title_ar': 'تحليل البحث في السوق',
                'description': 'Conduct comprehensive market research to identify opportunities and validate product ideas.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Product-Market Fit
        SimulationTemplate.objects.get_or_create(
            slug='product-market-fit',
            defaults={
                'title': 'Product-Market Fit Validation',
                'title_ar': 'التحقق من توافق المنتج مع السوق',
                'description': 'Validate product-market fit through metrics, user feedback, and growth analysis.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_prioritization(self, domain, ai_config):
        """Seed Prioritization simulations"""
        # Beginner: Feature Prioritization
        SimulationTemplate.objects.get_or_create(
            slug='feature-prioritization',
            defaults={
                'title': 'Feature Prioritization',
                'title_ar': 'أولوية الميزات',
                'description': 'Learn to prioritize features using frameworks like RICE, ICE, and MoSCoW.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 15,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Roadmap Planning
        SimulationTemplate.objects.get_or_create(
            slug='roadmap-planning',
            defaults={
                'title': 'Roadmap Planning',
                'title_ar': 'تخطيط خارطة الطريق',
                'description': 'Create and communicate product roadmaps that align stakeholders and guide development.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Strategic Trade-offs
        SimulationTemplate.objects.get_or_create(
            slug='strategic-trade-offs',
            defaults={
                'title': 'Strategic Trade-offs',
                'title_ar': 'التنازلات الاستراتيجية',
                'description': 'Make difficult strategic trade-offs between features, markets, and resources.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_feature_spec(self, domain, ai_config):
        """Seed Feature Spec simulations"""
        # Beginner: User Stories
        SimulationTemplate.objects.get_or_create(
            slug='user-stories',
            defaults={
                'title': 'User Stories & Requirements',
                'title_ar': 'قصص المستخدم و المتطلبات',
                'description': 'Write effective user stories and gather detailed requirements for features.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 15,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: PRD Writing
        SimulationTemplate.objects.get_or_create(
            slug='prd-writing',
            defaults={
                'title': 'PRD Writing',
                'title_ar': 'كتابة وثيقة متطلبات المنتج',
                'description': 'Create comprehensive Product Requirements Documents that guide development.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Acceptance Criteria
        SimulationTemplate.objects.get_or_create(
            slug='acceptance-criteria',
            defaults={
                'title': 'Acceptance Criteria Development',
                'title_ar': 'تطوير معايير القبول',
                'description': 'Define clear acceptance criteria that ensure quality and alignment.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_stakeholder_management(self, domain, ai_config):
        """Seed Stakeholder Management simulations"""
        # Beginner: Communication
        SimulationTemplate.objects.get_or_create(
            slug='stakeholder-comms',
            defaults={
                'title': 'Stakeholder Communication',
                'title_ar': 'اتصال أصحاب المصلحة',
                'description': 'Learn to communicate effectively with stakeholders including executives, engineers, and marketing.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 15,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Alignment
        SimulationTemplate.objects.get_or_create(
            slug='stakeholder-alignment',
            defaults={
                'title': 'Stakeholder Alignment',
                'title_ar': 'توحيد أصحاب المصلحة',
                'description': 'Align diverse stakeholders on product vision, priorities, and trade-offs.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Executive Buy-in
        SimulationTemplate.objects.get_or_create(
            slug='executive-buy-in',
            defaults={
                'title': 'Executive Buy-in',
                'title_ar': 'حصول موافقة تنفيذية',
                'description': 'Secure executive buy-in for product initiatives through compelling presentations and data.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_analytics_metrics(self, domain, ai_config):
        """Seed Analytics & Metrics simulations"""
        # Beginner: Metric Definition
        SimulationTemplate.objects.get_or_create(
            slug='metric-definition',
            defaults={
                'title': 'Metric Definition',
                'title_ar': 'تعريف المقاييس',
                'description': 'Define meaningful product metrics and KPIs that drive decision-making.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 15,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Funnel Analysis
        SimulationTemplate.objects.get_or_create(
            slug='funnel-analysis',
            defaults={
                'title': 'Funnel Analysis',
                'title_ar': 'تحليل سلسلة التحويل',
                'description': 'Analyze user funnels to identify drop-off points and optimization opportunities.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Cohort Analysis
        SimulationTemplate.objects.get_or_create(
            slug='cohort-analysis',
            defaults={
                'title': 'Cohort Analysis',
                'title_ar': 'تحليل المجموعات',
                'description': 'Perform cohort analysis to understand user behavior and retention patterns.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )