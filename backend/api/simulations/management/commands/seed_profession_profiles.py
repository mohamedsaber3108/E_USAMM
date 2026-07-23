"""
Seed ProfessionProfile data for dynamic simulations.
Phase 1: Marketing, Business, Product Management
"""

from django.core.management.base import BaseCommand
from api.simulations.models import ProfessionProfile
from api.courses.models import Domain


class Command(BaseCommand):
    help = 'Seed ProfessionProfile data for Marketing, Business, Product Management'

    def handle(self, *args, **options):
        profiles_created = 0

        # Marketing Profile
        marketing_domain = Domain.objects.filter(slug='marketing').first()
        if marketing_domain:
            profile, created = ProfessionProfile.objects.get_or_create(
                domain=marketing_domain,
                defaults={
                    'responsibilities': [
                        'campaign_strategy',
                        'budget_allocation',
                        'audience_targeting',
                        'content_creation',
                        'performance_optimization',
                        'analytics_reporting',
                        'brand_management',
                        'competitor_analysis',
                        'client_communication',
                        'team_coordination',
                        'crisis_management',
                        'trend_adaptation'
                    ],
                    'kpis': [
                        {'id': 'roas', 'name': 'Return on Ad Spend', 'unit': 'x', 'good': 3.0},
                        {'id': 'cac', 'name': 'Customer Acquisition Cost', 'unit': '$', 'good': 30},
                        {'id': 'engagement', 'name': 'Engagement Rate', 'unit': '%', 'good': 4.5},
                        {'id': 'conversion', 'name': 'Conversion Rate', 'unit': '%', 'good': 3.0},
                        {'id': 'brand_awareness', 'name': 'Brand Awareness', 'unit': '%', 'good': 40},
                        {'id': 'budget_efficiency', 'name': 'Budget Utilization', 'unit': '%', 'good': 90}
                    ],
                    'tools': [
                        'google_ads', 'meta_ads', 'analytics', 'crm',
                        'email_platform', 'social_scheduler', 'seo_tools', 'a_b_testing'
                    ],
                    'market_dynamics': [
                        'competitor_campaigns', 'algorithm_changes', 'seasonal_demand',
                        'budget_cuts', 'viral_trends', 'negative_pr', 'new_platform_launch',
                        'economic_downturn', 'industry_regulation'
                    ],
                    'seniority_levels': [
                        {'level': 'junior', 'focus': ['execution', 'reporting', 'content'], 'weeks': 4},
                        {'level': 'mid', 'focus': ['strategy', 'optimization', 'budget', 'team'], 'weeks': 8},
                        {'level': 'senior', 'focus': ['leadership', 'innovation', 'stakeholders', 'crisis'], 'weeks': 12}
                    ],
                    'company_templates': [
                        {'name': 'TechCorp', 'size': '50 employees', 'industry': 'SaaS'},
                        {'name': 'RetailMax', 'size': '200 employees', 'industry': 'E-commerce'},
                        {'name': 'BrandLaunch', 'size': '10 employees', 'industry': 'Startup'},
                        {'name': 'GlobalMedia', 'size': '500 employees', 'industry': 'Media'}
                    ]
                }
            )
            if created:
                profiles_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created Marketing ProfessionProfile'))

        # Business Profile
        business_domain = Domain.objects.filter(slug='business').first()
        if business_domain:
            profile, created = ProfessionProfile.objects.get_or_create(
                domain=business_domain,
                defaults={
                    'responsibilities': [
                        'strategic_planning',
                        'financial_management',
                        'market_analysis',
                        'competitive_positioning',
                        'revenue_growth',
                        'cost_optimization',
                        'stakeholder_management',
                        'risk_assessment',
                        'partnership_development',
                        'operational_efficiency',
                        'team_leadership',
                        'crisis_response'
                    ],
                    'kpis': [
                        {'id': 'revenue', 'name': 'Monthly Revenue', 'unit': '$', 'good': 100000},
                        {'id': 'profit_margin', 'name': 'Profit Margin', 'unit': '%', 'good': 20},
                        {'id': 'cash_runway', 'name': 'Cash Runway', 'unit': 'months', 'good': 12},
                        {'id': 'customer_retention', 'name': 'Retention Rate', 'unit': '%', 'good': 85},
                        {'id': 'team_productivity', 'name': 'Team Productivity', 'unit': 'score', 'good': 80},
                        {'id': 'market_share', 'name': 'Market Share', 'unit': '%', 'good': 15}
                    ],
                    'tools': [
                        'financial_software', 'crm', 'project_management',
                        'analytics_dashboard', 'forecasting_tools', 'collaboration_platform'
                    ],
                    'market_dynamics': [
                        'competitor_pricing', 'market_saturation', 'economic_conditions',
                        'regulatory_changes', 'technology_disruption', 'customer_preferences',
                        'talent_market', 'supply_chain_issues', 'funding_environment'
                    ],
                    'seniority_levels': [
                        {'level': 'junior', 'focus': ['operations', 'analysis', 'reporting'], 'weeks': 4},
                        {'level': 'mid', 'focus': ['strategy', 'partnerships', 'optimization'], 'weeks': 8},
                        {'level': 'senior', 'focus': ['vision', 'transformation', 'board_management'], 'weeks': 12}
                    ],
                    'company_templates': [
                        {'name': 'TaskFlow', 'size': '50 employees', 'industry': 'SaaS'},
                        {'name': 'LocalVenture', 'size': '15 employees', 'industry': 'Services'},
                        {'name': 'ScaleCo', 'size': '150 employees', 'industry': 'Marketplace'},
                        {'name': 'InnovateLabs', 'size': '30 employees', 'industry': 'FinTech'}
                    ]
                }
            )
            if created:
                profiles_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created Business ProfessionProfile'))

        # Product Management Profile
        product_domain = Domain.objects.filter(name__icontains='Product').first()
        if not product_domain:
            product_domain = Domain.objects.filter(slug='business').first()  # Fallback

        if product_domain and product_domain.slug != 'business':  # Avoid duplicate if no Product domain
            profile, created = ProfessionProfile.objects.get_or_create(
                domain=product_domain,
                defaults={
                    'responsibilities': [
                        'product_vision',
                        'roadmap_planning',
                        'feature_prioritization',
                        'user_research',
                        'stakeholder_alignment',
                        'sprint_planning',
                        'metrics_definition',
                        'competitive_analysis',
                        'go_to_market',
                        'feedback_synthesis',
                        'technical_collaboration',
                        'launch_execution'
                    ],
                    'kpis': [
                        {'id': 'user_adoption', 'name': 'User Adoption Rate', 'unit': '%', 'good': 60},
                        {'id': 'nps', 'name': 'Net Promoter Score', 'unit': 'score', 'good': 50},
                        {'id': 'feature_usage', 'name': 'Feature Usage', 'unit': '%', 'good': 40},
                        {'id': 'time_to_value', 'name': 'Time to Value', 'unit': 'days', 'good': 7},
                        {'id': 'churn_reduction', 'name': 'Churn Reduction', 'unit': '%', 'good': -15},
                        {'id': 'sprint_velocity', 'name': 'Sprint Velocity', 'unit': 'points', 'good': 40}
                    ],
                    'tools': [
                        'jira', 'figma', 'analytics', 'user_testing',
                        'roadmap_tool', 'slack', 'sql', 'prototyping'
                    ],
                    'market_dynamics': [
                        'competitor_features', 'user_expectations', 'technology_trends',
                        'platform_changes', 'regulatory_requirements', 'team_capacity',
                        'technical_debt', 'market_opportunity', 'customer_churn'
                    ],
                    'seniority_levels': [
                        {'level': 'junior', 'focus': ['features', 'execution', 'metrics'], 'weeks': 4},
                        {'level': 'mid', 'focus': ['roadmap', 'stakeholders', 'strategy'], 'weeks': 8},
                        {'level': 'senior', 'focus': ['vision', 'platform', 'organization'], 'weeks': 12}
                    ],
                    'company_templates': [
                        {'name': 'AppCo', 'size': '40 employees', 'industry': 'Mobile App'},
                        {'name': 'DataPlatform', 'size': '80 employees', 'industry': 'B2B SaaS'},
                        {'name': 'ConsumerTech', 'size': '200 employees', 'industry': 'Consumer Tech'},
                        {'name': 'StartupPM', 'size': '12 employees', 'industry': 'Early-stage Startup'}
                    ]
                }
            )
            if created:
                profiles_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created Product Management ProfessionProfile'))

        if profiles_created == 0:
            self.stdout.write(self.style.WARNING('All ProfessionProfiles already exist'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Successfully created {profiles_created} ProfessionProfiles'))
