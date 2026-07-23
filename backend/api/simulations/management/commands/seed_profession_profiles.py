"""
Seed ProfessionProfile data for dynamic simulations.
Phase A: All 10 core professions (Marketing, Business, Product, Project Mgmt,
Entrepreneurship, Sales, HR, Finance, Software Engineering, UX/UI Design)
"""

from django.core.management.base import BaseCommand
from api.simulations.models import ProfessionProfile
from api.courses.models import Domain


class Command(BaseCommand):
    help = 'Seed ProfessionProfile data for all core professions'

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

        # Project Management Profile
        pm_domain = Domain.objects.filter(name__icontains='Project').first()
        if not pm_domain:
            pm_domain = Domain.objects.filter(slug='business').first()

        if pm_domain:
            profile, created = ProfessionProfile.objects.get_or_create(
                domain=pm_domain,
                defaults={
                    'responsibilities': [
                        'project_planning',
                        'timeline_management',
                        'resource_allocation',
                        'risk_management',
                        'stakeholder_coordination',
                        'budget_tracking',
                        'team_communication',
                        'scope_management',
                        'deliverable_tracking',
                        'issue_resolution',
                        'process_improvement',
                        'status_reporting'
                    ],
                    'kpis': [
                        {'id': 'on_time_delivery', 'name': 'On-Time Delivery', 'unit': '%', 'good': 90},
                        {'id': 'budget_variance', 'name': 'Budget Variance', 'unit': '%', 'good': 5},
                        {'id': 'team_velocity', 'name': 'Team Velocity', 'unit': 'points', 'good': 50},
                        {'id': 'stakeholder_satisfaction', 'name': 'Stakeholder Satisfaction', 'unit': 'score', 'good': 85},
                        {'id': 'scope_creep', 'name': 'Scope Creep', 'unit': '%', 'good': 10},
                        {'id': 'risk_mitigation', 'name': 'Risk Mitigation Rate', 'unit': '%', 'good': 80}
                    ],
                    'tools': [
                        'jira', 'asana', 'trello', 'ms_project',
                        'slack', 'gantt_charts', 'confluence', 'excel'
                    ],
                    'market_dynamics': [
                        'resource_availability', 'priority_changes', 'technical_blockers',
                        'stakeholder_demands', 'deadline_pressure', 'team_turnover',
                        'dependency_delays', 'scope_changes', 'budget_cuts'
                    ],
                    'seniority_levels': [
                        {'level': 'junior', 'focus': ['coordination', 'tracking', 'reporting'], 'weeks': 4},
                        {'level': 'mid', 'focus': ['planning', 'risk', 'stakeholders', 'delivery'], 'weeks': 8},
                        {'level': 'senior', 'focus': ['strategy', 'portfolio', 'transformation', 'leadership'], 'weeks': 12}
                    ],
                    'company_templates': [
                        {'name': 'BuildIt', 'size': '100 employees', 'industry': 'Construction Tech'},
                        {'name': 'DevSquad', 'size': '30 employees', 'industry': 'Software Agency'},
                        {'name': 'ConsultCorp', 'size': '250 employees', 'industry': 'Consulting'},
                        {'name': 'LaunchPad', 'size': '15 employees', 'industry': 'Startup Studio'}
                    ]
                }
            )
            if created:
                profiles_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created Project Management ProfessionProfile'))

        # Entrepreneurship Profile
        entrepreneur_domain = Domain.objects.filter(name__icontains='Entrepreneur').first()
        if not entrepreneur_domain:
            entrepreneur_domain = Domain.objects.filter(slug='business').first()

        if entrepreneur_domain:
            profile, created = ProfessionProfile.objects.get_or_create(
                domain=entrepreneur_domain,
                defaults={
                    'responsibilities': [
                        'market_validation',
                        'mvp_development',
                        'fundraising',
                        'pitch_preparation',
                        'customer_discovery',
                        'pivot_decisions',
                        'team_building',
                        'financial_planning',
                        'growth_strategy',
                        'partnership_development',
                        'brand_positioning',
                        'crisis_management'
                    ],
                    'kpis': [
                        {'id': 'mrr', 'name': 'Monthly Recurring Revenue', 'unit': '$', 'good': 10000},
                        {'id': 'user_growth', 'name': 'User Growth Rate', 'unit': '%', 'good': 20},
                        {'id': 'burn_rate', 'name': 'Burn Rate', 'unit': '$', 'good': 15000},
                        {'id': 'product_market_fit', 'name': 'PMF Score', 'unit': 'score', 'good': 70},
                        {'id': 'fundraising_progress', 'name': 'Funding Secured', 'unit': '$', 'good': 500000},
                        {'id': 'team_retention', 'name': 'Team Retention', 'unit': '%', 'good': 90}
                    ],
                    'tools': [
                        'lean_canvas', 'pitch_deck', 'cap_table', 'financial_model',
                        'crm', 'analytics', 'prototyping', 'investor_network'
                    ],
                    'market_dynamics': [
                        'investor_interest', 'competitor_launches', 'market_timing',
                        'regulatory_changes', 'team_availability', 'customer_feedback',
                        'funding_environment', 'technology_trends', 'economic_conditions'
                    ],
                    'seniority_levels': [
                        {'level': 'junior', 'focus': ['validation', 'mvp', 'customers'], 'weeks': 4},
                        {'level': 'mid', 'focus': ['growth', 'fundraising', 'team', 'scaling'], 'weeks': 8},
                        {'level': 'senior', 'focus': ['exits', 'series_funding', 'board', 'expansion'], 'weeks': 12}
                    ],
                    'company_templates': [
                        {'name': 'TechVenture', 'size': '5 employees', 'industry': 'SaaS Startup'},
                        {'name': 'LocalHero', 'size': '3 employees', 'industry': 'Local Services'},
                        {'name': 'DeepTech', 'size': '8 employees', 'industry': 'AI/ML'},
                        {'name': 'ImpactCo', 'size': '6 employees', 'industry': 'Social Enterprise'}
                    ]
                }
            )
            if created:
                profiles_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created Entrepreneurship ProfessionProfile'))

        # Sales Profile
        sales_domain = Domain.objects.filter(name__icontains='Sales').first()
        if not sales_domain:
            sales_domain = Domain.objects.filter(slug='business').first()

        if sales_domain:
            profile, created = ProfessionProfile.objects.get_or_create(
                domain=sales_domain,
                defaults={
                    'responsibilities': [
                        'lead_generation',
                        'prospecting',
                        'qualification',
                        'pipeline_management',
                        'negotiation',
                        'closing',
                        'relationship_building',
                        'needs_discovery',
                        'demo_delivery',
                        'objection_handling',
                        'account_management',
                        'quota_tracking'
                    ],
                    'kpis': [
                        {'id': 'quota_attainment', 'name': 'Quota Attainment', 'unit': '%', 'good': 100},
                        {'id': 'win_rate', 'name': 'Win Rate', 'unit': '%', 'good': 25},
                        {'id': 'avg_deal_size', 'name': 'Average Deal Size', 'unit': '$', 'good': 50000},
                        {'id': 'sales_cycle', 'name': 'Sales Cycle Length', 'unit': 'days', 'good': 45},
                        {'id': 'pipeline_velocity', 'name': 'Pipeline Velocity', 'unit': '$', 'good': 200000},
                        {'id': 'customer_retention', 'name': 'Customer Retention', 'unit': '%', 'good': 85}
                    ],
                    'tools': [
                        'crm', 'linkedin_sales_nav', 'email_automation', 'call_recording',
                        'calendar_scheduling', 'proposal_software', 'contract_management', 'forecasting'
                    ],
                    'market_dynamics': [
                        'competitor_pricing', 'buyer_budget_cycles', 'market_demand',
                        'economic_conditions', 'product_updates', 'customer_churn',
                        'territory_changes', 'pricing_pressure', 'new_competitors'
                    ],
                    'seniority_levels': [
                        {'level': 'junior', 'focus': ['prospecting', 'qualification', 'demos'], 'weeks': 4},
                        {'level': 'mid', 'focus': ['closing', 'accounts', 'upselling', 'pipeline'], 'weeks': 8},
                        {'level': 'senior', 'focus': ['strategy', 'enterprise', 'team', 'forecasting'], 'weeks': 12}
                    ],
                    'company_templates': [
                        {'name': 'SaaSMax', 'size': '80 employees', 'industry': 'B2B SaaS'},
                        {'name': 'EnterpriseTech', 'size': '500 employees', 'industry': 'Enterprise Software'},
                        {'name': 'StartupSales', 'size': '12 employees', 'industry': 'Early Stage'},
                        {'name': 'ConsumerGoods', 'size': '200 employees', 'industry': 'E-commerce'}
                    ]
                }
            )
            if created:
                profiles_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created Sales ProfessionProfile'))

        # Human Resources Profile
        hr_domain = Domain.objects.filter(name__icontains='Human Resources').first()
        if not hr_domain:
            hr_domain = Domain.objects.filter(slug='business').first()

        if hr_domain:
            profile, created = ProfessionProfile.objects.get_or_create(
                domain=hr_domain,
                defaults={
                    'responsibilities': [
                        'recruitment',
                        'onboarding',
                        'performance_management',
                        'employee_relations',
                        'compensation_planning',
                        'talent_development',
                        'conflict_resolution',
                        'policy_enforcement',
                        'culture_building',
                        'offboarding',
                        'compliance',
                        'workforce_planning'
                    ],
                    'kpis': [
                        {'id': 'time_to_hire', 'name': 'Time to Hire', 'unit': 'days', 'good': 30},
                        {'id': 'employee_retention', 'name': 'Employee Retention', 'unit': '%', 'good': 90},
                        {'id': 'engagement_score', 'name': 'Engagement Score', 'unit': 'score', 'good': 80},
                        {'id': 'offer_acceptance', 'name': 'Offer Acceptance Rate', 'unit': '%', 'good': 85},
                        {'id': 'training_completion', 'name': 'Training Completion', 'unit': '%', 'good': 95},
                        {'id': 'diversity_ratio', 'name': 'Diversity Hiring', 'unit': '%', 'good': 40}
                    ],
                    'tools': [
                        'ats', 'hris', 'performance_review', 'survey_platform',
                        'learning_management', 'payroll', 'onboarding_platform', 'slack'
                    ],
                    'market_dynamics': [
                        'talent_shortage', 'salary_inflation', 'remote_work_demand',
                        'regulatory_changes', 'employee_expectations', 'competition_for_talent',
                        'economic_layoffs', 'skill_gaps', 'cultural_shifts'
                    ],
                    'seniority_levels': [
                        {'level': 'junior', 'focus': ['recruitment', 'onboarding', 'admin'], 'weeks': 4},
                        {'level': 'mid', 'focus': ['performance', 'culture', 'relations', 'development'], 'weeks': 8},
                        {'level': 'senior', 'focus': ['strategy', 'transformation', 'leadership', 'org_design'], 'weeks': 12}
                    ],
                    'company_templates': [
                        {'name': 'TechGrowth', 'size': '150 employees', 'industry': 'Tech Scale-up'},
                        {'name': 'RetailCorp', 'size': '500 employees', 'industry': 'Retail'},
                        {'name': 'StartupHR', 'size': '20 employees', 'industry': 'Startup'},
                        {'name': 'HealthcarePlus', 'size': '300 employees', 'industry': 'Healthcare'}
                    ]
                }
            )
            if created:
                profiles_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created Human Resources ProfessionProfile'))

        # Finance Profile
        finance_domain = Domain.objects.filter(name__icontains='Finance').first()
        if not finance_domain:
            finance_domain = Domain.objects.filter(slug='business').first()

        if finance_domain:
            profile, created = ProfessionProfile.objects.get_or_create(
                domain=finance_domain,
                defaults={
                    'responsibilities': [
                        'financial_planning',
                        'budgeting',
                        'forecasting',
                        'financial_reporting',
                        'cash_flow_management',
                        'investment_analysis',
                        'cost_control',
                        'audit_preparation',
                        'tax_planning',
                        'risk_assessment',
                        'stakeholder_reporting',
                        'variance_analysis'
                    ],
                    'kpis': [
                        {'id': 'gross_margin', 'name': 'Gross Margin', 'unit': '%', 'good': 60},
                        {'id': 'operating_cashflow', 'name': 'Operating Cash Flow', 'unit': '$', 'good': 100000},
                        {'id': 'budget_accuracy', 'name': 'Budget Accuracy', 'unit': '%', 'good': 95},
                        {'id': 'days_sales_outstanding', 'name': 'DSO', 'unit': 'days', 'good': 30},
                        {'id': 'current_ratio', 'name': 'Current Ratio', 'unit': 'ratio', 'good': 2.0},
                        {'id': 'ebitda_margin', 'name': 'EBITDA Margin', 'unit': '%', 'good': 25}
                    ],
                    'tools': [
                        'quickbooks', 'excel', 'financial_modeling', 'erp',
                        'tableau', 'sql', 'forecasting_software', 'audit_tools'
                    ],
                    'market_dynamics': [
                        'economic_cycles', 'interest_rates', 'currency_fluctuations',
                        'regulatory_changes', 'tax_law_changes', 'market_volatility',
                        'funding_availability', 'inflation', 'supplier_pricing'
                    ],
                    'seniority_levels': [
                        {'level': 'junior', 'focus': ['reporting', 'reconciliation', 'analysis'], 'weeks': 4},
                        {'level': 'mid', 'focus': ['budgeting', 'forecasting', 'variance', 'planning'], 'weeks': 8},
                        {'level': 'senior', 'focus': ['strategy', 'investments', 'board', 'ma'], 'weeks': 12}
                    ],
                    'company_templates': [
                        {'name': 'FinTechCo', 'size': '100 employees', 'industry': 'FinTech'},
                        {'name': 'ManufactureCorp', 'size': '400 employees', 'industry': 'Manufacturing'},
                        {'name': 'InvestGroup', 'size': '50 employees', 'industry': 'Investment Firm'},
                        {'name': 'StartupFinance', 'size': '15 employees', 'industry': 'Startup'}
                    ]
                }
            )
            if created:
                profiles_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created Finance ProfessionProfile'))

        # Software Engineering Profile
        software_domain = Domain.objects.filter(slug='programming').first()
        if not software_domain:
            software_domain = Domain.objects.filter(name__icontains='Software').first()

        if software_domain:
            profile, created = ProfessionProfile.objects.get_or_create(
                domain=software_domain,
                defaults={
                    'responsibilities': [
                        'architecture_design',
                        'code_implementation',
                        'code_review',
                        'testing',
                        'debugging',
                        'performance_optimization',
                        'technical_documentation',
                        'sprint_planning',
                        'technical_debt_management',
                        'security_implementation',
                        'deployment',
                        'mentoring'
                    ],
                    'kpis': [
                        {'id': 'code_quality', 'name': 'Code Quality Score', 'unit': 'score', 'good': 85},
                        {'id': 'bug_density', 'name': 'Bug Density', 'unit': 'bugs/kloc', 'good': 5},
                        {'id': 'test_coverage', 'name': 'Test Coverage', 'unit': '%', 'good': 80},
                        {'id': 'deployment_frequency', 'name': 'Deployment Frequency', 'unit': 'per_week', 'good': 5},
                        {'id': 'mean_time_to_recovery', 'name': 'MTTR', 'unit': 'hours', 'good': 2},
                        {'id': 'technical_debt', 'name': 'Tech Debt Ratio', 'unit': '%', 'good': 15}
                    ],
                    'tools': [
                        'git', 'vscode', 'docker', 'kubernetes',
                        'ci_cd', 'monitoring', 'testing_framework', 'code_review'
                    ],
                    'market_dynamics': [
                        'framework_updates', 'security_vulnerabilities', 'infrastructure_costs',
                        'performance_requirements', 'team_capacity', 'technical_debt',
                        'scalability_demands', 'compliance_requirements', 'technology_obsolescence'
                    ],
                    'seniority_levels': [
                        {'level': 'junior', 'focus': ['implementation', 'testing', 'debugging'], 'weeks': 4},
                        {'level': 'mid', 'focus': ['architecture', 'optimization', 'reviews', 'design'], 'weeks': 8},
                        {'level': 'senior', 'focus': ['platform', 'technical_strategy', 'mentoring', 'standards'], 'weeks': 12}
                    ],
                    'company_templates': [
                        {'name': 'CloudApp', 'size': '60 employees', 'industry': 'SaaS Platform'},
                        {'name': 'MobileTech', 'size': '30 employees', 'industry': 'Mobile Apps'},
                        {'name': 'EnterpriseIT', 'size': '200 employees', 'industry': 'Enterprise Software'},
                        {'name': 'StartupDev', 'size': '10 employees', 'industry': 'Tech Startup'}
                    ]
                }
            )
            if created:
                profiles_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created Software Engineering ProfessionProfile'))

        # UX/UI Design Profile
        design_domain = Domain.objects.filter(name__icontains='Design').first()
        if not design_domain:
            design_domain = Domain.objects.filter(slug='business').first()

        if design_domain:
            profile, created = ProfessionProfile.objects.get_or_create(
                domain=design_domain,
                defaults={
                    'responsibilities': [
                        'user_research',
                        'wireframing',
                        'prototyping',
                        'visual_design',
                        'interaction_design',
                        'usability_testing',
                        'design_system_management',
                        'stakeholder_presentations',
                        'a_b_testing',
                        'accessibility_compliance',
                        'design_reviews',
                        'user_journey_mapping'
                    ],
                    'kpis': [
                        {'id': 'user_satisfaction', 'name': 'User Satisfaction', 'unit': 'score', 'good': 85},
                        {'id': 'task_completion_rate', 'name': 'Task Completion Rate', 'unit': '%', 'good': 90},
                        {'id': 'time_on_task', 'name': 'Time on Task', 'unit': 'seconds', 'good': 30},
                        {'id': 'error_rate', 'name': 'User Error Rate', 'unit': '%', 'good': 5},
                        {'id': 'nps', 'name': 'Net Promoter Score', 'unit': 'score', 'good': 60},
                        {'id': 'conversion_rate', 'name': 'Conversion Rate', 'unit': '%', 'good': 5}
                    ],
                    'tools': [
                        'figma', 'sketch', 'adobe_xd', 'principle',
                        'user_testing', 'analytics', 'miro', 'invision'
                    ],
                    'market_dynamics': [
                        'design_trends', 'user_expectations', 'device_fragmentation',
                        'accessibility_standards', 'competitive_designs', 'brand_guidelines',
                        'technology_constraints', 'user_feedback', 'business_priorities'
                    ],
                    'seniority_levels': [
                        {'level': 'junior', 'focus': ['wireframes', 'visual_design', 'testing'], 'weeks': 4},
                        {'level': 'mid', 'focus': ['research', 'systems', 'interaction', 'strategy'], 'weeks': 8},
                        {'level': 'senior', 'focus': ['vision', 'leadership', 'methodology', 'org_design'], 'weeks': 12}
                    ],
                    'company_templates': [
                        {'name': 'DesignFirst', 'size': '40 employees', 'industry': 'Design Agency'},
                        {'name': 'ProductCo', 'size': '120 employees', 'industry': 'Consumer Tech'},
                        {'name': 'B2BApp', 'size': '70 employees', 'industry': 'B2B SaaS'},
                        {'name': 'StartupDesign', 'size': '8 employees', 'industry': 'Startup'}
                    ]
                }
            )
            if created:
                profiles_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created UX/UI Design ProfessionProfile'))

        if profiles_created == 0:
            self.stdout.write(self.style.WARNING('All ProfessionProfiles already exist'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Successfully created {profiles_created} ProfessionProfiles'))
