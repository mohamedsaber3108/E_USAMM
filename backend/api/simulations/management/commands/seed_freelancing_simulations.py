"""
Seed Freelancing simulations for:
- Client Acquisition
- Proposal Writing
- Pricing & Negotiation
- Project Management
- Client Communication
- Portfolio Building
- Time Management
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain

class Command(BaseCommand):
    help = 'Seed Freelancing domain simulations'

    def handle(self, *args, **options):
        # Get or create Freelancing domain
        freelancing_domain, _ = Domain.objects.get_or_create(
            slug='freelancing',
            defaults={
                'name': 'Freelancing',
                'name_ar': 'العمل الحر',
                'description': 'Building a successful freelance business',
                'icon': '💼',
                'color_hex': '#06B6D4'
            }
        )

        # Create Freelancing AI Config
        ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='freelancing',
            defaults={
                'narrator_prompt': 'You are a freelancing expert narrator. Create realistic client scenarios with budget constraints, scope creep, and relationship challenges.',
                'evaluator_prompt': 'You are a freelancing advisor evaluating business decisions. Score based on client satisfaction (25%), profitability (25%), professional boundaries (20%), quality delivery (15%), and long-term sustainability (15%).',
                'coach_prompt': 'You are a freelancing mentor providing guidance on client management, pricing, and business growth.',
                'npc_base_prompt': 'You are a freelance client or platform stakeholder (client, prospect, referral, platform rep). Express realistic budget concerns and expectations.',
                'evaluation_rubric': [
                    {'criterion': 'Client Satisfaction', 'weight': 25, 'description': 'Communication, expectations, relationship quality'},
                    {'criterion': 'Profitability', 'weight': 25, 'description': 'Pricing, margins, payment terms, efficiency'},
                    {'criterion': 'Professional Boundaries', 'weight': 20, 'description': 'Scope management, availability, work-life balance'},
                    {'criterion': 'Quality Delivery', 'weight': 15, 'description': 'Standards, deadlines, revisions'},
                    {'criterion': 'Long-term Sustainability', 'weight': 15, 'description': 'Repeat business, referrals, reputation'}
                ],
                'feedback_style': 'practical',
                'typical_resources': ['hourly_rate', 'project_budget', 'client_satisfaction', 'time_available', 'reputation_score'],
                'typical_personas': ['small_business_client', 'enterprise_client', 'startup_client', 'agency_client', 'platform_manager']
            }
        )

        # Seed simulations
        self._seed_client_acquisition(freelancing_domain, ai_config)
        self._seed_proposals(freelancing_domain, ai_config)
        self._seed_pricing(freelancing_domain, ai_config)
        self._seed_project_management(freelancing_domain, ai_config)
        self._seed_client_relations(freelancing_domain, ai_config)

        self.stdout.write(self.style.SUCCESS('Freelancing simulations seeded successfully'))

    def _seed_client_acquisition(self, domain, ai_config):
        """Seed Client Acquisition simulations"""
        # Beginner: Profile Optimization
        SimulationTemplate.objects.get_or_create(
            slug='freelance-profile-optimization',
            defaults={
                'title': 'Optimizing Your Freelance Profile',
                'title_ar': 'تحسين ملف العمل الحر الخاص بك',
                'description': 'Create a compelling Upwork/Fiverr profile that attracts ideal clients.',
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

        # Intermediate: Cold Outreach
        SimulationTemplate.objects.get_or_create(
            slug='cold-outreach-clients',
            defaults={
                'title': 'Cold Outreach to Dream Clients',
                'title_ar': 'التواصل المباشر مع العملاء المثاليين',
                'description': 'Research prospects, craft personalized pitches, and land discovery calls.',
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

        # Advanced: Niche Positioning
        SimulationTemplate.objects.get_or_create(
            slug='niche-positioning-strategy',
            defaults={
                'title': 'Defining Your Freelance Niche',
                'title_ar': 'تحديد تخصصك في العمل الحر',
                'description': 'Choose a profitable niche based on skills, market demand, and competition.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )

    def _seed_proposals(self, domain, ai_config):
        """Seed Proposal Writing simulations"""
        # Beginner: Discovery Call
        SimulationTemplate.objects.get_or_create(
            slug='discovery-call-freelance',
            defaults={
                'title': 'Conducting Discovery Calls',
                'title_ar': 'إجراء مكالمات الاستكشاف',
                'description': 'Ask the right questions to understand client needs, budget, and decision process.',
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

        # Intermediate: Proposal Writing
        SimulationTemplate.objects.get_or_create(
            slug='winning-proposal-writing',
            defaults={
                'title': 'Writing Winning Proposals',
                'title_ar': 'كتابة مقترحات فائزة',
                'description': 'Craft proposals that showcase value, address objections, and close deals.',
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

        # Advanced: Value-Based Proposals
        SimulationTemplate.objects.get_or_create(
            slug='value-based-proposals',
            defaults={
                'title': 'Value-Based Proposal Strategy',
                'title_ar': 'استراتيجية المقترحات القائمة على القيمة',
                'description': 'Frame proposals around business outcomes, not hours, to command premium rates.',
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

    def _seed_pricing(self, domain, ai_config):
        """Seed Pricing & Negotiation simulations"""
        # Beginner: Rate Setting
        SimulationTemplate.objects.get_or_create(
            slug='setting-freelance-rates',
            defaults={
                'title': 'Setting Your Freelance Rates',
                'title_ar': 'تحديد أسعار العمل الحر',
                'description': 'Calculate sustainable rates based on expenses, desired income, and market positioning.',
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

        # Intermediate: Rate Negotiation
        SimulationTemplate.objects.get_or_create(
            slug='rate-negotiation-freelance',
            defaults={
                'title': 'Negotiating Your Rates',
                'title_ar': 'التفاوض على أسعارك',
                'description': 'Handle price objections, anchor high, and close deals without lowering rates.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'time_pressure',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Advanced: Raising Rates
        SimulationTemplate.objects.get_or_create(
            slug='raising-rates-existing-clients',
            defaults={
                'title': 'Raising Rates with Existing Clients',
                'title_ar': 'رفع الأسعار مع العملاء الحاليين',
                'description': 'Communicate rate increases to long-term clients while preserving relationships.',
                'domain': domain,
                'difficulty': 'advanced',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'time_pressure',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 75,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )

    def _seed_project_management(self, domain, ai_config):
        """Seed Project Management simulations"""
        # Beginner: Project Kickoff
        SimulationTemplate.objects.get_or_create(
            slug='project-kickoff-freelance',
            defaults={
                'title': 'Project Kickoff Meeting',
                'title_ar': 'اجتماع بدء المشروع',
                'description': 'Set clear expectations, define scope, and establish communication protocols.',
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

        # Intermediate: Scope Creep Management
        SimulationTemplate.objects.get_or_create(
            slug='managing-scope-creep',
            defaults={
                'title': 'Managing Scope Creep',
                'title_ar': 'إدارة توسع النطاق',
                'description': 'Handle additional requests professionally while protecting your boundaries and profitability.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'time_pressure',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 200,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Advanced: Difficult Client Situations
        SimulationTemplate.objects.get_or_create(
            slug='difficult-client-resolution',
            defaults={
                'title': 'Resolving Difficult Client Situations',
                'title_ar': 'حل المواقف الصعبة مع العملاء',
                'description': 'Navigate late payments, unrealistic expectations, and potential project termination.',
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

    def _seed_client_relations(self, domain, ai_config):
        """Seed Client Relations simulations"""
        # Intermediate: Asking for Testimonials
        SimulationTemplate.objects.get_or_create(
            slug='requesting-testimonials',
            defaults={
                'title': 'Requesting Client Testimonials',
                'title_ar': 'طلب شهادات العملاء',
                'description': 'Ask for testimonials at the right time with the right approach to build social proof.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 15,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Intermediate: Getting Referrals
        SimulationTemplate.objects.get_or_create(
            slug='generating-client-referrals',
            defaults={
                'title': 'Generating Client Referrals',
                'title_ar': 'الحصول على إحالات العملاء',
                'description': 'Turn satisfied clients into your best marketing channel through strategic referral asks.',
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

        # Advanced: Retainer Conversion
        SimulationTemplate.objects.get_or_create(
            slug='retainer-conversion-strategy',
            defaults={
                'title': 'Converting Projects to Retainers',
                'title_ar': 'تحويل المشاريع إلى عقود شهرية',
                'description': 'Transition project-based clients to ongoing retainers for predictable revenue.',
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
