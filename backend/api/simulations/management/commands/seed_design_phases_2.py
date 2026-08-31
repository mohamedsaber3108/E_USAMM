"""Seed phases for UI/UX Design batch 2: microinteractions-design, visual-hierarchy, color-systems-design, design-system-creation, usability-test-planning."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for UI/UX Design batch 2 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'microinteractions-design': self._microinteractions_design(),
            'visual-hierarchy': self._visual_hierarchy(),
            'color-systems-design': self._color_systems_design(),
            'design-system-creation': self._design_system_creation(),
            'usability-test-planning': self._usability_test_planning(),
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
    # microinteractions-design
    # ------------------------------------------------------------------
    def _microinteractions_design(self):
        return [
            {
                'phase_id': 'micro_situation',
                'title': 'Microinteraction Brief',
                'title_ar': 'ملخص التفاعلات الدقيقة',
                'order': 0,
                'narrative_prompt': (
                    'You are designing a task management app. User testing reveals that completing a task feels "anticlimactic" — '
                    'the checkbox simply turns grey. Competitors use satisfying animations and sounds. '
                    'The PM wants you to design microinteractions for key moments: task completion, list reordering, and deadline reminders. '
                    'You have one sprint to ship them all.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'audit_moments',
                        'label': 'Audit all interaction moments first: map every user trigger, rule, feedback, and loop in the app',
                        'label_ar': 'دقق جميع لحظات التفاعل أولا: ارسم كل محفز ومستخدم وقاعدة وتغذية راجعة وحلقة في التطبيق',
                        'description': 'Systematic approach, ensures consistency, but delays design work',
                    },
                    {
                        'id': 'focus_completion',
                        'label': 'Focus only on task completion first — it is the highest-frequency action and the biggest gap',
                        'label_ar': 'ركز فقط على إكمال المهمة أولا — هو الإجراء الأكثر تكرارا والفجوة الأكبر',
                        'description': 'Deep dive on the most impactful moment, ships one polished interaction fast',
                    },
                    {
                        'id': 'competitive_teardown',
                        'label': 'Record and analyze microinteractions from 5 top task apps to identify patterns that feel best',
                        'label_ar': 'سجل وحلل التفاعلات الدقيقة من 5 تطبيقات مهام رائدة لتحديد الأنماط الأفضل شعورا',
                        'description': 'Learn from proven patterns, risk of copying instead of innovating',
                    },
                ],
                'transitions': {
                    'audit_moments': 'micro_investigation',
                    'focus_completion': 'micro_investigation',
                    'competitive_teardown': 'micro_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'micro_investigation',
                'title': 'Designing the Feedback Loop',
                'title_ar': 'تصميم حلقة التغذية الراجعة',
                'order': 1,
                'narrative_prompt': (
                    'You are designing the task-completion microinteraction. Research shows the ideal feedback loop has four parts: '
                    'trigger (user taps checkbox), rules (what happens), feedback (visual/audio/haptic), and loops (does it repeat?). '
                    'The engineering team warns that complex animations cause jank on older Android devices. '
                    'You need to balance delight with performance.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'layered_feedback',
                        'label': 'Layered feedback: quick color change (instant), strikethrough animation (200ms), confetti burst (400ms)',
                        'label_ar': 'تغذية راجعة متدرجة: تغيير لون سريع (فوري) وشطب متحرك (200 مللي ثانية) وانفجار قصاصات (400 مللي ثانية)',
                        'description': 'Multi-sensory delight, progressive enhancement possible, needs performance tuning',
                    },
                    {
                        'id': 'subtle_motion',
                        'label': 'Subtle motion: smooth checkmark draw animation with a gentle haptic tap, no particles',
                        'label_ar': 'حركة خفيفة: رسم متحرك سلس لعلامة الصح مع نقرة لمسية لطيفة بدون جسيمات',
                        'description': 'Performant on all devices, elegant but may not feel celebratory enough',
                    },
                    {
                        'id': 'sound_first',
                        'label': 'Sound-first design: satisfying "ding" sound with simple visual confirmation and optional haptic',
                        'label_ar': 'تصميم يبدأ بالصوت: صوت "دينغ" مرضٍ مع تأكيد بصري بسيط واهتزاز اختياري',
                        'description': 'Memorable audio branding, problematic in quiet environments, needs mute toggle',
                    },
                ],
                'transitions': {
                    'layered_feedback': 'micro_decision',
                    'subtle_motion': 'micro_decision',
                    'sound_first': 'micro_decision',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'micro_decision',
                'title': 'Animation Timing and Easing',
                'title_ar': 'توقيت الحركة والتسارع',
                'order': 2,
                'narrative_prompt': (
                    'You prototype three timing variants for the completion animation. Version A is 150ms with ease-out (snappy). '
                    'Version B is 400ms with spring easing (bouncy). Version C is 600ms with ease-in-out (smooth). '
                    'Internal testing is split: designers prefer B, engineers prefer A, and the PM likes C. '
                    'You need to decide based on UX principles, not personal preference.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'perception_test',
                        'label': 'Run a quick perception test with 15 users: measure which version feels fastest AND most satisfying',
                        'label_ar': 'أجرِ اختبار إدراك سريع مع 15 مستخدما: قس أي نسخة تبدو الأسرع والأكثر إرضاء',
                        'description': 'Data-driven decision, perceived speed often differs from actual speed',
                    },
                    {
                        'id': 'context_adaptive',
                        'label': 'Make timing context-dependent: quick (150ms) for bulk actions, celebratory (400ms) for single completions',
                        'label_ar': 'اجعل التوقيت يعتمد على السياق: سريع (150 مللي ثانية) للإجراءات الجماعية واحتفالي (400 مللي ثانية) للإكمال المفرد',
                        'description': 'Best of both worlds, adds implementation complexity, smart design choice',
                    },
                    {
                        'id': 'follow_guidelines',
                        'label': 'Follow Material Design / HIG guidelines: 200-300ms for state changes, ease-out for exits',
                        'label_ar': 'اتبع إرشادات Material Design / HIG: 200-300 مللي ثانية لتغييرات الحالة وease-out للخروج',
                        'description': 'Platform-consistent, users already have muscle memory for these timings',
                    },
                ],
                'transitions': {
                    'perception_test': 'micro_execution',
                    'context_adaptive': 'micro_execution',
                    'follow_guidelines': 'micro_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'micro_execution',
                'title': 'Building the Motion Spec',
                'title_ar': 'بناء مواصفات الحركة',
                'order': 3,
                'narrative_prompt': (
                    'You need to hand off the microinteraction design to developers. Past handoffs failed because designers '
                    'described animations in words ("make it feel springy") and developers interpreted differently. '
                    'You need to create a spec that communicates intent precisely and can be implemented consistently.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'lottie_export',
                        'label': 'Export the animation as a Lottie file from After Effects: pixel-perfect, code-agnostic',
                        'label_ar': 'صدّر الحركة كملف Lottie من After Effects: دقة بكسل مثالية ومستقلة عن الكود',
                        'description': 'Exact reproduction of design intent, may need performance optimization per platform',
                    },
                    {
                        'id': 'token_spec',
                        'label': 'Create a motion token spec: duration, easing curve, scale values, and color keyframes as code-ready values',
                        'label_ar': 'أنشئ مواصفات رموز حركة: المدة ومنحنى التسارع وقيم المقياس والإطارات المفتاحية للألوان كقيم جاهزة للكود',
                        'description': 'Developers implement natively per platform, slight interpretation variation possible',
                    },
                    {
                        'id': 'interactive_prototype',
                        'label': 'Build an interactive prototype in Framer/Origami with real spring physics and share the parameter values',
                        'label_ar': 'أنشئ نموذجا أوليا تفاعليا في Framer/Origami بفيزياء نوابض حقيقية وشارك قيم المعاملات',
                        'description': 'Developers can feel the interaction and copy physics values, high fidelity',
                    },
                ],
                'transitions': {
                    'lottie_export': 'micro_outcome',
                    'token_spec': 'micro_outcome',
                    'interactive_prototype': 'micro_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'micro_outcome',
                'title': 'Measuring Delight Impact',
                'title_ar': 'قياس تأثير البهجة',
                'order': 4,
                'narrative_prompt': (
                    'The microinteractions ship. Qualitative feedback is positive: "It feels so good to check things off now." '
                    'But the PM asks: "How do we measure the business impact of delight?" Task completion rate did not change. '
                    'You need to justify the investment and plan the next round of microinteraction improvements.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'engagement_metrics',
                        'label': 'Track engagement metrics: session frequency, tasks completed per session, and return rate after 7 days',
                        'label_ar': 'تتبع مقاييس التفاعل: تكرار الجلسات والمهام المنجزة لكل جلسة ومعدل العودة بعد 7 أيام',
                        'description': 'Captures habitual behavior changes, but many confounds affect these metrics',
                    },
                    {
                        'id': 'nps_survey',
                        'label': 'Compare NPS scores before and after the update, plus add a "How does this app make you feel?" pulse survey',
                        'label_ar': 'قارن درجات NPS قبل التحديث وبعده مع إضافة استطلاع نبض "كيف يشعرك هذا التطبيق؟"',
                        'description': 'Direct measurement of sentiment, lagging indicator, survey fatigue risk',
                    },
                    {
                        'id': 'retention_cohort',
                        'label': 'Run a retention cohort analysis: compare 30-day retention of users exposed vs. not exposed to new animations',
                        'label_ar': 'أجرِ تحليل مجموعة الاحتفاظ: قارن احتفاظ 30 يوما للمستخدمين المعرضين مقابل غير المعرضين للحركات الجديدة',
                        'description': 'Strongest causal evidence, requires controlled rollout or feature flag',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 20,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # visual-hierarchy
    # ------------------------------------------------------------------
    def _visual_hierarchy(self):
        return [
            {
                'phase_id': 'vh_situation',
                'title': 'Visual Hierarchy Audit',
                'title_ar': 'تدقيق التسلسل البصري',
                'order': 0,
                'narrative_prompt': (
                    'A SaaS analytics dashboard has a critical problem: users miss important alerts because everything looks '
                    'equally important. The dashboard shows 12 metric cards, 3 charts, a notification panel, and action buttons. '
                    'Eye-tracking studies show users scan randomly with no consistent pattern. '
                    'You need to establish a clear visual hierarchy.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'user_priority',
                        'label': 'Interview 10 power users to rank which information they check first, second, and never',
                        'label_ar': 'قابل 10 مستخدمين متمرسين لترتيب المعلومات التي يتحققون منها أولا وثانيا وأبدا',
                        'description': 'User-defined hierarchy matches actual needs, but users may say one thing and do another',
                    },
                    {
                        'id': 'task_analysis',
                        'label': 'Analyze the top 5 tasks users perform on the dashboard and design hierarchy around task flow',
                        'label_ar': 'حلل أهم 5 مهام يؤديها المستخدمون على لوحة القيادة وصمم التسلسل حول تدفق المهام',
                        'description': 'Task-centered approach, ensures important actions are prominent',
                    },
                    {
                        'id': 'heatmap_study',
                        'label': 'Run a heatmap study on the current layout to understand existing attention patterns and gaps',
                        'label_ar': 'أجرِ دراسة خريطة حرارية على التخطيط الحالي لفهم أنماط الانتباه والفجوات القائمة',
                        'description': 'Objective data on current behavior, does not tell you the ideal state',
                    },
                ],
                'transitions': {
                    'user_priority': 'vh_investigation',
                    'task_analysis': 'vh_investigation',
                    'heatmap_study': 'vh_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'vh_investigation',
                'title': 'Hierarchy Principles Application',
                'title_ar': 'تطبيق مبادئ التسلسل',
                'order': 1,
                'narrative_prompt': (
                    'Analysis reveals 3 priority tiers: Tier 1 (critical alerts and key metric), Tier 2 (trend charts and secondary metrics), '
                    'Tier 3 (detailed tables and settings). Currently all tiers use the same font size, weight, and card elevation. '
                    'You need to apply visual hierarchy principles to create clear differentiation between tiers.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'size_contrast',
                        'label': 'Use dramatic size contrast: Tier 1 metrics at 48px, Tier 2 at 24px, Tier 3 at 14px with proportional cards',
                        'label_ar': 'استخدم تباين حجم حاد: مقاييس المستوى 1 بـ48 بكسل والمستوى 2 بـ24 بكسل والمستوى 3 بـ14 بكسل مع بطاقات متناسبة',
                        'description': 'Strongest visual differentiation, may waste space on large Tier 1 elements',
                    },
                    {
                        'id': 'color_weight',
                        'label': 'Use color saturation and font weight: Tier 1 in bold primary color, Tier 2 in medium grey, Tier 3 in light grey',
                        'label_ar': 'استخدم تشبع اللون وثقل الخط: المستوى 1 بلون أساسي غامق والمستوى 2 برمادي متوسط والمستوى 3 برمادي فاتح',
                        'description': 'Elegant differentiation, risk of Tier 3 becoming invisible',
                    },
                    {
                        'id': 'spatial_grouping',
                        'label': 'Use spatial layout: Tier 1 in a prominent hero section at top, Tier 2 in a grid below, Tier 3 in a collapsible panel',
                        'label_ar': 'استخدم التخطيط المكاني: المستوى 1 في قسم بارز بالأعلى والمستوى 2 في شبكة أدناه والمستوى 3 في لوحة قابلة للطي',
                        'description': 'Position-based hierarchy leverages natural F-pattern scanning, major layout change',
                    },
                ],
                'transitions': {
                    'size_contrast': 'vh_decision',
                    'color_weight': 'vh_decision',
                    'spatial_grouping': 'vh_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'vh_decision',
                'title': 'Alert System Redesign',
                'title_ar': 'إعادة تصميم نظام التنبيهات',
                'order': 2,
                'narrative_prompt': (
                    'The critical alerts are now visually prominent, but a new problem surfaces: when multiple alerts fire simultaneously, '
                    'users experience "alert fatigue" and start ignoring all of them. Last month, 40% of critical alerts were never acknowledged. '
                    'You need to redesign the alert hierarchy so the most urgent alerts always cut through the noise.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'severity_tiers',
                        'label': 'Create 3 severity tiers with distinct visual treatments: critical (red pulse + sound), warning (amber badge), info (grey dot)',
                        'label_ar': 'أنشئ 3 مستويات شدة بمعاملات بصرية مميزة: حرج (نبض أحمر + صوت) وتحذير (شارة كهرمانية) ومعلومات (نقطة رمادية)',
                        'description': 'Clear visual language for urgency, requires careful threshold calibration',
                    },
                    {
                        'id': 'smart_aggregation',
                        'label': 'Aggregate related alerts into a single summary card with expandable details and show count badges',
                        'label_ar': 'اجمع التنبيهات المرتبطة في بطاقة ملخص واحدة مع تفاصيل قابلة للتوسيع وعرض شارات العدد',
                        'description': 'Reduces visual clutter, risk of hiding urgent items inside an aggregate',
                    },
                    {
                        'id': 'progressive_escalation',
                        'label': 'Progressive escalation: alerts start subtle and become more prominent if unacknowledged after 5, 15, 30 minutes',
                        'label_ar': 'تصعيد تدريجي: تبدأ التنبيهات خفيفة وتصبح أكثر بروزا إذا لم يتم الاعتراف بها بعد 5 و15 و30 دقيقة',
                        'description': 'Respects user attention initially, escalates only when needed, novel pattern',
                    },
                ],
                'transitions': {
                    'severity_tiers': 'vh_execution',
                    'smart_aggregation': 'vh_execution',
                    'progressive_escalation': 'vh_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'vh_execution',
                'title': 'Responsive Hierarchy Adaptation',
                'title_ar': 'تكييف التسلسل للاستجابة',
                'order': 3,
                'narrative_prompt': (
                    'The desktop hierarchy works well. But 45% of users access the dashboard on tablets and phones. '
                    'On mobile, the carefully designed spatial hierarchy collapses into a vertical scroll. '
                    'Tier 1, Tier 2, and Tier 3 become a long list where everything looks equally important again. '
                    'You need to maintain the hierarchy across breakpoints.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'mobile_first_redesign',
                        'label': 'Design a separate mobile layout: show only Tier 1 by default with a "See More" button for lower tiers',
                        'label_ar': 'صمم تخطيطا منفصلا للهاتف: اعرض المستوى 1 فقط افتراضيا مع زر "عرض المزيد" للمستويات الأدنى',
                        'description': 'Optimal mobile experience, two layouts to maintain, content parity concerns',
                    },
                    {
                        'id': 'sticky_hero',
                        'label': 'Make Tier 1 a sticky header that stays visible while scrolling through Tier 2 and 3 content',
                        'label_ar': 'اجعل المستوى 1 رأسا ثابتا يبقى مرئيا أثناء التمرير خلال محتوى المستوى 2 و3',
                        'description': 'Ensures critical info is always visible, reduces screen space for other content',
                    },
                    {
                        'id': 'tab_pattern',
                        'label': 'Use tabs or a bottom sheet to separate tiers on mobile: "Overview" (Tier 1) / "Details" (Tier 2) / "Advanced" (Tier 3)',
                        'label_ar': 'استخدم تبويبات أو ورقة سفلية لفصل المستويات على الهاتف: "نظرة عامة" (المستوى 1) / "تفاصيل" (المستوى 2) / "متقدم" (المستوى 3)',
                        'description': 'Clear separation, familiar pattern, but hides content behind taps',
                    },
                ],
                'transitions': {
                    'mobile_first_redesign': 'vh_outcome',
                    'sticky_hero': 'vh_outcome',
                    'tab_pattern': 'vh_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'vh_outcome',
                'title': 'Hierarchy Validation Results',
                'title_ar': 'نتائج التحقق من التسلسل',
                'order': 4,
                'narrative_prompt': (
                    'After the redesign launches, a new eye-tracking study shows users now follow a consistent F-pattern and '
                    'find critical alerts 3x faster. Alert acknowledgement rate improved from 60% to 89%. '
                    'But the Tier 3 section gets 40% less engagement than before. The data team says some Tier 3 insights '
                    'are actually valuable. How do you balance hierarchy clarity with content discoverability?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'contextual_promotion',
                        'label': 'Create a system that temporarily promotes Tier 3 items to Tier 2 when they become contextually relevant',
                        'label_ar': 'أنشئ نظاما يرقّي عناصر المستوى 3 مؤقتا إلى المستوى 2 عندما تصبح ذات صلة سياقية',
                        'description': 'Dynamic hierarchy adapts to context, complex to implement and maintain rules',
                    },
                    {
                        'id': 'weekly_digest',
                        'label': 'Add a weekly "Insights You Missed" digest that surfaces valuable Tier 3 content proactively',
                        'label_ar': 'أضف ملخصا أسبوعيا "رؤى فاتتك" يعرض محتوى المستوى 3 القيم بشكل استباقي',
                        'description': 'Non-intrusive discovery mechanism, does not change the dashboard hierarchy',
                    },
                    {
                        'id': 'accept_tradeoff',
                        'label': 'Accept the tradeoff: hierarchy means some things get less attention, and that is by design',
                        'label_ar': 'اقبل المقايضة: التسلسل يعني أن بعض الأشياء تحصل على اهتمام أقل وهذا حسب التصميم',
                        'description': 'Principled stance, the whole point of hierarchy is prioritization',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # color-systems-design
    # ------------------------------------------------------------------
    def _color_systems_design(self):
        return [
            {
                'phase_id': 'color_situation',
                'title': 'Color System Need Assessment',
                'title_ar': 'تقييم الحاجة لنظام ألوان',
                'order': 0,
                'narrative_prompt': (
                    'A growing fintech company has 4 products built by different teams. Each uses slightly different blues, '
                    'different error reds, and inconsistent neutral greys. Brand recognition across products is low. '
                    'You are tasked with creating a unified color system. The brand team insists on their "signature blue" (#1A56DB) '
                    'but it fails WCAG AA contrast on white backgrounds.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'audit_first',
                        'label': 'Audit every color used across all 4 products: catalog them, find overlaps and conflicts',
                        'label_ar': 'دقق كل لون مستخدم عبر المنتجات الأربعة: فهرسها واعثر على التداخلات والتعارضات',
                        'description': 'Complete picture of the current state, time-intensive but prevents surprises',
                    },
                    {
                        'id': 'principles_first',
                        'label': 'Define color principles first: accessibility requirements, semantic meaning, and brand expression goals',
                        'label_ar': 'حدد مبادئ الألوان أولا: متطلبات إمكانية الوصول والمعنى الدلالي وأهداف التعبير عن العلامة',
                        'description': 'Principles guide every decision, but without an audit you may miss practical constraints',
                    },
                    {
                        'id': 'contrast_fix',
                        'label': 'Fix the brand blue accessibility issue first — it blocks everything else and demonstrates your approach',
                        'label_ar': 'أصلح مشكلة إمكانية الوصول للون الأزرق للعلامة أولا — يعيق كل شيء آخر ويوضح نهجك',
                        'description': 'Quick win that builds trust with stakeholders, narrow focus may miss systemic issues',
                    },
                ],
                'transitions': {
                    'audit_first': 'color_investigation',
                    'principles_first': 'color_investigation',
                    'contrast_fix': 'color_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'color_investigation',
                'title': 'Palette Architecture',
                'title_ar': 'هندسة لوحة الألوان',
                'order': 1,
                'narrative_prompt': (
                    'You need to design the palette structure. The system must support: light and dark themes, '
                    'semantic colors (success, error, warning, info), data visualization with 8+ distinct series, '
                    'and brand expression. You have the signature blue as the anchor. '
                    'How do you generate a complete, harmonious, and accessible palette?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'perceptual_scale',
                        'label': 'Build a perceptually uniform scale: generate 10 shades per hue using OKLCH color space for consistent lightness steps',
                        'label_ar': 'أنشئ مقياسا إدراكيا موحدا: ولّد 10 درجات لكل صبغة باستخدام فضاء ألوان OKLCH لخطوات إضاءة متسقة',
                        'description': 'Mathematically consistent, modern approach, requires team education on OKLCH',
                    },
                    {
                        'id': 'semantic_tokens',
                        'label': 'Design semantic color tokens first (background, surface, text, border, interactive) then map colors to roles',
                        'label_ar': 'صمم رموز الألوان الدلالية أولا (الخلفية والسطح والنص والحدود والتفاعلي) ثم اربط الألوان بالأدوار',
                        'description': 'Token-first approach makes theming easy, abstracts raw values behind meaningful names',
                    },
                    {
                        'id': 'reference_system',
                        'label': 'Adopt a proven reference system (Radix Colors, Tailwind palette) and customize from there',
                        'label_ar': 'اعتمد نظاما مرجعيا مثبتا (Radix Colors أو لوحة Tailwind) وخصصه من هناك',
                        'description': 'Battle-tested foundations, faster to ship, less custom brand expression',
                    },
                ],
                'transitions': {
                    'perceptual_scale': 'color_decision',
                    'semantic_tokens': 'color_decision',
                    'reference_system': 'color_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'color_decision',
                'title': 'Dark Mode Strategy',
                'title_ar': 'استراتيجية الوضع الداكن',
                'order': 2,
                'narrative_prompt': (
                    'The product requires dark mode support. Naively inverting colors creates washed-out surfaces and vibrating text. '
                    'The brand blue that works on white backgrounds looks different on dark grey. '
                    'Data visualization colors that are distinct in light mode become indistinguishable in dark mode. '
                    'You need a dark mode strategy that maintains the brand identity and readability.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'dual_palette',
                        'label': 'Create a separate curated dark palette: hand-pick every color for dark surfaces instead of auto-mapping',
                        'label_ar': 'أنشئ لوحة ألوان داكنة منفصلة منسقة: اختر يدويا كل لون للأسطح الداكنة بدلا من الربط التلقائي',
                        'description': 'Highest quality results, doubles the maintenance burden',
                    },
                    {
                        'id': 'algorithmic_mapping',
                        'label': 'Use algorithmic mapping: swap lightness values in OKLCH (light 90 becomes dark 20) while preserving hue and chroma',
                        'label_ar': 'استخدم الربط الخوارزمي: بدل قيم الإضاءة في OKLCH (فاتح 90 يصبح داكن 20) مع الحفاظ على الصبغة والتشبع',
                        'description': 'Consistent and maintainable, may need manual tweaks for edge cases',
                    },
                    {
                        'id': 'semantic_swap',
                        'label': 'Use semantic tokens so dark mode only swaps the token values without touching component code',
                        'label_ar': 'استخدم الرموز الدلالية بحيث يبدل الوضع الداكن قيم الرموز فقط دون المساس بكود المكونات',
                        'description': 'Clean architecture, components are theme-agnostic, requires upfront token planning',
                    },
                ],
                'transitions': {
                    'dual_palette': 'color_execution',
                    'algorithmic_mapping': 'color_execution',
                    'semantic_swap': 'color_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'color_execution',
                'title': 'Accessibility Compliance',
                'title_ar': 'الامتثال لإمكانية الوصول',
                'order': 3,
                'narrative_prompt': (
                    'QA runs an accessibility audit on the new color system. Results: 4 color combinations fail WCAG AA (4.5:1) '
                    'for normal text, the error red is indistinguishable from the link color for color-blind users, '
                    'and the chart palette has 3 series that merge for deuteranopia. '
                    'Fixing these issues may require visible changes to the brand expression.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'adjust_lightness',
                        'label': 'Adjust lightness values to meet contrast ratios while keeping hue and brand feel intact',
                        'label_ar': 'اضبط قيم الإضاءة لتحقيق نسب التباين مع الحفاظ على الصبغة والشعور بالعلامة',
                        'description': 'Minimal visual change, maintains brand identity, may not fix color-blind issues',
                    },
                    {
                        'id': 'redundant_cues',
                        'label': 'Add redundant visual cues: icons for status colors, patterns for chart series, underlines for links',
                        'label_ar': 'أضف إشارات بصرية متكررة: أيقونات لألوان الحالة وأنماط لسلاسل المخططات وخطوط تحت الروابط',
                        'description': 'Does not rely on color alone, most inclusive approach, adds visual complexity',
                    },
                    {
                        'id': 'colorblind_safe_palette',
                        'label': 'Replace problematic colors with a colorblind-safe palette and run CVD simulation tests',
                        'label_ar': 'استبدل الألوان المشكلة بلوحة آمنة لعمى الألوان وأجرِ اختبارات محاكاة CVD',
                        'description': 'Direct fix for the specific problem, brand team may resist color changes',
                    },
                ],
                'transitions': {
                    'adjust_lightness': 'color_outcome',
                    'redundant_cues': 'color_outcome',
                    'colorblind_safe_palette': 'color_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'color_outcome',
                'title': 'Color System Rollout',
                'title_ar': 'نشر نظام الألوان',
                'order': 4,
                'narrative_prompt': (
                    'The color system is finalized and documented. Now it must be adopted across 4 products with 12 front-end developers. '
                    'Previous design system rollouts failed because developers hardcoded hex values instead of using tokens. '
                    'You need a rollout strategy that ensures consistent adoption and prevents drift.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'lint_enforcement',
                        'label': 'Add a Stylelint rule that flags raw hex/rgb values and requires design token usage in all CSS',
                        'label_ar': 'أضف قاعدة Stylelint تحدد قيم hex/rgb الخام وتتطلب استخدام رموز التصميم في جميع CSS',
                        'description': 'Automated enforcement, catches violations at PR time, no human overhead',
                    },
                    {
                        'id': 'gradual_migration',
                        'label': 'Migrate one product at a time with a designer embedded in each team for 2 weeks to guide adoption',
                        'label_ar': 'رحّل منتجا واحدا في كل مرة مع مصمم مدمج في كل فريق لمدة أسبوعين لتوجيه التبني',
                        'description': 'High-touch support, builds team capability, resource-intensive',
                    },
                    {
                        'id': 'token_package',
                        'label': 'Publish the color system as an npm package with auto-generated CSS custom properties and Figma sync',
                        'label_ar': 'انشر نظام الألوان كحزمة npm مع خصائص CSS مخصصة مولدة تلقائيا ومزامنة Figma',
                        'description': 'Single source of truth, version-controlled, easy to update across products',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # design-system-creation
    # ------------------------------------------------------------------
    def _design_system_creation(self):
        return [
            {
                'phase_id': 'ds_situation',
                'title': 'Design System Business Case',
                'title_ar': 'دراسة جدوى نظام التصميم',
                'order': 0,
                'narrative_prompt': (
                    'Your company has 3 product teams shipping independently. The same button component exists in 7 different styles. '
                    'A developer survey reveals 30% of front-end time is spent rebuilding components that already exist in other products. '
                    'You propose building a shared design system. The CTO asks: "How long until we see ROI, and what is the team cost?"'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'full_system',
                        'label': 'Propose a dedicated 3-person design system team with a 6-month roadmap to full component library',
                        'label_ar': 'اقترح فريق نظام تصميم مخصص من 3 أشخاص بخارطة طريق 6 أشهر لمكتبة مكونات كاملة',
                        'description': 'Comprehensive approach, high initial investment, strongest long-term ROI',
                    },
                    {
                        'id': 'federated',
                        'label': 'Propose a federated model: each team contributes components to a shared library with you as curator',
                        'label_ar': 'اقترح نموذجا فيدراليا: يساهم كل فريق بمكونات في مكتبة مشتركة وأنت كمنسق',
                        'description': 'Lower cost, distributed ownership, risk of inconsistency without strong governance',
                    },
                    {
                        'id': 'lean_start',
                        'label': 'Start lean: build only the 10 most-duplicated components as a proof of concept in 6 weeks',
                        'label_ar': 'ابدأ بأقل تكلفة: أنشئ فقط أكثر 10 مكونات مكررة كإثبات مفهوم في 6 أسابيع',
                        'description': 'Quick proof of value, builds momentum, may stall after initial components',
                    },
                ],
                'transitions': {
                    'full_system': 'ds_investigation',
                    'federated': 'ds_investigation',
                    'lean_start': 'ds_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'ds_investigation',
                'title': 'Component Inventory and Prioritization',
                'title_ar': 'جرد المكونات وترتيب الأولويات',
                'order': 1,
                'narrative_prompt': (
                    'You catalog 142 unique components across 3 products. Many are variants of the same thing: '
                    '7 button styles, 4 modal patterns, 3 form input designs. The teams are reluctant to adopt shared components '
                    'because "our product has unique needs." You need to decide what to standardize first and how to handle variation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'primitives_first',
                        'label': 'Start with design primitives: tokens for color, spacing, typography, and elevation that all teams use',
                        'label_ar': 'ابدأ بالبدائيات: رموز اللون والتباعد والطباعة والارتفاع التي تستخدمها جميع الفرق',
                        'description': 'Foundation that enables everything, low-controversy, no component adoption friction',
                    },
                    {
                        'id': 'high_frequency',
                        'label': 'Start with the 5 highest-frequency components: button, input, card, modal, and navigation',
                        'label_ar': 'ابدأ بأكثر 5 مكونات تكرارا: الزر والمدخل والبطاقة والنافذة المنبثقة والتنقل',
                        'description': 'Maximum impact per component, but requires resolving team disagreements on implementation',
                    },
                    {
                        'id': 'new_feature',
                        'label': 'Build the system for a new feature all 3 products need, so teams adopt it naturally alongside new work',
                        'label_ar': 'أنشئ النظام لميزة جديدة تحتاجها المنتجات الثلاثة ليتبناها الفرق طبيعيا مع العمل الجديد',
                        'description': 'Organic adoption, but new feature scope may not cover foundational components',
                    },
                ],
                'transitions': {
                    'primitives_first': 'ds_decision',
                    'high_frequency': 'ds_decision',
                    'new_feature': 'ds_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'ds_decision',
                'title': 'Component API Design',
                'title_ar': 'تصميم واجهة برمجة المكونات',
                'order': 2,
                'narrative_prompt': (
                    'You are designing the Button component API. Product A needs a button with an icon and loading state. '
                    'Product B needs a button that can be a link. Product C needs an async button that disables on click. '
                    'The risk: an overly flexible API becomes complex and hard to use. '
                    'An overly rigid API forces teams to hack around it.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'composition_pattern',
                        'label': 'Use a composition pattern: small primitives (ButtonBase, ButtonIcon, ButtonGroup) that compose into any variant',
                        'label_ar': 'استخدم نمط التكوين: بدائيات صغيرة (ButtonBase وButtonIcon وButtonGroup) تتركب في أي متغير',
                        'description': 'Maximum flexibility, requires teams to learn composition patterns, steeper learning curve',
                    },
                    {
                        'id': 'variant_props',
                        'label': 'Single Button with variant props: size, color, loading, icon, asChild — cover 90% of cases in one component',
                        'label_ar': 'زر واحد مع خصائص متغيرة: الحجم واللون والتحميل والأيقونة وasChild — غطِ 90% من الحالات في مكون واحد',
                        'description': 'Simple API, easy adoption, may bloat over time as edge cases accumulate',
                    },
                    {
                        'id': 'headless_approach',
                        'label': 'Build headless components with behavior hooks and let each team apply their own styling layer',
                        'label_ar': 'أنشئ مكونات بلا رأس مع خطافات سلوك ودع كل فريق يطبق طبقة التنسيق الخاصة به',
                        'description': 'Decouples behavior from style, teams keep visual autonomy, harder to enforce visual consistency',
                    },
                ],
                'transitions': {
                    'composition_pattern': 'ds_execution',
                    'variant_props': 'ds_execution',
                    'headless_approach': 'ds_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'ds_execution',
                'title': 'Documentation and Contribution Model',
                'title_ar': 'التوثيق ونموذج المساهمة',
                'order': 3,
                'narrative_prompt': (
                    'The first 10 components are built and working. Teams start using them but questions pile up: '
                    '"How do I customize the padding?" "Can I override the border radius?" "We need a variant not in the system." '
                    'Without good documentation and a contribution workflow, the system will fork. '
                    'You need to establish how teams consume and extend the system.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'storybook_docs',
                        'label': 'Build a Storybook site with interactive examples, prop tables, do/don\'t guidelines, and copy-paste code snippets',
                        'label_ar': 'أنشئ موقع Storybook بأمثلة تفاعلية وجداول خصائص وإرشادات افعل/لا تفعل ومقتطفات كود جاهزة للنسخ',
                        'description': 'Developer-friendly, interactive, becomes the single source of truth',
                    },
                    {
                        'id': 'figma_code_sync',
                        'label': 'Maintain design-code parity: Figma components with matching code components, auto-synced via CI',
                        'label_ar': 'حافظ على التوافق بين التصميم والكود: مكونات Figma مع مكونات كود مطابقة ومزامنة تلقائية عبر CI',
                        'description': 'Eliminates design-developer drift, requires tooling investment',
                    },
                    {
                        'id': 'rfc_process',
                        'label': 'Create an RFC process for new components: teams propose, community reviews, system team builds',
                        'label_ar': 'أنشئ عملية RFC للمكونات الجديدة: تقترح الفرق ويراجع المجتمع ويبني فريق النظام',
                        'description': 'Democratic governance, prevents bloat, but adds process overhead',
                    },
                ],
                'transitions': {
                    'storybook_docs': 'ds_outcome',
                    'figma_code_sync': 'ds_outcome',
                    'rfc_process': 'ds_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'ds_outcome',
                'title': 'Measuring System Health',
                'title_ar': 'قياس صحة النظام',
                'order': 4,
                'narrative_prompt': (
                    'Three months after launch, the design system has 28 components. Two teams adopted it fully, but one team '
                    'still uses custom components for 60% of their UI. Adoption is uneven. The CTO asks for a quarterly health report. '
                    'You need to measure whether the system is succeeding and identify what is blocking full adoption.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'coverage_metrics',
                        'label': 'Build an automated coverage dashboard: scan each product codebase for system-component vs. custom-component usage',
                        'label_ar': 'أنشئ لوحة تغطية آلية: امسح كل كود منتج لاستخدام مكونات النظام مقابل المكونات المخصصة',
                        'description': 'Objective data, visible to leadership, may feel punitive to the lagging team',
                    },
                    {
                        'id': 'developer_survey',
                        'label': 'Run a developer experience survey: satisfaction, pain points, missing components, documentation quality',
                        'label_ar': 'أجرِ استطلاع تجربة المطور: الرضا ونقاط الألم والمكونات المفقودة وجودة التوثيق',
                        'description': 'Qualitative insight into why adoption is low, identifies actionable improvements',
                    },
                    {
                        'id': 'pairing_sessions',
                        'label': 'Embed with the lagging team for a week to understand their blockers through pairing sessions',
                        'label_ar': 'اندمج مع الفريق المتأخر لأسبوع لفهم عوائقهم من خلال جلسات العمل المشترك',
                        'description': 'Highest empathy and understanding, time-intensive, builds trust with resistant team',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # usability-test-planning
    # ------------------------------------------------------------------
    def _usability_test_planning(self):
        return [
            {
                'phase_id': 'utp_situation',
                'title': 'Test Planning Brief',
                'title_ar': 'ملخص التخطيط للاختبار',
                'order': 0,
                'narrative_prompt': (
                    'Your team is about to launch a major redesign of the checkout flow for an e-commerce platform. '
                    'The new design reduces steps from 5 to 3 but introduces a single-page layout that is very different from the current flow. '
                    'The VP of Product wants usability testing before the launch in 3 weeks. '
                    'You need to plan the study: goals, participants, method, and timeline.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'comparative_test',
                        'label': 'Plan a comparative test: current checkout vs. new checkout with the same tasks to measure improvement',
                        'label_ar': 'خطط لاختبار مقارن: الدفع الحالي مقابل الجديد بنفس المهام لقياس التحسين',
                        'description': 'Clear before/after comparison, doubles the session time, strong evidence for stakeholders',
                    },
                    {
                        'id': 'task_based',
                        'label': 'Plan a task-based test on the new design only: 5 core tasks with success rate and time-on-task metrics',
                        'label_ar': 'خطط لاختبار مبني على المهام للتصميم الجديد فقط: 5 مهام أساسية بمعدل النجاح ووقت المهمة',
                        'description': 'Focused on finding issues in the new design, no baseline comparison',
                    },
                    {
                        'id': 'think_aloud',
                        'label': 'Plan exploratory think-aloud sessions: let users navigate the new checkout freely and narrate their thoughts',
                        'label_ar': 'خطط لجلسات التفكير بصوت عالٍ الاستكشافية: دع المستخدمين يتنقلون في الدفع الجديد بحرية ويروون أفكارهم',
                        'description': 'Rich qualitative insights, harder to quantify, reveals unexpected issues',
                    },
                ],
                'transitions': {
                    'comparative_test': 'utp_investigation',
                    'task_based': 'utp_investigation',
                    'think_aloud': 'utp_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'utp_investigation',
                'title': 'Participant Recruitment Strategy',
                'title_ar': 'استراتيجية استقطاب المشاركين',
                'order': 1,
                'narrative_prompt': (
                    'You need participants who represent your actual users. The platform serves both frequent buyers (3+ purchases/month) '
                    'and occasional buyers (1 purchase every few months). Your screener draft is ready. '
                    'The research budget covers 10 participants. You need to decide the mix and recruitment channel.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'balanced_mix',
                        'label': 'Recruit 5 frequent and 5 occasional buyers to compare behavior across segments',
                        'label_ar': 'استقطب 5 مشترين متكررين و5 عرضيين لمقارنة السلوك عبر الشرائح',
                        'description': 'Balanced representation, small sample per segment may not reach saturation',
                    },
                    {
                        'id': 'struggle_focus',
                        'label': 'Over-recruit occasional buyers (7 occasional, 3 frequent) since they are more likely to struggle',
                        'label_ar': 'زد استقطاب المشترين العرضيين (7 عرضيين و3 متكررين) لأنهم أكثر عرضة للصعوبة',
                        'description': 'Tests with the harder audience, frequent buyers will likely succeed regardless',
                    },
                    {
                        'id': 'panel_plus_intercept',
                        'label': 'Use a research panel for 7 participants and intercept 3 real users mid-session on the live site',
                        'label_ar': 'استخدم لوحة بحث لـ7 مشاركين واعترض 3 مستخدمين حقيقيين أثناء جلستهم على الموقع الحي',
                        'description': 'Mix of controlled and realistic contexts, intercepts are harder to schedule',
                    },
                ],
                'transitions': {
                    'balanced_mix': 'utp_decision',
                    'struggle_focus': 'utp_decision',
                    'panel_plus_intercept': 'utp_decision',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'utp_decision',
                'title': 'Task Scenario Design',
                'title_ar': 'تصميم سيناريوهات المهام',
                'order': 2,
                'narrative_prompt': (
                    'You need to write 5 task scenarios for the test. The PM wants you to test: adding to cart, applying a promo code, '
                    'changing shipping address, editing item quantity, and completing payment. '
                    'You know that overly prescriptive tasks ("Click the cart icon, then click checkout") test reading comprehension, not usability. '
                    'But too-vague tasks ("Buy something") give inconsistent data.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'goal_oriented',
                        'label': 'Write goal-oriented scenarios: "You found a gift for a friend. Complete the purchase and have it shipped to their address."',
                        'label_ar': 'اكتب سيناريوهات موجهة للهدف: "وجدت هدية لصديق. أكمل الشراء واشحنها إلى عنوانه."',
                        'description': 'Natural and realistic, tests the full flow, gives users freedom to navigate',
                    },
                    {
                        'id': 'structured_tasks',
                        'label': 'Write structured tasks with clear start and end: "Starting from this product page, complete checkout with the 10% off code SAVE10"',
                        'label_ar': 'اكتب مهاما منظمة ببداية ونهاية واضحة: "بدءا من صفحة المنتج هذه أكمل الدفع مع كود خصم SAVE10"',
                        'description': 'Measurable and comparable across participants, slightly artificial',
                    },
                    {
                        'id': 'escalating_difficulty',
                        'label': 'Start with a simple task to build confidence, then escalate to complex multi-step scenarios',
                        'label_ar': 'ابدأ بمهمة بسيطة لبناء الثقة ثم تصاعد إلى سيناريوهات معقدة متعددة الخطوات',
                        'description': 'Reduces participant anxiety, reveals where complexity causes failures',
                    },
                ],
                'transitions': {
                    'goal_oriented': 'utp_execution',
                    'structured_tasks': 'utp_execution',
                    'escalating_difficulty': 'utp_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'utp_execution',
                'title': 'Test Environment and Logistics',
                'title_ar': 'بيئة الاختبار واللوجستيات',
                'order': 3,
                'narrative_prompt': (
                    'You need to decide the test format. The team is distributed: designers in Cairo, developers in Riyadh, '
                    'the PM in Dubai. Participants are spread across 3 cities. The prototype is in Figma with limited interactivity. '
                    'Some checkout flows require real payment processing that the prototype cannot simulate. '
                    'You have 3 weeks until launch.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'remote_moderated',
                        'label': 'Remote moderated sessions via Zoom: screen share with the Figma prototype, record everything, stakeholders observe live',
                        'label_ar': 'جلسات معتدلة عن بعد عبر Zoom: مشاركة شاشة مع نموذج Figma وتسجيل كل شيء ومراقبة أصحاب المصلحة مباشرة',
                        'description': 'Flexible scheduling, stakeholders can observe, prototype limitations may cause false failures',
                    },
                    {
                        'id': 'staging_env',
                        'label': 'Test on a staging environment with real functionality: actual cart, payment sandbox, and real shipping forms',
                        'label_ar': 'اختبر على بيئة مرحلية بوظائف حقيقية: سلة فعلية وصندوق رمل دفع ونماذج شحن حقيقية',
                        'description': 'Most realistic, requires engineering to set up staging, 1 week of prep time',
                    },
                    {
                        'id': 'hybrid_approach',
                        'label': 'Use the Figma prototype for flow testing and a staging link for the payment step only',
                        'label_ar': 'استخدم نموذج Figma لاختبار التدفق ورابط المرحلة لخطوة الدفع فقط',
                        'description': 'Pragmatic compromise, two environments may confuse participants slightly',
                    },
                ],
                'transitions': {
                    'remote_moderated': 'utp_outcome',
                    'staging_env': 'utp_outcome',
                    'hybrid_approach': 'utp_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'utp_outcome',
                'title': 'Pilot Test and Plan Refinement',
                'title_ar': 'الاختبار التجريبي وتنقيح الخطة',
                'order': 4,
                'narrative_prompt': (
                    'You run a pilot session with an internal colleague. Issues surface: Task 3 is confusing because the prototype '
                    'does not have a way to change addresses. The session runs 75 minutes instead of the planned 60. '
                    'The screen recording software drops the audio twice. You have 2 days before real sessions begin. '
                    'How do you adapt the plan?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'cut_scope',
                        'label': 'Cut Task 3, tighten remaining tasks to 45 minutes, switch to a more reliable recording tool',
                        'label_ar': 'احذف المهمة 3 وشد المهام المتبقية إلى 45 دقيقة وانتقل لأداة تسجيل أكثر موثوقية',
                        'description': 'Practical adjustments, loses the address-change insight, de-risks technical issues',
                    },
                    {
                        'id': 'fix_prototype',
                        'label': 'Ask the developer to add the missing address-change flow to the prototype and re-test the pilot',
                        'label_ar': 'اطلب من المطور إضافة تدفق تغيير العنوان المفقود للنموذج وأعد اختبار النسخة التجريبية',
                        'description': 'Preserves the full test plan, adds 1 day of dev work, tighter timeline',
                    },
                    {
                        'id': 'wizard_of_oz',
                        'label': 'Keep Task 3 but use a Wizard-of-Oz approach: manually advance the prototype when the user tries to change address',
                        'label_ar': 'أبقِ المهمة 3 لكن استخدم نهج ساحر أوز: تقدم يدويا بالنموذج عندما يحاول المستخدم تغيير العنوان',
                        'description': 'Preserves the task at low cost, moderator must be skilled, slight artificiality',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 20,
                'is_terminal': True,
            },
        ]
