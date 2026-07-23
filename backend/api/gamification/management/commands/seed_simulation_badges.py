"""
Seed simulation-specific badges for Phase 1.
"""

from django.core.management.base import BaseCommand
from api.gamification.models import Badge


class Command(BaseCommand):
    help = 'Seed simulation-specific badges'

    def handle(self, *args, **options):
        badges_data = [
            {
                'title': 'First Simulation',
                'title_ar': 'أول محاكاة',
                'description': 'Complete your first simulation',
                'description_ar': 'أكمل أول محاكاة لك',
                'icon': '🎯',
                'color_hex': '#4CAF50',
                'rarity': 'common',
                'badge_type': 'achievement',
                'criteria_type': 'simulations_completed',
                'criteria_value': 1,
                'xp_reward': 50
            },
            {
                'title': 'Simulation Enthusiast',
                'title_ar': 'عاشق المحاكاة',
                'description': 'Complete 5 simulations',
                'description_ar': 'أكمل 5 محاكاة',
                'icon': '🎮',
                'color_hex': '#2196F3',
                'rarity': 'common',
                'badge_type': 'milestone',
                'criteria_type': 'simulations_completed',
                'criteria_value': 5,
                'xp_reward': 100
            },
            {
                'title': 'The Strategist',
                'title_ar': 'الاستراتيجي',
                'description': 'Earn an A grade in a business simulation',
                'description_ar': 'احصل على درجة A في محاكاة أعمال',
                'icon': '💼',
                'color_hex': '#FF9800',
                'rarity': 'rare',
                'badge_type': 'achievement',
                'criteria_type': 'simulation_grade_a',
                'criteria_value': 1,
                'xp_reward': 200
            },
            {
                'title': 'Marketing Pro',
                'title_ar': 'محترف التسويق',
                'description': 'Earn an A grade in a marketing simulation',
                'description_ar': 'احصل على درجة A في محاكاة تسويق',
                'icon': '📊',
                'color_hex': '#E91E63',
                'rarity': 'rare',
                'badge_type': 'achievement',
                'criteria_type': 'simulation_grade_a',
                'criteria_value': 1,
                'xp_reward': 200
            },
            {
                'title': 'Code Commander',
                'title_ar': 'قائد الأكواد',
                'description': 'Earn an A grade in a programming simulation',
                'description_ar': 'احصل على درجة A في محاكاة برمجة',
                'icon': '💻',
                'color_hex': '#00BCD4',
                'rarity': 'rare',
                'badge_type': 'achievement',
                'criteria_type': 'simulation_grade_a',
                'criteria_value': 1,
                'xp_reward': 200
            },
            {
                'title': 'Crisis Manager',
                'title_ar': 'مدير الأزمات',
                'description': 'Earn A grades in 3 different domains',
                'description_ar': 'احصل على درجة A في 3 مجالات مختلفة',
                'icon': '🚨',
                'color_hex': '#F44336',
                'rarity': 'epic',
                'badge_type': 'achievement',
                'criteria_type': 'simulation_domains',
                'criteria_value': 3,
                'xp_reward': 500
            },
            {
                'title': 'Virtual Professional',
                'title_ar': 'المحترف الافتراضي',
                'description': 'Complete 50 simulation sessions',
                'description_ar': 'أكمل 50 جلسة محاكاة',
                'icon': '🌟',
                'color_hex': '#9C27B0',
                'rarity': 'epic',
                'badge_type': 'milestone',
                'criteria_type': 'simulations_completed',
                'criteria_value': 50,
                'xp_reward': 1000
            },
            {
                'title': 'Simulation Master',
                'title_ar': 'خبير المحاكاة',
                'description': 'Earn A grades in 5 different domains',
                'description_ar': 'احصل على درجة A في 5 مجالات مختلفة',
                'icon': '👑',
                'color_hex': '#FFD700',
                'rarity': 'legendary',
                'badge_type': 'achievement',
                'criteria_type': 'simulation_domains',
                'criteria_value': 5,
                'xp_reward': 2000
            },
            {
                'title': 'Perfect Score',
                'title_ar': 'النتيجة المثالية',
                'description': 'Score 100% in any simulation',
                'description_ar': 'احصل على 100% في أي محاكاة',
                'icon': '💯',
                'color_hex': '#FFEB3B',
                'rarity': 'rare',
                'badge_type': 'special',
                'criteria_type': 'simulation_grade_a',
                'criteria_value': 1,
                'xp_reward': 300
            },
            {
                'title': 'Simulation Pioneer',
                'title_ar': 'رائد المحاكاة',
                'description': 'Complete 100 simulation sessions',
                'description_ar': 'أكمل 100 جلسة محاكاة',
                'icon': '🚀',
                'color_hex': '#FF5722',
                'rarity': 'legendary',
                'badge_type': 'milestone',
                'criteria_type': 'simulations_completed',
                'criteria_value': 100,
                'xp_reward': 3000
            },
        ]

        badges_created = 0
        for badge_data in badges_data:
            badge, created = Badge.objects.get_or_create(
                title=badge_data['title'],
                defaults=badge_data
            )
            if created:
                badges_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created badge: {badge.title}'))

        if badges_created == 0:
            self.stdout.write(self.style.WARNING('All simulation badges already exist'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Successfully created {badges_created} simulation badges'))
