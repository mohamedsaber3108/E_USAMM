from django.core.management.base import BaseCommand
from api.simulations.models import SimulationAIConfig, SimulationTemplate, SimulationPhase
from api.courses.models import Domain


class Command(BaseCommand):
    help = 'Seed initial simulation data (AI config + first template with phases)'

    def handle(self, *args, **options):
        business_domain = Domain.objects.filter(slug='business').first()
        if not business_domain:
            business_domain = Domain.objects.filter(name__icontains='business').first()

        ai_config, created = SimulationAIConfig.objects.get_or_create(
            domain='startup',
            defaults={
                'narrator_prompt': (
                    'You are an expert business storyteller narrating a startup simulation. '
                    'Generate immersive, realistic scenarios based on the phase context. '
                    'Use vivid details: names, numbers, emotions. Write in second person ("You"). '
                    'Keep narratives 150-250 words. End with a clear decision point.'
                ),
                'evaluator_prompt': (
                    'You are a startup strategy expert evaluating decisions. '
                    'Score based on: strategic thinking (40%), stakeholder management (30%), '
                    'data-driven reasoning (20%), long-term impact (10%). '
                    'Be fair but rigorous. Provide specific feedback on what was good and what could improve.'
                ),
                'coach_prompt': (
                    'You are a helpful business mentor. Give hints that guide thinking '
                    'without revealing the answer. Use Socratic questions. '
                    'Level 1: general direction. Level 2: specific framework to apply. '
                    'Level 3: near-direct guidance.'
                ),
                'npc_base_prompt': (
                    'You are an NPC in a startup simulation. Stay in character. '
                    'Respond realistically based on your role and the situation.'
                ),
                'evaluation_rubric': [
                    {'criterion': 'Strategic Thinking', 'weight': 40, 'description': 'Long-term vision, market awareness'},
                    {'criterion': 'Stakeholder Management', 'weight': 30, 'description': 'Team, board, customer relationships'},
                    {'criterion': 'Data-Driven Reasoning', 'weight': 20, 'description': 'Use of evidence over gut feeling'},
                    {'criterion': 'Adaptability', 'weight': 10, 'description': 'Response to changing conditions'},
                ],
                'feedback_style': 'balanced',
                'typical_resources': ['cash_runway_months', 'team_morale', 'customer_trust', 'board_confidence'],
                'typical_personas': ['CTO', 'CFO', 'Board Chair', 'Key Customer', 'Lead Engineer'],
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created startup AI config'))
        else:
            self.stdout.write('Startup AI config already exists')

        template, created = SimulationTemplate.objects.get_or_create(
            slug='startup-crisis-taskflow',
            defaults={
                'title': 'The TaskFlow Crisis',
                'title_ar': 'أزمة تاسك فلو',
                'description': 'You are the CEO of TaskFlow, a B2B SaaS startup. Revenue has stalled, a key competitor just raised $50M, and your board is getting nervous. Navigate this crisis through strategic decisions.',
                'description_ar': 'أنت الرئيس التنفيذي لشركة تاسك فلو، شركة ناشئة في مجال البرمجيات. توقفت الإيرادات، وجمع منافس رئيسي 50 مليون دولار، ومجلس الإدارة يشعر بالقلق. تعامل مع هذه الأزمة من خلال قرارات استراتيجية.',
                'domain': business_domain,
                'experience_type': 'scenario',
                'interface_type': 'narrative',
                'difficulty': 'intermediate',
                'time_mode': 'relaxed',
                'estimated_minutes': 25,
                'max_score': 100,
                'passing_score': 60,
                'resources_config': [
                    {'id': 'cash_runway_months', 'name': 'Cash Runway', 'name_ar': 'المدرج النقدي', 'initial_value': 8, 'min': 0, 'max': 24, 'unit': 'months'},
                    {'id': 'team_morale', 'name': 'Team Morale', 'name_ar': 'معنويات الفريق', 'initial_value': 70, 'min': 0, 'max': 100, 'unit': '%'},
                    {'id': 'customer_trust', 'name': 'Customer Trust', 'name_ar': 'ثقة العملاء', 'initial_value': 65, 'min': 0, 'max': 100, 'unit': '%'},
                    {'id': 'board_confidence', 'name': 'Board Confidence', 'name_ar': 'ثقة مجلس الإدارة', 'initial_value': 50, 'min': 0, 'max': 100, 'unit': '%'},
                ],
                'scenario_context': {
                    'en': 'You are the CEO of TaskFlow, a B2B SaaS startup with 50 employees. Revenue has stalled at $2M ARR, a key competitor just raised $50M, and your board is getting nervous.',
                    'ar': 'أنت الرئيس التنفيذي لشركة تاسك فلو، شركة ناشئة في مجال البرمجيات بها 50 موظفاً. توقفت الإيرادات عند 2 مليون دولار سنوياً.',
                },
                'learner_role': {
                    'title': 'CEO',
                    'title_ar': 'الرئيس التنفيذي',
                    'responsibilities': ['Strategy', 'Team leadership', 'Board management', 'Fundraising'],
                },
                'is_active': True,
                'is_featured': True,
                'ai_config': ai_config,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created TaskFlow Crisis template'))
        else:
            self.stdout.write('TaskFlow Crisis template already exists')
            return

        phases_data = [
            {
                'phase_id': 'crisis_discovery',
                'title': 'The Morning That Changed Everything',
                'title_ar': 'الصباح الذي غيّر كل شيء',
                'order': 0,
                'narrative_prompt': 'Generate an opening scene: Monday morning, the CEO arrives to find their CTO waiting with grim news. Competitor CloudWork just raised $50M and is targeting TaskFlow\'s enterprise clients. Monthly churn jumped to 8%. The board chair texted: "We need to talk." Set the tension high.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'call_emergency', 'label': 'Call emergency leadership meeting', 'label_ar': 'عقد اجتماع طوارئ للقيادة', 'description': 'Rally the team immediately'},
                    {'id': 'analyze_data', 'label': 'Pull up the data before reacting', 'label_ar': 'تحليل البيانات قبل اتخاذ أي إجراء', 'description': 'Understand before acting'},
                    {'id': 'call_board', 'label': 'Call the board chair immediately', 'label_ar': 'الاتصال برئيس مجلس الإدارة فوراً', 'description': 'Address board concerns first'},
                ],
                'transitions': {'call_emergency': 'team_meeting', 'analyze_data': 'data_analysis', 'call_board': 'board_pressure'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'team_meeting',
                'title': 'The War Room',
                'title_ar': 'غرفة الحرب',
                'order': 1,
                'narrative_prompt': 'Generate a tense leadership meeting. CTO wants to rebuild the platform. CFO says we have 8 months of runway. VP Sales says enterprise clients are asking about CloudWork. VP Product has 3 different feature roadmaps. Everyone has strong opinions. The team looks to the CEO for direction.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'pivot', 'label': 'Propose a strategic pivot', 'label_ar': 'اقتراح تحول استراتيجي', 'description': 'New direction entirely'},
                    {'id': 'double_down', 'label': 'Double down on current strengths', 'label_ar': 'مضاعفة الجهود على نقاط القوة الحالية', 'description': 'Fix what we have'},
                    {'id': 'customer_first', 'label': 'Talk to customers before deciding', 'label_ar': 'التحدث للعملاء قبل اتخاذ القرار', 'description': 'Let data drive the decision'},
                    {'id': 'explore_acquisition', 'label': 'Explore acquisition options', 'label_ar': 'استكشاف خيارات الاستحواذ', 'description': 'Consider an exit'},
                ],
                'transitions': {'pivot': 'pivot_planning', 'double_down': 'strategic_choice', 'customer_first': 'customer_research', 'explore_acquisition': 'acquisition_negotiation'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'data_analysis',
                'title': 'Deep Data Dive',
                'title_ar': 'تعمق في البيانات',
                'order': 1,
                'narrative_prompt': 'The CEO decides to analyze data before reacting. Generate a scene where they pull up analytics dashboards, customer feedback, and churn data. Reveal that 60% of churned customers cited missing integrations. Show patterns that suggest a specific market segment is underserved.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'segment_focus', 'label': 'Focus on the underserved segment', 'label_ar': 'التركيز على القطاع غير المخدوم', 'description': 'Double down on what the data shows'},
                    {'id': 'broad_fix', 'label': 'Fix the gaps across all segments', 'label_ar': 'سد الثغرات عبر جميع القطاعات', 'description': 'Address issues holistically'},
                    {'id': 'share_findings', 'label': 'Share findings with the team', 'label_ar': 'مشاركة النتائج مع الفريق', 'description': 'Collaborate before deciding'},
                ],
                'transitions': {'segment_focus': 'strategic_choice', 'broad_fix': 'strategic_choice', 'share_findings': 'team_meeting'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'board_pressure',
                'title': 'Board Emergency Call',
                'title_ar': 'مكالمة طوارئ مع مجلس الإدارة',
                'order': 1,
                'narrative_prompt': 'The CEO calls the board chair Jennifer Wu immediately. Generate a tense phone call where she\'s blunt: "I\'ve seen this before in three other portfolio companies. You have 60 days to show me a plan or we start discussing wind-down options." She pushes for aggressive action.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'accept_timeline', 'label': 'Accept the 60-day timeline', 'label_ar': 'قبول الجدول الزمني 60 يوم', 'description': 'Work within board constraints'},
                    {'id': 'push_back', 'label': 'Push back - request 90 days', 'label_ar': 'الاعتراض - طلب 90 يوم', 'description': 'Negotiate more time'},
                    {'id': 'present_plan', 'label': 'Promise a plan by next week', 'label_ar': 'الوعد بخطة الاسبوع القادم', 'description': 'Show urgency and leadership'},
                ],
                'transitions': {'accept_timeline': 'strategic_choice', 'push_back': 'strategic_choice', 'present_plan': 'team_meeting'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'strategic_choice',
                'title': 'The Strategic Decision',
                'title_ar': 'القرار الاستراتيجي',
                'order': 2,
                'narrative_prompt': 'Based on everything learned so far, generate a pivotal moment where the CEO must commit to a strategic direction. Present the options with realistic trade-offs. Show the weight of the decision - jobs, investor money, customer relationships all hang in the balance.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'aggressive_pivot', 'label': 'Aggressive pivot to new market', 'label_ar': 'تحول جذري لسوق جديد', 'description': 'High risk, high reward'},
                    {'id': 'optimize_current', 'label': 'Optimize and defend current position', 'label_ar': 'تحسين والدفاع عن الموقف الحالي', 'description': 'Lower risk, steady improvement'},
                    {'id': 'strategic_partnership', 'label': 'Seek strategic partnership', 'label_ar': 'البحث عن شراكة استراتيجية', 'description': 'Share risk and resources'},
                ],
                'transitions': {'aggressive_pivot': 'pivot_execution', 'optimize_current': 'optimization', 'strategic_partnership': 'acquisition_negotiation'},
                'max_phase_score': 30,
            },
            {
                'phase_id': 'pivot_planning',
                'title': 'The Pivot Blueprint',
                'title_ar': 'خطة التحول',
                'order': 2,
                'narrative_prompt': 'The CEO has proposed a pivot. Generate a planning session where the team debates: Which market to target? What features to cut vs build? How to communicate to existing customers? CTO is excited about the tech challenge. CFO is worried about cash burn during transition.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'narrow_niche', 'label': 'Narrow to a specific niche market', 'label_ar': 'التضييق على قطاع محدد', 'description': 'Less risk, smaller total market'},
                    {'id': 'adjacent_market', 'label': 'Expand to adjacent market', 'label_ar': 'التوسع لسوق مجاور', 'description': 'Leverage existing tech, new customers'},
                    {'id': 'rebuild_core', 'label': 'Rebuild the core for a new audience', 'label_ar': 'إعادة بناء النواة لجمهور جديد', 'description': 'Higher risk, higher potential reward'},
                ],
                'transitions': {'narrow_niche': 'pivot_execution', 'adjacent_market': 'pivot_execution', 'rebuild_core': 'pivot_execution'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'customer_research',
                'title': 'Customer Discovery Sprint',
                'title_ar': 'سباق استكشاف العملاء',
                'order': 2,
                'narrative_prompt': 'The team conducts rapid customer interviews over one week. Generate realistic findings: 5 key customers share their pain points, 3 churned customers explain why they left, 2 prospects describe what they\'d pay for. Reveal a surprising insight that challenges the team\'s assumptions.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'follow_insight', 'label': 'Follow the surprising insight', 'label_ar': 'متابعة الاكتشاف المفاجئ', 'description': 'Trust the customer data'},
                    {'id': 'validate_more', 'label': 'Validate with more interviews', 'label_ar': 'التحقق بمزيد من المقابلات', 'description': 'More data before deciding'},
                    {'id': 'act_now', 'label': 'We have enough - decide now', 'label_ar': 'لدينا ما يكفي - قرر الآن', 'description': 'Speed over certainty'},
                ],
                'transitions': {'follow_insight': 'strategic_choice', 'validate_more': 'strategic_choice', 'act_now': 'strategic_choice'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'pivot_execution',
                'title': 'Executing the Pivot',
                'title_ar': 'تنفيذ التحول',
                'order': 3,
                'narrative_prompt': 'Three months into the pivot. Generate a checkpoint: some metrics improving, some challenges emerging. A key engineer quit because they disagreed with the direction. Two early adopters in the new market gave glowing feedback. Cash runway is now 5 months. Board wants an update.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'accelerate', 'label': 'Accelerate - hire more, spend faster', 'label_ar': 'تسريع - توظيف أكثر، إنفاق أسرع', 'description': 'Bet big on early signals'},
                    {'id': 'steady_course', 'label': 'Stay the course, preserve runway', 'label_ar': 'الاستمرار بالمسار، حفظ الميزانية', 'description': 'Cautious optimism'},
                    {'id': 'raise_funding', 'label': 'Start fundraising now', 'label_ar': 'البدء بجمع التمويل الآن', 'description': 'Secure future before proving fully'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 30,
                'is_terminal': True,
            },
            {
                'phase_id': 'optimization',
                'title': 'Double Down Execution',
                'title_ar': 'تنفيذ مضاعفة الجهود',
                'order': 3,
                'narrative_prompt': 'Two months into doubling down. Generate a scenario where the team has cut 40% of features to polish the core. Some improvements show results (retention up 2%), but revenue is still flat. A key competitor launches a feature you just cut. Team morale is fragile.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'stay_focused', 'label': 'Stay focused, trust the process', 'label_ar': 'البقاء مركزاً، ثق بالعملية', 'description': 'Patience will pay off'},
                    {'id': 'add_back_feature', 'label': 'Re-add the feature competitor launched', 'label_ar': 'إعادة الميزة التي أطلقها المنافس', 'description': 'React to competition'},
                    {'id': 'pivot_late', 'label': "Admit this isn't working, pivot now", 'label_ar': 'الاعتراف أن هذا لا يعمل، تحول الآن', 'description': 'Cut losses'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 30,
                'is_terminal': True,
            },
            {
                'phase_id': 'acquisition_negotiation',
                'title': 'The Acquisition Dance',
                'title_ar': 'مفاوضات الاستحواذ',
                'order': 3,
                'narrative_prompt': 'A larger competitor has expressed interest in acquiring TaskFlow. Generate a negotiation scenario: they offer 1.5x invested capital. The team would be absorbed. Some employees would be let go. The product would be sunset. How hard do you negotiate?',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'accept_offer', 'label': 'Accept the 1.5x offer', 'label_ar': 'قبول العرض 1.5x', 'description': 'Guaranteed outcome, move on'},
                    {'id': 'counter_2x', 'label': 'Counter with 2.5x', 'label_ar': 'عرض مقابل 2.5x', 'description': 'Push for better terms'},
                    {'id': 'walk_away', 'label': 'Walk away, keep fighting', 'label_ar': 'الانسحاب، مواصلة القتال', 'description': 'Bet on yourself'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 30,
                'is_terminal': True,
            },
            {
                'phase_id': 'final_outcome',
                'title': 'The Outcome',
                'title_ar': 'النتيجة',
                'order': 4,
                'narrative_prompt': 'Based on all decisions made, generate the final outcome. If the learner made strategic, data-driven decisions with good stakeholder management, generate a positive outcome. If they were reactive, ignored data, or mismanaged relationships, generate a negative outcome. Be specific about metrics.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'reflect', 'label': 'Reflect on the journey', 'label_ar': 'التأمل في الرحلة', 'description': 'View your complete analysis'},
                ],
                'transitions': {},
                'max_phase_score': 0,
                'is_terminal': True,
            },
        ]

        for phase_data in phases_data:
            SimulationPhase.objects.get_or_create(
                template=template,
                phase_id=phase_data['phase_id'],
                defaults=phase_data,
            )

        self.stdout.write(self.style.SUCCESS(
            f'Seeded {len(phases_data)} phases for TaskFlow Crisis simulation'
        ))
