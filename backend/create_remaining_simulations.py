"""
Create remaining high-priority simulations based on USER_DEMAND_REPORT.md analysis
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate
from api.courses.models import Domain


class Command(BaseCommand):
    help = 'Create remaining priority simulations'

    def _create_simulation(self, domain, ai_config, data):
        """Helper method to create a simulation with Arabic translation"""
        defaults = {
            'title': data['title'],
            'title_ar': data.get('title_ar', ''),
            'description': data['description'],
            'description_ar': data.get('description_ar', ''),
            'domain': domain,
            'difficulty': data['difficulty'],
            'experience_type': data['experience_type'],
            'interface_type': data['interface_type'],
            'time_mode': data['time_mode'],
            'estimated_minutes': data['estimated_minutes'],
            'max_score': data['max_score'],
            'passing_score': data['passing_score'],
            'xp_reward': data['xp_reward'],
            'ai_config': ai_config,
            'is_active': True
        }
        obj, created = SimulationTemplate.objects.get_or_create(
            slug=data['slug'],
            defaults=defaults
        )
        status = "Created" if created else "Already exists"
        self.stdout.write(f"      - {data['title']} ({status})")
        return obj

    def handle(self, *args, **options):
        self.stdout.write("Starting remaining priority simulation creation...")

        # ============================================
        # 9. SOFT SKILLS - LEADERSHIP - BEGINNER (P1 - 3 simulations)
        # Already has 2 simulations, adding 1 more
        # ============================================
        self.stdout.write("\n9. Creating additional Soft Skills Leadership simulation...")

        soft_skills_domain = Domain.objects.get(slug='soft-skills')
        soft_skills_ai_config = SimulationAIConfig.objects.get(domain='soft-skills')

        # Additional Beginner Leadership
        self._create_simulation(soft_skills_domain, soft_skills_ai_config, {
            'slug': 'feedback-delivery',
            'title': 'Effective Feedback Delivery',
            'title_ar': 'تقديم الملاحظات بفعالية',
            'description': 'Learn to give constructive feedback that motivates and improves performance.',
            'description_ar': 'تعلم تقديم ملاحظات بناءة تحفز وتحسن الأداء.',
            'difficulty': 'beginner',
            'experience_type': 'conversation',
            'interface_type': 'conversation',
            'time_mode': 'relaxed',
            'estimated_minutes': 15,
            'max_score': 100,
            'passing_score': 60,
            'xp_reward': 150
        })

        self.stdout.write(f"   ✅ Created additional Soft Skills Leadership simulation")

        # ============================================
        # 10. PRODUCT - PRODUCT DISCOVERY - INTERMEDIATE (P1 - 3 simulations)
        # Already has 2 simulations, adding 1 more
        # ============================================
        self.stdout.write("\n10. Creating additional Product Discovery simulation...")

        product_domain = Domain.objects.get(slug='product-management')
        product_ai_config = SimulationAIConfig.objects.get(domain='product-management')

        # Additional Intermediate Product Discovery
        self._create_simulation(product_domain, product_ai_config, {
            'slug': 'feature-validation',
            'title': 'Feature Validation',
            'title_ar': 'التحقق من صلاحية الميزة',
            'description': 'Validate new feature ideas through experiments, prototypes, and user testing.',
            'description_ar': 'التحقق من صلاحية أفكار الميزات الجديدة من خلال التجارب والنماذج واختبارات المستخدم.',
            'difficulty': 'intermediate',
            'experience_type': 'scenario',
            'interface_type': 'dashboard',
            'time_mode': 'relaxed',
            'estimated_minutes': 25,
            'max_score': 100,
            'passing_score': 70,
            'xp_reward': 250
        })

        self.stdout.write(f"   ✅ Created additional Product Discovery simulation")

        # ============================================
        # Summary
        # ============================================
        self.stdout.write("\n" + "=" * 60)
        self.stdout.write("SUMMARY")
        self.stdout.write("=" * 60)

        domains = [
            ('entrepreneurship', 'Entrepreneurship'),
            ('ui-ux-design', 'UI/UX Design'),
            ('marketing', 'Marketing'),
            ('programming', 'Programming'),
            ('ai-ml', 'AI/ML'),
            ('business', 'Business'),
            ('data', 'Data'),
            ('cybersecurity', 'Cybersecurity'),
            ('soft-skills', 'Soft Skills'),
            ('product-management', 'Product Management'),
        ]

        for slug, name in domains:
            count = SimulationTemplate.objects.filter(domain__slug=slug).count()
            self.stdout.write(f"   {name}: {count} simulations")

        total = SimulationTemplate.objects.count()
        self.stdout.write(f"\n   Total simulations: {total}")
        self.stdout.write(self.style.SUCCESS("\n✅ All priority simulations created successfully!"))