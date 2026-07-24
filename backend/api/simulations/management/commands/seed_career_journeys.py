"""
Seed Career Journeys - Multi-week professional progression paths

Creates sample career journeys across multiple domains:
- Marketing: Performance Marketing Career Path (8 weeks)
- AI/ML: Prompt Engineering Journey (6 weeks)
- Cybersecurity: Security Analyst Path (12 weeks)
- Product: Product Manager Journey (10 weeks)
"""

from django.core.management.base import BaseCommand
from django.utils.text import slugify
from api.simulations.models import (
    CareerJourney,
    JourneySimulation,
    SimulationTemplate,
    DomainSpecialization
)
from api.courses.models import Domain


class Command(BaseCommand):
    help = 'Seed sample career journeys across multiple domains'

    def handle(self, *args, **options):
        journeys_data = [
            # Marketing Journey
            {
                'domain_slug': 'marketing',
                'specialization_slug': 'marketing-performance-marketing',
                'title': 'Performance Marketing Career Path',
                'title_ar': 'مسار التسويق الأدائي المهني',
                'description': 'A comprehensive 8-week journey through performance marketing. Start with campaign basics and progress to advanced optimization, scaling, and strategic decision-making.',
                'description_ar': 'رحلة شاملة مدتها 8 أسابيع عبر التسويق الأدائي. ابدأ بأساسيات الحملات وتقدم إلى التحسين المتقدم والتوسع واتخاذ القرارات الاستراتيجية.',
                'duration_weeks': 8,
                'estimated_hours': 32,
                'journey_type': 'professional',
                'difficulty_progression': [
                    {'week': 1, 'difficulty': 'beginner'},
                    {'week': 3, 'difficulty': 'intermediate'},
                    {'week': 6, 'difficulty': 'advanced'},
                ],
                'recurring_clients': [
                    {
                        'id': 'client_techstartup',
                        'name': 'TechStart Inc.',
                        'name_ar': 'شركة تك ستارت',
                        'type': 'tech_startup',
                        'industry': 'SaaS',
                        'budget': 'medium',
                        'frequency': 'every_2_weeks'
                    },
                    {
                        'id': 'client_ecommerce',
                        'name': 'EcoShop',
                        'name_ar': 'إيكو شوب',
                        'type': 'ecommerce',
                        'industry': 'Retail',
                        'budget': 'high',
                        'frequency': 'every_3_weeks'
                    },
                ],
                'recurring_projects': [
                    {
                        'id': 'project_q1_campaign',
                        'name': 'Q1 Growth Campaign',
                        'name_ar': 'حملة النمو للربع الأول',
                        'duration_weeks': 8,
                        'goal': 'Increase qualified leads by 40%'
                    },
                ],
                'recurring_team_members': [
                    {
                        'id': 'manager_sarah',
                        'name': 'Sarah Johnson',
                        'name_ar': 'سارة جونسون',
                        'role': 'Marketing Director',
                        'personality': 'supportive',
                        'expertise': 'strategy'
                    },
                    {
                        'id': 'colleague_mike',
                        'name': 'Mike Chen',
                        'name_ar': 'مايك تشن',
                        'role': 'Senior Performance Marketer',
                        'personality': 'analytical',
                        'expertise': 'data_analysis'
                    },
                ],
                'simulations': [
                    {'week': 1, 'phase': 'Week 1-2: Foundation', 'order': 1},
                    {'week': 2, 'phase': 'Week 1-2: Foundation', 'order': 2},
                    {'week': 3, 'phase': 'Week 3-5: Growth', 'order': 3},
                    {'week': 4, 'phase': 'Week 3-5: Growth', 'order': 4},
                    {'week': 5, 'phase': 'Week 3-5: Growth', 'order': 5},
                    {'week': 6, 'phase': 'Week 6-8: Mastery', 'order': 6},
                    {'week': 7, 'phase': 'Week 6-8: Mastery', 'order': 7},
                    {'week': 8, 'phase': 'Week 6-8: Mastery', 'order': 8},
                ],
            },

            # AI/ML Journey
            {
                'domain_slug': 'ai-ml',
                'specialization_slug': 'ai-ml-prompt-engineering',
                'title': 'Prompt Engineering Mastery Journey',
                'title_ar': 'رحلة إتقان هندسة الأوامر',
                'description': 'A 6-week intensive journey into prompt engineering. Master the art of crafting effective prompts, from basic interactions to complex multi-agent systems.',
                'description_ar': 'رحلة مكثفة مدتها 6 أسابيع في هندسة الأوامر. أتقن فن صياغة الأوامر الفعالة، من التفاعلات الأساسية إلى أنظمة الوكلاء المتعددة المعقدة.',
                'duration_weeks': 6,
                'estimated_hours': 24,
                'journey_type': 'specialization',
                'difficulty_progression': [
                    {'week': 1, 'difficulty': 'beginner'},
                    {'week': 3, 'difficulty': 'intermediate'},
                    {'week': 5, 'difficulty': 'advanced'},
                ],
                'recurring_clients': [
                    {
                        'id': 'client_ailab',
                        'name': 'AI Research Lab',
                        'name_ar': 'مختبر أبحاث الذكاء الاصطناعي',
                        'type': 'research',
                        'industry': 'AI/ML',
                        'budget': 'high',
                        'frequency': 'weekly'
                    },
                ],
                'recurring_projects': [
                    {
                        'id': 'project_llm_app',
                        'name': 'LLM Application Development',
                        'name_ar': 'تطوير تطبيق نموذج اللغة الكبير',
                        'duration_weeks': 6,
                        'goal': 'Build production-ready LLM application'
                    },
                ],
                'recurring_team_members': [
                    {
                        'id': 'lead_dr_patel',
                        'name': 'Dr. Priya Patel',
                        'name_ar': 'الدكتورة بريا باتل',
                        'role': 'AI Research Lead',
                        'personality': 'demanding',
                        'expertise': 'machine_learning'
                    },
                ],
                'simulations': [
                    {'week': 1, 'phase': 'Week 1-2: Foundations', 'order': 1},
                    {'week': 2, 'phase': 'Week 1-2: Foundations', 'order': 2},
                    {'week': 3, 'phase': 'Week 3-4: Advanced Techniques', 'order': 3},
                    {'week': 4, 'phase': 'Week 3-4: Advanced Techniques', 'order': 4},
                    {'week': 5, 'phase': 'Week 5-6: Production Systems', 'order': 5},
                    {'week': 6, 'phase': 'Week 5-6: Production Systems', 'order': 6},
                ],
            },

            # Cybersecurity Journey
            {
                'domain_slug': 'cybersecurity',
                'specialization_slug': 'cybersecurity-incident-response',
                'title': 'Security Analyst Career Path',
                'title_ar': 'مسار محلل الأمن السيبراني',
                'description': 'A comprehensive 12-week journey from junior security analyst to incident response expert. Handle real-world threats, investigations, and security operations.',
                'description_ar': 'رحلة شاملة مدتها 12 أسبوعًا من محلل أمن مبتدئ إلى خبير استجابة للحوادث. تعامل مع التهديدات الواقعية والتحقيقات وعمليات الأمن.',
                'duration_weeks': 12,
                'estimated_hours': 48,
                'journey_type': 'professional',
                'difficulty_progression': [
                    {'week': 1, 'difficulty': 'beginner'},
                    {'week': 4, 'difficulty': 'intermediate'},
                    {'week': 8, 'difficulty': 'advanced'},
                ],
                'recurring_clients': [
                    {
                        'id': 'client_fintech',
                        'name': 'SecureBank Corp',
                        'name_ar': 'مؤسسة البنك الآمن',
                        'type': 'financial',
                        'industry': 'FinTech',
                        'budget': 'enterprise',
                        'frequency': 'weekly'
                    },
                ],
                'recurring_projects': [
                    {
                        'id': 'project_soc',
                        'name': 'Security Operations Center Enhancement',
                        'name_ar': 'تحسين مركز العمليات الأمنية',
                        'duration_weeks': 12,
                        'goal': 'Reduce incident response time by 60%'
                    },
                ],
                'recurring_team_members': [
                    {
                        'id': 'ciso_james',
                        'name': 'James Rodriguez',
                        'name_ar': 'جيمس رودريغيز',
                        'role': 'CISO',
                        'personality': 'direct',
                        'expertise': 'security_strategy'
                    },
                    {
                        'id': 'analyst_lisa',
                        'name': 'Lisa Wang',
                        'name_ar': 'ليزا وانغ',
                        'role': 'Senior Security Analyst',
                        'personality': 'collaborative',
                        'expertise': 'threat_hunting'
                    },
                ],
                'simulations': [
                    {'week': 1, 'phase': 'Week 1-3: Foundation', 'order': 1},
                    {'week': 2, 'phase': 'Week 1-3: Foundation', 'order': 2},
                    {'week': 3, 'phase': 'Week 1-3: Foundation', 'order': 3},
                    {'week': 4, 'phase': 'Week 4-7: Intermediate', 'order': 4},
                    {'week': 5, 'phase': 'Week 4-7: Intermediate', 'order': 5},
                    {'week': 6, 'phase': 'Week 4-7: Intermediate', 'order': 6},
                    {'week': 7, 'phase': 'Week 4-7: Intermediate', 'order': 7},
                    {'week': 8, 'phase': 'Week 8-10: Advanced', 'order': 8},
                    {'week': 9, 'phase': 'Week 8-10: Advanced', 'order': 9},
                    {'week': 10, 'phase': 'Week 8-10: Advanced', 'order': 10},
                    {'week': 11, 'phase': 'Week 11-12: Expert', 'order': 11},
                    {'week': 12, 'phase': 'Week 11-12: Expert', 'order': 12},
                ],
            },

            # Product Management Journey
            {
                'domain_slug': 'product',
                'specialization_slug': 'product-product-discovery',
                'title': 'Product Manager Journey',
                'title_ar': 'رحلة مدير المنتج',
                'description': 'A 10-week journey through the complete product management lifecycle. From discovery and validation to launch and iteration.',
                'description_ar': 'رحلة مدتها 10 أسابيع عبر دورة حياة إدارة المنتج الكاملة. من الاكتشاف والتحقق إلى الإطلاق والتكرار.',
                'duration_weeks': 10,
                'estimated_hours': 40,
                'journey_type': 'professional',
                'difficulty_progression': [
                    {'week': 1, 'difficulty': 'beginner'},
                    {'week': 4, 'difficulty': 'intermediate'},
                    {'week': 7, 'difficulty': 'advanced'},
                ],
                'recurring_clients': [
                    {
                        'id': 'client_saas',
                        'name': 'CloudFlow SaaS',
                        'name_ar': 'كلاود فلو ساس',
                        'type': 'saas_company',
                        'industry': 'SaaS',
                        'budget': 'high',
                        'frequency': 'weekly'
                    },
                ],
                'recurring_projects': [
                    {
                        'id': 'project_new_feature',
                        'name': 'Next-Gen Feature Launch',
                        'name_ar': 'إطلاق ميزة الجيل القادم',
                        'duration_weeks': 10,
                        'goal': '10,000 active users in first month'
                    },
                ],
                'recurring_team_members': [
                    {
                        'id': 'cpo_emma',
                        'name': 'Emma Thompson',
                        'name_ar': 'إيما طومسون',
                        'role': 'Chief Product Officer',
                        'personality': 'visionary',
                        'expertise': 'product_strategy'
                    },
                    {
                        'id': 'designer_alex',
                        'name': 'Alex Kim',
                        'name_ar': 'أليكس كيم',
                        'role': 'Lead Designer',
                        'personality': 'creative',
                        'expertise': 'ux_design'
                    },
                    {
                        'id': 'engineer_tom',
                        'name': 'Tom Martinez',
                        'name_ar': 'توم مارتينيز',
                        'role': 'Engineering Lead',
                        'personality': 'pragmatic',
                        'expertise': 'technical_architecture'
                    },
                ],
                'simulations': [
                    {'week': 1, 'phase': 'Week 1-3: Discovery', 'order': 1},
                    {'week': 2, 'phase': 'Week 1-3: Discovery', 'order': 2},
                    {'week': 3, 'phase': 'Week 1-3: Discovery', 'order': 3},
                    {'week': 4, 'phase': 'Week 4-6: Development', 'order': 4},
                    {'week': 5, 'phase': 'Week 4-6: Development', 'order': 5},
                    {'week': 6, 'phase': 'Week 4-6: Development', 'order': 6},
                    {'week': 7, 'phase': 'Week 7-8: Launch', 'order': 7},
                    {'week': 8, 'phase': 'Week 7-8: Launch', 'order': 8},
                    {'week': 9, 'phase': 'Week 9-10: Iteration', 'order': 9},
                    {'week': 10, 'phase': 'Week 9-10: Iteration', 'order': 10},
                ],
            },
        ]

        created_journeys = 0
        skipped_journeys = 0
        created_links = 0

        for journey_data in journeys_data:
            try:
                # Get domain and specialization
                domain = Domain.objects.get(slug=journey_data['domain_slug'])

                specialization = None
                if journey_data.get('specialization_slug'):
                    try:
                        specialization = DomainSpecialization.objects.get(
                            slug=journey_data['specialization_slug']
                        )
                    except DomainSpecialization.DoesNotExist:
                        self.stdout.write(
                            self.style.WARNING(
                                f"⚠ Specialization '{journey_data['specialization_slug']}' not found. Creating journey without specialization."
                            )
                        )

                # Create or update journey
                slug = slugify(journey_data['title'])
                journey, created = CareerJourney.objects.update_or_create(
                    slug=slug,
                    defaults={
                        'domain': domain,
                        'specialization': specialization,
                        'title': journey_data['title'],
                        'title_ar': journey_data['title_ar'],
                        'description': journey_data['description'],
                        'description_ar': journey_data['description_ar'],
                        'journey_type': journey_data['journey_type'],
                        'duration_weeks': journey_data['duration_weeks'],
                        'estimated_hours': journey_data['estimated_hours'],
                        'difficulty_progression': journey_data['difficulty_progression'],
                        'recurring_clients': journey_data['recurring_clients'],
                        'recurring_projects': journey_data['recurring_projects'],
                        'recurring_team_members': journey_data['recurring_team_members'],
                        'is_active': True,
                        'is_featured': True,
                    }
                )

                if created:
                    self.stdout.write(
                        self.style.SUCCESS(f"✅ Created journey: {journey.title}")
                    )
                    created_journeys += 1
                else:
                    self.stdout.write(f"→ Updated journey: {journey.title}")

                # Link simulations to journey
                # Get available simulations from this domain
                available_sims = list(
                    SimulationTemplate.objects.filter(
                        domain=domain,
                        is_active=True
                    ).order_by('?')[:journey_data['duration_weeks']]
                )

                if len(available_sims) < len(journey_data['simulations']):
                    self.stdout.write(
                        self.style.WARNING(
                            f"  ⚠ Only {len(available_sims)} simulations available for {journey_data['duration_weeks']}-week journey"
                        )
                    )

                # Clear existing links
                JourneySimulation.objects.filter(journey=journey).delete()

                # Create new links
                for i, sim_config in enumerate(journey_data['simulations']):
                    if i < len(available_sims):
                        simulation = available_sims[i]

                        JourneySimulation.objects.create(
                            journey=journey,
                            simulation=simulation,
                            week_number=sim_config['week'],
                            phase_in_journey=sim_config['phase'],
                            order=sim_config['order'],
                            context_override={}
                        )
                        created_links += 1

                self.stdout.write(
                    f"  → Linked {min(len(available_sims), len(journey_data['simulations']))} simulations"
                )

            except Domain.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(
                        f"❌ Domain '{journey_data['domain_slug']}' not found. Skipping journey."
                    )
                )
                skipped_journeys += 1
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"❌ Error creating journey: {str(e)}")
                )
                skipped_journeys += 1

        # Summary
        self.stdout.write(
            self.style.SUCCESS(
                f"\n{'='*60}\n"
                f"✅ Career journey seeding complete!\n"
                f"   Journeys created/updated: {created_journeys}\n"
                f"   Simulation links created: {created_links}\n"
                f"   Skipped: {skipped_journeys}\n"
                f"{'='*60}"
            )
        )
