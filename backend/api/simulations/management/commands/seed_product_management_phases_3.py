"""Seed phases for Product Management templates batch 3: stakeholder-alignment, executive-buy-in, metric-definition, funnel-analysis, cohort-analysis."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Product Management batch 3 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'stakeholder-alignment': self._stakeholder_alignment(),
            'executive-buy-in': self._executive_buy_in(),
            'metric-definition': self._metric_definition(),
            'funnel-analysis': self._funnel_analysis(),
            'cohort-analysis': self._cohort_analysis(),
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

    def _stakeholder_alignment(self):
        return [
            {'phase_id': 'alignment_assessment', 'title': 'Alignment Assessment', 'title_ar': 'تقييم التوافق', 'order': 0,
             'narrative_prompt': 'You are a PM at an enterprise SaaS company leading a platform consolidation initiative that will eliminate 3 internal tools. In your first round of meetings, you discover each of the 5 department heads has a fundamentally different vision for what the consolidated platform should look like. Engineering wants technical flexibility, Sales wants CRM integration, Support wants ticket workflow preservation, and two others want contradictory feature priorities. You need to assess the alignment landscape before moving forward.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'stakeholder_map', 'label': 'Create a stakeholder influence-interest matrix to prioritize engagement', 'label_ar': 'إنشاء مصفوفة تأثير-اهتمام لأصحاب المصلحة لترتيب أولويات التواصل', 'description': 'Map who has power and who has urgency to sequence your approach'},
                 {'id': 'survey_needs', 'label': 'Send a structured needs survey to all 5 department heads', 'label_ar': 'إرسال استبيان احتياجات منظم لجميع رؤساء الأقسام الخمسة', 'description': 'Get each vision documented before anyone influences the others'},
                 {'id': 'executive_sponsor', 'label': 'Secure an executive sponsor before engaging department heads', 'label_ar': 'تأمين راعٍ تنفيذي قبل التواصل مع رؤساء الأقسام', 'description': 'Top-down authority can accelerate alignment but may create resentment'},
             ],
             'transitions': {'stakeholder_map': 'resistance_mapping', 'survey_needs': 'resistance_mapping', 'executive_sponsor': 'resistance_mapping'},
             'max_phase_score': 20},
            {'phase_id': 'resistance_mapping', 'title': 'Resistance Mapping', 'title_ar': 'رسم خريطة المقاومة', 'order': 1,
             'narrative_prompt': 'Your initial engagement reveals that surface-level objections about cost and timeline are masking deeper concerns. The Support director fears her team will be reduced if their custom tool is retired. The Sales VP built his tool with a former colleague and sees it as a personal legacy. Engineering is concerned about technical debt but frames it as a resource issue. You need to uncover and document the real sources of resistance before they derail the initiative.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'one_on_one', 'label': 'Conduct confidential 1-on-1 meetings with each department head', 'label_ar': 'إجراء اجتماعات سرية فردية مع كل رئيس قسم', 'description': 'Safe space for honest concerns, time-intensive but builds trust'},
                 {'id': 'team_interviews', 'label': 'Interview team leads below the department heads to triangulate concerns', 'label_ar': 'مقابلة قادة الفرق تحت رؤساء الأقسام لتثليث المخاوف', 'description': 'Ground-level perspective often reveals what bosses won\'t say'},
                 {'id': 'impact_analysis', 'label': 'Commission a formal impact analysis showing headcount and workflow changes', 'label_ar': 'تكليف تحليل أثر رسمي يوضح تغييرات الموظفين وسير العمل', 'description': 'Makes the implicit fears explicit and addressable with data'},
             ],
             'transitions': {'one_on_one': 'alignment_strategy', 'team_interviews': 'alignment_strategy', 'impact_analysis': 'alignment_strategy'},
             'max_phase_score': 20},
            {'phase_id': 'alignment_strategy', 'title': 'Alignment Strategy', 'title_ar': 'استراتيجية التوافق', 'order': 2,
             'narrative_prompt': 'Your 1-on-1 meetings reveal that the Sales VP and the Support director are actively working against the initiative behind closed doors. The Sales VP has been lobbying the CFO to cut the consolidation budget, and the Support director has told her team to slow-walk requirements gathering. You have 3 supporters but 2 active blockers. You need to choose a strategy to build alignment without escalating into open political warfare.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'coalition_first', 'label': 'Build a strong coalition with the 3 supporters and present a united front', 'label_ar': 'بناء تحالف قوي مع المؤيدين الثلاثة وتقديم جبهة موحدة', 'description': 'Majority pressure can move the blockers, but risks deepening the divide'},
                 {'id': 'address_concerns', 'label': 'Directly address the blockers\' real fears with concrete guarantees', 'label_ar': 'معالجة المخاوف الحقيقية للمعارضين بضمانات ملموسة', 'description': 'Promise no headcount reduction and legacy tool credit to neutralize fear'},
                 {'id': 'co_design', 'label': 'Invite the 2 blockers to co-design the consolidation roadmap', 'label_ar': 'دعوة المعارضين للمشاركة في تصميم خارطة طريق التوحيد', 'description': 'Give them ownership to transform resistance into investment'},
             ],
             'transitions': {'coalition_first': 'facilitated_workshop', 'address_concerns': 'facilitated_workshop', 'co_design': 'facilitated_workshop'},
             'max_phase_score': 25},
            {'phase_id': 'facilitated_workshop', 'title': 'Facilitated Workshop', 'title_ar': 'ورشة عمل ميسّرة', 'order': 3,
             'narrative_prompt': 'You organize a full-day alignment workshop with all 5 department heads and an external facilitator. On the morning of the workshop, the Sales VP sends his deputy instead of attending personally, claiming a client emergency. The deputy has no decision-making authority and the Sales VP\'s absence signals continued resistance. You have 4 people in the room and one conspicuously empty chair. The facilitator looks to you for direction on whether to proceed.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'proceed_document', 'label': 'Proceed with the 4 attendees and document decisions for the Sales VP to ratify', 'label_ar': 'المتابعة مع الحاضرين الأربعة وتوثيق القرارات ليصادق عليها نائب المبيعات', 'description': 'Momentum matters -- don\'t let one absence hold everyone hostage'},
                 {'id': 'reschedule_half', 'label': 'Run a half-day session on non-controversial items, reschedule key decisions', 'label_ar': 'عقد جلسة نصف يوم للبنود غير الخلافية وإعادة جدولة القرارات الرئيسية', 'description': 'Productive use of time without making decisions that will be challenged'},
                 {'id': 'escalate_attendance', 'label': 'Pause the workshop and escalate the Sales VP\'s absence to the executive sponsor', 'label_ar': 'إيقاف الورشة وتصعيد غياب نائب المبيعات للراعي التنفيذي', 'description': 'Sends a clear signal that participation is mandatory, not optional'},
             ],
             'transitions': {'default': 'sustaining_alignment'},
             'max_phase_score': 20},
            {'phase_id': 'sustaining_alignment', 'title': 'Sustaining Alignment', 'title_ar': 'الحفاظ على التوافق', 'order': 4,
             'narrative_prompt': 'The workshop produced a signed alignment document and a phased roadmap that all 5 department heads agreed to. Two weeks later, a company-wide budget cut forces you to descope 30% of planned features. The features being cut include a custom reporting module that the Support director considered her non-negotiable condition for supporting the consolidation. She is threatening to withdraw her support and take the issue to the board. You must maintain the hard-won alignment while dealing with a real constraint.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'renegotiate_scope', 'label': 'Convene an emergency session to collectively re-prioritize the reduced scope', 'label_ar': 'عقد جلسة طارئة لإعادة ترتيب الأولويات الجماعية للنطاق المخفّض', 'description': 'Shared sacrifice preserves shared ownership of the outcome'},
                 {'id': 'phased_delivery', 'label': 'Propose phased delivery: must-haves in v1, descoped features in v2 with committed dates', 'label_ar': 'اقتراح تسليم مرحلي: الأساسيات في الإصدار 1 والميزات المؤجلة في الإصدار 2 بتواريخ ملتزمة', 'description': 'Nothing is cancelled, just sequenced -- reduces the feeling of loss'},
                 {'id': 'alternative_solution', 'label': 'Find a lower-cost alternative for the reporting module using existing BI tools', 'label_ar': 'إيجاد بديل أقل تكلفة لوحدة التقارير باستخدام أدوات BI الموجودة', 'description': 'Creative problem-solving shows commitment to stakeholder needs'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _executive_buy_in(self):
        return [
            {'phase_id': 'building_the_case', 'title': 'Building the Case', 'title_ar': 'بناء القضية', 'order': 0,
             'narrative_prompt': 'You are a PM who has identified an opportunity to build an AI-powered feature that could differentiate your product in a crowded market. The investment required is $2M over 18 months. Before pitching, you need to understand the executive landscape: the CFO is notoriously cost-conscious and has killed 3 initiatives this quarter, the CTO is excited about AI but overcommitted on technical debt, and the CEO wants visible quick wins to show the board. Each executive has a different definition of success.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'exec_interviews', 'label': 'Schedule pre-pitch meetings with each executive to understand their priorities', 'label_ar': 'جدولة اجتماعات تمهيدية مع كل تنفيذي لفهم أولوياتهم', 'description': 'Tailor your pitch to what each stakeholder values most'},
                 {'id': 'competitive_scan', 'label': 'Conduct a competitive analysis to identify market urgency', 'label_ar': 'إجراء تحليل تنافسي لتحديد إلحاح السوق', 'description': 'External pressure is the strongest argument for internal investment'},
                 {'id': 'financial_model', 'label': 'Build a detailed financial model with 3-year ROI projections', 'label_ar': 'بناء نموذج مالي مفصل مع توقعات عائد الاستثمار لـ3 سنوات', 'description': 'Numbers-first approach appeals to the CFO\'s analytical mindset'},
             ],
             'transitions': {'exec_interviews': 'evidence_gathering', 'competitive_scan': 'evidence_gathering', 'financial_model': 'evidence_gathering'},
             'max_phase_score': 20},
            {'phase_id': 'evidence_gathering', 'title': 'Evidence Gathering', 'title_ar': 'جمع الأدلة', 'order': 1,
             'narrative_prompt': 'While building your business case, your competitive intelligence team reveals that your closest rival has just hired a 15-person AI team and filed 2 patents in the exact feature area you are proposing. The timeline pressure just increased dramatically. However, rushing the business case could lead to a weak pitch that the CFO will reject. You need to gather compelling evidence quickly without sacrificing rigor.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'customer_evidence', 'label': 'Fast-track 10 customer interviews to quantify demand and willingness to pay', 'label_ar': 'تسريع 10 مقابلات عملاء لقياس الطلب والاستعداد للدفع', 'description': 'Customer voice is the most credible evidence for any executive'},
                 {'id': 'prototype_demo', 'label': 'Build a 2-week prototype to demonstrate feasibility and "wow factor"', 'label_ar': 'بناء نموذج أولي في أسبوعين لإثبات الجدوى وعامل الإبهار', 'description': 'Seeing is believing -- a working demo speaks louder than slides'},
                 {'id': 'market_sizing', 'label': 'Commission a TAM/SAM/SOM analysis with analyst-grade market data', 'label_ar': 'تكليف تحليل حجم السوق الكلي/المتاح/القابل للتحقيق ببيانات محللين', 'description': 'Rigorous market sizing gives the CFO the numbers she needs'},
             ],
             'transitions': {'customer_evidence': 'pitch_strategy', 'prototype_demo': 'pitch_strategy', 'market_sizing': 'pitch_strategy'},
             'max_phase_score': 25},
            {'phase_id': 'pitch_strategy', 'title': 'Pitch Strategy', 'title_ar': 'استراتيجية العرض', 'order': 2,
             'narrative_prompt': 'Your evidence is strong: 8 of 10 customers said they would pay a 20% premium for the AI feature, the prototype impressed the CTO, and the market analysis shows a $500M opportunity. But the CFO wants guaranteed ROI within 12 months (impossible for a novel AI feature), and the CEO wants a "10x vision" that will excite the board. You need to frame the $2M investment in a way that satisfies both the conservative and the visionary in the room.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'staged_investment', 'label': 'Propose a staged investment: $500K for Phase 1 with go/no-go gates', 'label_ar': 'اقتراح استثمار مرحلي: 500 ألف$ للمرحلة 1 مع نقاط قرار استمرار/توقف', 'description': 'Reduces risk for the CFO while preserving the full vision for the CEO'},
                 {'id': 'dual_narrative', 'label': 'Prepare two narratives: a financial case for the CFO and a vision deck for the CEO', 'label_ar': 'إعداد سرديتين: حالة مالية للمدير المالي ورؤية شاملة للمدير التنفيذي', 'description': 'Speak each executive\'s language in a single cohesive pitch'},
                 {'id': 'competitive_urgency', 'label': 'Lead with competitive threat: "If we don\'t invest now, we lose the market window"', 'label_ar': 'القيادة بالتهديد التنافسي: "إذا لم نستثمر الآن، سنفقد نافذة السوق"', 'description': 'Fear of losing is more motivating than hope of gaining'},
             ],
             'transitions': {'staged_investment': 'the_executive_pitch', 'dual_narrative': 'the_executive_pitch', 'competitive_urgency': 'the_executive_pitch'},
             'max_phase_score': 25},
            {'phase_id': 'the_executive_pitch', 'title': 'The Executive Pitch', 'title_ar': 'العرض التنفيذي', 'order': 3,
             'narrative_prompt': 'You are 5 minutes into your pitch to the CEO, CFO, and CTO. The CEO interrupts to challenge your market assumptions with data from a board advisor that contradicts your TAM estimate by 40%. The room shifts -- the CFO leans back, the CTO looks uncomfortable. You have not seen this data before and cannot verify it on the spot. Your credibility is being tested in real time, and how you handle the next 60 seconds will determine whether the pitch survives.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'acknowledge_pivot', 'label': 'Acknowledge the data gap and pivot to customer evidence as your primary proof point', 'label_ar': 'الاعتراف بفجوة البيانات والانتقال لأدلة العملاء كنقطة إثبات رئيسية', 'description': 'Honesty about what you don\'t know while pivoting to what you do know'},
                 {'id': 'reframe_tam', 'label': 'Reframe: "Even at 60% of our estimate, the opportunity justifies the investment"', 'label_ar': 'إعادة التأطير: "حتى عند 60% من تقديرنا، الفرصة تبرر الاستثمار"', 'description': 'Show that the case holds even under pessimistic assumptions'},
                 {'id': 'request_followup', 'label': 'Propose a 48-hour follow-up to reconcile the two data sets before deciding', 'label_ar': 'اقتراح متابعة خلال 48 ساعة للتوفيق بين مجموعتي البيانات قبل القرار', 'description': 'Buys time for a rigorous response but risks losing momentum'},
             ],
             'transitions': {'default': 'post_approval'},
             'max_phase_score': 20},
            {'phase_id': 'post_approval', 'title': 'Post-Approval Accountability', 'title_ar': 'المساءلة بعد الموافقة', 'order': 4,
             'narrative_prompt': 'The board approves the initiative but with a reduced budget of $1.2M instead of $2M, and attaches aggressive milestones you did not propose: a working MVP in 4 months and 50 paying customers in 8 months. The CTO privately tells you the MVP timeline is unrealistic with the reduced budget. You are now accountable for milestones you did not design, with resources you did not request. How you navigate this determines whether the initiative succeeds or becomes a cautionary tale.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'scope_negotiation', 'label': 'Immediately renegotiate scope: present a realistic plan for $1.2M with adjusted milestones', 'label_ar': 'إعادة التفاوض الفوري على النطاق: تقديم خطة واقعية بـ1.2 مليون$ مع معالم معدّلة', 'description': 'Set expectations correctly now rather than fail later'},
                 {'id': 'creative_resourcing', 'label': 'Find creative resourcing: open-source models, partner APIs, and a lean team', 'label_ar': 'إيجاد موارد إبداعية: نماذج مفتوحة المصدر وواجهات شركاء وفريق مرن', 'description': 'Make the budget work by being resourceful rather than pushing back'},
                 {'id': 'milestone_reframing', 'label': 'Accept the milestones but redefine MVP as a narrower feature set that\'s achievable', 'label_ar': 'قبول المعالم مع إعادة تعريف MVP كمجموعة ميزات أضيق قابلة للتحقيق', 'description': 'Hit the dates by smartly scoping what "MVP" means'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _metric_definition(self):
        return [
            {'phase_id': 'metric_landscape', 'title': 'Metric Landscape', 'title_ar': 'مشهد المقاييس', 'order': 0,
             'narrative_prompt': 'You are a PM at a health-tech company that has built a patient engagement platform used by 200 clinics. The platform tracks 47 different events but has no coherent metric framework -- teams cherry-pick whichever metric supports their argument. The clinical team cites "appointment adherence," the business team cites "DAU," and the regulatory team tracks "consent completion rate." Leadership has asked you to create a unified metric framework that everyone can rally around.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'metric_audit', 'label': 'Audit all 47 tracked events and categorize them by stakeholder relevance', 'label_ar': 'تدقيق جميع الأحداث الـ47 المتتبعة وتصنيفها حسب صلة أصحاب المصلحة', 'description': 'Understand what you have before deciding what you need'},
                 {'id': 'north_star', 'label': 'Define a single North Star metric that the entire company can align on', 'label_ar': 'تحديد مقياس نجم شمالي واحد يمكن للشركة بأكملها التوافق حوله', 'description': 'One metric to rule them all -- simplifies alignment but risks oversimplification'},
                 {'id': 'stakeholder_workshops', 'label': 'Run metric workshops with clinical, business, and regulatory stakeholders separately', 'label_ar': 'عقد ورش عمل للمقاييس مع أصحاب المصلحة السريريين والتجاريين والتنظيميين منفصلين', 'description': 'Understand each group\'s measurement needs before attempting to unify'},
             ],
             'transitions': {'metric_audit': 'stakeholder_metric_needs', 'north_star': 'stakeholder_metric_needs', 'stakeholder_workshops': 'stakeholder_metric_needs'},
             'max_phase_score': 20},
            {'phase_id': 'stakeholder_metric_needs', 'title': 'Stakeholder Metric Needs', 'title_ar': 'احتياجات مقاييس أصحاب المصلحة', 'order': 1,
             'narrative_prompt': 'Your investigation reveals deep disagreements. The clinical team insists that health outcomes (HbA1c reduction, blood pressure control) are the only metrics that matter, but these take 6-12 months to measure. The business team wants engagement metrics (DAU, session length) that move weekly. The regulatory team requires specific compliance metrics (data access logs, consent rates) that are non-negotiable for FDA audit readiness. Each group believes the others\' metrics are either vanity metrics or irrelevant.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'leading_lagging', 'label': 'Propose a leading/lagging framework: engagement leads to outcomes which satisfy compliance', 'label_ar': 'اقتراح إطار مؤشرات قائدة/متأخرة: التفاعل يقود للنتائج التي تلبي الامتثال', 'description': 'Show how the metrics connect causally rather than compete'},
                 {'id': 'metric_tiers', 'label': 'Create 3 metric tiers: company-level, team-level, and regulatory-level', 'label_ar': 'إنشاء 3 مستويات مقاييس: مستوى الشركة ومستوى الفريق ومستوى التنظيم', 'description': 'Each group gets their metrics within a unified hierarchy'},
                 {'id': 'proxy_metrics', 'label': 'Identify proxy metrics that bridge the gap between short-term engagement and long-term outcomes', 'label_ar': 'تحديد مقاييس بديلة تسد الفجوة بين التفاعل قصير المدى والنتائج طويلة المدى', 'description': 'Find measurable early signals that predict the clinical outcomes everyone cares about'},
             ],
             'transitions': {'leading_lagging': 'framework_design', 'metric_tiers': 'framework_design', 'proxy_metrics': 'framework_design'},
             'max_phase_score': 25},
            {'phase_id': 'framework_design', 'title': 'Framework Design', 'title_ar': 'تصميم الإطار', 'order': 2,
             'narrative_prompt': 'You need to design a metric hierarchy that satisfies clinical rigor, business viability, and regulatory compliance without creating metric overload. The clinical director warns that "gamifying health metrics" could lead to perverse incentives where the platform optimizes for engagement at the expense of patient wellbeing. The business team warns that without engagement metrics, they cannot justify the $3M annual platform cost to investors. You must balance these tensions in a single framework.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'balanced_scorecard', 'label': 'Adapt a balanced scorecard: 4 perspectives (clinical, engagement, financial, compliance) with 3 metrics each', 'label_ar': 'تكييف بطاقة أداء متوازنة: 4 منظورات (سريري، تفاعل، مالي، امتثال) بـ3 مقاييس لكل منها', 'description': 'Structured, comprehensive, and familiar to executives'},
                 {'id': 'input_output', 'label': 'Design an input-output model: inputs (engagement) drive outputs (health outcomes) within guardrails (compliance)', 'label_ar': 'تصميم نموذج مدخلات-مخرجات: المدخلات (التفاعل) تقود المخرجات (النتائج الصحية) ضمن حواجز (الامتثال)', 'description': 'Makes the causal chain explicit and testable'},
                 {'id': 'north_star_tree', 'label': 'Build a metric tree: one North Star ("Patient Health Improvement") decomposing into sub-metrics for each team', 'label_ar': 'بناء شجرة مقاييس: نجم شمالي واحد ("تحسين صحة المريض") يتفرع لمقاييس فرعية لكل فريق', 'description': 'Everyone sees their work contributing to the same ultimate goal'},
             ],
             'transitions': {'balanced_scorecard': 'implementation_tradeoffs', 'input_output': 'implementation_tradeoffs', 'north_star_tree': 'implementation_tradeoffs'},
             'max_phase_score': 25},
            {'phase_id': 'implementation_tradeoffs', 'title': 'Implementation Trade-offs', 'title_ar': 'مقايضات التنفيذ', 'order': 3,
             'narrative_prompt': 'The framework is approved and you are ready to implement. The data engineering team reviews the requirements and delivers bad news: 3 of your critical metrics (medication adherence rate, care plan completion, and patient-reported outcomes) require a data pipeline rebuild that will add 6 weeks to the timeline. The board expects the metric dashboard to be live for next month\'s investor presentation. You cannot have both the full framework and the deadline.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'phased_rollout', 'label': 'Launch with 8 available metrics now, add the 3 complex metrics in phase 2', 'label_ar': 'الإطلاق بـ8 مقاييس متاحة الآن وإضافة المقاييس الـ3 المعقدة في المرحلة 2', 'description': 'Meet the deadline with a useful but incomplete dashboard'},
                 {'id': 'proxy_metrics_temp', 'label': 'Use temporary proxy metrics for the 3 complex ones until pipelines are rebuilt', 'label_ar': 'استخدام مقاييس بديلة مؤقتة للـ3 المعقدة حتى إعادة بناء خطوط البيانات', 'description': 'Full framework on time, but with lower-fidelity data for some metrics'},
                 {'id': 'negotiate_timeline', 'label': 'Push back on the deadline: a metric framework built on bad data is worse than no framework', 'label_ar': 'التفاوض على الموعد: إطار مقاييس مبني على بيانات سيئة أسوأ من عدم وجود إطار', 'description': 'Protect data integrity even if it means a difficult conversation with the board'},
             ],
             'transitions': {'default': 'metric_review_launch'},
             'max_phase_score': 20},
            {'phase_id': 'metric_review_launch', 'title': 'Metric Review Launch', 'title_ar': 'إطلاق مراجعة المقاييس', 'order': 4,
             'narrative_prompt': 'The metric dashboard is live and you are presenting the first quarterly metric review to the leadership team. Early data delivers a surprise: the metric the clinical team assumed would drive patient outcomes (daily app logins) shows zero correlation with health improvement. Instead, a metric no one prioritized -- "care plan message response time" -- is the strongest predictor of positive health outcomes. This contradicts the team\'s assumptions and challenges the framework you just launched.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'framework_update', 'label': 'Propose an immediate framework update: elevate the new predictor metric and demote daily logins', 'label_ar': 'اقتراح تحديث فوري للإطار: رفع المقياس التنبؤي الجديد وتخفيض تسجيلات الدخول اليومية', 'description': 'Follow the data even if it means admitting the initial framework was wrong'},
                 {'id': 'deeper_analysis', 'label': 'Commission a deeper causal analysis before changing the framework to avoid whiplash', 'label_ar': 'تكليف تحليل سببي أعمق قبل تغيير الإطار لتجنب التذبذب', 'description': 'One quarter of data may not be enough to overturn the framework'},
                 {'id': 'dual_track', 'label': 'Run both metrics in parallel for the next quarter and let the data settle', 'label_ar': 'تشغيل كلا المقياسين بالتوازي للربع القادم وترك البيانات تستقر', 'description': 'Balanced approach that avoids premature optimization of the framework'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _funnel_analysis(self):
        return [
            {'phase_id': 'funnel_diagnostic', 'title': 'Funnel Diagnostic', 'title_ar': 'تشخيص القمع', 'order': 0,
             'narrative_prompt': 'You are a PM at an e-commerce company where the sign-up-to-first-purchase funnel converts at only 3%, well below the 8% industry benchmark. The CEO wants this fixed in one quarter. Your first look at the data reveals massive drop-offs at both sign-up (60% abandonment) and checkout (45% cart abandonment), but the analytics instrumentation is incomplete -- 3 key funnel steps have no event tracking, making it impossible to pinpoint exactly where users are falling off.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'fix_instrumentation', 'label': 'Prioritize fixing analytics instrumentation before making any changes', 'label_ar': 'إعطاء الأولوية لإصلاح أدوات التحليل قبل إجراء أي تغييرات', 'description': 'You cannot optimize what you cannot measure -- invest 2 weeks in tracking'},
                 {'id': 'session_recordings', 'label': 'Use session recordings and heatmaps to diagnose drop-offs qualitatively', 'label_ar': 'استخدام تسجيلات الجلسات وخرائط الحرارة لتشخيص نقاط الانسحاب نوعياً', 'description': 'Watching real users reveals friction that numbers alone cannot explain'},
                 {'id': 'benchmark_comparison', 'label': 'Map your funnel step-by-step against competitor funnels to identify structural gaps', 'label_ar': 'مقارنة قمعك خطوة بخطوة مع أقماع المنافسين لتحديد الفجوات الهيكلية', 'description': 'Competitors at 8% are doing something structurally different'},
             ],
             'transitions': {'fix_instrumentation': 'dropoff_investigation', 'session_recordings': 'dropoff_investigation', 'benchmark_comparison': 'dropoff_investigation'},
             'max_phase_score': 20},
            {'phase_id': 'dropoff_investigation', 'title': 'Drop-off Investigation', 'title_ar': 'التحقيق في نقاط الانسحاب', 'order': 1,
             'narrative_prompt': 'Session recordings reveal the biggest friction point: users are required to create a full account (email, password, address, phone) before they can even browse product details. 62% of users who hit the sign-up wall leave immediately. Users who persist through sign-up show high purchase intent but hit a second wall at checkout where they must re-enter their address. The sign-up flow was designed by a security team that insists on account creation for fraud prevention.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'guest_browsing', 'label': 'Propose guest browsing with deferred sign-up: let users browse and sign up only at checkout', 'label_ar': 'اقتراح التصفح كضيف مع تأجيل التسجيل: السماح بالتصفح والتسجيل عند الدفع فقط', 'description': 'Remove the biggest barrier -- most e-commerce sites allow guest browsing'},
                 {'id': 'progressive_profiling', 'label': 'Implement progressive profiling: collect minimal info now, gather the rest over time', 'label_ar': 'تنفيذ التجميع التدريجي: جمع الحد الأدنى الآن والباقي بمرور الوقت', 'description': 'Email-only sign-up, then ask for address at checkout, phone for delivery'},
                 {'id': 'social_login', 'label': 'Add social login (Google/Apple) to reduce sign-up friction to one click', 'label_ar': 'إضافة تسجيل دخول اجتماعي (Google/Apple) لتقليل احتكاك التسجيل لنقرة واحدة', 'description': 'Fastest path to account creation, trades data control for conversion'},
             ],
             'transitions': {'guest_browsing': 'optimization_strategy', 'progressive_profiling': 'optimization_strategy', 'social_login': 'optimization_strategy'},
             'max_phase_score': 25},
            {'phase_id': 'optimization_strategy', 'title': 'Optimization Strategy', 'title_ar': 'استراتيجية التحسين', 'order': 2,
             'narrative_prompt': 'You must choose between two approaches. Quick wins (button color changes, copy improvements, trust badge additions) can ship in 2 weeks and typically yield 5-15% improvements. Structural changes (guest checkout, progressive profiling, redesigned checkout flow) require 6-8 weeks of development but could yield 50-100% improvement. The CEO wants visible results in 6 weeks. The engineering team has capacity for one major initiative, not both.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'quick_wins_first', 'label': 'Ship quick wins in weeks 1-2 to show progress, then start structural changes', 'label_ar': 'تنفيذ المكاسب السريعة في الأسبوعين 1-2 لإظهار التقدم ثم بدء التغييرات الهيكلية', 'description': 'Early wins build credibility and buy time for the bigger bet'},
                 {'id': 'structural_only', 'label': 'Go all-in on structural changes: guest checkout is worth more than 100 button tweaks', 'label_ar': 'التركيز الكامل على التغييرات الهيكلية: الدفع كضيف يستحق أكثر من 100 تعديل زر', 'description': 'Maximize impact but show nothing for 6 weeks'},
                 {'id': 'parallel_tracks', 'label': 'Split the team: frontend devs on quick wins, backend devs on structural changes simultaneously', 'label_ar': 'تقسيم الفريق: مطورو الواجهة على المكاسب السريعة ومطورو الخلفية على التغييرات الهيكلية', 'description': 'Do both, but each track gets less focused attention'},
             ],
             'transitions': {'quick_wins_first': 'ab_test_execution', 'structural_only': 'ab_test_execution', 'parallel_tracks': 'ab_test_execution'},
             'max_phase_score': 25},
            {'phase_id': 'ab_test_execution', 'title': 'A/B Test Execution', 'title_ar': 'تنفيذ اختبار A/B', 'order': 3,
             'narrative_prompt': 'Your first A/B test results are in. The new sign-up flow shows a 15% improvement in sign-up completion rate -- a clear win. However, the data team flags a concerning pattern: users who signed up through the simplified flow have a 10% higher return rate on their first purchase, and their average order value is 18% lower. The easier sign-up is attracting less committed buyers. The CEO sees the sign-up improvement and wants to ship it immediately. The CFO sees the return rate data and wants to kill it.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'cohort_monitoring', 'label': 'Ship the new flow but add cohort monitoring to track long-term purchase quality', 'label_ar': 'إطلاق التدفق الجديد مع إضافة مراقبة الأفواج لتتبع جودة الشراء طويلة المدى', 'description': 'The volume increase may outweigh the quality decrease in total revenue'},
                 {'id': 'hybrid_approach', 'label': 'Design a hybrid: easy sign-up but add trust-building steps before checkout', 'label_ar': 'تصميم نهج هجين: تسجيل سهل مع إضافة خطوات بناء ثقة قبل الدفع', 'description': 'Optimize for both quantity and quality by adding social proof and reviews'},
                 {'id': 'segment_test', 'label': 'Run a second test targeting only high-intent traffic (search/email) with the new flow', 'label_ar': 'تشغيل اختبار ثانٍ يستهدف فقط الزيارات عالية النية (بحث/بريد) بالتدفق الجديد', 'description': 'Test whether the quality issue is about the flow or the traffic source'},
             ],
             'transitions': {'default': 'funnel_results_presentation'},
             'max_phase_score': 20},
            {'phase_id': 'funnel_results_presentation', 'title': 'Funnel Results Presentation', 'title_ar': 'عرض نتائج القمع', 'order': 4,
             'narrative_prompt': 'The quarter is over. Overall conversion improved from 3% to 5.5% -- an 83% improvement and a significant business impact. However, the CEO\'s target of 8% was not met. Revenue from new customers is up 40% due to volume, but the return rate issue remains under investigation. You must present these results honestly while framing them as a success and securing continued investment for phase 2 optimizations.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'progress_narrative', 'label': 'Frame as "83% improvement in one quarter" and present a roadmap to 8% by end of next quarter', 'label_ar': 'تأطير كـ"تحسن 83% في ربع واحد" وتقديم خارطة طريق لـ8% بنهاية الربع القادم', 'description': 'Celebrate the win while acknowledging there\'s more to do'},
                 {'id': 'revenue_focus', 'label': 'Lead with revenue impact: "$X additional revenue from funnel improvements" rather than conversion rate', 'label_ar': 'القيادة بأثر الإيرادات: "إيرادات إضافية بقيمة X$ من تحسينات القمع" بدلاً من معدل التحويل', 'description': 'Revenue speaks louder than percentages to executives'},
                 {'id': 'honest_assessment', 'label': 'Present the full picture: 5.5% is good progress but quality concerns need addressing before pushing to 8%', 'label_ar': 'تقديم الصورة الكاملة: 5.5% تقدم جيد لكن مخاوف الجودة تحتاج معالجة قبل الوصول لـ8%', 'description': 'Build trust by showing you understand the trade-offs'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _cohort_analysis(self):
        return [
            {'phase_id': 'cohort_setup', 'title': 'Cohort Setup', 'title_ar': 'إعداد الأفواج', 'order': 0,
             'narrative_prompt': 'You are a PM at a subscription SaaS company where overall retention sits at a comfortable-looking 85%. The board meeting is in 3 weeks and the CEO plans to present this as a strength. But you suspect this aggregate number is masking diverging trends. You need to decide how to segment users into meaningful cohorts. Time-based monthly cohorts are the obvious choice, but the real story might be hidden in acquisition channel, plan tier, or feature adoption segments.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'time_cohorts', 'label': 'Start with monthly signup cohorts to see if recent cohorts behave differently from older ones', 'label_ar': 'البدء بأفواج التسجيل الشهرية لمعرفة إذا كانت الأفواج الحديثة تتصرف بشكل مختلف', 'description': 'The most standard cohort analysis -- reveals trends over time'},
                 {'id': 'multi_dimensional', 'label': 'Build multi-dimensional cohorts: time x acquisition channel x plan tier', 'label_ar': 'بناء أفواج متعددة الأبعاد: الوقت x قناة الاستحواذ x مستوى الخطة', 'description': 'More granular but risks over-segmentation with small sample sizes'},
                 {'id': 'behavioral_cohorts', 'label': 'Define behavioral cohorts based on feature adoption in the first 7 days', 'label_ar': 'تحديد أفواج سلوكية بناءً على تبني الميزات في أول 7 أيام', 'description': 'What users do matters more than when they signed up'},
             ],
             'transitions': {'time_cohorts': 'trend_discovery', 'multi_dimensional': 'trend_discovery', 'behavioral_cohorts': 'trend_discovery'},
             'max_phase_score': 20},
            {'phase_id': 'trend_discovery', 'title': 'Trend Discovery', 'title_ar': 'اكتشاف الاتجاهات', 'order': 1,
             'narrative_prompt': 'The cohort curves tell a alarming story. Cohorts from 12+ months ago retain at 92% -- these loyal users are propping up the overall number. But the last 6 monthly cohorts show a clear downward trend: 80%, 77%, 74%, 71%, 68%, 65% retention at the 3-month mark. The most recent cohort is retaining 20 percentage points worse than cohorts from a year ago. The aggregate 85% masks a rapidly deteriorating trend that will hit the topline within 2 quarters if not addressed.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'churn_interviews', 'label': 'Launch urgent churn interviews with users from the worst-performing recent cohorts', 'label_ar': 'إطلاق مقابلات عاجلة مع المستخدمين المغادرين من أسوأ الأفواج الحديثة أداءً', 'description': 'Hear directly from churned users why they left'},
                 {'id': 'changelog_correlation', 'label': 'Correlate the retention decline with the product changelog to find what changed 6 months ago', 'label_ar': 'ربط انخفاض الاحتفاظ بسجل تغييرات المنتج لمعرفة ما تغير قبل 6 أشهر', 'description': 'If the decline started at a specific point, something caused it'},
                 {'id': 'acquisition_analysis', 'label': 'Analyze whether acquisition channels shifted -- are you attracting lower-quality users?', 'label_ar': 'تحليل ما إذا تغيرت قنوات الاستحواذ -- هل تجذب مستخدمين أقل جودة؟', 'description': 'The product may be fine but the audience may have changed'},
             ],
             'transitions': {'churn_interviews': 'root_cause_segmentation', 'changelog_correlation': 'root_cause_segmentation', 'acquisition_analysis': 'root_cause_segmentation'},
             'max_phase_score': 25},
            {'phase_id': 'root_cause_segmentation', 'title': 'Root Cause Segmentation', 'title_ar': 'تقسيم السبب الجذري', 'order': 2,
             'narrative_prompt': 'Your investigation reveals three potential root causes overlapping in time. Six months ago: (1) the onboarding flow was redesigned to be "faster" by removing the guided setup wizard, (2) the marketing team shifted budget from content marketing to paid ads, bringing in less educated users, and (3) a major feature (collaboration tools) was moved from the free tier to the paid tier. Each factor could independently explain the decline. You need to isolate which factor is the primary culprit to focus your intervention.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'control_group', 'label': 'Compare users who completed old onboarding vs new onboarding within the same cohort', 'label_ar': 'مقارنة المستخدمين الذين أكملوا الإعداد القديم مقابل الجديد ضمن نفس الفوج', 'description': 'If onboarding matters, users who were onboarded differently should retain differently'},
                 {'id': 'channel_segmentation', 'label': 'Segment each cohort by acquisition channel to isolate the paid ads effect', 'label_ar': 'تقسيم كل فوج حسب قناة الاستحواذ لعزل تأثير الإعلانات المدفوعة', 'description': 'If paid users churn more than organic users, acquisition quality is the issue'},
                 {'id': 'feature_usage', 'label': 'Analyze feature usage patterns: do users who hit the collaboration paywall churn more?', 'label_ar': 'تحليل أنماط استخدام الميزات: هل المستخدمون الذين يصلون لجدار دفع التعاون يغادرون أكثر؟', 'description': 'If the paywall is the trigger, the pricing change is the primary cause'},
             ],
             'transitions': {'control_group': 'intervention_design', 'channel_segmentation': 'intervention_design', 'feature_usage': 'intervention_design'},
             'max_phase_score': 25},
            {'phase_id': 'intervention_design', 'title': 'Intervention Design', 'title_ar': 'تصميم التدخلات', 'order': 3,
             'narrative_prompt': 'The data is clear: the onboarding flow change is the primary culprit. Users who signed up after the onboarding redesign are 3x more likely to churn in the first 30 days. The "faster" onboarding removed the guided setup wizard that helped users configure their workspace, invite team members, and complete their first workflow. Without it, users land in an empty workspace and don\'t know where to start. The Head of Design defends the change, arguing the old wizard had a 40% completion rate. You need to design interventions that fix retention without reigniting the onboarding design debate.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'reintroduce_wizard', 'label': 'Propose a reimagined onboarding wizard: shorter, optional, but with clear value hooks', 'label_ar': 'اقتراح معالج إعداد معاد تصميمه: أقصر واختياري لكن مع محفزات قيمة واضحة', 'description': 'Address the root cause directly with an improved version of what worked'},
                 {'id': 'in_app_guidance', 'label': 'Add contextual in-app guidance: tooltips and checklists that activate based on user behavior', 'label_ar': 'إضافة إرشاد سياقي داخل التطبيق: تلميحات وقوائم مهام تنشط بناءً على سلوك المستخدم', 'description': 'Guides users without forcing a linear wizard flow'},
                 {'id': 'human_onboarding', 'label': 'Launch a concierge onboarding program: scheduled calls for new users in the first week', 'label_ar': 'إطلاق برنامج إعداد شخصي: مكالمات مجدولة للمستخدمين الجدد في الأسبوع الأول', 'description': 'High-touch approach that guarantees activation but doesn\'t scale'},
             ],
             'transitions': {'default': 'board_narrative'},
             'max_phase_score': 20},
            {'phase_id': 'board_narrative', 'title': 'Board Narrative', 'title_ar': 'سردية مجلس الإدارة', 'order': 4,
             'narrative_prompt': 'The board meeting is tomorrow. The CEO\'s original slide says "85% retention -- a key strength." You must replace this with a more honest narrative: recent cohorts are degrading rapidly and without intervention, overall retention will drop below 75% within two quarters. But you also need to present the root cause analysis and intervention plan so the board sees competence, not just bad news. The CEO is nervous about scaring investors and asks you to "soften the message." You need to be honest without causing panic.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'problem_solution', 'label': 'Present as "problem identified and solution underway": lead with the fix, not the failure', 'label_ar': 'التقديم كـ"مشكلة محددة وحل قيد التنفيذ": القيادة بالحل لا بالفشل', 'description': 'Board sees a team that found a hidden issue and is already acting on it'},
                 {'id': 'transparent_data', 'label': 'Show the full cohort curves with a clear narrative: "Here\'s what we found, why it happened, and what we\'re doing"', 'label_ar': 'عرض منحنيات الأفواج الكاملة مع سردية واضحة: "هذا ما وجدناه ولماذا حدث وماذا نفعل"', 'description': 'Full transparency builds long-term credibility even if it\'s uncomfortable now'},
                 {'id': 'forward_looking', 'label': 'Reframe the metric: replace "85% overall retention" with "projected retention trajectory" showing the improvement plan', 'label_ar': 'إعادة تأطير المقياس: استبدال "احتفاظ كلي 85%" بـ"مسار الاحتفاظ المتوقع" مع خطة التحسين', 'description': 'Forward-looking metrics tell a more useful story than backward-looking aggregates'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
