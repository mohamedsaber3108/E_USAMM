"""
Seed AI/ML simulations for:
- Prompt Engineering
- Model Training
- MLOps
- AI Product Management
- Computer Vision
- NLP
- AI Security
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain

class Command(BaseCommand):
    help = 'Seed AI/ML domain simulations'
    
    def handle(self, *args, **options):
        # Get or create AI/ML domain
        ai_ml_domain, _ = Domain.objects.get_or_create(
            slug='ai-ml',
            defaults={
                'name': 'AI & Machine Learning',
                'name_ar': 'الذكاء الاصطناعي وتعلم الآلة',
                'description': 'Artificial intelligence and machine learning professions',
                'icon': '🤖',
                'color_hex': '#10B981'
            }
        )
        
        # Create AI/ML AI Config
        ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='ai-ml',
            defaults={
                'narrator_prompt': 'You are an AI/ML expert narrator. Create realistic AI project scenarios with technical challenges, ethical considerations, and business impact.',
                'evaluator_prompt': 'You are an AI/ML expert evaluating technical decisions. Score based on technical correctness (40%), ethical considerations (25%), business impact (20%), and implementation feasibility (15%).',
                'coach_prompt': 'You are an AI/ML mentor providing guidance on model development, deployment, and ethical considerations.',
                'npc_base_prompt': 'You are an AI/ML stakeholder (data scientist, engineer, product manager, ethicist). Express realistic technical and ethical concerns.',
                'evaluation_rubric': [
                    {'criterion': 'Technical Correctness', 'weight': 40, 'description': 'Model quality, data handling, evaluation'},
                    {'criterion': 'Ethical Considerations', 'weight': 25, 'description': 'Bias, fairness, transparency, privacy'},
                    {'criterion': 'Business Impact', 'weight': 20, 'description': 'ROI, scalability, user value'},
                    {'criterion': 'Implementation Feasibility', 'weight': 15, 'description': 'Practical deployment, maintenance'}
                ],
                'feedback_style': 'direct',
                'typical_resources': ['model_accuracy', 'data_quality', 'computation_budget', 'user_satisfaction', 'bias_score'],
                'typical_personas': ['data_scientist', 'ml_engineer', 'product_manager', 'ethics_reviewer', 'business_stakeholder']
            }
        )
        
        # Seed Prompt Engineering Simulations
        self._seed_prompt_engineering(ai_ml_domain, ai_config)
        self._seed_model_training(ai_ml_domain, ai_config)
        self._seed_mlops(ai_ml_domain, ai_config)
        
        self.stdout.write(self.style.SUCCESS('AI/ML simulations seeded successfully'))
    
    def _seed_prompt_engineering(self, domain, ai_config):
        """Seed Prompt Engineering simulations"""
        # Beginner: Basic Prompt Crafting
        SimulationTemplate.objects.get_or_create(
            slug='prompt-basics',
            defaults={
                'title': 'Prompt Engineering Basics',
                'title_ar': 'أساسيات تحسين المطالبات',
                'description': 'Learn to craft effective prompts for LLMs. Practice different prompt techniques and understand their impact on output quality.',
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
        
        # Intermediate: Chain-of-Thought
        SimulationTemplate.objects.get_or_create(
            slug='chain-of-thought',
            defaults={
                'title': 'Chain-of-Thought Reasoning',
                'title_ar': 'التفكير المتسلسل',
                'description': 'Master advanced prompting techniques including chain-of-thought, few-shot learning, and self-consistency.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: Multi-Agent Systems
        SimulationTemplate.objects.get_or_create(
            slug='multi-agent',
            defaults={
                'title': 'Multi-Agent Prompt Engineering',
                'title_ar': 'أنظمة الوكلاء المتعددة',
                'description': 'Design complex multi-agent systems with specialized agents collaborating to solve complex problems.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 35,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 400,
                'ai_config': ai_config,
                'is_active': True
            }
        )
    
    def _seed_model_training(self, domain, ai_config):
        """Seed Model Training simulations"""
        # Beginner: Dataset Preparation
        SimulationTemplate.objects.get_or_create(
            slug='dataset-prep',
            defaults={
                'title': 'Dataset Preparation',
                'title_ar': 'تحضير مجموعة البيانات',
                'description': 'Learn to collect, clean, and prepare datasets for model training. Understand data quality and bias issues.',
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
        
        # Intermediate: Fine-Tuning
        SimulationTemplate.objects.get_or_create(
            slug='fine-tuning',
            defaults={
                'title': 'Model Fine-Tuning',
                'title_ar': 'ضبط النموذج الدقيق',
                'description': 'Master fine-tuning techniques for LLMs. Learn about LoRA, adapter layers, and parameter-efficient fine-tuning.',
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
        
        # Advanced: Hyperparameter Optimization
        SimulationTemplate.objects.get_or_create(
            slug='hyperparameter-optim',
            defaults={
                'title': 'Hyperparameter Optimization',
                'title_ar': 'تحسين المعلمات الفائقة',
                'description': 'Advanced hyperparameter tuning for deep learning models. Bayesian optimization, genetic algorithms, and automated ML.',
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
    
    def _seed_mlops(self, domain, ai_config):
        """Seed MLOps simulations"""
        # Beginner: Model Deployment
        SimulationTemplate.objects.get_or_create(
            slug='model-deployment',
            defaults={
                'title': 'Model Deployment Basics',
                'title_ar': 'أساسيات نشر النموذج',
                'description': 'Learn to deploy ML models to production. Understand API design, containerization, and serving frameworks.',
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
        
        # Intermediate: Monitoring & Alerting
        SimulationTemplate.objects.get_or_create(
            slug='ml-monitoring',
            defaults={
                'title': 'ML Model Monitoring',
                'title_ar': 'مراقبة نموذج ML',
                'description': 'Implement comprehensive monitoring for deployed models. Track data drift, concept drift, and performance degradation.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'dashboard',
                'time_mode': 'relaxed',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 280,
                'ai_config': ai_config,
                'is_active': True
            }
        )
        
        # Advanced: CI/CD for ML
        SimulationTemplate.objects.get_or_create(
            slug='ml-cicd',
            defaults={
                'title': 'CI/CD for Machine Learning',
                'title_ar': 'CI/CD لتعلم الآلة',
                'description': 'Build automated ML pipelines with version control, testing, and deployment. Handle model registry and A/B testing.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'code',
                'time_mode': 'relaxed',
                'estimated_minutes': 40,
                'max_score': 100,
                'passing_score': 80,
                'xp_reward': 380,
                'ai_config': ai_config,
                'is_active': True
            }
        )