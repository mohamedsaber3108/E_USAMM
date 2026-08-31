"""
Seed Data Analysis simulations for:
- Data Analysis
- Business Intelligence
- Data Engineering
- Data Science
- Data Storytelling
- Data Governance
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain

class Command(BaseCommand):
    help = 'Seed Data Analysis domain simulations'
    
    def handle(self, *args, **options):
        # Get or create Data domain
        data_domain, _ = Domain.objects.get_or_create(
            slug='data',
            defaults={
                'name': 'Data & Analytics',
                'name_ar': 'البيانات والتحليلات',
                'description': 'Data analysis, engineering, and analytics professions',
                'icon': '📊',
                'color_hex': '#F59E0B'
            }
        )
        
        # Create Data Analysis AI Config
        ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='data-analysis',
            defaults={
                'narrator_prompt': 'You are a data analysis narrator. Create realistic data scenarios with business questions, data quality issues, and storytelling challenges.',
                'evaluator_prompt': 'You are a data expert evaluating analysis decisions. Score based on analytical rigor (35%), business alignment (25%), data quality (20%), and storytelling (20%).',
                'coach_prompt': 'You are a data mentor providing guidance on analysis techniques, visualization, and communication.',
                'npc_base_prompt': 'You are a data stakeholder (business user, analyst, engineer, executive). Express realistic data needs and concerns.',
                'evaluation_rubric': [
                    {'criterion': 'Analytical Rigor', 'weight': 35, 'description': 'Statistical validity, methodology, conclusions'},
                    {'criterion': 'Business Alignment', 'weight': 25, 'description': 'Relevance to business questions, actionable insights'},
                    {'criterion': 'Data Quality', 'weight': 20, 'description': 'Data cleaning, validation, handling missing data'},
                    {'criterion': 'Storytelling', 'weight': 20, 'description': 'Communication, visualization, narrative flow'}
                ],
                'feedback_style': 'balanced',
                'typical_resources': ['data_quality_score', 'analysis_time', 'stakeholder_satisfaction', 'insight_actionability', 'visualization_quality'],
                'typical_personas': ['business_stakeholder', 'data_engineer', 'senior_analyst', 'cfo', 'marketing_manager']
            }
        )
        
        # Seed Data Analysis Simulations
        self._seed_data_analysis(data_domain, ai_config)
        self._seed_business_intelligence(data_domain, ai_config)
        self._seed_data_engineering(data_domain, ai_config)
        self._seed_data_science(data_domain, ai_config)
        self._seed_data_storytelling(data_domain, ai_config)
        
        self.stdout.write(self.style.SUCCESS('Data Analysis simulations seeded successfully'))
    
    def _seed_data_analysis(self, domain, ai_config):
        """Seed Data Analysis simulations"""
        # Beginner: Exploratory Data Analysis
        SimulationTemplate.objects.get_or_create(
            slug='eda-basics',
            defaults={
                'title': 'Exploratory Data Analysis',
                'title_ar': 'تحليل البيانات الاستكشافي',
                'description': 'Learn EDA techniques to understand data patterns, identify outliers, and generate hypotheses.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'data',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 180,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Statistical Analysis
        SimulationTemplate.objects.get_or_create(
            slug='statistical-analysis',
            defaults={
                'title': 'Statistical Analysis',
                'title_ar': 'التحليل الإحصائي',
                'description': 'Apply statistical tests, confidence intervals, and hypothesis testing to business data.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'data',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Causal Inference
        SimulationTemplate.objects.get_or_create(
            slug='causal-inference',
            defaults={
                'title': 'Causal Inference',
                'title_ar': 'الاستدلال السببي',
                'description': 'Advanced techniques for establishing causality in observational data.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'data',
                'time_mode': 'relaxed',
                'estimated_minutes': 35,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 350,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_business_intelligence(self, domain, ai_config):
        """Seed Business Intelligence simulations"""
        # Beginner: Dashboard Creation
        SimulationTemplate.objects.get_or_create(
            slug='dashboard-basics',
            defaults={
                'title': 'Dashboard Creation',
                'title_ar': 'إنشاء لوحة المعلومات',
                'description': 'Build effective dashboards with KPIs, filters, and interactive elements.',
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
        
        # Intermediate: KPI Design
        SimulationTemplate.objects.get_or_create(
            slug='kpi-design',
            defaults={
                'title': 'KPI Design & Tracking',
                'title_ar': 'تصميم و تتبع مؤشرات الأداء',
                'description': 'Design meaningful KPIs, set targets, and implement tracking systems.',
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
        
        # Advanced: Predictive Analytics
        SimulationTemplate.objects.get_or_create(
            slug='predictive-analytics',
            defaults={
                'title': 'Predictive Analytics',
                'title_ar': 'التحليل التنبؤي',
                'description': 'Build predictive models and integrate them into business dashboards.',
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
    
    def _seed_data_engineering(self, domain, ai_config):
        """Seed Data Engineering simulations"""
        # Beginner: ETL Pipeline
        SimulationTemplate.objects.get_or_create(
            slug='etl-basics',
            defaults={
                'title': 'ETL Pipeline Design',
                'title_ar': 'تصميم خطوط ETL',
                'description': 'Design and implement ETL pipelines for data ingestion and transformation.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Data Warehouse
        SimulationTemplate.objects.get_or_create(
            slug='data-warehouse',
            defaults={
                'title': 'Data Warehouse Design',
                'title_ar': 'تصميم مستودع البيانات',
                'description': 'Design star schemas, implement data warehouse solutions, and optimize queries.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 280,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Data Governance
        SimulationTemplate.objects.get_or_create(
            slug='data-governance',
            defaults={
                'title': 'Data Governance Framework',
                'title_ar': 'إطار حوكمة البيانات',
                'description': 'Implement data governance, quality standards, and compliance processes.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 35,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 350,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_data_science(self, domain, ai_config):
        """Seed Data Science simulations"""
        # Beginner: Machine Learning Basics
        SimulationTemplate.objects.get_or_create(
            slug='ml-basics',
            defaults={
                'title': 'Machine Learning Fundamentals',
                'title_ar': 'أساسيات تعلم الآلة',
                'description': 'Apply ML algorithms to business problems and evaluate model performance.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Intermediate: Feature Engineering
        SimulationTemplate.objects.get_or_create(
            slug='feature-engineering',
            defaults={
                'title': 'Feature Engineering',
                'title_ar': 'هندسة الميزات',
                'description': 'Create meaningful features, handle categorical variables, and improve model performance.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 280,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Deep Learning
        SimulationTemplate.objects.get_or_create(
            slug='deep-learning',
            defaults={
                'title': 'Deep Learning Applications',
                'title_ar': 'تطبيقات التعلم العميق',
                'description': 'Build and deploy deep learning models for complex problems.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 40,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 400,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_data_storytelling(self, domain, ai_config):
        """Seed Data Storytelling simulations"""
        # Beginner: Basic Visualization
        SimulationTemplate.objects.get_or_create(
            slug='viz-basics',
            defaults={
                'title': 'Data Visualization Basics',
                'title_ar': 'أساسيات تصور البيانات',
                'description': 'Create effective visualizations that communicate insights clearly.',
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
        
        # Intermediate: Narrative Building
        SimulationTemplate.objects.get_or_create(
            slug='narrative-building',
            defaults={
                'title': 'Data Narrative Building',
                'title_ar': 'بناء السرد البياناتي',
                'description': 'Craft compelling data-driven stories that drive action.',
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
        
        # Advanced: Executive Presentation
        SimulationTemplate.objects.get_or_create(
            slug='exec-presentation',
            defaults={
                'title': 'Executive Data Presentation',
                'title_ar': 'عرض البيانات التنفيذي',
                'description': 'Present complex data insights to executives and board members.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 300,
                'ai_config': ai_config,
                'is_active': True
            }
        )