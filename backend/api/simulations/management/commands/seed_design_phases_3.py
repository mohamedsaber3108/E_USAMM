"""Seed phases for UI/UX Design batch 3: moderated-usability-test, usability-findings-analysis, accessibility-fundamentals, accessibility-audit, inclusive-design-strategy."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for UI/UX Design batch 3 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'moderated-usability-test': self._moderated_usability_test(),
            'usability-findings-analysis': self._usability_findings_analysis(),
            'accessibility-fundamentals': self._accessibility_fundamentals(),
            'accessibility-audit': self._accessibility_audit(),
            'inclusive-design-strategy': self._inclusive_design_strategy(),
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
    # moderated-usability-test
    # ------------------------------------------------------------------
    def _moderated_usability_test(self):
        return [
            {
                'phase_id': 'mut_situation',
                'title': 'Session Preparation',
                'title_ar': 'التحضير للجلسة',
                'order': 0,
                'narrative_prompt': (
                    'You are about to moderate your first usability test session for a banking app\'s new money transfer feature. '
                    'The participant arrives in 15 minutes. Your observer (the PM) messages you: "Make sure to ask them about the fee display — '
                    'we have a bet with engineering that users miss it." This request could bias your moderation. '
                    'You need to set up the session and handle stakeholder expectations.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'acknowledge_redirect',
                        'label': 'Acknowledge the PM\'s interest but explain you will let the fee topic emerge naturally during the session',
                        'label_ar': 'اعترف باهتمام مدير المنتج لكن اشرح أنك ستدع موضوع الرسوم يظهر طبيعيا خلال الجلسة',
                        'description': 'Protects study integrity, sets professional boundaries diplomatically',
                    },
                    {
                        'id': 'add_to_guide',
                        'label': 'Add a specific fee-related question at the end of the session guide as a follow-up probe',
                        'label_ar': 'أضف سؤالا محددا عن الرسوم في نهاية دليل الجلسة كسؤال متابعة',
                        'description': 'Accommodates the request without biasing the exploratory part of the session',
                    },
                    {
                        'id': 'separate_task',
                        'label': 'Create a dedicated task: "Find out how much it costs to send $500 to a friend" to test fee discoverability',
                        'label_ar': 'أنشئ مهمة مخصصة: "اكتشف تكلفة إرسال 500$ لصديق" لاختبار قابلية اكتشاف الرسوم',
                        'description': 'Direct test of the PM\'s concern, gives clean data, may prime subsequent tasks',
                    },
                ],
                'transitions': {
                    'acknowledge_redirect': 'mut_investigation',
                    'add_to_guide': 'mut_investigation',
                    'separate_task': 'mut_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'mut_investigation',
                'title': 'Building Rapport with the Participant',
                'title_ar': 'بناء علاقة مع المشارك',
                'order': 1,
                'narrative_prompt': (
                    'The participant, a 58-year-old retired teacher, sits down. She seems nervous and says: "I am not very good with technology. '
                    'I hope I do not break anything." She asks if she is being tested. The first 5 minutes set the tone for the entire session. '
                    'You need to make her comfortable enough to think aloud honestly without feeling judged.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'warm_script',
                        'label': 'Use a warm-up script: "We are testing the app, not you. There are no wrong answers. If something is confusing, that is the app\'s fault."',
                        'label_ar': 'استخدم نصا تمهيديا: "نحن نختبر التطبيق وليس أنتِ. لا توجد إجابات خاطئة. إذا كان شيء مربكا فهذا خطأ التطبيق."',
                        'description': 'Standard reassurance, effective for most participants, may feel rehearsed',
                    },
                    {
                        'id': 'practice_task',
                        'label': 'Start with an easy practice task on a different app so she gets used to thinking aloud without pressure',
                        'label_ar': 'ابدأ بمهمة تدريبية سهلة على تطبيق مختلف لتعتاد على التفكير بصوت عالٍ دون ضغط',
                        'description': 'Builds confidence through success, adds 5-7 minutes to the session time',
                    },
                    {
                        'id': 'personal_connection',
                        'label': 'Spend 3 minutes chatting about her experience with banking apps to find common ground and reduce formality',
                        'label_ar': 'اقضِ 3 دقائق بالحديث عن تجربتها مع تطبيقات البنوك لإيجاد أرضية مشتركة وتقليل الرسمية',
                        'description': 'Genuine rapport, also gathers context about her tech comfort level',
                    },
                ],
                'transitions': {
                    'warm_script': 'mut_decision',
                    'practice_task': 'mut_decision',
                    'personal_connection': 'mut_decision',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'mut_decision',
                'title': 'Handling a Critical Moment',
                'title_ar': 'التعامل مع لحظة حرجة',
                'order': 2,
                'narrative_prompt': (
                    'During the money transfer task, the participant gets stuck on the recipient selection screen. '
                    'She has been silent for 45 seconds, tapping random areas. Her frustration is visible. '
                    'She looks at you and asks: "Where do I enter the phone number?" '
                    'The moderator\'s dilemma: helping her moves past the issue but loses the insight; '
                    'staying silent risks her shutting down emotionally.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'reflect_back',
                        'label': 'Reflect the question back: "Where would you expect to enter it?" to understand her mental model',
                        'label_ar': 'اعكس السؤال: "أين تتوقعين إدخاله؟" لفهم نموذجها الذهني',
                        'description': 'Classic technique, preserves insight, may frustrate an already-frustrated participant',
                    },
                    {
                        'id': 'gentle_nudge',
                        'label': 'Give a minimal nudge: "Take a moment to look at the options on this screen" without pointing to the answer',
                        'label_ar': 'أعطِ دفعة لطيفة: "خذي لحظة للنظر في الخيارات على هذه الشاشة" دون الإشارة للإجابة',
                        'description': 'Resets attention without solving the problem, maintains some observational value',
                    },
                    {
                        'id': 'note_and_assist',
                        'label': 'Note the failure, then help her past the block: "Let me show you — and let us talk about why that was hard to find"',
                        'label_ar': 'سجل الفشل ثم ساعدها لتجاوز العائق: "دعيني أريكِ — ولنتحدث عن لماذا كان صعب الإيجاد"',
                        'description': 'Preserves the relationship and remaining tasks, loses clean task-completion data for this step',
                    },
                ],
                'transitions': {
                    'reflect_back': 'mut_execution',
                    'gentle_nudge': 'mut_execution',
                    'note_and_assist': 'mut_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'mut_execution',
                'title': 'Post-Task Probing',
                'title_ar': 'الاستقصاء بعد المهمة',
                'order': 3,
                'narrative_prompt': (
                    'The participant completes the transfer but skips the fee confirmation screen entirely — she tapped "Confirm" without '
                    'reading the fee. When you ask about it afterward, she says: "I did not see any fee." '
                    'The PM watching remotely sends you a message: "Ask her why she missed the fee!!!" '
                    'You need to probe this moment without leading the participant or validating the PM\'s assumption.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'neutral_replay',
                        'label': 'Show her a screenshot of the confirmation screen and ask: "Can you walk me through what you see here?"',
                        'label_ar': 'اعرض عليها لقطة شاشة التأكيد واسأل: "هل يمكنكِ أن تخبريني بما ترينه هنا؟"',
                        'description': 'Non-leading, lets her discover or miss the fee again, strong observational data',
                    },
                    {
                        'id': 'comparison_probe',
                        'label': 'Ask: "How does this compare to how you normally send money? What information did you expect to see?"',
                        'label_ar': 'اسأل: "كيف يقارن هذا بطريقتكِ المعتادة لإرسال المال؟ ما المعلومات التي توقعتِ رؤيتها؟"',
                        'description': 'Explores expectations without pointing to the fee, reveals mental model gaps',
                    },
                    {
                        'id': 'direct_but_delayed',
                        'label': 'Wait until the end of all tasks, then ask directly: "Were you aware of any fees during the transfer?"',
                        'label_ar': 'انتظر حتى نهاية جميع المهام ثم اسأل مباشرة: "هل كنتِ على علم بأي رسوم أثناء التحويل؟"',
                        'description': 'Direct answer to the PM\'s question, positioned at the end to avoid contaminating other tasks',
                    },
                ],
                'transitions': {
                    'neutral_replay': 'mut_outcome',
                    'comparison_probe': 'mut_outcome',
                    'direct_but_delayed': 'mut_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'mut_outcome',
                'title': 'Debrief and Observer Alignment',
                'title_ar': 'استخلاص المعلومات ومواءمة المراقبين',
                'order': 4,
                'narrative_prompt': (
                    'The session ends. The PM immediately says: "We need to make the fee display bigger and red — she clearly missed it." '
                    'But you observed something different: the participant was focused on speed, not detail. Making the fee bigger might not help '
                    'if the real issue is that users are in a "tap-through" mindset. You need to align on what was actually learned '
                    'versus what the PM interpreted.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'structured_debrief',
                        'label': 'Run a structured debrief: have the PM list observations, then share yours, then discuss interpretations separately',
                        'label_ar': 'أجرِ استخلاصا منظما: اطلب من مدير المنتج سرد ملاحظاته ثم شارك ملاحظاتك ثم ناقش التفسيرات بشكل منفصل',
                        'description': 'Separates observation from interpretation, reduces confirmation bias',
                    },
                    {
                        'id': 'pattern_patience',
                        'label': 'Ask the PM to hold conclusions until all sessions are complete: "One participant is an anecdote, not a pattern"',
                        'label_ar': 'اطلب من مدير المنتج تأجيل الاستنتاجات حتى اكتمال جميع الجلسات: "مشارك واحد حكاية وليس نمطا"',
                        'description': 'Sound research practice, may frustrate a PM eager for answers',
                    },
                    {
                        'id': 'hypothesis_framing',
                        'label': 'Reframe the PM\'s conclusion as a testable hypothesis: "Let us see if other participants also skip the fee"',
                        'label_ar': 'أعد صياغة استنتاج مدير المنتج كفرضية قابلة للاختبار: "لنرَ إذا تخطى مشاركون آخرون الرسوم أيضا"',
                        'description': 'Validates the PM\'s concern while maintaining research rigor, collaborative approach',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 20,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # usability-findings-analysis
    # ------------------------------------------------------------------
    def _usability_findings_analysis(self):
        return [
            {
                'phase_id': 'ufa_situation',
                'title': 'Raw Data Overwhelm',
                'title_ar': 'الإرباك بالبيانات الخام',
                'order': 0,
                'narrative_prompt': (
                    'You just completed 10 moderated usability test sessions for a travel booking platform. '
                    'You have 10 hours of video recordings, 47 pages of notes from 3 observers, 10 SUS questionnaires, '
                    'and a shared spreadsheet where the PM has already started color-coding "problems." '
                    'The stakeholder presentation is in 5 days. You need to choose a systematic analysis approach.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'rainbow_spreadsheet',
                        'label': 'Build a rainbow spreadsheet: rows are findings, columns are participants, cells show severity per user',
                        'label_ar': 'أنشئ جدول قوس قزح: الصفوف نتائج والأعمدة مشاركون والخلايا تعرض الشدة لكل مستخدم',
                        'description': 'Visual pattern detection across participants, structured and comprehensive',
                    },
                    {
                        'id': 'thematic_coding',
                        'label': 'Do thematic coding: watch all videos, tag observations with codes, then cluster codes into themes',
                        'label_ar': 'قم بالتشفير الموضوعي: شاهد جميع الفيديوهات ووسم الملاحظات بأكواد ثم جمع الأكواد في مواضيع',
                        'description': 'Rigorous qualitative analysis, extremely time-consuming for 10 hours of video',
                    },
                    {
                        'id': 'collaborative_synthesis',
                        'label': 'Run a collaborative analysis session: all 3 observers review notes together and build an affinity diagram',
                        'label_ar': 'أجرِ جلسة تحليل تعاونية: يراجع المراقبون الثلاثة الملاحظات معا ويبنون مخطط تقارب',
                        'description': 'Multiple perspectives, faster than solo analysis, risk of groupthink',
                    },
                ],
                'transitions': {
                    'rainbow_spreadsheet': 'ufa_investigation',
                    'thematic_coding': 'ufa_investigation',
                    'collaborative_synthesis': 'ufa_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'ufa_investigation',
                'title': 'Severity Rating Calibration',
                'title_ar': 'معايرة تصنيف الشدة',
                'order': 1,
                'narrative_prompt': (
                    'You identify 32 usability issues. Now you need to rate their severity. The challenge: one observer rated '
                    '"confusing date picker" as critical while another rated it minor. The PM pre-flagged 5 issues as "must fix" '
                    'before seeing the data. You need a severity framework that is consistent and defensible.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'nielsen_scale',
                        'label': 'Use Nielsen\'s severity scale (0-4): frequency x impact x persistence, rated independently by each evaluator then averaged',
                        'label_ar': 'استخدم مقياس شدة نيلسن (0-4): التكرار × التأثير × الاستمرارية ويقيمه كل مقيم مستقلا ثم يؤخذ المتوسط',
                        'description': 'Industry standard, systematic, inter-rater reliability highlights disagreements',
                    },
                    {
                        'id': 'task_impact',
                        'label': 'Rate by task impact: could users complete the task? How long did it take? Did they need help?',
                        'label_ar': 'قيّم حسب تأثير المهمة: هل استطاع المستخدمون إكمال المهمة؟ كم استغرقت؟ هل احتاجوا مساعدة؟',
                        'description': 'Behavioral evidence, harder to argue with than subjective ratings',
                    },
                    {
                        'id': 'user_reported',
                        'label': 'Combine observed severity with user-reported frustration: cross-reference task data with SUS scores and verbal frustration cues',
                        'label_ar': 'اجمع الشدة الملاحظة مع إحباط المستخدم المبلغ عنه: قارن بيانات المهام مع درجات SUS وإشارات الإحباط اللفظية',
                        'description': 'Multi-source triangulation, strongest evidence, most time to compile',
                    },
                ],
                'transitions': {
                    'nielsen_scale': 'ufa_decision',
                    'task_impact': 'ufa_decision',
                    'user_reported': 'ufa_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'ufa_decision',
                'title': 'Distinguishing Symptoms from Root Causes',
                'title_ar': 'التمييز بين الأعراض والأسباب الجذرية',
                'order': 2,
                'narrative_prompt': (
                    'Your analysis reveals a pattern: 7 of 10 participants struggled with date selection, but the specific complaints differ. '
                    'Some say the calendar is too small. Others say they cannot select date ranges. One says the labels are confusing. '
                    'If you report each as a separate finding, the team will fix symptoms. '
                    'You suspect there is a single root cause: the date picker component itself is fundamentally flawed.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'root_cause_analysis',
                        'label': 'Group related symptoms under root causes using a "5 Whys" analysis for each cluster',
                        'label_ar': 'اجمع الأعراض المرتبطة تحت أسباب جذرية باستخدام تحليل "لماذا 5 مرات" لكل مجموعة',
                        'description': 'Identifies the real problem to solve, prevents whack-a-mole fixes',
                    },
                    {
                        'id': 'report_both',
                        'label': 'Report both: individual symptoms for immediate fixes plus root cause analysis for strategic improvements',
                        'label_ar': 'أبلغ عن كليهما: أعراض فردية للإصلاحات الفورية وتحليل الأسباب الجذرية للتحسينات الاستراتيجية',
                        'description': 'Complete picture, actionable at both tactical and strategic levels',
                    },
                    {
                        'id': 'component_audit',
                        'label': 'Audit the date picker component against heuristics to create a specific redesign brief',
                        'label_ar': 'دقق مكون منتقي التاريخ مقابل الاستدلالات لإنشاء ملخص إعادة تصميم محدد',
                        'description': 'Directly actionable for the team, may miss related issues in other components',
                    },
                ],
                'transitions': {
                    'root_cause_analysis': 'ufa_execution',
                    'report_both': 'ufa_execution',
                    'component_audit': 'ufa_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'ufa_execution',
                'title': 'Crafting Actionable Recommendations',
                'title_ar': 'صياغة توصيات قابلة للتنفيذ',
                'order': 3,
                'narrative_prompt': (
                    'You have 15 prioritized findings. The team expects recommendations, not just problems. '
                    'But you are a researcher, not a designer — some findings need design exploration before a recommendation is clear. '
                    'The PM wants specific solutions. The lead designer worries about researchers dictating design decisions. '
                    'You need to frame recommendations that are helpful without overstepping.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'problem_solution_pairs',
                        'label': 'For each finding, provide the problem evidence plus 2-3 possible solution directions without prescribing one',
                        'label_ar': 'لكل نتيجة قدم دليل المشكلة مع 2-3 اتجاهات حلول ممكنة دون تحديد واحد',
                        'description': 'Respects design ownership, gives enough direction to act, may feel indecisive',
                    },
                    {
                        'id': 'design_principles',
                        'label': 'Derive design principles from the findings: "Users need confirmation before irreversible actions" rather than specific UI changes',
                        'label_ar': 'استنبط مبادئ التصميم من النتائج: "يحتاج المستخدمون لتأكيد قبل الإجراءات غير القابلة للعكس" بدلا من تغييرات واجهة محددة',
                        'description': 'Strategic and reusable beyond this project, may be too abstract for immediate action',
                    },
                    {
                        'id': 'collaborative_ideation',
                        'label': 'Present findings to the design team in a workshop format and co-create solutions together',
                        'label_ar': 'قدم النتائج لفريق التصميم في شكل ورشة عمل وابتكروا الحلول معا',
                        'description': 'Builds shared ownership, generates better solutions, requires scheduling a workshop',
                    },
                ],
                'transitions': {
                    'problem_solution_pairs': 'ufa_outcome',
                    'design_principles': 'ufa_outcome',
                    'collaborative_ideation': 'ufa_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'ufa_outcome',
                'title': 'Presenting to Skeptical Stakeholders',
                'title_ar': 'العرض على أصحاب مصلحة متشككين',
                'order': 4,
                'narrative_prompt': (
                    'You present findings to the leadership team. The VP of Engineering pushes back: "10 users is not statistically significant. '
                    'How can you make recommendations from such a small sample?" The Head of Design questions your severity ratings. '
                    'The CEO asks: "What is the dollar impact of fixing these issues?" '
                    'You need to defend qualitative research rigor while making findings compelling.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'educate_method',
                        'label': 'Explain that usability testing finds 85% of issues with 5 users (cite Nielsen/Landauer) and show the saturation curve',
                        'label_ar': 'اشرح أن اختبار قابلية الاستخدام يجد 85% من المشاكل مع 5 مستخدمين (استشهد بنيلسن/لانداور) واعرض منحنى التشبع',
                        'description': 'Research-backed defense, establishes credibility, may sound academic',
                    },
                    {
                        'id': 'video_evidence',
                        'label': 'Show a 3-minute highlight reel of real users struggling — let the evidence speak for itself',
                        'label_ar': 'اعرض مقطع فيديو 3 دقائق لمستخدمين حقيقيين يعانون — دع الدليل يتحدث عن نفسه',
                        'description': 'Emotionally compelling, hard to argue with video of real users, risks cherry-picking perception',
                    },
                    {
                        'id': 'business_framing',
                        'label': 'Frame findings in business terms: "7 of 10 users failed at checkout — if this reflects even 5% of real traffic, that is $X in lost revenue"',
                        'label_ar': 'أطّر النتائج بمصطلحات تجارية: "7 من 10 مستخدمين فشلوا عند الدفع — إذا عكس هذا حتى 5% من حركة المرور الفعلية فهذا $X إيرادات مفقودة"',
                        'description': 'Speaks the language of executives, requires revenue data you may not have precisely',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # accessibility-fundamentals
    # ------------------------------------------------------------------
    def _accessibility_fundamentals(self):
        return [
            {
                'phase_id': 'a11y_situation',
                'title': 'Accessibility Wake-Up Call',
                'title_ar': 'جرس إنذار إمكانية الوصول',
                'order': 0,
                'narrative_prompt': (
                    'Your company receives a legal complaint: a visually impaired user cannot complete a purchase on your e-commerce site '
                    'because the checkout form is not screen-reader accessible. The CEO asks: "Is our entire site like this?" '
                    'You run an automated scan and find 847 accessibility violations across 120 pages. '
                    'The team has never considered accessibility. Where do you start?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'legal_first',
                        'label': 'Fix the checkout flow immediately to resolve the legal complaint, then create a broader remediation plan',
                        'label_ar': 'أصلح تدفق الدفع فورا لحل الشكوى القانونية ثم أنشئ خطة إصلاح أوسع',
                        'description': 'Addresses the urgent risk, does not fix the systemic problem',
                    },
                    {
                        'id': 'education_first',
                        'label': 'Run an accessibility awareness workshop for the entire product team before making any fixes',
                        'label_ar': 'أقم ورشة عمل توعية بإمكانية الوصول لفريق المنتج بأكمله قبل إجراء أي إصلاحات',
                        'description': 'Builds lasting capability, but delayed action on the legal issue is risky',
                    },
                    {
                        'id': 'parallel_track',
                        'label': 'Fix checkout in parallel with training: developers fix the form this sprint while you plan a company-wide accessibility program',
                        'label_ar': 'أصلح الدفع بالتوازي مع التدريب: يصلح المطورون النموذج هذا السبرينت بينما تخطط لبرنامج إمكانية وصول على مستوى الشركة',
                        'description': 'Handles urgency and systemic change simultaneously, requires clear priorities and resources',
                    },
                ],
                'transitions': {
                    'legal_first': 'a11y_investigation',
                    'education_first': 'a11y_investigation',
                    'parallel_track': 'a11y_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'a11y_investigation',
                'title': 'Understanding User Needs',
                'title_ar': 'فهم احتياجات المستخدمين',
                'order': 1,
                'narrative_prompt': (
                    'You realize your team has never observed how people with disabilities actually use the web. '
                    'Automated tools caught 847 code violations, but they only detect 30% of real accessibility barriers. '
                    'You have budget for user research. You want the team to develop genuine empathy, not just WCAG compliance.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'user_sessions',
                        'label': 'Recruit 5 users with different disabilities (blind, low vision, motor, cognitive, deaf) and observe them using your site',
                        'label_ar': 'استقطب 5 مستخدمين بإعاقات مختلفة (كفيف وضعف بصر وحركي وإدراكي وأصم) وراقبهم يستخدمون موقعك',
                        'description': 'Transformative learning experience for the team, logistics and recruitment are challenging',
                    },
                    {
                        'id': 'assistive_tech_lab',
                        'label': 'Set up an assistive technology lab: screen readers, switch devices, and magnifiers for the team to try themselves',
                        'label_ar': 'أعد مختبر تقنيات مساعدة: قارئات شاشة وأجهزة تبديل ومكبرات ليجربها الفريق بأنفسهم',
                        'description': 'First-hand experience builds lasting empathy, but team experience is simulated not real',
                    },
                    {
                        'id': 'expert_audit',
                        'label': 'Hire an accessibility consultant with a disability to audit the site and present findings to the team',
                        'label_ar': 'وظف مستشار إمكانية وصول من ذوي الإعاقة لتدقيق الموقع وعرض النتائج على الفريق',
                        'description': 'Expert perspective, authentic voice, but the team observes rather than experiences',
                    },
                ],
                'transitions': {
                    'user_sessions': 'a11y_decision',
                    'assistive_tech_lab': 'a11y_decision',
                    'expert_audit': 'a11y_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'a11y_decision',
                'title': 'Choosing a Compliance Standard',
                'title_ar': 'اختيار معيار الامتثال',
                'order': 2,
                'narrative_prompt': (
                    'The legal team asks: "What standard should we comply with?" Options are WCAG 2.1 Level A (minimum), '
                    'Level AA (recommended), or Level AAA (gold standard). Your market includes government clients who require AA. '
                    'AAA would add significant design constraints. The CTO wants to know the cost and timeline for each level.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'target_aa',
                        'label': 'Target WCAG 2.1 AA: it covers the legal requirement, government client needs, and is the industry standard',
                        'label_ar': 'استهدف WCAG 2.1 AA: يغطي المتطلبات القانونية واحتياجات العملاء الحكوميين وهو معيار الصناعة',
                        'description': 'Pragmatic target, achievable with effort, covers most user needs',
                    },
                    {
                        'id': 'progressive_levels',
                        'label': 'Start with Level A this quarter, reach AA by end of year, and adopt select AAA criteria where they add clear value',
                        'label_ar': 'ابدأ بالمستوى A هذا الربع وصل AA بنهاية العام واعتمد معايير AAA مختارة حيث تضيف قيمة واضحة',
                        'description': 'Incremental progress, clear milestones, may lose momentum after A is achieved',
                    },
                    {
                        'id': 'beyond_wcag',
                        'label': 'Target AA compliance plus go beyond WCAG: include cognitive accessibility, plain language, and neurodivergent-friendly design',
                        'label_ar': 'استهدف امتثال AA مع تجاوز WCAG: شمل إمكانية الوصول الإدراكية واللغة البسيطة والتصميم الملائم للتنوع العصبي',
                        'description': 'Most inclusive approach, exceeds legal requirements, positions the company as a leader',
                    },
                ],
                'transitions': {
                    'target_aa': 'a11y_execution',
                    'progressive_levels': 'a11y_execution',
                    'beyond_wcag': 'a11y_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'a11y_execution',
                'title': 'Integrating Accessibility into the Workflow',
                'title_ar': 'دمج إمكانية الوصول في سير العمل',
                'order': 3,
                'narrative_prompt': (
                    'You have a standard and a remediation plan. But accessibility treated as a one-time project will degrade as '
                    'new features ship without consideration. 60% of the 847 violations were introduced in the last 6 months of development. '
                    'You need to embed accessibility into the daily workflow so it is not an afterthought.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'shift_left',
                        'label': 'Shift left: add accessibility acceptance criteria to every user story, review in design critiques, and test in QA',
                        'label_ar': 'انقل لليسار: أضف معايير قبول إمكانية الوصول لكل قصة مستخدم وراجع في نقد التصميم واختبر في QA',
                        'description': 'Catches issues at every stage, requires training all roles, adds to sprint ceremonies',
                    },
                    {
                        'id': 'automated_gates',
                        'label': 'Add automated accessibility checks to CI/CD: axe-core in unit tests, Lighthouse in PR checks, block deploy on regressions',
                        'label_ar': 'أضف فحوصات إمكانية وصول آلية لـ CI/CD: axe-core في اختبارات الوحدة وLighthouse في فحوصات PR وامنع النشر عند التراجع',
                        'description': 'Catches regressions automatically, only covers the 30% that tools can detect',
                    },
                    {
                        'id': 'a11y_champions',
                        'label': 'Create an accessibility champions program: train one person per team to be the local expert and reviewer',
                        'label_ar': 'أنشئ برنامج أبطال إمكانية الوصول: درب شخصا واحدا لكل فريق ليكون الخبير والمراجع المحلي',
                        'description': 'Distributes knowledge, scales with the organization, depends on champion engagement',
                    },
                ],
                'transitions': {
                    'shift_left': 'a11y_outcome',
                    'automated_gates': 'a11y_outcome',
                    'a11y_champions': 'a11y_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'a11y_outcome',
                'title': 'Measuring Accessibility Progress',
                'title_ar': 'قياس تقدم إمكانية الوصول',
                'order': 4,
                'narrative_prompt': (
                    'Six months in: automated violations dropped from 847 to 120. The checkout flow passes AA. '
                    'But a user with a motor disability reports they still cannot complete a complex filter interaction '
                    'that requires precise drag-and-drop. Automated tools never flagged this. '
                    'You need to decide how to measure real accessibility progress beyond automated scores.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'regular_user_testing',
                        'label': 'Establish quarterly usability testing with users with disabilities as an ongoing program, not a one-off',
                        'label_ar': 'أسس اختبار قابلية استخدام ربع سنوي مع مستخدمين من ذوي الإعاقة كبرنامج مستمر وليس مرة واحدة',
                        'description': 'Real users find real barriers, ongoing commitment, strong signal quality',
                    },
                    {
                        'id': 'task_success_metrics',
                        'label': 'Define accessibility-specific KPIs: task completion rate by assistive technology type, time-on-task ratios, and support ticket categories',
                        'label_ar': 'حدد مؤشرات أداء خاصة بإمكانية الوصول: معدل إكمال المهام حسب نوع التقنية المساعدة ونسب الوقت وفئات تذاكر الدعم',
                        'description': 'Quantitative tracking of real outcomes, requires analytics instrumentation',
                    },
                    {
                        'id': 'vpat_maturity',
                        'label': 'Create and publish a VPAT (Voluntary Product Accessibility Template) and commit to updating it annually',
                        'label_ar': 'أنشئ وانشر قالب إمكانية الوصول الطوعي VPAT والتزم بتحديثه سنويا',
                        'description': 'Industry-standard documentation, builds trust with government clients, formal accountability',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # accessibility-audit
    # ------------------------------------------------------------------
    def _accessibility_audit(self):
        return [
            {
                'phase_id': 'audit_situation',
                'title': 'Audit Scope Definition',
                'title_ar': 'تحديد نطاق التدقيق',
                'order': 0,
                'narrative_prompt': (
                    'A government agency wants to procure your SaaS platform but requires a WCAG 2.1 AA accessibility audit report first. '
                    'The platform has 85 distinct page templates and 200+ interactive components. '
                    'A full manual audit of everything would take 3 months and cost $80K. '
                    'The deal closes in 6 weeks. You need to scope the audit strategically.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'critical_paths',
                        'label': 'Audit only the 12 critical user paths (signup, login, core workflows, settings) that cover 80% of usage',
                        'label_ar': 'دقق فقط 12 مسارا حرجا للمستخدم (التسجيل والدخول وسير العمل الأساسي والإعدادات) تغطي 80% من الاستخدام',
                        'description': 'Focused and achievable in 6 weeks, honestly communicates partial coverage',
                    },
                    {
                        'id': 'component_audit',
                        'label': 'Audit the design system components: if the 45 shared components are accessible, pages built from them likely are too',
                        'label_ar': 'دقق مكونات نظام التصميم: إذا كانت 45 مكونا مشتركا متاحة فالصفحات المبنية منها على الأرجح كذلك',
                        'description': 'Efficient leverage, catches systemic issues, misses page-level composition problems',
                    },
                    {
                        'id': 'automated_plus_sample',
                        'label': 'Run automated scans on all 85 templates plus deep manual audit on a representative sample of 20 pages',
                        'label_ar': 'أجرِ مسحا آليا على 85 قالبا جميعها مع تدقيق يدوي عميق على عينة تمثيلية من 20 صفحة',
                        'description': 'Broad automated coverage plus deep manual quality, requires clear sampling methodology',
                    },
                ],
                'transitions': {
                    'critical_paths': 'audit_investigation',
                    'component_audit': 'audit_investigation',
                    'automated_plus_sample': 'audit_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'audit_investigation',
                'title': 'Audit Methodology Selection',
                'title_ar': 'اختيار منهجية التدقيق',
                'order': 1,
                'narrative_prompt': (
                    'You need to choose the audit methodology. The automated tool (axe-core) found 340 issues in the first scan. '
                    'But automated tools miss keyboard traps, logical reading order, meaningful alt text quality, '
                    'and many cognitive accessibility barriers. You have 2 auditors available for 4 weeks.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'wcag_criterion_walk',
                        'label': 'Walk through every WCAG 2.1 AA success criterion for each page: systematic, thorough, slow',
                        'label_ar': 'امشِ عبر كل معيار نجاح WCAG 2.1 AA لكل صفحة: منهجي وشامل وبطيء',
                        'description': 'Most thorough coverage, very time-consuming, ensures nothing is missed',
                    },
                    {
                        'id': 'task_based_audit',
                        'label': 'Audit along user task flows using screen reader, keyboard-only, and zoom to 200% for each critical path',
                        'label_ar': 'دقق على طول تدفقات مهام المستخدم باستخدام قارئ الشاشة ولوحة المفاتيح فقط والتكبير 200% لكل مسار حرج',
                        'description': 'Tests real user experience, catches interaction issues automated tools miss, may skip static content',
                    },
                    {
                        'id': 'hybrid_methodology',
                        'label': 'Automated scan first to fix quick wins, then manual audit focusing on the 25 criteria most often failed',
                        'label_ar': 'مسح آلي أولا لإصلاح المكاسب السريعة ثم تدقيق يدوي يركز على 25 معيارا الأكثر فشلا',
                        'description': 'Efficient prioritization, risk of missing uncommon but critical issues',
                    },
                ],
                'transitions': {
                    'wcag_criterion_walk': 'audit_decision',
                    'task_based_audit': 'audit_decision',
                    'hybrid_methodology': 'audit_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'audit_decision',
                'title': 'Handling Ambiguous Findings',
                'title_ar': 'التعامل مع النتائج الغامضة',
                'order': 2,
                'narrative_prompt': (
                    'During the audit, you encounter ambiguous cases. A complex data table uses ARIA roles that work in NVDA on Chrome '
                    'but fail in VoiceOver on Safari. An icon button has a tooltip for its label, which works for sighted keyboard users '
                    'but is invisible to screen readers. The WCAG guideline is technically met in some configurations but not others. '
                    'How do you report these edge cases?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'strictest_interpretation',
                        'label': 'Apply the strictest interpretation: if it fails on ANY major screen reader and browser combination, report it as a failure',
                        'label_ar': 'طبق التفسير الأكثر صرامة: إذا فشل على أي مجموعة رئيسية من قارئ الشاشة والمتصفح أبلغ عنه كفشل',
                        'description': 'Most conservative and user-protective, may overcount issues',
                    },
                    {
                        'id': 'matrix_reporting',
                        'label': 'Create a compatibility matrix: report pass/fail per screen reader and browser combination with clear context',
                        'label_ar': 'أنشئ مصفوفة توافق: أبلغ عن نجاح/فشل لكل مجموعة قارئ شاشة ومتصفح مع سياق واضح',
                        'description': 'Transparent and nuanced, gives developers specific targets to fix',
                    },
                    {
                        'id': 'user_impact_rating',
                        'label': 'Rate by user impact: if most users with disabilities can complete the task, note the issue but do not flag as critical',
                        'label_ar': 'قيّم حسب تأثير المستخدم: إذا استطاع معظم المستخدمين ذوي الإعاقة إكمال المهمة سجل المشكلة لكن لا تصنفها كحرجة',
                        'description': 'Pragmatic prioritization, risk of dismissing barriers for minority assistive tech users',
                    },
                ],
                'transitions': {
                    'strictest_interpretation': 'audit_execution',
                    'matrix_reporting': 'audit_execution',
                    'user_impact_rating': 'audit_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'audit_execution',
                'title': 'Remediation Prioritization',
                'title_ar': 'ترتيب أولويات الإصلاح',
                'order': 3,
                'narrative_prompt': (
                    'The audit report identifies 89 issues: 12 critical, 34 major, 28 minor, and 15 best-practice recommendations. '
                    'The development team has capacity for about 40 fixes in the 4 weeks before the deal deadline. '
                    'The sales team pressures you to mark more issues as "minor" to make the report look better. '
                    'You need to create an honest and strategic remediation plan.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'critical_major_first',
                        'label': 'Fix all 12 critical and as many major issues as possible (target 28 of 34), present the minor issues as a roadmap',
                        'label_ar': 'أصلح 12 مشكلة حرجة وأكبر عدد ممكن من المشاكل الكبرى (استهدف 28 من 34) وقدم المشاكل الصغيرة كخارطة طريق',
                        'description': 'Honest prioritization, demonstrates commitment with a clear remediation timeline',
                    },
                    {
                        'id': 'impact_sorted',
                        'label': 'Sort all 89 issues by user impact regardless of severity label and fix the top 40 highest-impact items',
                        'label_ar': 'رتب 89 مشكلة حسب تأثير المستخدم بغض النظر عن تصنيف الشدة وأصلح أعلى 40 عنصرا تأثيرا',
                        'description': 'Maximizes user benefit per fix, some critical-labeled issues may be deprioritized',
                    },
                    {
                        'id': 'component_leverage',
                        'label': 'Fix issues in shared components first: fixing 1 component can resolve the same issue across 15 pages',
                        'label_ar': 'أصلح المشاكل في المكونات المشتركة أولا: إصلاح مكون واحد يمكن أن يحل نفس المشكلة عبر 15 صفحة',
                        'description': 'Maximum leverage per fix, requires understanding component reuse patterns',
                    },
                ],
                'transitions': {
                    'critical_major_first': 'audit_outcome',
                    'impact_sorted': 'audit_outcome',
                    'component_leverage': 'audit_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'audit_outcome',
                'title': 'Audit Report and Ongoing Commitment',
                'title_ar': 'تقرير التدقيق والالتزام المستمر',
                'order': 4,
                'narrative_prompt': (
                    'The remediation sprint is complete. 46 issues fixed: all 12 critical, 24 of 34 major, and 10 quick minor fixes. '
                    'You need to write the final audit report for the government client. '
                    'The sales team wants a "clean bill of health." The remaining 43 issues are real. '
                    'How do you present the report honestly while supporting the deal?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'transparent_vpat',
                        'label': 'Write a VPAT with honest status per criterion (Supports / Partially Supports / Does Not Support) plus the remediation roadmap',
                        'label_ar': 'اكتب VPAT بحالة صادقة لكل معيار (يدعم / يدعم جزئيا / لا يدعم) مع خارطة طريق الإصلاح',
                        'description': 'Honest and professional, government clients appreciate transparency, competitive differentiator',
                    },
                    {
                        'id': 'progress_narrative',
                        'label': 'Frame as a progress story: "We went from 847 issues to 43, with zero critical issues remaining, and here is our timeline for full compliance"',
                        'label_ar': 'أطّر كقصة تقدم: "انتقلنا من 847 مشكلة إلى 43 مع صفر مشاكل حرجة متبقية وإليكم جدولنا الزمني للامتثال الكامل"',
                        'description': 'Compelling narrative of commitment, still honest about gaps, shows momentum',
                    },
                    {
                        'id': 'third_party_validation',
                        'label': 'Hire a third-party accessibility firm to validate your fixes and issue an independent compliance statement',
                        'label_ar': 'وظف شركة إمكانية وصول خارجية للتحقق من إصلاحاتك وإصدار بيان امتثال مستقل',
                        'description': 'Strongest credibility, additional cost and 1-2 weeks, independent verification carries weight',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # inclusive-design-strategy
    # ------------------------------------------------------------------
    def _inclusive_design_strategy(self):
        return [
            {
                'phase_id': 'ids_situation',
                'title': 'Inclusive Design Mandate',
                'title_ar': 'تفويض التصميم الشامل',
                'order': 0,
                'narrative_prompt': (
                    'Your company is expanding from North America to the Middle East, South Asia, and Sub-Saharan Africa. '
                    'The product was designed for English-speaking users on high-speed connections with large screens. '
                    'New market research shows: 70% of target users are mobile-only, 40% have intermittent connectivity, '
                    '30% are non-native English speakers, and 15% have low literacy levels. '
                    'The VP of International asks you to create an inclusive design strategy.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'research_first',
                        'label': 'Spend 4 weeks doing contextual research in target markets: observe real users in their real environments',
                        'label_ar': 'اقضِ 4 أسابيع في بحث سياقي في الأسواق المستهدفة: راقب المستخدمين الحقيقيين في بيئاتهم الحقيقية',
                        'description': 'Deep understanding of real constraints, high travel cost, critical for getting it right',
                    },
                    {
                        'id': 'principles_framework',
                        'label': 'Define inclusive design principles first: document the constraints and create a design framework before touching the product',
                        'label_ar': 'حدد مبادئ التصميم الشامل أولا: وثق القيود وأنشئ إطار تصميم قبل لمس المنتج',
                        'description': 'Strategic foundation, ensures consistency, but may be based on assumptions without field research',
                    },
                    {
                        'id': 'pilot_market',
                        'label': 'Pick one pilot market, adapt the product for it, learn from the experience, then expand to other markets',
                        'label_ar': 'اختر سوقا تجريبيا واحدا وكيف المنتج له وتعلم من التجربة ثم توسع لأسواق أخرى',
                        'description': 'Focused learning, faster to ship, risk of over-fitting to one market',
                    },
                ],
                'transitions': {
                    'research_first': 'ids_investigation',
                    'principles_framework': 'ids_investigation',
                    'pilot_market': 'ids_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'ids_investigation',
                'title': 'Identifying Exclusion Patterns',
                'title_ar': 'تحديد أنماط الإقصاء',
                'order': 1,
                'narrative_prompt': (
                    'Your research reveals specific exclusion patterns in the current product: '
                    'the onboarding form requires a street address (many users have no formal address), '
                    'payment only accepts credit cards (most target users use mobile money), '
                    'content assumes Western cultural references, and the UI breaks on low-end Android devices with small screens. '
                    'Each exclusion loses a segment of potential users.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'exclusion_matrix',
                        'label': 'Build an exclusion matrix: map each feature against user constraints (connectivity, literacy, device, cultural, economic)',
                        'label_ar': 'أنشئ مصفوفة إقصاء: اربط كل ميزة بقيود المستخدمين (الاتصال والقراءة والجهاز والثقافة والاقتصاد)',
                        'description': 'Systematic identification of every exclusion point, comprehensive but time-consuming',
                    },
                    {
                        'id': 'persona_spectrum',
                        'label': 'Create a persona spectrum: for each capability (vision, motor, cognitive, connectivity) show the range from full to none',
                        'label_ar': 'أنشئ طيف شخصيات: لكل قدرة (البصر والحركة والإدراك والاتصال) اعرض النطاق من كامل إلى معدوم',
                        'description': 'Shows that inclusion is a spectrum not a binary, makes the case for universal design',
                    },
                    {
                        'id': 'impact_sizing',
                        'label': 'Size the impact: calculate how many potential users each exclusion blocks and estimate the revenue at stake',
                        'label_ar': 'قدّر التأثير: احسب عدد المستخدمين المحتملين الذين يحظرهم كل إقصاء وقدّر الإيرادات المعرضة للخطر',
                        'description': 'Business case for inclusion, speaks to executives, may reduce inclusion to a profit argument',
                    },
                ],
                'transitions': {
                    'exclusion_matrix': 'ids_decision',
                    'persona_spectrum': 'ids_decision',
                    'impact_sizing': 'ids_decision',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'ids_decision',
                'title': 'Design Strategy for Low-Resource Environments',
                'title_ar': 'استراتيجية التصميم لبيئات الموارد المحدودة',
                'order': 2,
                'narrative_prompt': (
                    'The biggest technical challenge: 40% of target users have intermittent 2G/3G connectivity. '
                    'Your current app is 12MB initial load, requires constant server connection, and times out on slow networks. '
                    'Users in these markets often share devices and have data-limited plans. '
                    'You need a design and technical strategy for low-resource environments.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'offline_first',
                        'label': 'Design offline-first: core features work without connectivity, sync when connection is available',
                        'label_ar': 'صمم بأولوية عدم الاتصال: الميزات الأساسية تعمل بدون اتصال ومزامنة عند توفر الاتصال',
                        'description': 'Best user experience in low-connectivity, significant architecture change required',
                    },
                    {
                        'id': 'lite_version',
                        'label': 'Create a lite version: stripped-down PWA under 1MB that handles core tasks with minimal data usage',
                        'label_ar': 'أنشئ نسخة خفيفة: PWA مبسط تحت 1 ميجابايت يتعامل مع المهام الأساسية بأقل استخدام للبيانات',
                        'description': 'Separate product optimized for constraints, two products to maintain long-term',
                    },
                    {
                        'id': 'progressive_enhancement',
                        'label': 'Progressive enhancement: build a fast-loading core experience, layer richness for better connections',
                        'label_ar': 'التحسين التدريجي: أنشئ تجربة أساسية سريعة التحميل وأضف غنى للاتصالات الأفضل',
                        'description': 'One product that adapts, technically elegant, harder to test all degradation paths',
                    },
                ],
                'transitions': {
                    'offline_first': 'ids_execution',
                    'lite_version': 'ids_execution',
                    'progressive_enhancement': 'ids_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'ids_execution',
                'title': 'Cultural and Linguistic Adaptation',
                'title_ar': 'التكيف الثقافي واللغوي',
                'order': 3,
                'narrative_prompt': (
                    'Beyond technical constraints, the product needs cultural adaptation. Your current UI uses left-to-right layout only. '
                    'Illustrations show Western-centric scenarios. Colour meanings differ across cultures (red means danger in the West, '
                    'prosperity in East Asia, mourning in parts of Africa). Date formats, name structures, and form validation assumptions '
                    'are all Western-centric. The localization team asks: "How deep do we go?"'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'deep_localization',
                        'label': 'Full cultural adaptation: RTL layout, culturally appropriate imagery, local colour semantics, flexible name and address fields',
                        'label_ar': 'تكيف ثقافي كامل: تخطيط من اليمين لليسار وصور ملائمة ثقافيا ودلالات ألوان محلية وحقول اسم وعنوان مرنة',
                        'description': 'Most respectful and effective, significant design and engineering investment per market',
                    },
                    {
                        'id': 'universal_core',
                        'label': 'Design a culturally neutral core: abstract icons, minimal text in UI, configurable layouts, universal color meanings',
                        'label_ar': 'صمم نواة محايدة ثقافيا: أيقونات مجردة ونص قليل في الواجهة وتخطيطات قابلة للتكوين ومعاني ألوان عالمية',
                        'description': 'Scales to many markets, may feel generic and fail to connect with any specific culture',
                    },
                    {
                        'id': 'local_partners',
                        'label': 'Partner with local designers in each target market to co-create culturally appropriate adaptations',
                        'label_ar': 'تشارك مع مصممين محليين في كل سوق مستهدف لإنشاء تكييفات ملائمة ثقافيا بشكل مشترك',
                        'description': 'Authentic local insight, builds local relationships, coordination complexity increases',
                    },
                ],
                'transitions': {
                    'deep_localization': 'ids_outcome',
                    'universal_core': 'ids_outcome',
                    'local_partners': 'ids_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'ids_outcome',
                'title': 'Measuring Inclusion Impact',
                'title_ar': 'قياس تأثير الشمولية',
                'order': 4,
                'narrative_prompt': (
                    'The inclusive redesign launches in the first target market. Early results: sign-ups increased 340%, '
                    'but engagement after day 7 is only 12% (vs. 45% in North America). Users are signing up but not staying. '
                    'The lite version loads fast, but users report it "looks like a broken version of the real app." '
                    'Inclusion without quality creates a different kind of exclusion. How do you measure and iterate?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'equity_metrics',
                        'label': 'Define equity metrics: track engagement, satisfaction, and task success separately by market, device tier, and connectivity level',
                        'label_ar': 'حدد مقاييس المساواة: تتبع التفاعل والرضا ونجاح المهام بشكل منفصل حسب السوق ومستوى الجهاز والاتصال',
                        'description': 'Reveals disparities in experience quality, enables targeted improvements',
                    },
                    {
                        'id': 'local_research',
                        'label': 'Conduct in-market research: interview users who signed up but churned to understand what "quality" means to them',
                        'label_ar': 'أجرِ بحثا في السوق: قابل المستخدمين الذين سجلوا لكن غادروا لفهم ماذا تعني "الجودة" لهم',
                        'description': 'Direct insight into the gap between access and perceived value, essential for iteration',
                    },
                    {
                        'id': 'feature_parity_audit',
                        'label': 'Audit feature parity: ensure the lite version delivers equivalent value, not a degraded experience',
                        'label_ar': 'دقق تكافؤ الميزات: تأكد أن النسخة الخفيفة تقدم قيمة مكافئة وليست تجربة متدهورة',
                        'description': 'Addresses the "broken app" perception directly, may require significant engineering',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 20,
                'is_terminal': True,
            },
        ]
