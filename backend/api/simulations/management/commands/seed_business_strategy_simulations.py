"""
Seed Business Strategy simulations for:
- Strategy Consulting
- Operations Management
- Financial Planning
- Business Development
- Risk Management
- Change Management
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain

class Command(BaseCommand):
    help = 'Seed Business Strategy domain simulations'
    
    def handle(self, *args, **options):
        # Get or create Business domain
        business_domain, _ = Domain.objects.get_or_create(
            slug='business',
            defaults={
                'name': 'Business',
                'name_ar': 'الأعمال والاستراتيجية',
                'description': 'Business management, strategy, and operations',
                'icon': '💼',
                'color_hex': '#6366F1'
            }
        )
        
        # Create Business Strategy AI Config
        ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='business-strategy',
            defaults={
                'narrator_prompt': 'You are a business strategy narrator. Create realistic business scenarios with strategic decisions, operational challenges, and financial considerations.',
                'evaluator_prompt': 'You are a business strategy expert evaluating decisions. Score based on strategic thinking (35%), financial acumen (25%), operational efficiency (20%), stakeholder alignment (10%), and long-term impact (10%).',
                'coach_prompt': 'You are a business strategy mentor providing guidance on strategic planning, financial management, and operational excellence.',
                'npc_base_prompt': 'You are a business stakeholder (executive, investor, department head, partner). Express realistic business concerns and priorities.',
                'evaluation_rubric': [
                    {'criterion': 'Strategic Thinking', 'weight': 35, 'description': 'Long-term vision, market awareness, competitive positioning'},
                    {'criterion': 'Financial Acumen', 'weight': 25, 'description': 'Financial analysis, ROI, cost management'},
                    {'criterion': 'Operational Efficiency', 'weight': 20, 'description': 'Process optimization, resource allocation, execution'},
                    {'criterion': 'Stakeholder Alignment', 'weight': 10, 'description': 'Communication, buy-in, collaboration'},
                    {'criterion': 'Long-Term Impact', 'weight': 10, 'description': 'Sustainability, growth potential, risk mitigation'}
                ],
                'feedback_style': 'balanced',
                'typical_resources': ['revenue_growth', 'profit_margin', 'operational_efficiency', 'stakeholder_satisfaction', 'market_share'],
                'typical_personas': ['ceo', 'cfo', 'cdo', 'board_member', 'investor', 'department_head']
            }
        )
        
        # Seed Strategy Consulting Simulations
        self._seed_strategy_consulting(business_domain, ai_config)
        self._seed_operations_management(business_domain, ai_config)
        self._seed_financial_planning(business_domain, ai_config)
        self._seed_business_development(business_domain, ai_config)
        self._seed_risk_management(business_domain, ai_config)
        
        self.stdout.write(self.style.SUCCESS('Business Strategy simulations seeded successfully'))
    
    def _seed_strategy_consulting(self, domain, ai_config):
        """Seed Strategy Consulting simulations"""
        # Beginner: SWOT Analysis
        SimulationTemplate.objects.get_or_create(
            slug='swot-analysis',
            defaults={
                'title': 'SWOT Analysis',
                'title_ar': 'تحليل SWOT',
                'description': 'Learn to conduct SWOT analysis and translate findings into strategic recommendations.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 180,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Porter\'s Five Forces
        SimulationTemplate.objects.get_or_create(
            slug='five-forces',
            defaults={
                'title': 'Porter\'s Five Forces Analysis',
                'title_ar': 'تحليل قوى بورتر الخمس',
                'description': 'Apply Porter\'s Five Forces framework to analyze industry competitiveness and strategy.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Corporate Strategy
        SimulationTemplate.objects.get_or_create(
            slug='corporate-strategy',
            defaults={
                'title': 'Corporate Strategy Decision',
                'title_ar': 'قرار الاستراتيجية المؤسسية',
                'description': 'Make high-level corporate strategy decisions including M&A, diversification, and international expansion.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 35,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 350,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_operations_management(self, domain, ai_config):
        """Seed Operations Management simulations"""
        # Beginner: Process Optimization
        SimulationTemplate.objects.get_or_create(
            slug='process-optimization',
            defaults={
                'title': 'Process Optimization',
                'title_ar': 'تحسين العمليات',
                'description': 'Identify inefficiencies in business processes and implement optimization solutions.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 180,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Supply Chain Management
        SimulationTemplate.objects.get_or_create(
            slug='supply-chain',
            defaults={
                'title': 'Supply Chain Management',
                'title_ar': 'إدارة سلسلة التوريد',
                'description': 'Manage supply chain operations including procurement, logistics, and inventory optimization.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Lean Six Sigma
        SimulationTemplate.objects.get_or_create(
            slug='lean-six-sigma',
            defaults={
                'title': 'Lean Six Sigma Implementation',
                'title_ar': 'تطبيق Lean Six Sigma',
                'description': 'Implement Lean Six Sigma methodologies to drive operational excellence and quality improvement.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 35,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 350,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_financial_planning(self, domain, ai_config):
        """Seed Financial Planning simulations"""
        # Beginner: Budgeting
        SimulationTemplate.objects.get_or_create(
            slug='budgeting',
            defaults={
                'title': 'Budgeting & Forecasting',
                'title_ar': 'الميزانية والتوقعات',
                'description': 'Create realistic budgets and financial forecasts for business units.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 180,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Financial Analysis
        SimulationTemplate.objects.get_or_create(
            slug='financial-analysis',
            defaults={
                'title': 'Financial Analysis & Decision Making',
                'title_ar': 'التحليل المالي واتخاذ القرار',
                'description': 'Analyze financial statements and make data-driven business decisions.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Investment Analysis
        SimulationTemplate.objects.get_or_create(
            slug='investment-analysis',
            defaults={
                'title': 'Investment Analysis',
                'title_ar': 'تحليل الاستثمارات',
                'description': 'Evaluate investment opportunities using NPV, IRR, and other financial metrics.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 300,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_business_development(self, domain, ai_config):
        """Seed Business Development simulations"""
        # Beginner: Partnership Identification
        SimulationTemplate.objects.get_or_create(
            slug='partnership-id',
            defaults={
                'title': 'Partnership Identification',
                'title_ar': 'تحديد الشراكات',
                'description': 'Identify potential partners and evaluate partnership opportunities.',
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
        
        # Intermediate: Deal Structuring
        SimulationTemplate.objects.get_or_create(
            slug='deal-structuring',
            defaults={
                'title': 'Deal Structuring',
                'title_ar': 'هيكلة الصفقات',
                'description': 'Structure business deals including terms, pricing, and risk allocation.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Strategic Alliance Management
        SimulationTemplate.objects.get_or_create(
            slug='strategic-alliance',
            defaults={
                'title': 'Strategic Alliance Management',
                'title_ar': 'إدارة التحالفات الاستراتيجية',
                'description': 'Manage strategic alliances and partnerships for mutual growth.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 300,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_risk_management(self, domain, ai_config):
        """Seed Risk Management simulations"""
        # Beginner: Risk Identification
        SimulationTemplate.objects.get_or_create(
            slug='risk-identification',
            defaults={
                'title': 'Risk Identification',
                'title_ar': 'تحديد المخاطر',
                'description': 'Identify and categorize business risks across operational, financial, and strategic domains.',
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
        
        # Intermediate: Risk Mitigation
        SimulationTemplate.objects.get_or_create(
            slug='risk-mitigation',
            defaults={
                'title': 'Risk Mitigation Strategies',
                'title_ar': 'استراتيجيات تقليل المخاطر',
                'description': 'Develop and implement risk mitigation strategies for identified business risks.',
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
        
        # Advanced: Crisis Management
        SimulationTemplate.objects.get_or_create(
            slug='crisis-management',
            defaults={
                'title': 'Crisis Management',
                'title_ar': 'إدارة الأزمات',
                'description': 'Lead organizational response during business crises including financial, reputational, and operational threats.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'soft',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 300,
                'ai_config': ai_config,
                'is_active': True
            }
        )