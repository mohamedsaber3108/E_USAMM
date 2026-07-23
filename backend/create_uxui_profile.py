#!/usr/bin/env python
"""
Create UX/UI Design profession profile.
Run: python manage.py shell < create_uxui_profile.py
"""

from api.simulations.models import ProfessionProfile
from api.courses.models import Domain

design_domain = Domain.objects.filter(slug='ux-ui-design').first()

if design_domain:
    profile, created = ProfessionProfile.objects.get_or_create(
        domain=design_domain,
        defaults={
            'responsibilities': [
                'user_research',
                'wireframing',
                'prototyping',
                'visual_design',
                'interaction_design',
                'usability_testing',
                'design_system_management',
                'stakeholder_presentations',
                'a_b_testing',
                'accessibility_compliance',
                'design_reviews',
                'user_journey_mapping'
            ],
            'kpis': [
                {'id': 'user_satisfaction', 'name': 'User Satisfaction', 'unit': 'score', 'good': 85},
                {'id': 'task_completion_rate', 'name': 'Task Completion Rate', 'unit': '%', 'good': 90},
                {'id': 'time_on_task', 'name': 'Time on Task', 'unit': 'seconds', 'good': 30},
                {'id': 'error_rate', 'name': 'User Error Rate', 'unit': '%', 'good': 5},
                {'id': 'nps', 'name': 'Net Promoter Score', 'unit': 'score', 'good': 60},
                {'id': 'conversion_rate', 'name': 'Conversion Rate', 'unit': '%', 'good': 5}
            ],
            'tools': [
                'figma', 'sketch', 'adobe_xd', 'principle',
                'user_testing', 'analytics', 'miro', 'invision'
            ],
            'market_dynamics': [
                'design_trends', 'user_expectations', 'device_fragmentation',
                'accessibility_standards', 'competitive_designs', 'brand_guidelines',
                'technology_constraints', 'user_feedback', 'business_priorities'
            ],
            'seniority_levels': [
                {'level': 'junior', 'focus': ['wireframes', 'visual_design', 'testing'], 'weeks': 4},
                {'level': 'mid', 'focus': ['research', 'systems', 'interaction', 'strategy'], 'weeks': 8},
                {'level': 'senior', 'focus': ['vision', 'leadership', 'methodology', 'org_design'], 'weeks': 12}
            ],
            'company_templates': [
                {'name': 'DesignFirst', 'size': '40 employees', 'industry': 'Design Agency'},
                {'name': 'ProductCo', 'size': '120 employees', 'industry': 'Consumer Tech'},
                {'name': 'B2BApp', 'size': '70 employees', 'industry': 'B2B SaaS'},
                {'name': 'StartupDesign', 'size': '8 employees', 'industry': 'Startup'}
            ]
        }
    )
    if created:
        print("✓ Created UX/UI Design ProfessionProfile")
    else:
        print("- Already exists: UX/UI Design ProfessionProfile")
else:
    print("✗ Domain 'ux-ui-design' not found!")

print("\nDone! Now run: python manage.py seed_dynamic_templates")
