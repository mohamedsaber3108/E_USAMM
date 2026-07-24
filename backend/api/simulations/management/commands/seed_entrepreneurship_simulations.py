"""
Seed Entrepreneurship simulations for:
- Startup Ideation
- Business Planning
- Fundraising
- Product-Market Fit
- Growth & Scaling
- Team Building
- Pivot Decisions
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain

class Command(BaseCommand):
    help = 'Seed Entrepreneurship domain simulations'

    def handle(self, *args, **options):
        # Get or create Entrepreneurship domain
        entrepreneurship_domain, _ = Domain.objects.get_or_create(
            slug='entrepreneurship',
            defaults={
                'name': 'Entrepreneurship',
                'name_ar': 'ريادة الأعمال',
                'description': 'Building and scaling startups and businesses',
                'icon': '🚀',
                'color_hex': '#F59E0B'
            }
        )

        # Create Entrepreneurship AI Config
        ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='entrepreneurship',
            defaults={
                'narrator_prompt': 'You are an entrepreneurship expert narrator. Create realistic startup scenarios with market challenges, funding pressures, and strategic decisions.',
                'evaluator_prompt': 'You are a startup advisor evaluating entrepreneurial decisions. Score based on market validation (25%), financial viability (25%), execution strategy (20%), team dynamics (15%), and innovation (15%).',
                'coach_prompt': 'You are an entrepreneurship mentor providing guidance on validation, fundraising, growth, and pivots.',
                'npc_base_prompt': 'You are a startup stakeholder (investor, co-founder, customer, advisor, competitor). Express realistic business concerns.',
                'evaluation_rubric': [
                    {'criterion': 'Market Validation', 'weight': 25, 'description': 'Customer discovery, problem-solution fit, PMF signals'},
                    {'criterion': 'Financial Viability', 'weight': 25, 'description': 'Unit economics, runway, profitability path'},
                    {'criterion': 'Execution Strategy', 'weight': 20, 'description': 'Go-to-market, traction, milestones'},
                    {'criterion': 'Team Dynamics', 'weight': 15, 'description': 'Co-founder alignment, hiring, culture'},
                    {'criterion': 'Innovation', 'weight': 15, 'description': 'Differentiation, competitive advantage, defensibility'}
                ],
                'feedback_style': 'direct',
                'typical_resources': ['runway_months', 'customer_count', 'mrr', 'team_morale', 'investor_interest'],
                'typical_personas': ['investor', 'co_founder', 'customer', 'advisor', 'competitor', 'employee']
            }
        )

        # Seed simulations
        self._seed_ideation(entrepreneurship_domain, ai_config)
        self._seed_validation(entrepreneurship_domain, ai_config)
        self._seed_fundraising(entrepreneurship_domain, ai_config)
        self._seed_growth(entrepreneurship_domain, ai_config)
        self._seed_pivots(entrepreneurship_domain, ai_config)

        self.stdout.write(self.style.SUCCESS('Entrepreneurship simulations seeded successfully'))

    def _seed_ideation(self, domain, ai_config):
        """Seed Startup Ideation simulations"""
        # Beginner: Problem Discovery
        SimulationTemplate.objects.get_or_create(
            slug='problem-discovery',
            defaults={
                'title': 'Discovering Real Problems',
                'title_ar': 'اكتشاف المشاكل الحقيقية',
                'description': 'Conduct customer interviews to identify painful, expensive, frequent problems worth solving.',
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

        # Intermediate: Idea Evaluation
        SimulationTemplate.objects.get_or_create(
            slug='startup-idea-evaluation',
            defaults={
                'title': 'Evaluating Startup Ideas',
                'title_ar': 'تقييم أفكار الشركات الناشئة',
                'description': 'Assess market size, competition, and feasibility to prioritize your best startup idea.',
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

        # Advanced: Market Sizing
        SimulationTemplate.objects.get_or_create(
            slug='market-sizing-tam-sam-som',
            defaults={
                'title': 'TAM/SAM/SOM Market Sizing',
                'title_ar': 'تحديد حجم السوق TAM/SAM/SOM',
                'description': 'Build a bottoms-up market sizing model to validate your addressable market.',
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

    def _seed_validation(self, domain, ai_config):
        """Seed Product-Market Fit simulations"""
        # Beginner: MVP Definition
        SimulationTemplate.objects.get_or_create(
            slug='mvp-definition',
            defaults={
                'title': 'Defining Your MVP',
                'title_ar': 'تحديد الحد الأدنى من المنتج القابل للتطبيق',
                'description': 'Identify core features for a lean MVP that tests your riskiest assumptions.',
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

        # Intermediate: Early Customer Acquisition
        SimulationTemplate.objects.get_or_create(
            slug='early-customer-acquisition',
            defaults={
                'title': 'Acquiring Your First 10 Customers',
                'title_ar': 'الحصول على أول 10 عملاء',
                'description': 'Launch guerilla marketing tactics to land your first paying customers.',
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

        # Advanced: PMF Signals
        SimulationTemplate.objects.get_or_create(
            slug='product-market-fit-signals',
            defaults={
                'title': 'Detecting Product-Market Fit',
                'title_ar': 'اكتشاف ملاءمة المنتج للسوق',
                'description': 'Recognize PMF signals: retention curves, NPS, organic growth, and customer desperation.',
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

    def _seed_fundraising(self, domain, ai_config):
        """Seed Fundraising simulations"""
        # Beginner: Pitch Deck
        SimulationTemplate.objects.get_or_create(
            slug='pitch-deck-creation',
            defaults={
                'title': 'Crafting Your Pitch Deck',
                'title_ar': 'إنشاء عرض تقديمي للمستثمرين',
                'description': 'Build a compelling 10-slide pitch deck that tells your startup story.',
                'domain': domain,
                'difficulty': 'beginner',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 60,
                'xp_reward': 150,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Intermediate: Investor Pitch
        SimulationTemplate.objects.get_or_create(
            slug='investor-pitch-meeting',
            defaults={
                'title': 'Pitching to Investors',
                'title_ar': 'العرض على المستثمرين',
                'description': 'Deliver a 15-minute pitch to VCs, handle tough questions, and negotiate terms.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'time_pressure',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Advanced: Term Sheet Negotiation
        SimulationTemplate.objects.get_or_create(
            slug='term-sheet-negotiation',
            defaults={
                'title': 'Negotiating Term Sheets',
                'title_ar': 'التفاوض على شروط الاستثمار',
                'description': 'Navigate valuation, board seats, liquidation preferences, and founder vesting.',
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

    def _seed_growth(self, domain, ai_config):
        """Seed Growth & Scaling simulations"""
        # Beginner: Growth Channels
        SimulationTemplate.objects.get_or_create(
            slug='growth-channels-testing',
            defaults={
                'title': 'Testing Growth Channels',
                'title_ar': 'اختبار قنوات النمو',
                'description': 'Experiment with SEO, content, paid ads, and partnerships to find your growth engine.',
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

        # Intermediate: Unit Economics
        SimulationTemplate.objects.get_or_create(
            slug='unit-economics-optimization',
            defaults={
                'title': 'Optimizing Unit Economics',
                'title_ar': 'تحسين اقتصاديات الوحدة',
                'description': 'Improve LTV:CAC ratio through retention, pricing, and acquisition efficiency.',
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

        # Advanced: Scaling Team
        SimulationTemplate.objects.get_or_create(
            slug='scaling-team-culture',
            defaults={
                'title': 'Scaling Team & Culture',
                'title_ar': 'توسيع الفريق والثقافة',
                'description': 'Hire fast while preserving culture, delegate effectively, and build leadership.',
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

    def _seed_pivots(self, domain, ai_config):
        """Seed Pivot & Strategy simulations"""
        # Intermediate: Pivot Decision
        SimulationTemplate.objects.get_or_create(
            slug='pivot-or-persevere',
            defaults={
                'title': 'Pivot or Persevere Decision',
                'title_ar': 'قرار التحول أو الاستمرار',
                'description': 'Analyze metrics, talk to customers, and decide whether to pivot or double down.',
                'domain': domain,
                'difficulty': 'intermediate',
                'experience_type': 'scenario',
                'interface_type': 'conversation',
                'time_mode': 'time_pressure',
                'estimated_minutes': 30,
                'max_score': 100,
                'passing_score': 70,
                'xp_reward': 250,
                'ai_config': ai_config,
                'is_active': True
            }
        )

        # Advanced: Competitive Response
        SimulationTemplate.objects.get_or_create(
            slug='competitive-response-strategy',
            defaults={
                'title': 'Responding to Competition',
                'title_ar': 'الاستجابة للمنافسة',
                'description': 'Navigate a well-funded competitor entering your market with a strategic response.',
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

        # Advanced: Acquisition Offer
        SimulationTemplate.objects.get_or_create(
            slug='acquisition-offer-evaluation',
            defaults={
                'title': 'Evaluating an Acquisition Offer',
                'title_ar': 'تقييم عرض الاستحواذ',
                'description': 'Assess an acquisition offer considering team, mission, financials, and alternatives.',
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
