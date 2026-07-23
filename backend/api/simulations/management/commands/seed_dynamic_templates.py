"""
Seed dynamic simulation templates for all professions.
Creates one dynamic template per profession profile.
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, ProfessionProfile, SimulationAIConfig
from api.courses.models import Domain


class Command(BaseCommand):
    help = 'Seed dynamic simulation templates for all professions'

    def handle(self, *args, **options):
        templates_created = 0

        # Template data for each profession (keys match domain slugs with hyphens)
        template_data = {
            'marketing': {
                'title': 'Marketing Manager Career Journey',
                'description': 'Lead marketing campaigns, manage budgets, analyze performance, and drive growth. Experience the full scope of a marketing professional\'s responsibilities.',
                'estimated_minutes': 120,
                'xp_reward': 500,
            },
            'business': {
                'title': 'Business Manager Career Journey',
                'description': 'Make strategic decisions, manage finances, lead teams, and drive business growth. Experience the complete lifecycle of business management.',
                'estimated_minutes': 120,
                'xp_reward': 500,
            },
            'project-management': {
                'title': 'Project Manager Career Journey',
                'description': 'Plan projects, manage resources, mitigate risks, and deliver results. Experience end-to-end project management from kickoff to closure.',
                'estimated_minutes': 120,
                'xp_reward': 500,
            },
            'entrepreneurship': {
                'title': 'Entrepreneur Journey: Zero to Launch',
                'description': 'Build a startup from scratch. Validate your idea, develop an MVP, raise funding, and scale. Experience the complete entrepreneurial journey.',
                'estimated_minutes': 150,
                'xp_reward': 600,
            },
            'sales': {
                'title': 'Sales Professional Career Journey',
                'description': 'Build pipeline, qualify leads, negotiate deals, and hit quota. Experience the full sales cycle from prospecting to closing.',
                'estimated_minutes': 120,
                'xp_reward': 500,
            },
            'human-resources': {
                'title': 'HR Manager Career Journey',
                'description': 'Recruit talent, manage performance, resolve conflicts, and build culture. Experience the full spectrum of HR responsibilities.',
                'estimated_minutes': 120,
                'xp_reward': 500,
            },
            'finance': {
                'title': 'Finance Manager Career Journey',
                'description': 'Manage budgets, analyze financials, forecast revenue, and advise leadership. Experience comprehensive financial management.',
                'estimated_minutes': 120,
                'xp_reward': 500,
            },
            'programming': {
                'title': 'Software Engineer Career Journey',
                'description': 'Design systems, write code, review PRs, optimize performance, and mentor team members. Experience the complete software engineering role.',
                'estimated_minutes': 120,
                'xp_reward': 500,
            },
            'ux-ui-design': {
                'title': 'UX/UI Designer Career Journey',
                'description': 'Research users, create wireframes, design interfaces, test usability, and iterate. Experience the full UX/UI design process.',
                'estimated_minutes': 120,
                'xp_reward': 500,
            },
        }

        for domain_slug, data in template_data.items():
            # Get domain
            domain = Domain.objects.filter(slug=domain_slug).first()
            if not domain:
                self.stdout.write(self.style.WARNING(f'Domain not found: {domain_slug}'))
                continue

            # Get profession profile
            profile = ProfessionProfile.objects.filter(domain=domain).first()
            if not profile:
                self.stdout.write(self.style.WARNING(f'ProfessionProfile not found for domain: {domain_slug}'))
                continue

            # Get AI config
            ai_config = SimulationAIConfig.objects.filter(domain=domain_slug).first()
            if not ai_config:
                # Try alternative domain names
                if domain_slug == 'programming':
                    ai_config = SimulationAIConfig.objects.filter(domain='software_engineering').first()
                elif domain_slug == 'ux_ui_design':
                    ai_config = SimulationAIConfig.objects.filter(domain='ux_ui_design').first()

            # Create template
            slug = data['title'].lower().replace(' ', '-').replace(':', '').replace('/', '-')
            template, created = SimulationTemplate.objects.get_or_create(
                slug=slug,
                defaults={
                    'title': data['title'],
                    'description': data['description'],
                    'domain': domain,
                    'difficulty': 'intermediate',
                    'experience_type': 'campaign',
                    'simulation_mode': 'dynamic',
                    'profession_profile': profile,
                    'duration_weeks': 8,  # Default to mid-level (8 weeks)
                    'interface_type': 'dashboard',
                    'ai_config': ai_config,
                    'estimated_minutes': data['estimated_minutes'],
                    'xp_reward': data['xp_reward'],
                    'max_score': 1000,
                    'passing_score': 600,
                    'is_active': True,
                    'is_featured': True,
                    'scenario_context': {
                        'en': f'You are starting a new role as a {domain.name} professional. Over the coming weeks, you will face realistic challenges and make decisions that shape your career trajectory.',
                        'ar': f'أنت تبدأ دورًا جديدًا كمحترف في {domain.name}. خلال الأسابيع القادمة، ستواجه تحديات واقعية وتتخذ قرارات تشكل مسار حياتك المهنية.'
                    },
                    'learner_role': {
                        'title': f'{domain.name} Professional',
                        'title_ar': f'محترف {domain.name}',
                        'responsibilities': profile.responsibilities[:5],  # Top 5 responsibilities
                    }
                }
            )

            if created:
                templates_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created template: {data["title"]}'))

        if templates_created == 0:
            self.stdout.write(self.style.WARNING('All templates already exist'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Successfully created {templates_created} dynamic templates'))
