"""
Fix missing simulation phases so all transitions are valid.
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
os.environ['POSTGRES_DB'] = ''
django.setup()

from api.simulations.models import SimulationTemplate, SimulationPhase

template = SimulationTemplate.objects.first()
if not template:
    print("No template found!")
    exit(1)

existing_ids = set(template.phases.values_list('phase_id', flat=True))
print(f"Existing phases: {existing_ids}")

# Missing phases that transitions point to
missing_phases = [
    {
        "phase_id": "data_analysis",
        "title": "Deep Data Dive",
        "title_ar": "تعمق في البيانات",
        "order": 1,
        "narrative_prompt": "The CEO decides to analyze data before reacting. Generate a scene where they pull up analytics dashboards, customer feedback, and churn data. Reveal that 60% of churned customers cited missing integrations. Show patterns that suggest a specific market segment is underserved.",
        "input_mode": "choices",
        "available_actions": [
            {"id": "segment_focus", "label": "Focus on the underserved segment", "label_ar": "التركيز على القطاع غير المخدوم", "description": "Double down on what the data shows"},
            {"id": "broad_fix", "label": "Fix the gaps across all segments", "label_ar": "سد الثغرات عبر جميع القطاعات", "description": "Address issues holistically"},
            {"id": "share_findings", "label": "Share findings with the team", "label_ar": "مشاركة النتائج مع الفريق", "description": "Collaborate before deciding"}
        ],
        "transitions": {"segment_focus": "strategic_choice", "broad_fix": "strategic_choice", "share_findings": "team_meeting"},
        "max_phase_score": 20
    },
    {
        "phase_id": "board_pressure",
        "title": "Board Emergency Call",
        "title_ar": "مكالمة طوارئ مع مجلس الإدارة",
        "order": 1,
        "narrative_prompt": "The CEO calls the board chair Jennifer Wu immediately. Generate a tense phone call where she's blunt: 'I've seen this before in three other portfolio companies. You have 60 days to show me a plan or we start discussing wind-down options.' She pushes for aggressive action. The pressure is high.",
        "input_mode": "choices",
        "available_actions": [
            {"id": "accept_timeline", "label": "Accept the 60-day timeline", "label_ar": "قبول الجدول الزمني 60 يوم", "description": "Work within board constraints"},
            {"id": "push_back", "label": "Push back - request 90 days", "label_ar": "الاعتراض - طلب 90 يوم", "description": "Negotiate more time"},
            {"id": "present_plan", "label": "Promise a plan by next week", "label_ar": "الوعد بخطة الاسبوع القادم", "description": "Show urgency and leadership"}
        ],
        "transitions": {"accept_timeline": "strategic_choice", "push_back": "strategic_choice", "present_plan": "team_meeting"},
        "max_phase_score": 20
    },
    {
        "phase_id": "pivot_planning",
        "title": "The Pivot Blueprint",
        "title_ar": "خطة التحول",
        "order": 2,
        "narrative_prompt": "The CEO has proposed a pivot. Generate a planning session where the team debates: Which market to target? What features to cut vs build? How to communicate to existing customers? CTO is excited about the tech challenge. CFO is worried about cash burn during transition. Create realistic tension.",
        "input_mode": "choices",
        "available_actions": [
            {"id": "narrow_niche", "label": "Narrow to a specific niche market", "label_ar": "التضييق على قطاع محدد", "description": "Less risk, smaller total market"},
            {"id": "adjacent_market", "label": "Expand to adjacent market", "label_ar": "التوسع لسوق مجاور", "description": "Leverage existing tech, new customers"},
            {"id": "rebuild_core", "label": "Rebuild the core for a new audience", "label_ar": "إعادة بناء النواة لجمهور جديد", "description": "Higher risk, higher potential reward"}
        ],
        "transitions": {"narrow_niche": "pivot_execution", "adjacent_market": "pivot_execution", "rebuild_core": "pivot_execution"},
        "max_phase_score": 25
    },
    {
        "phase_id": "customer_research",
        "title": "Customer Discovery Sprint",
        "title_ar": "سباق استكشاف العملاء",
        "order": 2,
        "narrative_prompt": "The team conducts rapid customer interviews over one week. Generate realistic findings: 5 key customers share their pain points, 3 churned customers explain why they left, 2 prospects describe what they'd pay for. Reveal a surprising insight that challenges the team's assumptions.",
        "input_mode": "choices",
        "available_actions": [
            {"id": "follow_insight", "label": "Follow the surprising insight", "label_ar": "متابعة الاكتشاف المفاجئ", "description": "Trust the customer data"},
            {"id": "validate_more", "label": "Validate with more interviews", "label_ar": "التحقق بمزيد من المقابلات", "description": "More data before deciding"},
            {"id": "act_now", "label": "We have enough - decide now", "label_ar": "لدينا ما يكفي - قرر الآن", "description": "Speed over certainty"}
        ],
        "transitions": {"follow_insight": "strategic_choice", "validate_more": "strategic_choice", "act_now": "strategic_choice"},
        "max_phase_score": 20
    },
    {
        "phase_id": "optimization",
        "title": "Double Down Execution",
        "title_ar": "تنفيذ مضاعفة الجهود",
        "order": 3,
        "narrative_prompt": "Two months into doubling down. Generate a scenario where the team has cut 40% of features to polish the core. Some improvements show results (retention up 2%), but revenue is still flat. A key competitor launches a feature you just cut. Team morale is fragile.",
        "input_mode": "choices",
        "available_actions": [
            {"id": "stay_focused", "label": "Stay focused, trust the process", "label_ar": "البقاء مركزاً، ثق بالعملية", "description": "Patience will pay off"},
            {"id": "add_back_feature", "label": "Re-add the feature competitor launched", "label_ar": "إعادة الميزة التي أطلقها المنافس", "description": "React to competition"},
            {"id": "pivot_late", "label": "Admit this isn't working, pivot now", "label_ar": "الاعتراف أن هذا لا يعمل، تحول الآن", "description": "Cut losses"}
        ],
        "transitions": {"default": "final_outcome"},
        "max_phase_score": 30,
        "is_terminal": True
    },
    {
        "phase_id": "acquisition_negotiation",
        "title": "The Acquisition Dance",
        "title_ar": "مفاوضات الاستحواذ",
        "order": 3,
        "narrative_prompt": "A larger competitor has expressed interest in acquiring TaskFlow. Generate a negotiation scenario: they offer 1.5x invested capital (investors get their money back + 50%). The team would be absorbed. Some employees would be let go. The product would be sunset. How hard do you negotiate?",
        "input_mode": "choices",
        "available_actions": [
            {"id": "accept_offer", "label": "Accept the 1.5x offer", "label_ar": "قبول العرض 1.5x", "description": "Guaranteed outcome, move on"},
            {"id": "counter_2x", "label": "Counter with 2.5x", "label_ar": "عرض مقابل 2.5x", "description": "Push for better terms"},
            {"id": "walk_away", "label": "Walk away, keep fighting", "label_ar": "الانسحاب، مواصلة القتال", "description": "Bet on yourself"}
        ],
        "transitions": {"default": "final_outcome"},
        "max_phase_score": 30,
        "is_terminal": True
    },
    {
        "phase_id": "final_outcome",
        "title": "The Outcome",
        "title_ar": "النتيجة",
        "order": 4,
        "narrative_prompt": "Based on all decisions made, generate the final outcome. If the learner made strategic, data-driven decisions with good stakeholder management, generate a positive outcome. If they were reactive, ignored data, or mismanaged relationships, generate a negative outcome. Be specific about metrics: revenue change, team retention, customer growth.",
        "input_mode": "choices",
        "available_actions": [
            {"id": "reflect", "label": "Reflect on the journey", "label_ar": "التأمل في الرحلة", "description": "View your complete analysis"}
        ],
        "transitions": {},
        "max_phase_score": 0,
        "is_terminal": True
    }
]

created = 0
for phase_data in missing_phases:
    pid = phase_data['phase_id']
    if pid not in existing_ids:
        SimulationPhase.objects.create(template=template, **phase_data)
        created += 1
        print(f"  Created: {pid}")
    else:
        print(f"  Exists: {pid}")

print(f"\nCreated {created} missing phases")

# Verify all transitions now valid
print("\n=== VERIFICATION ===")
all_ids = set(template.phases.values_list('phase_id', flat=True))
print(f"All phase IDs: {sorted(all_ids)}")

for phase in template.phases.all().order_by('order'):
    targets = set()
    for k, v in phase.transitions.items():
        if isinstance(v, str) and v:
            targets.add(v)
    invalid = targets - all_ids
    status = 'OK' if (not invalid or phase.is_terminal) else f'BROKEN: {invalid}'
    print(f"  [{phase.order}] {phase.phase_id} -> {list(targets)} [{status}]")
