"""
Seed UI/UX Design simulations for:
- User Research
- Interaction Design
- Visual Design
- Usability Testing
- Accessibility
- Design Systems
- Prototyping
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain

class Command(BaseCommand):
    help = 'Seed UI/UX Design domain simulations'

    def handle(self, *args, **options):
        # Get or create Design domain
        design_domain, _ = Domain.objects.get_or_create(
            slug='design',
            defaults={
                'name': 'UI/UX Design',
                'name_ar': 'تصميم واجهة وتجربة المستخدم',
                'description': 'User interface and user experience design',
                'icon': '🎨',
                'color_hex': '#8B5CF6'
            }
        )

        # Create Design AI Config
        ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='design',
            defaults={
                'narrator_prompt': 'You are a UX design expert narrator. Create realistic design scenarios with user needs, business constraints, and design challenges.',
                'evaluator_prompt': 'You are a UX design expert evaluating design decisions. Score based on user-centricity (30%), design principles (25%), accessibility (20%), business value (15%), and implementation feasibility (10%).',
                'coach_prompt': 'You are a UX design mentor providing guidance on research, interaction design, visual design, and usability.',
                'npc_base_prompt': 'You are a design stakeholder (product manager, developer, user, researcher, designer). Express realistic design concerns and feedback.',
                'evaluation_rubric': [
                    {'criterion': 'User-Centricity', 'weight': 30, 'description': 'User needs, pain points, personas, journey mapping'},
                    {'criterion': 'Design Principles', 'weight': 25, 'description': 'Visual hierarchy, consistency, simplicity, feedback'},
                    {'criterion': 'Accessibility', 'weight': 20, 'description': 'WCAG compliance, inclusive design, assistive technology'},
                    {'criterion': 'Business Value', 'weight': 15, 'description': 'Goal alignment, KPI impact, ROI'},
                    {'criterion': 'Implementation Feasibility', 'weight': 10, 'description': 'Technical constraints, dev handoff'}
                ],
                'feedback_style': 'constructive',
                'typical_resources': ['user_satisfaction', 'design_quality', 'accessibility_score', 'time_budget', 'stakeholder_buy_in'],
                'typical_personas': ['product_manager', 'developer', 'user', 'researcher', 'visual_designer', 'stakeholder']
            }
        )

        # Seed simulations across specializations
        self._seed_user_research(design_domain, ai_config)
        self._seed_interaction_design(design_domain, ai_config)
        self._seed_visual_design(design_domain, ai_config)
        self._seed_usability_testing(design_domain, ai_config)
        self._seed_accessibility(design_domain, ai_config)

        self.stdout.write(self.style.SUCCESS('UI/UX Design simulations seeded successfully'))

    def _seed_user_research(self, domain, ai_config):
        """Seed User Research simulations"""
        # Beginner: User Interview
        SimulationTemplate.objects.get_or_create(
            slug='user-interview-basics',
            defaults={
                'title': 'Conducting User Interviews',
                'title_ar': 'إجراء مقابلات المستخدمين',
                'description': 'Learn to conduct effective user interviews: preparing questions, active listening, and extracting insights.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Intermediate: Persona Development
        SimulationTemplate.objects.get_or_create(
            slug='persona-development',
            defaults={
                'title': 'Creating User Personas',
                'title_ar': 'إنشاء شخصيات المستخدمين',
                'description': 'Synthesize research data into actionable user personas with goals, pain points, and behaviors.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Advanced: Journey Mapping
        SimulationTemplate.objects.get_or_create(
            slug='journey-mapping-workshop',
            defaults={
                'title': 'User Journey Mapping Workshop',
                'title_ar': 'ورشة رسم خريطة رحلة المستخدم',
                'description': 'Facilitate a journey mapping workshop to identify touchpoints, pain points, and opportunities.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'time_pressure',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 300,
                'ai_config': ai_config,
                'is_active': True
            }
        )

    def _seed_interaction_design(self, domain, ai_config):
        """Seed Interaction Design simulations"""
        # Beginner: Information Architecture
        SimulationTemplate.objects.get_or_create(
            slug='information-architecture-basics',
            defaults={
                'title': 'Information Architecture Fundamentals',
                'title_ar': 'أساسيات بنية المعلومات',
                'description': 'Design intuitive navigation structures and organize content for findability.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Intermediate: Interaction Patterns
        SimulationTemplate.objects.get_or_create(
            slug='interaction-patterns',
            defaults={
                'title': 'Designing Interaction Patterns',
                'title_ar': 'تصميم أنماط التفاعل',
                'description': 'Choose and implement effective interaction patterns for common UI scenarios.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Advanced: Microinteractions
        SimulationTemplate.objects.get_or_create(
            slug='microinteractions-design',
            defaults={
                'title': 'Crafting Microinteractions',
                'title_ar': 'صياغة التفاعلات الدقيقة',
                'description': 'Design delightful microinteractions that provide feedback and enhance user experience.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 300,
                'ai_config': ai_config,
                'is_active': True
            }
        )

    def _seed_visual_design(self, domain, ai_config):
        """Seed Visual Design simulations"""
        # Beginner: Visual Hierarchy
        SimulationTemplate.objects.get_or_create(
            slug='visual-hierarchy',
            defaults={
                'title': 'Establishing Visual Hierarchy',
                'title_ar': 'إنشاء التسلسل الهرمي البصري',
                'description': 'Use typography, color, and spacing to guide user attention and create clear hierarchy.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Intermediate: Color Systems
        SimulationTemplate.objects.get_or_create(
            slug='color-systems-design',
            defaults={
                'title': 'Designing Color Systems',
                'title_ar': 'تصميم أنظمة الألوان',
                'description': 'Create accessible, harmonious color palettes that support brand and usability.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Advanced: Design Systems
        SimulationTemplate.objects.get_or_create(
            slug='design-system-creation',
            defaults={
                'title': 'Building a Design System',
                'title_ar': 'بناء نظام التصميم',
                'description': 'Architect a comprehensive design system with components, tokens, and documentation.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'time_pressure',
                'estimated_minutes': 35,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 350,
                'ai_config': ai_config,
                'is_active': True
            }
        )

    def _seed_usability_testing(self, domain, ai_config):
        """Seed Usability Testing simulations"""
        # Beginner: Test Planning
        SimulationTemplate.objects.get_or_create(
            slug='usability-test-planning',
            defaults={
                'title': 'Planning Usability Tests',
                'title_ar': 'تخطيط اختبارات قابلية الاستخدام',
                'description': 'Define test objectives, recruit participants, and create test scripts.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Intermediate: Moderated Testing
        SimulationTemplate.objects.get_or_create(
            slug='moderated-usability-test',
            defaults={
                'title': 'Conducting Moderated Tests',
                'title_ar': 'إجراء اختبارات قابلية الاستخدام الموجهة',
                'description': 'Facilitate usability tests, ask probing questions, and observe user behavior.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Advanced: Test Analysis
        SimulationTemplate.objects.get_or_create(
            slug='usability-findings-analysis',
            defaults={
                'title': 'Analyzing Usability Findings',
                'title_ar': 'تحليل نتائج قابلية الاستخدام',
                'description': 'Synthesize test data, prioritize issues, and present actionable recommendations.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'time_pressure',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 300,
                'ai_config': ai_config,
                'is_active': True
            }
        )

    def _seed_accessibility(self, domain, ai_config):
        """Seed Accessibility simulations"""
        # Beginner: A11y Basics
        SimulationTemplate.objects.get_or_create(
            slug='accessibility-fundamentals',
            defaults={
                'title': 'Accessibility Fundamentals',
                'title_ar': 'أساسيات إمكانية الوصول',
                'description': 'Understand WCAG guidelines and design for screen readers, keyboard navigation, and color contrast.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 20,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Intermediate: A11y Audit
        SimulationTemplate.objects.get_or_create(
            slug='accessibility-audit',
            defaults={
                'title': 'Conducting Accessibility Audits',
                'title_ar': 'إجراء تدقيق إمكانية الوصول',
                'description': 'Audit an interface for WCAG compliance, identify barriers, and recommend fixes.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Advanced: Inclusive Design
        SimulationTemplate.objects.get_or_create(
            slug='inclusive-design-strategy',
            defaults={
                'title': 'Inclusive Design Strategy',
                'title_ar': 'استراتيجية التصميم الشامل',
                'description': 'Design experiences that work for users with diverse abilities, contexts, and needs.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'time_pressure',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 300,
                'ai_config': ai_config,
                'is_active': True
            }
        )
