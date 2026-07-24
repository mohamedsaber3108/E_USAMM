"""
Seed Marketing simulations for:
- Performance Marketing
- Content Marketing
- Social Media Marketing
- Email Marketing
- Brand Strategy
- Marketing Analytics
- Growth Marketing
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain

class Command(BaseCommand):
    help = 'Seed Marketing domain simulations'

    def handle(self, *args, **options):
        # Get or create Marketing domain
        marketing_domain, _ = Domain.objects.get_or_create(
            slug='marketing',
            defaults={
                'name': 'Marketing',
                'name_ar': 'التسويق',
                'description': 'Digital marketing, growth, and brand strategy',
                'icon': '📈',
                'color_hex': '#EF4444'
            }
        )

        # Create Marketing AI Config
        ai_config, _ = SimulationAIConfig.objects.get_or_create(
            domain='marketing',
            defaults={
                'narrator_prompt': 'You are a marketing expert narrator. Create realistic marketing scenarios with budget constraints, KPI targets, and channel decisions.',
                'evaluator_prompt': 'You are a marketing strategist evaluating campaign decisions. Score based on ROI potential (30%), strategic fit (25%), execution quality (20%), data-driven approach (15%), and creativity (10%).',
                'coach_prompt': 'You are a marketing mentor providing guidance on campaigns, analytics, and growth strategies.',
                'npc_base_prompt': 'You are a marketing stakeholder (CMO, client, analyst, creative, media buyer). Express realistic budget and performance concerns.',
                'evaluation_rubric': [
                    {'criterion': 'ROI Potential', 'weight': 30, 'description': 'Expected return, CAC, LTV, attribution'},
                    {'criterion': 'Strategic Fit', 'weight': 25, 'description': 'Brand alignment, audience targeting, positioning'},
                    {'criterion': 'Execution Quality', 'weight': 20, 'description': 'Creative, messaging, channel selection'},
                    {'criterion': 'Data-Driven Approach', 'weight': 15, 'description': 'Testing, measurement, optimization'},
                    {'criterion': 'Creativity', 'weight': 10, 'description': 'Innovation, differentiation, memorability'}
                ],
                'feedback_style': 'results_oriented',
                'typical_resources': ['budget', 'cac', 'conversion_rate', 'brand_awareness', 'engagement_rate'],
                'typical_personas': ['cmo', 'client', 'analyst', 'creative_director', 'media_buyer', 'content_manager']
            }
        )

        # Seed Performance Marketing simulations (6 new for journey)
        self._seed_performance_marketing(marketing_domain, ai_config)
        self._seed_content_marketing(marketing_domain, ai_config)
        self._seed_social_media(marketing_domain, ai_config)

        self.stdout.write(self.style.SUCCESS('Marketing simulations seeded successfully'))

    def _seed_performance_marketing(self, domain, ai_config):
        """Seed Performance Marketing simulations for career journey"""

        # Simulation 1: Facebook Ads Basics
        SimulationTemplate.objects.get_or_create(
            slug='facebook-ads-campaign-setup',
            defaults={
                'title': 'Facebook Ads Campaign Setup',
                'title_ar': 'إعداد حملة إعلانات فيسبوك',
                'description': 'Launch your first Facebook Ads campaign: audience targeting, ad creative, and budget allocation.',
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

        # Simulation 2: Google Ads Optimization
        SimulationTemplate.objects.get_or_create(
            slug='google-ads-optimization',
            defaults={
                'title': 'Google Ads Campaign Optimization',
                'title_ar': 'تحسين حملة إعلانات جوجل',
                'description': 'Optimize an underperforming Google Ads campaign by adjusting keywords, bids, and ad copy.',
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

        # Simulation 3: Landing Page Conversion
        SimulationTemplate.objects.get_or_create(
            slug='landing-page-conversion-optimization',
            defaults={
                'title': 'Landing Page Conversion Optimization',
                'title_ar': 'تحسين تحويل الصفحة المقصودة',
                'description': 'Run A/B tests to improve landing page conversion rate: headline, CTA, form fields, and social proof.',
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

        # Simulation 4: Attribution Modeling
        SimulationTemplate.objects.get_or_create(
            slug='multi-touch-attribution',
            defaults={
                'title': 'Multi-Touch Attribution Analysis',
                'title_ar': 'تحليل الإسناد متعدد اللمسات',
                'description': 'Analyze customer journey across channels to optimize budget allocation using attribution models.',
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

        # Simulation 5: Retargeting Strategy
        SimulationTemplate.objects.get_or_create(
            slug='retargeting-campaign-strategy',
            defaults={
                'title': 'Retargeting Campaign Strategy',
                'title_ar': 'استراتيجية حملة إعادة الاستهداف',
                'description': 'Design a retargeting funnel to convert warm traffic: audience segmentation, ad sequencing, and frequency caps.',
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

        # Simulation 6: Channel Mix Optimization
        SimulationTemplate.objects.get_or_create(
            slug='channel-mix-optimization',
            defaults={
                'title': 'Channel Mix Optimization',
                'title_ar': 'تحسين مزيج القنوات',
                'description': 'Allocate $100K budget across paid channels (Search, Social, Display, Video) to maximize ROAS.',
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

    def _seed_content_marketing(self, domain, ai_config):
        """Seed Content Marketing simulations"""

        # Content Strategy
        SimulationTemplate.objects.get_or_create(
            slug='content-strategy-planning',
            defaults={
                'title': 'Content Strategy Planning',
                'title_ar': 'تخطيط استراتيجية المحتوى',
                'description': 'Develop a content strategy aligned with business goals: topics, formats, distribution, and measurement.',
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

        # SEO Content
        SimulationTemplate.objects.get_or_create(
            slug='seo-content-optimization',
            defaults={
                'title': 'SEO Content Optimization',
                'title_ar': 'تحسين محتوى تحسين محركات البحث',
                'description': 'Optimize blog content for search engines: keyword research, on-page SEO, internal linking, and E-A-T.',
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

        # Viral Content
        SimulationTemplate.objects.get_or_create(
            slug='viral-content-creation',
            defaults={
                'title': 'Creating Viral Content',
                'title_ar': 'إنشاء محتوى فيروسي',
                'description': 'Craft shareable content that resonates emotionally and spreads organically across social platforms.',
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

    def _seed_social_media(self, domain, ai_config):
        """Seed Social Media Marketing simulations"""

        # Social Strategy
        SimulationTemplate.objects.get_or_create(
            slug='social-media-strategy',
            defaults={
                'title': 'Social Media Strategy',
                'title_ar': 'استراتيجية وسائل التواصل الاجتماعي',
                'description': 'Build a social media strategy: platform selection, content pillars, posting schedule, and community management.',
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

        # Influencer Marketing
        SimulationTemplate.objects.get_or_create(
            slug='influencer-partnership-campaign',
            defaults={
                'title': 'Influencer Partnership Campaign',
                'title_ar': 'حملة شراكة المؤثرين',
                'description': 'Partner with influencers to reach new audiences: selection, negotiation, briefing, and performance tracking.',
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

        # Crisis Management
        SimulationTemplate.objects.get_or_create(
            slug='social-media-crisis-management',
            defaults={
                'title': 'Social Media Crisis Management',
                'title_ar': 'إدارة أزمات وسائل التواصل الاجتماعي',
                'description': 'Handle a social media crisis: monitor sentiment, craft response, escalate appropriately, and protect brand reputation.',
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
