"""Seed phases for Soft Skills templates batch 1: team-motivation, delegation, vision-strategy, negotiation-basics, win-win-negotiation."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Soft Skills batch 1 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'team-motivation': self._team_motivation(),
            'delegation': self._delegation(),
            'vision-strategy': self._vision_strategy(),
            'negotiation-basics': self._negotiation_basics(),
            'win-win-negotiation': self._win_win_negotiation(),
        }
        for slug, phases_data in templates_phases.items():
            try:
                template = SimulationTemplate.objects.get(slug=slug)
            except SimulationTemplate.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'  Template "{slug}" not found — skipping'))
                continue
            if template.phases.count() > 0:
                self.stdout.write(f'  "{slug}" already has phases — skipping')
                continue
            if dry_run:
                self.stdout.write(f'  [DRY RUN] Would create {len(phases_data)} phases for "{slug}"')
                total += len(phases_data)
                continue
            for pd in phases_data:
                pd['template'] = template
                SimulationPhase.objects.create(**pd)
            total += len(phases_data)
            self.stdout.write(self.style.SUCCESS(f'  Created {len(phases_data)} phases for "{slug}"'))
        self.stdout.write(self.style.SUCCESS(f'\nDone — {total} phases created'))

    # ------------------------------------------------------------------
    # 1. Team Motivation (Beginner Leadership)
    # ------------------------------------------------------------------
    def _team_motivation(self):
        return [
            {
                'phase_id': 'morale_discovery',
                'title': 'Discovering the Morale Problem',
                'title_ar': 'اكتشاف مشكلة الروح المعنوية',
                'order': 0,
                'narrative_prompt': (
                    'You were promoted to team lead two weeks ago in a mid-size software company. '
                    'During your first Monday standup, you notice that only two of your six developers '
                    'have their cameras on. Answers are monosyllabic, nobody volunteers for the open task, '
                    'and two senior members leave the call the moment it ends. A colleague later tells you '
                    'that those two are actively interviewing elsewhere after last quarter\'s failed product launch.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'one_on_ones',
                        'label': 'Schedule private 1:1 meetings with each team member this week',
                        'label_ar': 'حدد اجتماعات فردية خاصة مع كل عضو في الفريق هذا الأسبوع',
                        'description': 'Shows personal investment; gives each person a safe space to talk honestly',
                    },
                    {
                        'id': 'team_retro',
                        'label': 'Run an anonymous team retrospective about the failed launch',
                        'label_ar': 'أجرِ استعراضاً مجهول الهوية للفريق حول الإطلاق الفاشل',
                        'description': 'Surfaces systemic issues quickly, but people may not trust anonymity yet',
                    },
                    {
                        'id': 'observe_quietly',
                        'label': 'Observe the team for another week before taking action',
                        'label_ar': 'راقب الفريق لأسبوع آخر قبل اتخاذ أي إجراء',
                        'description': 'Avoids premature intervention but risks losing the two members considering leaving',
                    },
                ],
                'transitions': {
                    'one_on_ones': 'root_cause_investigation',
                    'team_retro': 'root_cause_investigation',
                    'observe_quietly': 'root_cause_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'root_cause_investigation',
                'title': 'Investigating Root Causes',
                'title_ar': 'التحقيق في الأسباب الجذرية',
                'order': 1,
                'narrative_prompt': (
                    'Your investigation reveals a complex picture. Three developers say they feel '
                    'burned out after months of crunch with no recognition. One says the previous lead '
                    'micro-managed every pull request. The two flight risks tell you the real issue: '
                    'leadership blamed the team publicly for the failed launch, and nobody defended them. '
                    'You need to identify the primary root cause to address first.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'recognition_gap',
                        'label': 'The core issue is lack of recognition — the team feels invisible and expendable',
                        'label_ar': 'المشكلة الأساسية هي غياب التقدير — الفريق يشعر بأنه غير مرئي وقابل للاستبدال',
                        'description': 'Addresses the emotional wound; recognition is a powerful motivator',
                    },
                    {
                        'id': 'trust_deficit',
                        'label': 'The core issue is broken trust — leadership blamed them and nobody took accountability',
                        'label_ar': 'المشكلة الأساسية هي انعدام الثقة — القيادة لامتهم ولم يتحمل أحد المسؤولية',
                        'description': 'Addresses the deepest wound; without trust, no motivation tactic will stick',
                    },
                    {
                        'id': 'burnout_workload',
                        'label': 'The core issue is burnout — the workload was unsustainable and needs restructuring',
                        'label_ar': 'المشكلة الأساسية هي الإرهاق — عبء العمل كان غير مستدام ويحتاج لإعادة هيكلة',
                        'description': 'Addresses the practical root cause; sustainable pace prevents future crises',
                    },
                ],
                'transitions': {
                    'recognition_gap': 'strategy_selection',
                    'trust_deficit': 'strategy_selection',
                    'burnout_workload': 'strategy_selection',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'strategy_selection',
                'title': 'Choosing a Motivation Strategy',
                'title_ar': 'اختيار استراتيجية التحفيز',
                'order': 2,
                'narrative_prompt': (
                    'You now understand the problems. You have a team meeting scheduled for Thursday '
                    'and a skip-level meeting with the VP of Engineering on Friday. You need to choose '
                    'a concrete motivation strategy to present to the team. Your budget for team activities '
                    'is limited, but you have authority over work assignments and scheduling.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'public_accountability',
                        'label': 'Take public accountability for the launch failure and commit to protecting the team going forward',
                        'label_ar': 'تحمّل المسؤولية العلنية عن فشل الإطلاق والتزم بحماية الفريق مستقبلاً',
                        'description': 'Rebuilds trust through leadership courage; risky if upper management disagrees',
                    },
                    {
                        'id': 'quick_wins',
                        'label': 'Create a series of quick wins: ship small features, celebrate each one publicly',
                        'label_ar': 'أنشئ سلسلة انتصارات سريعة: أطلق ميزات صغيرة واحتفل بكل واحدة علناً',
                        'description': 'Builds momentum and confidence; tangible progress improves morale fast',
                    },
                    {
                        'id': 'autonomy_program',
                        'label': 'Launch an autonomy program: let each developer choose one project to own end-to-end',
                        'label_ar': 'أطلق برنامج استقلالية: دع كل مطور يختار مشروعاً واحداً يملكه من البداية للنهاية',
                        'description': 'Intrinsic motivation through ownership; addresses micro-management wound',
                    },
                ],
                'transitions': {
                    'public_accountability': 'implementation_resistance',
                    'quick_wins': 'implementation_resistance',
                    'autonomy_program': 'implementation_resistance',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'implementation_resistance',
                'title': 'Implementing the Approach',
                'title_ar': 'تنفيذ النهج المختار',
                'order': 3,
                'narrative_prompt': (
                    'You begin implementing your strategy. The initial reaction is cautiously positive, '
                    'but resistance surfaces quickly. One senior developer says "we\'ve heard promises before" '
                    'and refuses to engage. The VP of Engineering questions whether you should be "coddling" '
                    'the team instead of pushing for the next deadline. Meanwhile, the two flight risks '
                    'have second-round interviews at a competitor this week.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'stay_course',
                        'label': 'Stay the course — consistency builds credibility, do not cave to pressure',
                        'label_ar': 'استمر في المسار — الاتساق يبني المصداقية، لا تستسلم للضغوط',
                        'description': 'Long-term trust building; may lose the skeptics in the short term',
                    },
                    {
                        'id': 'hybrid_adapt',
                        'label': 'Adapt your approach: address the VP\'s concerns while privately doubling down with the skeptic',
                        'label_ar': 'عدّل نهجك: عالج مخاوف نائب الرئيس مع مضاعفة الجهد مع المتشكك على انفراد',
                        'description': 'Politically smart; manages up and down simultaneously',
                    },
                    {
                        'id': 'retention_offer',
                        'label': 'Have an honest conversation with the two flight risks about what would make them stay',
                        'label_ar': 'أجرِ محادثة صريحة مع المهددين بالمغادرة حول ما يجعلهم يبقون',
                        'description': 'Direct retention effort; shows you value them specifically',
                    },
                ],
                'transitions': {'default': 'outcome_evaluation'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'outcome_evaluation',
                'title': 'Evaluating Results & Sustaining Motivation',
                'title_ar': 'تقييم النتائج واستدامة التحفيز',
                'order': 4,
                'narrative_prompt': (
                    'Four weeks have passed. The team standup energy has noticeably improved — cameras '
                    'are on, people volunteer for tasks, and one developer shipped a side project that '
                    'impressed the CTO. However, one of the two flight risks still left, and the skeptical '
                    'senior developer remains guarded. You need to plan for sustainable, long-term motivation '
                    'rather than a temporary boost.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'rituals',
                        'label': 'Establish recurring rituals: weekly wins, monthly demos, quarterly team offsites',
                        'label_ar': 'أسّس طقوساً منتظمة: انتصارات أسبوعية، عروض شهرية، خلوات فصلية للفريق',
                        'description': 'Systematic approach ensures motivation is not dependent on one leader\'s energy',
                    },
                    {
                        'id': 'growth_paths',
                        'label': 'Create individual growth plans with each developer tied to their career goals',
                        'label_ar': 'أنشئ خطط نمو فردية مع كل مطور مرتبطة بأهدافهم المهنية',
                        'description': 'Long-term investment in people; strong retention but time-intensive',
                    },
                    {
                        'id': 'team_charter',
                        'label': 'Co-create a team charter: values, norms, and a shared definition of success',
                        'label_ar': 'أنشئ ميثاقاً للفريق بالتشارك: القيم والمعايير وتعريف مشترك للنجاح',
                        'description': 'Shared ownership of culture; builds collective identity beyond any single leader',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 2. Effective Delegation (Intermediate Leadership)
    # ------------------------------------------------------------------
    def _delegation(self):
        return [
            {
                'phase_id': 'overload_realization',
                'title': 'Realizing You Cannot Do It All',
                'title_ar': 'إدراك أنك لا تستطيع فعل كل شيء',
                'order': 0,
                'narrative_prompt': (
                    'It is early October and your calendar shows 47 hours of meetings this week alone. '
                    'You are a department manager with three direct reports, and the Q4 deliverable — a '
                    'new client onboarding portal — is due December 15th. Your manager pulls you aside: '
                    '"You look exhausted. You are doing the work of three people. If you do not learn '
                    'to delegate, you will burn out and the project will fail."'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'audit_tasks',
                        'label': 'Audit your task list: categorize everything as "only I can do" vs "someone else could do"',
                        'label_ar': 'راجع قائمة مهامك: صنّف كل شيء إلى "أنا فقط أستطيع" مقابل "شخص آخر يستطيع"',
                        'description': 'Data-driven approach; forces honest assessment of what truly requires you',
                    },
                    {
                        'id': 'delegate_meeting',
                        'label': 'Immediately delegate all recurring meetings that do not require your decision authority',
                        'label_ar': 'فوّض فوراً جميع الاجتماعات المتكررة التي لا تتطلب صلاحية قرارك',
                        'description': 'Quick calendar relief; meetings are the most visible time drain',
                    },
                    {
                        'id': 'ask_team',
                        'label': 'Ask your three reports what they would want to take on if given the chance',
                        'label_ar': 'اسأل مرؤوسيك الثلاثة ما الذي يودون تولّيه إذا أُتيحت لهم الفرصة',
                        'description': 'Empowering approach; discovers hidden interests and strengths',
                    },
                ],
                'transitions': {
                    'audit_tasks': 'capability_assessment',
                    'delegate_meeting': 'capability_assessment',
                    'ask_team': 'capability_assessment',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'capability_assessment',
                'title': 'Assessing Team Capabilities',
                'title_ar': 'تقييم قدرات الفريق',
                'order': 1,
                'narrative_prompt': (
                    'You map your three direct reports. Nadia is highly skilled and ambitious but already '
                    'carrying a heavy load on the API migration. Omar is junior but eager to prove himself; '
                    'he has been asking for more responsibility. Layla is mid-level, reliable, and has '
                    'domain knowledge of client onboarding, but she tends to avoid visibility and prefers '
                    'working behind the scenes.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'skill_matrix',
                        'label': 'Build a skill-interest matrix: map each person\'s competencies against the tasks to delegate',
                        'label_ar': 'ابنِ مصفوفة مهارات-اهتمامات: قارن كفاءات كل شخص مع المهام المطلوب تفويضها',
                        'description': 'Systematic matching ensures tasks go to the right person for the right reason',
                    },
                    {
                        'id': 'stretch_assignments',
                        'label': 'Identify stretch assignments: give each person one task slightly above their current level',
                        'label_ar': 'حدد مهام تحدّي: أعطِ كل شخص مهمة أعلى قليلاً من مستواه الحالي',
                        'description': 'Growth-oriented; develops capability while getting work done',
                    },
                    {
                        'id': 'workload_check',
                        'label': 'Check each person\'s current workload before adding anything new',
                        'label_ar': 'تحقق من عبء عمل كل شخص الحالي قبل إضافة أي شيء جديد',
                        'description': 'Prevents delegation from becoming "dumping" — protects team trust',
                    },
                ],
                'transitions': {
                    'skill_matrix': 'delegation_decisions',
                    'stretch_assignments': 'delegation_decisions',
                    'workload_check': 'delegation_decisions',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'delegation_decisions',
                'title': 'Deciding What to Delegate and to Whom',
                'title_ar': 'تحديد ما يجب تفويضه ولمن',
                'order': 2,
                'narrative_prompt': (
                    'You have three major work streams to delegate: (A) the client onboarding portal UX '
                    'review process, (B) weekly stakeholder status meetings with the sales team, and '
                    '(C) writing the technical specification for the Q4 deliverable. Each requires different '
                    'skills and carries different risk if mishandled.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'match_strengths',
                        'label': 'Match to strengths: Layla gets UX review (domain expert), Omar gets status meetings (visibility), Nadia gets tech spec (skill)',
                        'label_ar': 'طابق مع نقاط القوة: ليلى تأخذ مراجعة UX (خبيرة)، عمر يأخذ اجتماعات الحالة (ظهور)، نادية تأخذ المواصفات التقنية (مهارة)',
                        'description': 'Logical assignment; but Nadia is already overloaded and Layla may resist visibility',
                    },
                    {
                        'id': 'growth_focus',
                        'label': 'Optimize for growth: Layla gets status meetings (forces visibility), Omar gets tech spec (stretch), Nadia gets UX review (lighter load)',
                        'label_ar': 'حسّن للنمو: ليلى تأخذ اجتماعات الحالة (تفرض الظهور)، عمر يأخذ المواصفات (تحدٍّ)، نادية تأخذ مراجعة UX (حمل أخف)',
                        'description': 'Develops everyone; higher short-term risk but builds long-term capability',
                    },
                    {
                        'id': 'risk_based',
                        'label': 'Minimize risk: Nadia gets tech spec (safest bet), Layla gets UX review (her comfort zone), Omar shadows you on status meetings',
                        'label_ar': 'قلل المخاطر: نادية تأخذ المواصفات (الأكثر أماناً)، ليلى تأخذ مراجعة UX (منطقة راحتها)، عمر يرافقك في اجتماعات الحالة',
                        'description': 'Safest for Q4; least developmental for the team',
                    },
                ],
                'transitions': {
                    'match_strengths': 'handoff_execution',
                    'growth_focus': 'handoff_execution',
                    'risk_based': 'handoff_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'handoff_execution',
                'title': 'Handing Off with Proper Support',
                'title_ar': 'تسليم المهام مع الدعم المناسب',
                'order': 3,
                'narrative_prompt': (
                    'You begin the handoffs. Nadia accepts readily but immediately asks: "What is the '
                    'definition of done and how much autonomy do I have?" Omar is excited but clearly '
                    'nervous. Layla pushes back gently: "I am not sure I am the right person for this." '
                    'You need to brief each person effectively and set up a support structure that does '
                    'not turn into micro-management.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'clear_brief',
                        'label': 'Write a clear delegation brief for each: objective, authority level, check-in schedule, success criteria',
                        'label_ar': 'اكتب موجز تفويض واضح لكل شخص: الهدف ومستوى الصلاحية وجدول المتابعة ومعايير النجاح',
                        'description': 'Professional structure; everyone knows exactly what "good" looks like',
                    },
                    {
                        'id': 'coaching_sessions',
                        'label': 'Schedule weekly coaching sessions: 30 min each to troubleshoot and provide guidance',
                        'label_ar': 'حدد جلسات إرشاد أسبوعية: 30 دقيقة لكل شخص لحل المشكلات وتقديم التوجيه',
                        'description': 'Supportive without being controlling; builds confidence gradually',
                    },
                    {
                        'id': 'buddy_system',
                        'label': 'Pair them up: Nadia mentors Omar on technical work, you personally support Layla through visibility challenges',
                        'label_ar': 'اجعلهم أزواجاً: نادية تُرشد عمر في العمل التقني، وأنت تدعم ليلى شخصياً في تحديات الظهور',
                        'description': 'Distributes the mentoring load; builds team bonds while developing skills',
                    },
                ],
                'transitions': {'default': 'delegation_retrospective'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'delegation_retrospective',
                'title': 'Monitoring Results and Reflecting',
                'title_ar': 'مراقبة النتائج والتأمل',
                'order': 4,
                'narrative_prompt': (
                    'Six weeks in, results are mixed. Nadia delivered an excellent tech spec ahead of '
                    'schedule and is now asking for more strategic work. Omar stumbled in two stakeholder '
                    'meetings — he gave too much technical detail and lost the sales team. Layla surprised '
                    'everyone: the UX review was thorough and the design team praised her insights. Your '
                    'calendar is down to 32 hours. How do you sustain and improve your delegation practice?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'feedback_loop',
                        'label': 'Conduct individual feedback sessions: celebrate wins, address gaps, adjust delegation levels',
                        'label_ar': 'أجرِ جلسات تغذية راجعة فردية: احتفل بالإنجازات وعالج الفجوات وعدّل مستويات التفويض',
                        'description': 'Targeted improvement; each person gets specific, actionable feedback',
                    },
                    {
                        'id': 'delegation_framework',
                        'label': 'Formalize a delegation framework: document levels of authority for different task types',
                        'label_ar': 'رسّخ إطار تفويض: وثّق مستويات الصلاحية لأنواع المهام المختلفة',
                        'description': 'Scalable approach; reduces ambiguity as the team grows',
                    },
                    {
                        'id': 'progressive_autonomy',
                        'label': 'Increase autonomy progressively: move each person up one level of independence based on performance',
                        'label_ar': 'زِد الاستقلالية تدريجياً: انقل كل شخص مستوى أعلى من الاستقلالية بناءً على الأداء',
                        'description': 'Growth path; rewards success with more trust and responsibility',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 20,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 3. Vision & Strategy Communication (Advanced Leadership)
    # ------------------------------------------------------------------
    def _vision_strategy(self):
        return [
            {
                'phase_id': 'pivot_announcement',
                'title': 'The Pivot Announcement',
                'title_ar': 'إعلان التحول الاستراتيجي',
                'order': 0,
                'narrative_prompt': (
                    'The CEO just finished an all-hands meeting announcing a strategic pivot from '
                    'on-premise software to cloud-first products. The announcement was brief and '
                    'light on details. As VP of the largest engineering division (200+ people), you '
                    'watch Slack channels erupt: "Does this mean layoffs?", "My entire skill set is '
                    'on-premise", "Nobody asked us." Your inbox already has 14 messages from anxious '
                    'directors and senior engineers.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'immediate_message',
                        'label': 'Send an immediate Slack message: acknowledge the anxiety and promise a detailed briefing within 48 hours',
                        'label_ar': 'أرسل رسالة فورية على Slack: اعترف بالقلق ووعد بإحاطة مفصلة خلال 48 ساعة',
                        'description': 'Quick reassurance; buys time to prepare without leaving a communication vacuum',
                    },
                    {
                        'id': 'director_huddle',
                        'label': 'Call an emergency huddle with your 5 directors: align leadership first before addressing the wider team',
                        'label_ar': 'ادعُ لاجتماع طارئ مع مديريك الخمسة: وحّد القيادة أولاً قبل مخاطبة الفريق الأوسع',
                        'description': 'Top-down cascade; ensures directors carry a consistent message to their teams',
                    },
                    {
                        'id': 'ceo_alignment',
                        'label': 'Request an urgent meeting with the CEO to get clarity on the details before communicating anything',
                        'label_ar': 'اطلب اجتماعاً عاجلاً مع الرئيس التنفيذي للحصول على وضوح بشأن التفاصيل قبل أي تواصل',
                        'description': 'Ensures accuracy; but delays response while anxiety festers',
                    },
                ],
                'transitions': {
                    'immediate_message': 'intelligence_gathering',
                    'director_huddle': 'intelligence_gathering',
                    'ceo_alignment': 'intelligence_gathering',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'intelligence_gathering',
                'title': 'Gathering Intelligence on Concerns',
                'title_ar': 'جمع المعلومات حول المخاوف',
                'order': 1,
                'narrative_prompt': (
                    'You learn the landscape is more complex than expected. Three pockets of resistance '
                    'exist: (1) the on-premise infrastructure team (40 people) who fear obsolescence, '
                    '(2) mid-level managers who feel excluded from the decision, and (3) two star '
                    'architects who think the cloud pivot is technically premature. On the ally side, '
                    'the cloud-native team (25 people) is energized, and the CTO privately supports you.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'listening_tour',
                        'label': 'Conduct a 2-day listening tour: 30-minute sessions with every team lead and vocal skeptic',
                        'label_ar': 'قم بجولة استماع لمدة يومين: جلسات 30 دقيقة مع كل قائد فريق ومتشكك صريح',
                        'description': 'Comprehensive understanding; time-intensive but builds respect and uncovers hidden concerns',
                    },
                    {
                        'id': 'anonymous_survey',
                        'label': 'Deploy an anonymous survey with specific questions about fears, needs, and suggestions',
                        'label_ar': 'أطلق استبياناً مجهولاً بأسئلة محددة عن المخاوف والاحتياجات والمقترحات',
                        'description': 'Scalable data collection; people may be more honest anonymously',
                    },
                    {
                        'id': 'ally_network',
                        'label': 'Mobilize your allies: have the cloud team and CTO informally address concerns in their circles',
                        'label_ar': 'حشد حلفاءك: اجعل فريق السحابة والمدير التقني يعالجون المخاوف بشكل غير رسمي',
                        'description': 'Peer influence is powerful; leverages existing trust relationships',
                    },
                ],
                'transitions': {
                    'listening_tour': 'communication_strategy',
                    'anonymous_survey': 'communication_strategy',
                    'ally_network': 'communication_strategy',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'communication_strategy',
                'title': 'Crafting the Communication Strategy',
                'title_ar': 'صياغة استراتيجية التواصل',
                'order': 2,
                'narrative_prompt': (
                    'You now have a full picture of concerns and allies. You need to craft a communication '
                    'strategy that addresses the "what" (the pivot details), the "why" (market necessity), '
                    'and most importantly the "what about me" (individual impact). The CEO wants you to '
                    'present the transformation narrative at next week\'s town hall. You have 200+ people '
                    'watching and one chance to set the right tone.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'vision_narrative',
                        'label': 'Lead with an inspiring vision: paint the future state and show how each team fits into the cloud-first world',
                        'label_ar': 'ابدأ برؤية ملهمة: ارسم الحالة المستقبلية وأظهر كيف يتناسب كل فريق في عالم السحابة أولاً',
                        'description': 'Emotionally compelling; risks feeling disconnected from daily concerns',
                    },
                    {
                        'id': 'honest_roadmap',
                        'label': 'Lead with honesty: present a detailed 18-month transition roadmap with clear milestones and reskilling plans',
                        'label_ar': 'ابدأ بالصراحة: قدم خارطة طريق انتقالية مفصلة لـ18 شهراً مع معالم واضحة وخطط إعادة تأهيل',
                        'description': 'Builds trust through transparency; addresses "what about me" directly',
                    },
                    {
                        'id': 'co_creation',
                        'label': 'Invite co-creation: present the direction as decided but invite teams to shape HOW the transition happens',
                        'label_ar': 'ادعُ للمشاركة في التصميم: قدم الاتجاه كقرار محسوم لكن ادعُ الفرق لتشكيل كيفية الانتقال',
                        'description': 'Gives agency and ownership; takes longer but generates deeper buy-in',
                    },
                ],
                'transitions': {
                    'vision_narrative': 'execution_cascade',
                    'honest_roadmap': 'execution_cascade',
                    'co_creation': 'execution_cascade',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'execution_cascade',
                'title': 'Executing the Communication Plan',
                'title_ar': 'تنفيذ خطة التواصل',
                'order': 3,
                'narrative_prompt': (
                    'The town hall went well — the overall sentiment shifted from anxious to cautiously '
                    'hopeful. But execution is where communication strategies live or die. You need to '
                    'cascade the message through multiple channels: director briefings, team standups, '
                    'FAQ documents, and 1:1s with the most resistant individuals. The two star architects '
                    'publicly asked tough technical questions during the Q&A, and the on-premise team lead '
                    'was visibly skeptical.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'structured_cascade',
                        'label': 'Create a structured cascade kit: talking points, FAQ, and a feedback mechanism for directors to use with their teams',
                        'label_ar': 'أنشئ مجموعة تواصل متسلسلة: نقاط حوار وأسئلة شائعة وآلية تغذية راجعة للمديرين لاستخدامها مع فرقهم',
                        'description': 'Ensures message consistency; empowers middle management as communication partners',
                    },
                    {
                        'id': 'personal_outreach',
                        'label': 'Personally meet with the skeptical architects and the on-premise team lead for deep technical conversations',
                        'label_ar': 'قابل شخصياً المعماريين المتشككين وقائد فريق البنية المحلية لمحادثات تقنية معمّقة',
                        'description': 'High-touch approach for high-influence resistors; wins over opinion leaders',
                    },
                    {
                        'id': 'early_wins',
                        'label': 'Launch a pilot migration project with volunteers to create visible early success stories',
                        'label_ar': 'أطلق مشروع هجرة تجريبياً مع متطوعين لخلق قصص نجاح مبكرة مرئية',
                        'description': 'Actions speak louder than words; tangible proof reduces abstract fears',
                    },
                ],
                'transitions': {'default': 'alignment_assessment'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'alignment_assessment',
                'title': 'Assessing Alignment and Course-Correcting',
                'title_ar': 'تقييم التوافق وتصحيح المسار',
                'order': 4,
                'narrative_prompt': (
                    'One month after the announcement, you run a pulse survey. Results: 65% of the '
                    'organization is aligned and supportive, 20% is neutral but compliant, and 15% '
                    'remains actively resistant. The on-premise team morale is fragile. Two strong '
                    'engineers have resigned. But the pilot migration team delivered their first cloud '
                    'service on schedule, and internal momentum is building.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'double_down_resistors',
                        'label': 'Focus communication efforts on the 15% resistant group: they are the loudest voices and influence others',
                        'label_ar': 'ركّز جهود التواصل على المجموعة المقاومة 15%: هم أعلى الأصوات ويؤثرون على الآخرين',
                        'description': 'Prevents resistance from spreading; may neglect the supportive majority',
                    },
                    {
                        'id': 'celebrate_amplify',
                        'label': 'Amplify the success: celebrate the pilot team\'s win publicly and use it to accelerate momentum',
                        'label_ar': 'ضخّم النجاح: احتفل بإنجاز الفريق التجريبي علناً واستخدمه لتسريع الزخم',
                        'description': 'Positive reinforcement; shows the vision is achievable and rewards early adopters',
                    },
                    {
                        'id': 'reskilling_investment',
                        'label': 'Announce a major reskilling investment: cloud certification program with guaranteed roles for those who complete it',
                        'label_ar': 'أعلن عن استثمار كبير في إعادة التأهيل: برنامج شهادات سحابية مع أدوار مضمونة لمن يكملونه',
                        'description': 'Addresses the root fear (job security) with a concrete commitment',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 4. Negotiation Basics (Beginner Negotiation)
    # ------------------------------------------------------------------
    def _negotiation_basics(self):
        return [
            {
                'phase_id': 'emergency_meeting',
                'title': 'The Client\'s Urgent Demand',
                'title_ar': 'مطلب العميل العاجل',
                'order': 0,
                'narrative_prompt': (
                    'Your phone buzzes at 9 AM with a calendar invite titled "URGENT: Timeline Discussion." '
                    'The client, a VP of Operations at a logistics company, wants the shipment tracking '
                    'feature delivered in 4 weeks instead of the planned 6. Their peak shipping season '
                    'starts sooner than expected, and their CEO is pressuring them. Your dev team is '
                    'already at capacity.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'prepare_first',
                        'label': 'Ask for 2 hours to prepare before the meeting: gather data on team capacity and feature scope',
                        'label_ar': 'اطلب ساعتين للتحضير قبل الاجتماع: اجمع بيانات عن قدرة الفريق ونطاق الميزة',
                        'description': 'Preparation is the foundation of negotiation; avoids reactive concessions',
                    },
                    {
                        'id': 'join_immediately',
                        'label': 'Join the meeting immediately to show responsiveness and understand the client\'s urgency',
                        'label_ar': 'انضم للاجتماع فوراً لإظهار الاستجابة وفهم إلحاح العميل',
                        'description': 'Shows client priority; risks making commitments without full information',
                    },
                    {
                        'id': 'email_first',
                        'label': 'Send an email acknowledging the request and proposing a meeting tomorrow with a preliminary analysis',
                        'label_ar': 'أرسل بريداً إلكترونياً تعترف فيه بالطلب واقترح اجتماعاً غداً مع تحليل أولي',
                        'description': 'Maximum preparation time; might signal lack of urgency to the client',
                    },
                ],
                'transitions': {
                    'prepare_first': 'understanding_needs',
                    'join_immediately': 'understanding_needs',
                    'email_first': 'understanding_needs',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'understanding_needs',
                'title': 'Understanding True Needs',
                'title_ar': 'فهم الاحتياجات الحقيقية',
                'order': 1,
                'narrative_prompt': (
                    'In the meeting, the client VP is tense. Through careful questioning, you discover '
                    'the real picture: they do not actually need ALL tracking features in 4 weeks. Their '
                    'CEO wants to demo the system to a major logistics partner on a specific date. The '
                    'core need is a working demo of real-time tracking for that one meeting. The full '
                    'feature set can come later, but they are afraid to admit that to their CEO.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'reframe_scope',
                        'label': 'Reframe the conversation: "What if we deliver a fully functional demo version in 3 weeks and the complete feature in 6?"',
                        'label_ar': 'أعد صياغة المحادثة: "ماذا لو قدمنا نسخة عرض كاملة الوظائف في 3 أسابيع والميزة الكاملة في 6؟"',
                        'description': 'Addresses the real need; creates a win for both sides',
                    },
                    {
                        'id': 'explore_constraints',
                        'label': 'Dig deeper: ask about the CEO demo date, what features must be visible, and what is "nice to have"',
                        'label_ar': 'تعمّق أكثر: اسأل عن تاريخ عرض الرئيس التنفيذي وما الميزات الضرورية وما هو "يُستحسن وجوده"',
                        'description': 'More information gives more negotiation leverage and creative options',
                    },
                    {
                        'id': 'empathize_ally',
                        'label': 'Empathize with their position: "I understand the pressure. Let me help you build a case for your CEO that works for everyone."',
                        'label_ar': 'تعاطف مع موقفهم: "أفهم الضغط. دعني أساعدك في بناء حجة لرئيسك التنفيذي تناسب الجميع."',
                        'description': 'Positions you as an ally rather than an adversary; builds long-term relationship',
                    },
                ],
                'transitions': {
                    'reframe_scope': 'negotiation_approach',
                    'explore_constraints': 'negotiation_approach',
                    'empathize_ally': 'negotiation_approach',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'negotiation_approach',
                'title': 'Choosing Your Negotiation Approach',
                'title_ar': 'اختيار نهج التفاوض',
                'order': 2,
                'narrative_prompt': (
                    'You now understand the situation fully. The CEO demo is in 3.5 weeks. The client '
                    'needs real-time map tracking and a delivery status dashboard for the demo. The full '
                    'feature (historical analytics, driver management, automated alerts) can wait. However, '
                    'the client VP is still pushing for the full 6-week scope compressed into 4 weeks — '
                    'they want to impress their CEO with more than the minimum.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'phased_proposal',
                        'label': 'Propose a phased delivery: demo-ready in 3 weeks, core features in 5 weeks, full scope in 7 weeks',
                        'label_ar': 'اقترح تسليماً مرحلياً: جاهز للعرض في 3 أسابيع، ميزات أساسية في 5، نطاق كامل في 7',
                        'description': 'Structured compromise; gives client the demo win and you a realistic timeline',
                    },
                    {
                        'id': 'trade_offer',
                        'label': 'Offer a trade: "We can accelerate to 5 weeks for full scope if you approve the additional contractor budget"',
                        'label_ar': 'قدم مقايضة: "يمكننا التسريع لـ5 أسابيع للنطاق الكامل إذا وافقت على ميزانية مقاول إضافي"',
                        'description': 'Fair exchange; makes the constraint visible and shares the cost of acceleration',
                    },
                    {
                        'id': 'scope_negotiation',
                        'label': 'Negotiate scope: offer to add one impressive feature beyond the demo minimum as a goodwill gesture',
                        'label_ar': 'تفاوض على النطاق: اعرض إضافة ميزة مبهرة واحدة فوق الحد الأدنى للعرض كبادرة حسن نية',
                        'description': 'Gives the client something to take back to their CEO; you control the commitment',
                    },
                ],
                'transitions': {
                    'phased_proposal': 'negotiation_execution',
                    'trade_offer': 'negotiation_execution',
                    'scope_negotiation': 'negotiation_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'negotiation_execution',
                'title': 'Executing the Negotiation',
                'title_ar': 'تنفيذ التفاوض',
                'order': 3,
                'narrative_prompt': (
                    'You present your proposal. The client VP counters: "This is reasonable, but I need '
                    'one more thing — can your lead developer join the CEO demo to answer technical '
                    'questions live? That would really seal the deal for the partnership." This was not '
                    'planned, and your lead developer is already stretched thin on another project.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'accept_condition',
                        'label': 'Accept: having your lead dev at the demo is a small investment for a strong client relationship',
                        'label_ar': 'اقبل: وجود مطورك الرئيسي في العرض استثمار صغير لعلاقة قوية مع العميل',
                        'description': 'Builds goodwill; but sets a precedent for scope creep in negotiations',
                    },
                    {
                        'id': 'counter_offer',
                        'label': 'Counter: "Our lead dev is committed, but our solutions architect can join and is even better for executive audiences"',
                        'label_ar': 'ردّ: "مطورنا الرئيسي مشغول، لكن مهندس الحلول يمكنه الحضور وهو أفضل للجمهور التنفيذي"',
                        'description': 'Meets the need with an alternative; protects your lead developer\'s time',
                    },
                    {
                        'id': 'conditional_yes',
                        'label': 'Conditional yes: "Absolutely, if we can finalize the full agreement today including the timeline we discussed"',
                        'label_ar': 'نعم مشروطة: "بالتأكيد، إذا أمكننا إنهاء الاتفاق الكامل اليوم بما في ذلك الجدول الذي ناقشناه"',
                        'description': 'Ties the concession to a commitment; standard negotiation technique',
                    },
                ],
                'transitions': {'default': 'deal_closure'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'deal_closure',
                'title': 'Closing and Documenting the Agreement',
                'title_ar': 'إغلاق الصفقة وتوثيق الاتفاق',
                'order': 4,
                'narrative_prompt': (
                    'The negotiation concludes positively. The client VP agrees to the phased approach '
                    'and seems genuinely relieved. Before ending the meeting, you need to lock down the '
                    'agreement properly. Too many negotiations fall apart because the details were not '
                    'documented and both sides remember different things.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'written_summary',
                        'label': 'Send a detailed email summary within the hour: milestones, dates, responsibilities, and escalation path',
                        'label_ar': 'أرسل ملخصاً مفصلاً بالبريد خلال ساعة: المعالم والتواريخ والمسؤوليات ومسار التصعيد',
                        'description': 'Professional documentation; creates a reference point if disagreements arise later',
                    },
                    {
                        'id': 'verbal_recap',
                        'label': 'Do a verbal recap at the end of the meeting: "Let me summarize what we agreed to"',
                        'label_ar': 'قم بملخص شفهي في نهاية الاجتماع: "دعني ألخص ما اتفقنا عليه"',
                        'description': 'Catches misunderstandings immediately; should be followed by written confirmation',
                    },
                    {
                        'id': 'amended_contract',
                        'label': 'Propose a formal contract amendment reflecting the new timeline and deliverables',
                        'label_ar': 'اقترح تعديلاً رسمياً على العقد يعكس الجدول الجديد والتسليمات',
                        'description': 'Most formal approach; protects both parties legally but slows momentum',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 5. Win-Win Negotiation (Intermediate Negotiation)
    # ------------------------------------------------------------------
    def _win_win_negotiation(self):
        return [
            {
                'phase_id': 'conflict_surfaces',
                'title': 'The Resource Conflict Emerges',
                'title_ar': 'ظهور صراع الموارد',
                'order': 0,
                'narrative_prompt': (
                    'During the weekly leadership meeting, you present your new product launch timeline '
                    'requiring 3 senior engineers for the next 8 weeks. The Engineering VP, Karim, '
                    'immediately objects: those same 3 engineers are scheduled for a critical '
                    'infrastructure overhaul that cannot slip without risking platform stability. The '
                    'CEO looks at both of you: "Figure this out together. I need both projects to succeed."'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'propose_meeting',
                        'label': 'Propose a dedicated meeting with Karim: "Let us find a solution that works for both our teams"',
                        'label_ar': 'اقترح اجتماعاً مخصصاً مع كريم: "لنجد حلاً يناسب فريقينا معاً"',
                        'description': 'Collaborative tone from the start; signals good faith and avoids public power struggle',
                    },
                    {
                        'id': 'escalate_priority',
                        'label': 'Make the business case publicly: "The product launch has a hard revenue deadline; infrastructure can be phased"',
                        'label_ar': 'قدم الحجة التجارية علناً: "إطلاق المنتج له موعد إيرادات صارم؛ البنية التحتية يمكن تقسيمها مرحلياً"',
                        'description': 'Positions your project as higher priority; risks antagonizing Karim and creating a win-lose dynamic',
                    },
                    {
                        'id': 'acknowledge_both',
                        'label': 'Acknowledge both needs: "Karim is right that infrastructure is critical. Let me understand his timeline before I propose anything"',
                        'label_ar': 'اعترف بالاحتياجين: "كريم محق بأن البنية التحتية حرجة. دعوني أفهم جدوله قبل أن أقترح أي شيء"',
                        'description': 'Shows respect and intellectual humility; buys time to prepare a collaborative proposal',
                    },
                ],
                'transitions': {
                    'propose_meeting': 'interest_mapping',
                    'escalate_priority': 'interest_mapping',
                    'acknowledge_both': 'interest_mapping',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'interest_mapping',
                'title': 'Mapping Interests and Constraints',
                'title_ar': 'رسم خريطة المصالح والقيود',
                'order': 1,
                'narrative_prompt': (
                    'You sit down with Karim for a working session. Through patient questioning, you '
                    'discover: his real constraint is not all 8 weeks — the infrastructure overhaul has '
                    'a critical 3-week window (weeks 2-4) where the senior engineers are essential for '
                    'database migration. Before and after that window, there is flexibility. Meanwhile, '
                    'your product launch needs the engineers most heavily in weeks 1-3 for the core API '
                    'and then lighter involvement in weeks 4-8 for testing and polish.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'timeline_overlay',
                        'label': 'Create a visual timeline overlay: map both projects\' critical periods side-by-side to find the real conflict window',
                        'label_ar': 'أنشئ تراكباً زمنياً مرئياً: ارسم الفترات الحرجة لكلا المشروعين جنباً إلى جنب لإيجاد نافذة الصراع الحقيقية',
                        'description': 'Data-driven approach; often reveals the actual overlap is smaller than assumed',
                    },
                    {
                        'id': 'priority_matrix',
                        'label': 'Build a priority matrix: rank each task by urgency and impact to identify what truly cannot move',
                        'label_ar': 'ابنِ مصفوفة أولويات: رتّب كل مهمة حسب الإلحاح والتأثير لتحديد ما لا يمكن تحريكه فعلاً',
                        'description': 'Objective framework; removes emotion and focuses on business impact',
                    },
                    {
                        'id': 'engineer_input',
                        'label': 'Bring the 3 senior engineers into the conversation: they may see solutions leadership cannot',
                        'label_ar': 'أشرك المهندسين الثلاثة في المحادثة: قد يرون حلولاً لا تراها القيادة',
                        'description': 'Ground-level insight; engineers often know shortcuts and parallelization opportunities',
                    },
                ],
                'transitions': {
                    'timeline_overlay': 'creative_options',
                    'priority_matrix': 'creative_options',
                    'engineer_input': 'creative_options',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'creative_options',
                'title': 'Developing Creative Options',
                'title_ar': 'تطوير خيارات إبداعية',
                'order': 2,
                'narrative_prompt': (
                    'The real overlap is weeks 2-3 where both projects need the engineers at full capacity. '
                    'You brainstorm with Karim. The standard approach would be to split the engineers '
                    '(1.5 each), but context-switching would destroy productivity. You need a creative '
                    'solution that gives both projects what they need without splitting anyone\'s focus.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'time_share',
                        'label': 'Sequential time-sharing: engineers work 100% on infrastructure weeks 2-3, then 100% on product weeks 4-5 with your timeline shifted by 2 weeks',
                        'label_ar': 'مشاركة زمنية متسلسلة: المهندسون يعملون 100% على البنية التحتية أسبوعي 2-3، ثم 100% على المنتج أسبوعي 4-5 مع تأخير جدولك أسبوعين',
                        'description': 'Clean focus; your product launches 2 weeks later but with higher quality engineering',
                    },
                    {
                        'id': 'parallel_teams',
                        'label': 'Restructure both projects: pull 2 mid-level engineers from Karim\'s team to backfill your product work during weeks 2-3, with senior engineer oversight',
                        'label_ar': 'أعد هيكلة كلا المشروعين: اسحب مهندسَين متوسطي المستوى من فريق كريم لملء عمل منتجك خلال أسبوعي 2-3 بإشراف المهندسين الكبار',
                        'description': 'Creative redeployment; develops mid-level engineers but adds coordination overhead',
                    },
                    {
                        'id': 'scope_trade',
                        'label': 'Trade scope: offer to reduce your product launch scope for weeks 2-3 if Karim accelerates a specific infrastructure component your product depends on',
                        'label_ar': 'تبادل النطاق: اعرض تقليل نطاق إطلاق منتجك خلال أسبوعي 2-3 إذا سرّع كريم مكوناً محدداً في البنية التحتية يعتمد عليه منتجك',
                        'description': 'Synergistic solution; infrastructure work directly benefits the product',
                    },
                ],
                'transitions': {
                    'time_share': 'collaborative_proposal',
                    'parallel_teams': 'collaborative_proposal',
                    'scope_trade': 'collaborative_proposal',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'collaborative_proposal',
                'title': 'Presenting the Collaborative Proposal',
                'title_ar': 'تقديم المقترح التعاوني',
                'order': 3,
                'narrative_prompt': (
                    'You and Karim have a promising solution. Now you need to present it jointly to the '
                    'CEO. Karim suggests you lead the presentation since you initiated the collaboration. '
                    'The CEO will evaluate not just the plan but whether you two can actually work together '
                    'going forward. How you present matters as much as what you present.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'joint_presentation',
                        'label': 'Present together: alternate sections so the CEO sees genuine partnership, not one person dominating',
                        'label_ar': 'قدّما معاً: تناوبا على الأقسام ليرى الرئيس التنفيذي شراكة حقيقية لا هيمنة طرف واحد',
                        'description': 'Models the collaboration you want; strongest signal of alignment to leadership',
                    },
                    {
                        'id': 'you_lead_credit_karim',
                        'label': 'Lead the presentation but explicitly credit Karim\'s contributions and flexibility throughout',
                        'label_ar': 'قُد العرض لكن انسب الفضل صراحة لمساهمات كريم ومرونته طوال العرض',
                        'description': 'Efficient presentation; builds goodwill with Karim by publicly recognizing him',
                    },
                    {
                        'id': 'karim_leads',
                        'label': 'Let Karim lead the presentation: giving him the spotlight demonstrates your collaborative intent',
                        'label_ar': 'دع كريماً يقود العرض: منحه الأضواء يُظهر نيتك التعاونية',
                        'description': 'Generous move; earns deep trust from Karim but you lose visibility with the CEO',
                    },
                ],
                'transitions': {'default': 'agreement_finalization'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'agreement_finalization',
                'title': 'Finalizing the Agreement',
                'title_ar': 'إنهاء الاتفاق وبناء العلاقة',
                'order': 4,
                'narrative_prompt': (
                    'The CEO approves the plan and commends the collaboration. As you leave the meeting, '
                    'Karim shakes your hand: "This worked better than I expected." Now you need to '
                    'formalize the agreement and, more importantly, build a working relationship that '
                    'prevents future resource conflicts from becoming adversarial.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'shared_dashboard',
                        'label': 'Create a shared resource dashboard: both teams see engineer allocation in real-time, preventing future surprises',
                        'label_ar': 'أنشئ لوحة موارد مشتركة: كلا الفريقين يرى تخصيص المهندسين في الوقت الحقيقي لمنع المفاجآت المستقبلية',
                        'description': 'Systemic solution; transparency prevents conflicts from brewing in silence',
                    },
                    {
                        'id': 'regular_sync',
                        'label': 'Establish a bi-weekly sync with Karim: proactively surface resource needs before they become conflicts',
                        'label_ar': 'أسّس اجتماعاً نصف أسبوعي مع كريم: أبرز احتياجات الموارد بشكل استباقي قبل أن تصبح صراعات',
                        'description': 'Relationship-based approach; regular communication builds trust over time',
                    },
                    {
                        'id': 'framework_proposal',
                        'label': 'Propose a resource allocation framework to the leadership team: clear rules for prioritizing competing demands',
                        'label_ar': 'اقترح إطار تخصيص موارد لفريق القيادة: قواعد واضحة لترتيب أولويات المطالب المتنافسة',
                        'description': 'Organization-level improvement; prevents this pattern from recurring across all teams',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]
