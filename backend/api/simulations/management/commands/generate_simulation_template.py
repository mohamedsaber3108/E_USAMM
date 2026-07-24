"""
Admin AI Generation Tool for Simulation Templates

This management command allows admins to generate simulation templates using AI.
It uses the existing AI service to create comprehensive simulation templates
from domain and profession profile data.

Usage:
    python manage.py generate_simulation_template --domain <domain_slug> --title <title> [--difficulty <level>]
"""

import json
import logging
from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify

from api.courses.models import Domain
from api.simulations.models import (
    SimulationTemplate,
    SimulationAIConfig,
    SimulationPhase,
    ProfessionProfile
)
from services.ai_service import get_ai_service

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Generate a simulation template using AI'

    def add_arguments(self, parser):
        parser.add_argument(
            '--domain',
            type=str,
            required=True,
            help='Domain slug (e.g., "marketing", "programming")'
        )
        parser.add_argument(
            '--title',
            type=str,
            required=True,
            help='Title of the simulation'
        )
        parser.add_argument(
            '--difficulty',
            type=str,
            default='intermediate',
            choices=['beginner', 'intermediate', 'advanced'],
            help='Difficulty level (default: intermediate)'
        )
        parser.add_argument(
            '--specialization',
            type=str,
            default=None,
            help='Optional specialization slug'
        )
        parser.add_argument(
            '--experience-type',
            type=str,
            default='scenario',
            choices=['scenario', 'debug', 'incident', 'conversation', 'campaign', 'case_study', 'audit', 'build'],
            help='Experience type (default: scenario)'
        )
        parser.add_argument(
            '--interface-type',
            type=str,
            default='narrative',
            choices=['narrative', 'dashboard', 'code', 'conversation', 'command_center', 'data'],
            help='Interface type (default: narrative)'
        )
        parser.add_argument(
            '--phases',
            type=int,
            default=5,
            help='Number of phases (default: 5)'
        )
        parser.add_argument(
            '--admin',
            action='store_true',
            help='Run in admin mode (uses DeepSeek for higher quality)'
        )

    def handle(self, *args, **options):
        domain_slug = options['domain']
        title = options['title']
        difficulty = options['difficulty']
        specialization_slug = options.get('specialization')
        experience_type = options['experience_type']
        interface_type = options['interface_type']
        num_phases = options['phases']
        is_admin = options['admin']

        # Get domain
        try:
            domain = Domain.objects.get(slug=domain_slug)
        except Domain.DoesNotExist:
            raise CommandError(f'Domain "{domain_slug}" not found')

        # Get or create AI config for domain
        ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain=domain_slug,
            defaults={
                'narrator_prompt': self._get_default_narrator_prompt(domain_slug),
                'evaluator_prompt': self._get_default_evaluator_prompt(domain_slug),
                'coach_prompt': self._get_default_coach_prompt(domain_slug),
                'feedback_style': 'balanced',
                'typical_resources': self._get_typical_resources(domain_slug),
                'typical_personas': self._get_typical_personas(domain_slug),
            }
        )

        # Get profession profile if specialization provided
        profession_profile = None
        if specialization_slug:
            try:
                from api.simulations.models import DomainSpecialization
                specialization = DomainSpecialization.objects.get(slug=specialization_slug)
                profession_profile = specialization.domain.profession_profile if hasattr(specialization.domain, 'profession_profile') else None
            except DomainSpecialization.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'Specialization "{specialization_slug}" not found, using domain profile'))

        # Generate simulation template using AI
        self.stdout.write(self.style.SUCCESS(f'Generating simulation: {title}'))
        self.stdout.write(f'Domain: {domain.name}')
        self.stdout.write(f'Difficulty: {difficulty}')
        self.stdout.write(f'Phases: {num_phases}')
        self.stdout.write('')

        try:
            simulation_data = self._generate_simulation_data(
                domain=domain,
                title=title,
                difficulty=difficulty,
                experience_type=experience_type,
                interface_type=interface_type,
                num_phases=num_phases,
                profession_profile=profession_profile,
                is_admin=is_admin
            )

            # Create simulation template
            simulation = SimulationTemplate.objects.create(
                domain=domain,
                title=simulation_data['title'],
                title_ar=simulation_data.get('title_ar', ''),
                slug=slugify(simulation_data['title']),
                description=simulation_data['description'],
                description_ar=simulation_data.get('description_ar', ''),
                difficulty=difficulty,
                experience_type=experience_type,
                interface_type=interface_type,
                simulation_mode='guided',
                scenario_context=simulation_data.get('scenario_context', {}),
                learner_role=simulation_data.get('learner_role', {}),
                resources_config=simulation_data.get('resources_config', []),
                personas=simulation_data.get('personas', []),
                endings=simulation_data.get('endings', []),
                random_events=simulation_data.get('random_events', []),
                time_mode='relaxed',
                max_score=simulation_data.get('max_score', 100),
                passing_score=simulation_data.get('passing_score', 60),
                xp_reward=simulation_data.get('xp_reward', 100),
                estimated_minutes=simulation_data.get('estimated_minutes', 20),
                ai_config=ai_config,
                is_active=True,
                is_featured=False
            )

            # Create phases
            for phase_data in simulation_data.get('phases', []):
                SimulationPhase.objects.create(
                    template=simulation,
                    phase_id=phase_data['phase_id'],
                    title=phase_data['title'],
                    title_ar=phase_data.get('title_ar', ''),
                    narrative_prompt=phase_data.get('narrative_prompt', ''),
                    narrative_prompt_ar=phase_data.get('narrative_prompt_ar', ''),
                    static_narrative=phase_data.get('static_narrative', ''),
                    static_narrative_ar=phase_data.get('static_narrative_ar', ''),
                    input_mode=phase_data.get('input_mode', 'choices'),
                    available_actions=phase_data.get('available_actions', []),
                    evaluation_criteria=phase_data.get('evaluation_criteria', []),
                    transitions=phase_data.get('transitions', {}),
                    is_terminal=phase_data.get('is_terminal', False),
                    time_limit_seconds=phase_data.get('time_limit_seconds', 120),
                    timeout_action='penalty_only',
                    max_phase_score=phase_data.get('max_phase_score', 20),
                    active_persona_id=phase_data.get('active_persona_id', ''),
                    order=phase_data.get('order', 0)
                )

            self.stdout.write(self.style.SUCCESS(f'\n✓ Simulation template created: {simulation.title}'))
            self.stdout.write(f'  ID: {simulation.id}')
            self.stdout.write(f'  Slug: {simulation.slug}')
            self.stdout.write(f'  Phases: {simulation.phases.count()}')
            self.stdout.write(f'  URL: /simulations/templates/{simulation.slug}/')

        except Exception as e:
            logger.error(f'Error generating simulation: {e}')
            raise CommandError(f'Failed to generate simulation: {str(e)}')

    def _get_default_narrator_prompt(self, domain: str) -> str:
        """Get default narrator prompt for domain."""
        prompts = {
            'marketing': 'You are an expert marketing narrator guiding the learner through campaign scenarios. Use a professional, data-driven tone.',
            'programming': 'You are an experienced tech lead narrator guiding the learner through coding challenges. Use a precise, technical tone.',
            'cybersecurity': 'You are a security operations center narrator guiding the learner through incident response scenarios. Use a calm, methodical tone.',
            'business': 'You are a seasoned business executive narrator guiding the learner through strategic decision scenarios. Use a wise, experienced tone.',
            'data': 'You are a data science mentor narrator guiding the learner through data analysis scenarios. Use a clear, analytical tone.',
        }
        return prompts.get(domain, 'You are an expert narrator guiding the learner through professional scenarios.')

    def _get_default_evaluator_prompt(self, domain: str) -> str:
        """Get default evaluator prompt for domain."""
        prompts = {
            'marketing': 'You are a marketing performance evaluator. Score decisions based on ROI, engagement, and brand impact.',
            'programming': 'You are a code quality evaluator. Score decisions based on correctness, efficiency, and maintainability.',
            'cybersecurity': 'You are a security incident evaluator. Score decisions based on containment, investigation, and prevention.',
            'business': 'You are a strategic business evaluator. Score decisions based on profitability, growth, and sustainability.',
            'data': 'You are a data analysis evaluator. Score decisions based on accuracy, insights, and actionable recommendations.',
        }
        return prompts.get(domain, 'You are a professional skills evaluator. Score decisions based on effectiveness and professionalism.')

    def _get_default_coach_prompt(self, domain: str) -> str:
        """Get default coach prompt for domain."""
        prompts = {
            'marketing': 'You are a marketing coach providing guidance on campaign strategies and tactics.',
            'programming': 'You are a coding mentor providing guidance on algorithms and best practices.',
            'cybersecurity': 'You are a security advisor providing guidance on threat response and prevention.',
            'business': 'You are a business coach providing guidance on strategy and operations.',
            'data': 'You are a data science coach providing guidance on analysis and visualization.',
        }
        return prompts.get(domain, 'You are a professional development coach providing guidance on career skills.')

    def _get_typical_resources(self, domain: str) -> list:
        """Get typical resources for domain."""
        resources = {
            'marketing': [
                {'id': 'budget', 'name': 'Campaign Budget', 'icon': 'dollar-sign', 'initial_value': 10000, 'min': 0, 'max': 50000, 'unit': '$'},
                {'id': 'engagement', 'name': 'Customer Engagement', 'icon': 'users', 'initial_value': 500, 'min': 0, 'max': 10000, 'unit': 'users'},
                {'id': 'brand_awareness', 'name': 'Brand Awareness', 'icon': 'megaphone', 'initial_value': 50, 'min': 0, 'max': 100, 'unit': '%'},
            ],
            'programming': [
                {'id': 'code_quality', 'name': 'Code Quality', 'icon': 'code', 'initial_value': 70, 'min': 0, 'max': 100, 'unit': '%'},
                {'id': 'bugs', 'name': 'Active Bugs', 'icon': 'bug', 'initial_value': 5, 'min': 0, 'max': 50, 'unit': 'bugs'},
                {'id': 'deployments', 'name': 'Deployments', 'icon': 'cloud', 'initial_value': 3, 'min': 0, 'max': 20, 'unit': 'deployments'},
            ],
            'cybersecurity': [
                {'id': 'threat_level', 'name': 'Threat Level', 'icon': 'shield-alert', 'initial_value': 30, 'min': 0, 'max': 100, 'unit': '%'},
                {'id': 'systems_affected', 'name': 'Systems Affected', 'icon': 'server', 'initial_value': 2, 'min': 0, 'max': 100, 'unit': 'systems'},
                {'id': 'response_time', 'name': 'Response Time', 'icon': 'clock', 'initial_value': 300, 'min': 0, 'max': 3600, 'unit': 'seconds'},
            ],
            'business': [
                {'id': 'revenue', 'name': 'Monthly Revenue', 'icon': 'trending-up', 'initial_value': 50000, 'min': 0, 'max': 500000, 'unit': '$'},
                {'id': 'customer_satisfaction', 'name': 'Customer Satisfaction', 'icon': 'smile', 'initial_value': 75, 'min': 0, 'max': 100, 'unit': '%'},
                {'id': 'employee_engagement', 'name': 'Employee Engagement', 'icon': 'users', 'initial_value': 60, 'min': 0, 'max': 100, 'unit': '%'},
            ],
            'data': [
                {'id': 'data_quality', 'name': 'Data Quality', 'icon': 'database', 'initial_value': 80, 'min': 0, 'max': 100, 'unit': '%'},
                {'id': 'analysis_time', 'name': 'Analysis Time', 'icon': 'clock', 'initial_value': 4, 'min': 0, 'max': 48, 'unit': 'hours'},
                {'id': 'insights_generated', 'name': 'Insights Generated', 'icon': 'lightbulb', 'initial_value': 3, 'min': 0, 'max': 50, 'unit': 'insights'},
            ],
        }
        return resources.get(domain, [])

    def _get_typical_personas(self, domain: str) -> list:
        """Get typical personas for domain."""
        personas = {
            'marketing': [
                {'id': 'cmo', 'name': 'Chief Marketing Officer', 'role': 'Executive', 'personality_traits': ['results-driven', 'strategic'], 'communication_style': 'direct'},
                {'id': 'sales_lead', 'name': 'Sales Team Lead', 'role': 'Manager', 'personality_traits': ['persuasive', 'competitive'], 'communication_style': 'enthusiastic'},
            ],
            'programming': [
                {'id': 'tech_lead', 'name': 'Tech Lead', 'role': 'Senior Developer', 'personality_traits': ['detail-oriented', 'patient'], 'communication_style': 'precise'},
                {'id': 'product_manager', 'name': 'Product Manager', 'role': 'Product Owner', 'personality_traits': ['visionary', 'pragmatic'], 'communication_style': 'collaborative'},
            ],
            'cybersecurity': [
                {'id': 'cio', 'name': 'Chief Information Officer', 'role': 'Executive', 'personality_traits': ['risk-averse', 'strategic'], 'communication_style': 'formal'},
                {'id': 'soc_analyst', 'name': 'SOC Analyst', 'role': 'Technician', 'personality_traits': ['analytical', 'calm'], 'communication_style': 'technical'},
            ],
            'business': [
                {'id': 'ceo', 'name': 'Chief Executive Officer', 'role': 'Executive', 'personality_traits': ['visionary', 'decisive'], 'communication_style': 'authoritative'},
                {'id': 'finance_director', 'name': 'Finance Director', 'role': 'Manager', 'personality_traits': ['analytical', 'cautious'], 'communication_style': 'data-driven'},
            ],
            'data': [
                {'id': 'data_science_lead', 'name': 'Data Science Lead', 'role': 'Senior Analyst', 'personality_traits': ['curious', 'methodical'], 'communication_style': 'analytical'},
                {'id': 'business_stakeholder', 'name': 'Business Stakeholder', 'role': 'Manager', 'personality_traits': ['results-focused', ' impatient'], 'communication_style': 'direct'},
            ],
        }
        return personas.get(domain, [])

    def _generate_simulation_data(
        self,
        domain: Domain,
        title: str,
        difficulty: str,
        experience_type: str,
        interface_type: str,
        num_phases: int,
        profession_profile: ProfessionProfile = None,
        is_admin: bool = False
    ) -> dict:
        """Generate simulation template data using AI."""
        ai_service = get_ai_service()

        # Build profession context
        profession_context = ''
        if profession_profile:
            profession_context = f"""
Profession Profile:
- Responsibilities: {json.dumps(profession_profile.responsibilities)}
- KPIs: {json.dumps(profession_profile.kpis)}
- Tools: {json.dumps(profession_profile.tools)}
- Seniority Levels: {json.dumps(profession_profile.seniority_levels)}
"""

        # Build prompt based on domain
        domain_context = self._get_domain_context(domain.slug)

        prompt = f"""Generate a comprehensive simulation template for a {domain.name} {experience_type} simulation.

Simulation Details:
- Title: {title}
- Difficulty: {difficulty}
- Experience Type: {experience_type}
- Interface Type: {interface_type}
- Number of Phases: {num_phases}
- Domain: {domain.name}
{profession_context}

{domain_context}

Please generate a complete simulation template in JSON format with the following structure:

```json
{{
  "title": "{title}",
  "title_ar": "{title} (Arabic)",
  "description": "A comprehensive {domain.name} {experience_type} simulation that challenges learners with realistic scenarios.",
  "description_ar": "محاكاة شاملة في {domain.name} تتحدى المتعلمين بسيناريوهات واقعية.",
  "scenario_context": {{
    "en": "You are stepping into a {domain.name} role at a growing company. Your decisions will impact real business outcomes.",
    "ar": "أنت تدخل دوراً في مجال {domain.name} في شركة نامية. قراراتك ستؤثر على نتائج الأعمال الحقيقية."
  }},
  "learner_role": {{
    "title": "{self._get_learner_role_title(domain.slug, difficulty)}",
    "title_ar": "{self._get_learner_role_title_ar(domain.slug, difficulty)}",
    "responsibilities": ["Make strategic decisions", "Analyze data", "Manage resources"],
    "constraints": ["Limited budget", "Time pressure", "Stakeholder expectations"]
  }},
  "resources_config": {json.dumps(self._get_typical_resources(domain.slug)[:3])},
  "personas": {json.dumps(self._get_typical_personas(domain.slug)[:2])},
  "endings": [
    {{
      "id": "excellent",
      "title": "Excellent Performance",
      "title_ar": "أداء ممتاز",
      "conditions": {{"min_score": 90}},
      "grade": "A",
      "xp_multiplier": 1.5,
      "narrative": "Outstanding work! You've mastered {domain.name} principles.",
      "narrative_ar": "عمل رائع! لقد أتقنت مبادئ {domain.name}."
    }},
    {{
      "id": "good",
      "title": "Good Performance",
      "title_ar": "أداء جيد",
      "conditions": {{"min_score": 70}},
      "grade": "B",
      "xp_multiplier": 1.2,
      "narrative": "Well done! You have a solid understanding of {domain.name}.",
      "narrative_ar": "عمل جيد! لديك فهم جيد لـ {domain.name}."
    }},
    {{
      "id": "needs_improvement",
      "title": "Needs Improvement",
      "title_ar": "يحتاج تحسين",
      "conditions": {{"min_score": 60}},
      "grade": "C",
      "xp_multiplier": 1.0,
      "narrative": "Good effort. Review the feedback and try again.",
      "narrative_ar": "جهد جيد. راجع الملاحظات وحاول مرة أخرى."
    }},
    {{
      "id": "failed",
      "title": "Performance Review",
      "title_ar": "مراجعة الأداء",
      "conditions": {{"min_score": 0}},
      "grade": "D",
      "xp_multiplier": 0.5,
      "narrative": "There's room for improvement. Review the feedback carefully.",
      "narrative_ar": "هناك مجال للتحسين. راجع الملاحظات بعناية."
    }}
  ],
  "random_events": [
    {{
      "id": "unexpected_change",
      "trigger": "probability",
      "probability": 0.3,
      "title": "Unexpected Change",
      "title_ar": "تغيير غير متوقع",
      "description": "A new factor has emerged that affects your plan.",
      "impact": {{"resource_change": -5, "timeline_delay": 1}}
    }}
  ],
  "phases": [
    {{
      "phase_id": "phase_1",
      "title": "Introduction and Context",
      "title_ar": "المقدمة والسياق",
      "narrative_prompt": "Introduce the simulation scenario and set the context for the learner.",
      "narrative_prompt_ar": "قدم سيناريو المحاكاة وحدد السياق للمتعلم.",
      "static_narrative": "Welcome to the simulation. You are now in your new role as {self._get_learner_role_title(domain.slug, difficulty)}. Your journey begins here.",
      "static_narrative_ar": "مرحباً بالsimulation. أنت الآن في دورك الجديد كـ {self._get_learner_role_title_ar(domain.slug, difficulty)}. تبدأ رحلتك من هنا.",
      "input_mode": "choices",
      "available_actions": [
        {{"id": "start", "label": "Begin Simulation", "label_ar": "ابدأ المحاكاة", "description": "Start your {domain.name} journey", "hidden_consequences": []}}
      ],
      "transitions": {{"action_id": "phase_2"}},
      "is_terminal": false,
      "time_limit_seconds": 60,
      "max_phase_score": 10,
      "active_persona_id": "",
      "order": 0
    }},
    {{
      "phase_id": "phase_2",
      "title": "Initial Assessment",
      "title_ar": "التقييم الأولي",
      "narrative_prompt": "Present the first challenge or decision point.",
      "narrative_prompt_ar": "قدم التحدي أو نقطة القرار الأولى.",
      "input_mode": "choices",
      "available_actions": [
        {{"id": "option_a", "label": "Option A", "label_ar": "الخيار أ", "description": "First approach to the challenge", "hidden_consequences": []}},
        {{"id": "option_b", "label": "Option B", "label_ar": "الخيار ب", "description": "Alternative approach to the challenge", "hidden_consequences": []}}
      ],
      "transitions": {{"default": "phase_3"}},
      "is_terminal": false,
      "time_limit_seconds": 120,
      "max_phase_score": 20,
      "active_persona_id": "",
      "order": 1
    }},
    {{
      "phase_id": "phase_3",
      "title": "Deep Dive Analysis",
      "title_ar": "تحليل عميق",
      "narrative_prompt": "Present a complex analysis challenge with multiple data points.",
      "narrative_prompt_ar": "قدم تحدي تحليلي معقد مع نقاط بيانات متعددة.",
      "input_mode": "choices",
      "available_actions": [
        {{"id": "analyze_data", "label": "Analyze Data", "label_ar": "تحليل البيانات", "description": "Examine the available data carefully", "hidden_consequences": []}},
        {{"id": "consult_expert", "label": "Consult Expert", "label_ar": "استشارة خبير", "description": "Seek advice from a domain expert", "hidden_consequences": []}}
      ],
      "transitions": {{"default": "phase_4"}},
      "is_terminal": false,
      "time_limit_seconds": 180,
      "max_phase_score": 25,
      "active_persona_id": "",
      "order": 2
    }},
    {{
      "phase_id": "phase_4",
      "title": "Strategic Decision",
      "title_ar": "قرار استراتيجي",
      "narrative_prompt": "Present a high-stakes strategic decision with long-term implications.",
      "narrative_prompt_ar": "قدم قراراً استراتيجياً عالي المخاطر له آثار طويلة الأجل.",
      "input_mode": "choices",
      "available_actions": [
        {{"id": "strategy_a", "label": "Strategy A", "label_ar": "استراتيجية أ", "description": "Conservative approach", "hidden_consequences": []}},
        {{"id": "strategy_b", "label": "Strategy B", "label_ar": "استراتيجية ب", "description": "Aggressive approach", "hidden_consequences": []}}
      ],
      "transitions": {{"default": "phase_5"}},
      "is_terminal": false,
      "time_limit_seconds": 180,
      "max_phase_score": 25,
      "active_persona_id": "",
      "order": 3
    }},
    {{
      "phase_id": "phase_5",
      "title": "Final Review and Outcomes",
      "title_ar": "المراجعة النهائية والنتائج",
      "narrative_prompt": "Present the final outcomes and results of the simulation.",
      "narrative_prompt_ar": "قدم النتائج النهائية ونتائج المحاكاة.",
      "input_mode": "choices",
      "available_actions": [
        {{"id": "review", "label": "Review Results", "label_ar": "مراجعة النتائج", "description": "Review your performance and outcomes", "hidden_consequences": []}}
      ],
      "transitions": {{"action_id": "phase_5"}},
      "is_terminal": true,
      "time_limit_seconds": 60,
      "max_phase_score": 20,
      "active_persona_id": "",
      "order": 4
    }}
  ],
  "max_score": 100,
  "passing_score": 60,
  "xp_reward": 100,
  "estimated_minutes": 20
}}
```

IMPORTANT: Return ONLY the JSON object, no additional text. The JSON must be valid and complete."""

        try:
            # Use different AI model based on admin flag
            if is_admin:
                response = ai_service.call_deepseek(prompt)
            else:
                response = ai_service.call_mistral(prompt)

            # Extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                return json.loads(json_str)
            else:
                raise ValueError("Could not extract JSON from AI response")

        except Exception as e:
            self.stdout.write(self.style.WARNING(f'AI generation failed ({e}), using fallback template'))
            return self._get_fallback_template(domain, title, difficulty, experience_type, interface_type, num_phases)

    def _get_domain_context(self, domain_slug: str) -> str:
        """Get domain-specific context for AI generation."""
        contexts = {
            'marketing': """
Marketing Context:
- Campaign planning and execution
- Budget allocation and ROI tracking
- Customer acquisition and retention
- Brand positioning and messaging
- Digital marketing channels (SEO, SEM, social media)
- Analytics and performance measurement
""",
            'programming': """
Programming Context:
- Code quality and best practices
- Debugging and troubleshooting
- System architecture and design
- Testing and quality assurance
- Performance optimization
- Security and vulnerability management
""",
            'cybersecurity': """
Cybersecurity Context:
- Threat detection and response
- Incident handling and forensics
- Security policy and compliance
- Network and system security
- Vulnerability assessment
- Security awareness and training
""",
            'business': """
Business Context:
- Strategic planning and execution
- Financial management and analysis
- Operations and process improvement
- Human resources and leadership
- Market analysis and competition
- Risk management and mitigation
""",
            'data': """
Data Context:
- Data collection and cleaning
- Statistical analysis and modeling
- Data visualization and reporting
- Business intelligence
- Predictive analytics
- Data governance and quality
""",
        }
        return contexts.get(domain_slug, '')

    def _get_learner_role_title(self, domain: str, difficulty: str) -> str:
        """Get learner role title based on domain and difficulty."""
        titles = {
            'marketing': {
                'beginner': 'Marketing Assistant',
                'intermediate': 'Marketing Specialist',
                'advanced': 'Marketing Manager',
            },
            'programming': {
                'beginner': 'Junior Developer',
                'intermediate': 'Developer',
                'advanced': 'Senior Developer',
            },
            'cybersecurity': {
                'beginner': 'Security Analyst',
                'intermediate': 'Security Engineer',
                'advanced': 'Security Architect',
            },
            'business': {
                'beginner': 'Business Analyst',
                'intermediate': 'Business Manager',
                'advanced': 'VP of Operations',
            },
            'data': {
                'beginner': 'Data Analyst',
                'intermediate': 'Data Scientist',
                'advanced': 'Head of Data',
            },
        }
        return titles.get(domain, {}).get(difficulty, 'Professional')

    def _get_learner_role_title_ar(self, domain: str, difficulty: str) -> str:
        """Get Arabic learner role title based on domain and difficulty."""
        titles = {
            'marketing': {
                'beginner': 'مساعد تسويق',
                'intermediate': 'متخصص تسويق',
                'advanced': 'مدير تسويق',
            },
            'programming': {
                'beginner': 'مطور مبتدئ',
                'intermediate': 'مطور',
                'advanced': 'مطور متمرس',
            },
            'cybersecurity': {
                'beginner': 'محلل أمن سيبراني',
                'intermediate': 'مهندس أمن سيبراني',
                'advanced': 'مهندس معماري للأمن',
            },
            'business': {
                'beginner': 'محلل أعمال',
                'intermediate': 'مدير أعمال',
                'advanced': 'نائب رئيس العمليات',
            },
            'data': {
                'beginner': 'محلل بيانات',
                'intermediate': 'عالم بيانات',
                'advanced': 'رئيس قسم البيانات',
            },
        }
        return titles.get(domain, {}).get(difficulty, 'محترف')

    def _get_fallback_template(
        self,
        domain: Domain,
        title: str,
        difficulty: str,
        experience_type: str,
        interface_type: str,
        num_phases: int
    ) -> dict:
        """Generate a fallback template when AI generation fails."""
        return {
            "title": title,
            "title_ar": f"{title} (عربي)",
            "description": f"A {difficulty} {domain.name} {experience_type} simulation.",
            "description_ar": f"محاكاة {domain.name} {experience_type} بمستوى {difficulty}.",
            "scenario_context": {
                "en": f"You are participating in a {domain.name} simulation.",
                "ar": f"أنت تشارك في محاكاة {domain.name}."
            },
            "learner_role": {
                "title": f"{domain.name} Professional",
                "title_ar": f"محترف في {domain.name}",
                "responsibilities": ["Make informed decisions", "Analyze information", "Manage resources"],
                "constraints": ["Time limits", "Resource constraints", "Stakeholder expectations"]
            },
            "resources_config": [
                {"id": "score", "name": "Performance Score", "icon": "target", "initial_value": 50, "min": 0, "max": 100, "unit": "%"}
            ],
            "personas": [
                {"id": "supervisor", "name": "Supervisor", "role": "Manager", "personality_traits": ["supportive", "critical"], "communication_style": "professional"}
            ],
            "endings": [
                {"id": "excellent", "title": "Excellent", "title_ar": "ممتاز", "conditions": {"min_score": 90}, "grade": "A", "xp_multiplier": 1.5, "narrative": "Outstanding performance!", "narrative_ar": "أداء ممتاز!"},
                {"id": "good", "title": "Good", "title_ar": "جيد", "conditions": {"min_score": 70}, "grade": "B", "xp_multiplier": 1.2, "narrative": "Well done!", "narrative_ar": "عمل جيد!"},
                {"id": "average", "title": "Average", "title_ar": "متوسط", "conditions": {"min_score": 60}, "grade": "C", "xp_multiplier": 1.0, "narrative": "Good effort.", "narrative_ar": "جهد جيد."},
                {"id": "needs_work", "title": "Needs Work", "title_ar": "يحتاج عمل", "conditions": {"min_score": 0}, "grade": "D", "xp_multiplier": 0.5, "narrative": "Room for improvement.", "narrative_ar": "هناك مجال للتحسين."}
            ],
            "random_events": [],
            "phases": [
                {
                    "phase_id": f"phase_{i+1}",
                    "title": f"Phase {i+1}: {['Introduction', 'Assessment', 'Challenge', 'Decision', 'Review'][min(i, 4)]}",
                    "title_ar": f"المرحلة {i+1}: {['المقدمة', 'التقييم', 'التحدي', 'القرار', 'المراجعة'][min(i, 4)]}",
                    "narrative_prompt": f"Generate narrative for phase {i+1}.",
                    "narrative_prompt_ar": f"توليد السرد للمرحلة {i+1}.",
                    "input_mode": "choices",
                    "available_actions": [
                        {"id": "action_1", "label": "Action 1", "label_ar": "إجراء 1", "description": "First option", "hidden_consequences": []},
                        {"id": "action_2", "label": "Action 2", "label_ar": "إجراء 2", "description": "Second option", "hidden_consequences": []}
                    ],
                    "transitions": {"default": f"phase_{i+2}" if i < num_phases - 1 else f"phase_{i+1}"},
                    "is_terminal": i == num_phases - 1,
                    "time_limit_seconds": 120,
                    "max_phase_score": 20,
                    "active_persona_id": "",
                    "order": i
                }
                for i in range(num_phases)
            ],
            "max_score": 100,
            "passing_score": 60,
            "xp_reward": 100,
            "estimated_minutes": 20
        }