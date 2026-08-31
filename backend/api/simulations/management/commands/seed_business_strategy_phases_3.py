"""Seed phases for Business Strategy templates batch 3: deal-structuring, strategic-alliance, risk-identification, risk-mitigation, crisis-management."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Business Strategy batch 3 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'deal-structuring': self._deal_structuring(),
            'strategic-alliance': self._strategic_alliance(),
            'risk-identification': self._risk_identification(),
            'risk-mitigation': self._risk_mitigation(),
            'crisis-management': self._crisis_management(),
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
    # deal-structuring
    # ------------------------------------------------------------------
    def _deal_structuring(self):
        return [
            {
                'phase_id': 'target_identification',
                'title': 'Target Identification & Family Dynamics',
                'title_ar': 'تحديد الهدف وديناميكيات العائلة',
                'order': 0,
                'narrative_prompt': (
                    'Your private equity firm has identified Al-Baraka Manufacturing, a family-owned '
                    'industrial packaging company with $45M in revenue and 18% EBITDA margins. The '
                    'founder, now 67, wants a partial exit to fund retirement but insists his two '
                    'adult children retain meaningful involvement in the business. The company has '
                    'no debt, strong customer relationships, and a loyal workforce of 320 employees.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'meet_family',
                        'label': 'Meet the full family first: understand each member\'s goals and red lines',
                        'label_ar': 'قابل العائلة بالكامل أولاً: افهم أهداف كل فرد وخطوطه الحمراء',
                        'description': 'Family dynamics drive deal success more than financials in family buyouts',
                    },
                    {
                        'id': 'financial_deep_dive',
                        'label': 'Start with a financial deep dive: quality of earnings, customer concentration, capex needs',
                        'label_ar': 'ابدأ بتحليل مالي معمّق: جودة الأرباح، تركّز العملاء، احتياجات الإنفاق الرأسمالي',
                        'description': 'Valuation must be grounded before discussing structure',
                    },
                    {
                        'id': 'market_scan',
                        'label': 'Conduct a market scan: are there competing bidders or alternative targets?',
                        'label_ar': 'أجرِ مسحاً للسوق: هل يوجد مزايدون منافسون أو أهداف بديلة؟',
                        'description': 'Knowing your BATNA strengthens negotiation leverage',
                    },
                ],
                'transitions': {
                    'meet_family': 'value_driver_analysis',
                    'financial_deep_dive': 'value_driver_analysis',
                    'market_scan': 'value_driver_analysis',
                },
                'max_phase_score': 18,
            },
            {
                'phase_id': 'value_driver_analysis',
                'title': 'Value Drivers & Family Alignment',
                'title_ar': 'محركات القيمة والتوافق العائلي',
                'order': 1,
                'narrative_prompt': (
                    'Due diligence reveals strong fundamentals: recurring revenue from long-term '
                    'contracts (72% retention), proprietary manufacturing processes, and a defensible '
                    'regional market position. However, complications surface. The founder\'s son '
                    'wants to become CEO but lacks operational experience. The daughter, an MBA '
                    'graduate, wants a board seat and eventual buyback rights. The founder privately '
                    'confides he is worried neither child can run the company alone.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'management_assessment',
                        'label': 'Commission an independent management assessment of both children',
                        'label_ar': 'اطلب تقييماً إدارياً مستقلاً لكلا الابنين',
                        'description': 'Objective data removes emotion from a sensitive conversation',
                    },
                    {
                        'id': 'professional_ceo',
                        'label': 'Propose installing a professional CEO with the children in defined roles',
                        'label_ar': 'اقترح تعيين رئيس تنفيذي محترف مع تحديد أدوار واضحة للأبناء',
                        'description': 'Protects the investment while honoring family involvement',
                    },
                    {
                        'id': 'mentorship_plan',
                        'label': 'Design a 2-year mentorship plan for the son under an interim operating partner',
                        'label_ar': 'صمم خطة إرشاد لمدة سنتين للابن تحت إشراف شريك تشغيلي مؤقت',
                        'description': 'Bridges the gap between family wishes and business needs',
                    },
                ],
                'transitions': {
                    'management_assessment': 'structure_selection',
                    'professional_ceo': 'structure_selection',
                    'mentorship_plan': 'structure_selection',
                },
                'max_phase_score': 22,
            },
            {
                'phase_id': 'structure_selection',
                'title': 'Deal Structure Selection',
                'title_ar': 'اختيار هيكل الصفقة',
                'order': 2,
                'narrative_prompt': (
                    'You need to choose the deal structure. Enterprise value is agreed at $52M (6.4x '
                    'EBITDA). The founder wants at least $30M in liquidity now. The family wants to '
                    'retain meaningful equity. Your fund needs control to execute the value creation '
                    'plan. Three structures are on the table, each with different risk/reward profiles '
                    'for all parties.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'majority_buyout',
                        'label': 'Majority buyout (75%): $39M to family, they retain 25% equity with board representation',
                        'label_ar': 'استحواذ أغلبية (75%): 39 مليون$ للعائلة، يحتفظون بـ25% مع تمثيل في مجلس الإدارة',
                        'description': 'Clean control, family retains upside, standard PE structure',
                    },
                    {
                        'id': 'earnout_structure',
                        'label': 'Structured earnout: $32M upfront + $12M earnout tied to 3-year EBITDA growth targets',
                        'label_ar': 'هيكل أرباح مشروطة: 32 مليون$ مقدماً + 12 مليون$ مرتبطة بأهداف نمو EBITDA لـ3 سنوات',
                        'description': 'Aligns incentives and reduces upfront risk, but earnouts breed conflict',
                    },
                    {
                        'id': 'recapitalization',
                        'label': 'Dividend recapitalization: leverage the balance sheet to fund $30M distribution, buy 60% equity',
                        'label_ar': 'إعادة رسملة بتوزيعات: استخدم الرافعة المالية لتمويل توزيع 30 مليون$، واشترِ 60% من الأسهم',
                        'description': 'Family gets cash while retaining 40% — but debt increases risk',
                    },
                ],
                'transitions': {
                    'majority_buyout': 'negotiation_execution',
                    'earnout_structure': 'negotiation_execution',
                    'recapitalization': 'negotiation_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'negotiation_execution',
                'title': 'Negotiation & Deal Execution',
                'title_ar': 'التفاوض وتنفيذ الصفقة',
                'order': 3,
                'narrative_prompt': (
                    'Negotiations hit a snag. The founder\'s lawyer demands a non-compete that is '
                    'narrower than your standard terms, the daughter insists on anti-dilution '
                    'protection for the family\'s retained equity, and the son wants a guaranteed '
                    'COO title in the shareholders\' agreement. Meanwhile, your lender is getting '
                    'impatient and your investment committee wants the deal closed within 30 days.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'package_deal',
                        'label': 'Bundle all open issues into a single package and negotiate as a whole',
                        'label_ar': 'اجمع كل القضايا المعلّقة في حزمة واحدة وتفاوض عليها ككل',
                        'description': 'Trade-offs become possible when everything is on the table at once',
                    },
                    {
                        'id': 'concede_non_critical',
                        'label': 'Concede on the non-compete and title, hold firm on anti-dilution',
                        'label_ar': 'تنازل عن عدم المنافسة واللقب، وتمسّك بالحماية ضد التخفيف',
                        'description': 'Pick your battles: anti-dilution has financial impact, titles do not',
                    },
                    {
                        'id': 'deadline_pressure',
                        'label': 'Set a hard deadline: "These are our final terms — we close by the 15th or we walk"',
                        'label_ar': 'ضع موعداً نهائياً صارماً: "هذه شروطنا النهائية — نغلق بحلول الـ15 أو ننسحب"',
                        'description': 'Creates urgency but risks blowing up a good deal',
                    },
                ],
                'transitions': {'default': 'post_close_transition'},
                'max_phase_score': 22,
            },
            {
                'phase_id': 'post_close_transition',
                'title': 'Post-Close Transition Assessment',
                'title_ar': 'تقييم مرحلة الانتقال بعد الإغلاق',
                'order': 4,
                'narrative_prompt': (
                    'The deal closes. Day 60 post-close: the professional CEO you installed is '
                    'clashing with the founder\'s son over operational decisions. The daughter is '
                    'pushing for aggressive expansion the fund hasn\'t approved. Employee morale dipped '
                    '12% according to the first engagement survey — long-tenured staff feel the family '
                    'culture is eroding. The 100-day plan needs a course correction.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'governance_reset',
                        'label': 'Call a governance reset: clarify decision rights in a formal board session',
                        'label_ar': 'أجرِ إعادة ضبط للحوكمة: وضّح صلاحيات القرار في جلسة رسمية لمجلس الإدارة',
                        'description': 'Ambiguity breeds conflict — written roles prevent future disputes',
                    },
                    {
                        'id': 'culture_preservation',
                        'label': 'Launch a culture preservation initiative: keep family values while adding professional rigor',
                        'label_ar': 'أطلق مبادرة للحفاظ على الثقافة: أبقِ قيم العائلة مع إضافة الانضباط المهني',
                        'description': 'Employees joined because of the family feel — losing it costs talent',
                    },
                    {
                        'id': 'founder_mediation',
                        'label': 'Bring the founder back as chairman emeritus to mediate the transition',
                        'label_ar': 'أعِد المؤسس كرئيس فخري للتوسط في عملية الانتقال',
                        'description': 'The founder\'s presence reassures employees and children alike',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 18,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # strategic-alliance
    # ------------------------------------------------------------------
    def _strategic_alliance(self):
        return [
            {
                'phase_id': 'alliance_catalyst',
                'title': 'The Alliance Catalyst',
                'title_ar': 'المحفّز للتحالف',
                'order': 0,
                'narrative_prompt': (
                    'NovaPharma and Zenith Biologics are rivals in the oncology space, but neither '
                    'has the resources to develop a promising rare disease treatment alone. NovaPharma '
                    'has the molecule and clinical data; Zenith has the manufacturing platform and '
                    'regulatory expertise in orphan drugs. The FDA has granted fast-track designation, '
                    'creating a narrow window. Trust between the two companies is minimal after a '
                    'patent dispute two years ago.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'neutral_facilitator',
                        'label': 'Engage a neutral third-party facilitator to broker initial conversations',
                        'label_ar': 'استعِن بوسيط محايد لتسهيل المحادثات الأولية',
                        'description': 'A trusted intermediary lowers the risk of early miscommunication',
                    },
                    {
                        'id': 'ceo_direct',
                        'label': 'Arrange a CEO-to-CEO meeting: direct leadership engagement builds trust faster',
                        'label_ar': 'رتّب اجتماعاً مباشراً بين الرئيسين التنفيذيين: المشاركة المباشرة تبني الثقة أسرع',
                        'description': 'Top-level commitment signals seriousness to both organizations',
                    },
                    {
                        'id': 'pilot_project',
                        'label': 'Start with a small pilot: co-fund a preclinical study before committing to full alliance',
                        'label_ar': 'ابدأ بمشروع تجريبي صغير: موّلا معاً دراسة ما قبل سريرية قبل الالتزام بتحالف كامل',
                        'description': 'Low-risk test of working together before the high-stakes commitment',
                    },
                ],
                'transitions': {
                    'neutral_facilitator': 'capability_evaluation',
                    'ceo_direct': 'capability_evaluation',
                    'pilot_project': 'capability_evaluation',
                },
                'max_phase_score': 17,
            },
            {
                'phase_id': 'capability_evaluation',
                'title': 'Partner Capability & Conflict Assessment',
                'title_ar': 'تقييم قدرات الشريك وتعارض المصالح',
                'order': 1,
                'narrative_prompt': (
                    'Initial discussions are promising, but due diligence surfaces concerns. Zenith '
                    'is quietly developing a competing molecule in an adjacent indication. NovaPharma\'s '
                    'lead scientist has a history of difficulty collaborating with external teams. '
                    'Both companies\' legal departments are flagging IP ownership issues. Additionally, '
                    'Zenith\'s manufacturing facility will need a $15M upgrade to handle the specialized '
                    'production requirements.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'ip_firewall',
                        'label': 'Establish strict IP firewalls: define what is shared vs. proprietary from day one',
                        'label_ar': 'أنشئ جدران حماية صارمة للملكية الفكرية: حدد ما هو مشترك مقابل ما هو ملكية خاصة من اليوم الأول',
                        'description': 'Clear IP boundaries prevent the most common alliance failure mode',
                    },
                    {
                        'id': 'competing_program',
                        'label': 'Demand Zenith pause their competing molecule program as a condition of alliance',
                        'label_ar': 'اطلب من زينيث إيقاف برنامج الجزيء المنافس كشرط للتحالف',
                        'description': 'Eliminates the conflict but may be a dealbreaker for Zenith',
                    },
                    {
                        'id': 'joint_steering',
                        'label': 'Create a joint steering committee with both scientific and commercial oversight',
                        'label_ar': 'أنشئ لجنة توجيهية مشتركة بإشراف علمي وتجاري',
                        'description': 'Transparency through governance reduces the need for restrictive clauses',
                    },
                ],
                'transitions': {
                    'ip_firewall': 'governance_model',
                    'competing_program': 'governance_model',
                    'joint_steering': 'governance_model',
                },
                'max_phase_score': 23,
            },
            {
                'phase_id': 'governance_model',
                'title': 'Alliance Governance Model',
                'title_ar': 'نموذج حوكمة التحالف',
                'order': 2,
                'narrative_prompt': (
                    'Both sides agree to proceed. Now you must design the governance structure. '
                    'NovaPharma wants operational control since they own the molecule. Zenith argues '
                    'their manufacturing and regulatory expertise justifies equal decision-making power. '
                    'The total investment is estimated at $80M over 4 years. Revenue split, cost sharing, '
                    'and exit rights all need to be resolved before signing.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'equal_jv',
                        'label': 'Form a 50/50 joint venture with an independent board and dedicated management team',
                        'label_ar': 'أسس مشروعاً مشتركاً 50/50 بمجلس إدارة مستقل وفريق إدارة متفرّغ',
                        'description': 'Full commitment and shared governance, but slow decision-making',
                    },
                    {
                        'id': 'lead_partner',
                        'label': 'Lead partner model: NovaPharma leads development, Zenith leads manufacturing with veto rights',
                        'label_ar': 'نموذج الشريك القائد: نوفافارما تقود التطوير، وزينيث تقود التصنيع مع حق النقض',
                        'description': 'Clear accountability by function, but veto rights can create gridlock',
                    },
                    {
                        'id': 'contractual_alliance',
                        'label': 'Contractual alliance without a joint entity: detailed service agreements between the two companies',
                        'label_ar': 'تحالف تعاقدي بدون كيان مشترك: اتفاقيات خدمة مفصّلة بين الشركتين',
                        'description': 'Lightest structure, easiest to unwind, but weakest commitment signal',
                    },
                ],
                'transitions': {
                    'equal_jv': 'early_operations',
                    'lead_partner': 'early_operations',
                    'contractual_alliance': 'early_operations',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'early_operations',
                'title': 'Launching the Alliance & Managing Early Conflicts',
                'title_ar': 'إطلاق التحالف وإدارة النزاعات المبكرة',
                'order': 3,
                'narrative_prompt': (
                    'Six months into the alliance, conflicts emerge. NovaPharma\'s scientists refuse '
                    'to share raw data with Zenith\'s team, citing IP concerns. Zenith\'s manufacturing '
                    'upgrade is behind schedule and over budget by $3M. A Phase II trial design '
                    'disagreement has stalled progress for three weeks. Both CEOs are getting calls '
                    'from their boards questioning the alliance\'s viability.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'escalation_protocol',
                        'label': 'Activate the formal escalation protocol: unresolved issues go to the joint steering committee within 48 hours',
                        'label_ar': 'فعّل بروتوكول التصعيد الرسمي: القضايا المعلّقة تُحال للجنة التوجيهية خلال 48 ساعة',
                        'description': 'Process-driven conflict resolution prevents emotional decision-making',
                    },
                    {
                        'id': 'co_location',
                        'label': 'Co-locate the core team: move 10 scientists from each company into a shared lab for 6 months',
                        'label_ar': 'أسكن الفريق الأساسي معاً: انقل 10 علماء من كل شركة إلى مختبر مشترك لـ6 أشهر',
                        'description': 'Proximity builds trust faster than any contract clause',
                    },
                    {
                        'id': 'independent_audit',
                        'label': 'Commission an independent project audit to assess root causes and recommend corrective actions',
                        'label_ar': 'اطلب تدقيقاً مستقلاً للمشروع لتقييم الأسباب الجذرية والتوصية بإجراءات تصحيحية',
                        'description': 'Neutral assessment depersonalizes blame and focuses on solutions',
                    },
                ],
                'transitions': {'default': 'alliance_performance'},
                'max_phase_score': 22,
            },
            {
                'phase_id': 'alliance_performance',
                'title': 'Alliance Performance & Relationship Evaluation',
                'title_ar': 'تقييم أداء التحالف والعلاقة',
                'order': 4,
                'narrative_prompt': (
                    'Year one review: the Phase II trial launched 4 months late but early efficacy '
                    'data is promising. Manufacturing issues are resolved and Zenith\'s upgraded '
                    'facility passed FDA inspection. However, the relationship remains fragile. '
                    'NovaPharma\'s board is considering whether to continue, acquire Zenith\'s share, '
                    'or license the molecule to a larger pharma company. The alliance contract allows '
                    'renegotiation at the 18-month mark.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'deepen_alliance',
                        'label': 'Deepen the alliance: extend the scope to include two additional indications',
                        'label_ar': 'عمّق التحالف: وسّع النطاق ليشمل مؤشرين علاجيين إضافيين',
                        'description': 'Double down on a relationship that is producing results despite friction',
                    },
                    {
                        'id': 'buyout_partner',
                        'label': 'Offer to buy out Zenith\'s share: the data is valuable enough to go alone',
                        'label_ar': 'اعرض شراء حصة زينيث: البيانات قيّمة بما يكفي للمضي وحدك',
                        'description': 'Full control but loses Zenith\'s manufacturing expertise',
                    },
                    {
                        'id': 'structured_exit',
                        'label': 'Maintain the alliance as-is with improved KPIs and a structured exit clause at Phase III',
                        'label_ar': 'حافظ على التحالف كما هو مع مؤشرات أداء محسّنة وشرط خروج منظّم عند المرحلة الثالثة',
                        'description': 'Balanced approach: commitment with a clear off-ramp if results disappoint',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 18,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # risk-identification
    # ------------------------------------------------------------------
    def _risk_identification(self):
        return [
            {
                'phase_id': 'launch_pressure',
                'title': 'Launch Pressure Without Risk Assessment',
                'title_ar': 'ضغط الإطلاق بدون تقييم مخاطر',
                'order': 0,
                'narrative_prompt': (
                    'FinEdge, a fintech startup, is 8 weeks from launching its digital lending '
                    'platform in a market with strict consumer lending regulations. The CEO has '
                    'promised investors a Q3 launch. The CTO admits no formal risk assessment has '
                    'been conducted — the team has been heads-down building. The compliance officer, '
                    'hired just 3 weeks ago, flags this as a critical gap.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'full_stop',
                        'label': 'Pause launch preparations: no go-live until a comprehensive risk assessment is complete',
                        'label_ar': 'أوقف تحضيرات الإطلاق: لا إطلاق حتى يكتمل تقييم شامل للمخاطر',
                        'description': 'The safest option but delays the launch and frustrates investors',
                    },
                    {
                        'id': 'parallel_track',
                        'label': 'Run risk assessment in parallel with launch prep: 2-week sprint to identify critical risks',
                        'label_ar': 'أجرِ تقييم المخاطر بالتوازي مع تحضيرات الإطلاق: سباق أسبوعين لتحديد المخاطر الحرجة',
                        'description': 'Pragmatic compromise — identifies showstoppers without stopping everything',
                    },
                    {
                        'id': 'soft_launch',
                        'label': 'Proceed with a limited soft launch to 500 users while conducting the full assessment',
                        'label_ar': 'تابع بإطلاق تجريبي محدود لـ500 مستخدم أثناء إجراء التقييم الكامل',
                        'description': 'Real-world data reveals risks that workshops cannot, but exposure is real',
                    },
                ],
                'transitions': {
                    'full_stop': 'systematic_identification',
                    'parallel_track': 'systematic_identification',
                    'soft_launch': 'systematic_identification',
                },
                'max_phase_score': 17,
            },
            {
                'phase_id': 'systematic_identification',
                'title': 'Systematic Risk Identification',
                'title_ar': 'التحديد المنهجي للمخاطر',
                'order': 1,
                'narrative_prompt': (
                    'The risk identification workshop begins. Four categories are on the board: '
                    'Regulatory (licensing requirements, data privacy, anti-money laundering), '
                    'Technology (platform security, uptime, third-party API dependencies), '
                    'Operational (fraud detection, customer verification, dispute handling), and '
                    'Market (interest rate volatility, competitor response, customer adoption). '
                    'The team has identified 34 potential risks in 2 hours. The list is overwhelming.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'expert_interviews',
                        'label': 'Bring in domain experts: a banking regulator consultant, a cybersecurity auditor, and a lending veteran',
                        'label_ar': 'استعِن بخبراء متخصصين: مستشار تنظيمي مصرفي، ومدقق أمن سيبراني، وخبير إقراض',
                        'description': 'Experts identify blind spots the internal team cannot see',
                    },
                    {
                        'id': 'scenario_analysis',
                        'label': 'Run scenario analysis: "What could go wrong in week 1, month 1, and month 6?"',
                        'label_ar': 'أجرِ تحليل سيناريوهات: "ما الذي يمكن أن يسوء في الأسبوع الأول والشهر الأول والشهر السادس؟"',
                        'description': 'Time-based scenarios surface risks that category-based lists miss',
                    },
                    {
                        'id': 'pre_mortem',
                        'label': 'Conduct a pre-mortem: "It\'s 6 months from now and the platform failed. What happened?"',
                        'label_ar': 'أجرِ تحليل ما قبل الفشل: "نحن بعد 6 أشهر من الآن والمنصة فشلت. ماذا حدث؟"',
                        'description': 'Inverting the question unlocks risks people are reluctant to voice',
                    },
                ],
                'transitions': {
                    'expert_interviews': 'risk_prioritization',
                    'scenario_analysis': 'risk_prioritization',
                    'pre_mortem': 'risk_prioritization',
                },
                'max_phase_score': 24,
            },
            {
                'phase_id': 'risk_prioritization',
                'title': 'Risk Prioritization with the Risk Matrix',
                'title_ar': 'ترتيب المخاطر باستخدام مصفوفة المخاطر',
                'order': 2,
                'narrative_prompt': (
                    'After refinement, 18 meaningful risks remain. The team must prioritize using a '
                    'likelihood-impact matrix. A heated debate erupts: the CTO argues that platform '
                    'downtime (high likelihood, medium impact) should be the top priority, while the '
                    'compliance officer insists that AML violations (low likelihood, catastrophic impact) '
                    'must come first. The CEO just wants to know which risks could kill the company '
                    'versus which are manageable setbacks.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'quantitative_scoring',
                        'label': 'Use quantitative scoring: assign dollar values to impact and probability percentages',
                        'label_ar': 'استخدم التقييم الكمّي: خصص قيماً مالية للتأثير ونسباً مئوية للاحتمالية',
                        'description': 'Numbers cut through debate — expected loss = probability x impact',
                    },
                    {
                        'id': 'tiered_classification',
                        'label': 'Classify risks into 3 tiers: existential (could shut us down), significant (costly but survivable), minor (manageable)',
                        'label_ar': 'صنّف المخاطر إلى 3 مستويات: وجودية (قد تغلقنا)، جوهرية (مكلفة لكن يمكن النجاة)، ثانوية (يمكن إدارتها)',
                        'description': 'Simple framework that everyone can understand and rally behind',
                    },
                    {
                        'id': 'velocity_factor',
                        'label': 'Add a velocity dimension: how fast would this risk materialize? Fast-moving risks need immediate attention',
                        'label_ar': 'أضف بُعد السرعة: ما سرعة تحقق هذا الخطر؟ المخاطر سريعة الحركة تحتاج اهتماماً فورياً',
                        'description': 'A slow-moving existential risk is less urgent than a fast-moving significant one',
                    },
                ],
                'transitions': {
                    'quantitative_scoring': 'risk_register_build',
                    'tiered_classification': 'risk_register_build',
                    'velocity_factor': 'risk_register_build',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'risk_register_build',
                'title': 'Building the Risk Register & Assigning Owners',
                'title_ar': 'بناء سجل المخاطر وتعيين المسؤولين',
                'order': 3,
                'narrative_prompt': (
                    'The prioritized list is ready. The top 5 risks are: (1) AML compliance failure — '
                    'regulatory shutdown, (2) data breach — reputational and legal damage, (3) loan '
                    'default model failure — financial losses, (4) payment processor dependency — single '
                    'point of failure, (5) customer identity fraud — operational and legal exposure. '
                    'Each risk needs an owner, a mitigation plan, trigger indicators, and a review cadence.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'dedicated_risk_owners',
                        'label': 'Assign dedicated risk owners from the leadership team — each executive owns 1-2 top risks',
                        'label_ar': 'عيّن مسؤولين مخصصين من فريق القيادة — كل مسؤول تنفيذي يمتلك 1-2 من المخاطر العليا',
                        'description': 'Senior ownership ensures risks get budget and attention',
                    },
                    {
                        'id': 'cross_functional_pods',
                        'label': 'Form cross-functional risk pods: each pod has engineering, legal, and operations representation',
                        'label_ar': 'شكّل فرق مخاطر متعددة التخصصات: كل فريق يضم تمثيلاً هندسياً وقانونياً وتشغيلياً',
                        'description': 'Risks are multidimensional — pods mirror that complexity',
                    },
                    {
                        'id': 'automated_monitoring',
                        'label': 'Invest in automated monitoring first: dashboards with real-time risk indicators before assigning human owners',
                        'label_ar': 'استثمر في المراقبة الآلية أولاً: لوحات معلومات بمؤشرات مخاطر فورية قبل تعيين مسؤولين',
                        'description': 'Systems catch risks faster than people — but someone must still respond',
                    },
                ],
                'transitions': {'default': 'pre_launch_audit'},
                'max_phase_score': 22,
            },
            {
                'phase_id': 'pre_launch_audit',
                'title': 'Pre-Launch Risk Audit',
                'title_ar': 'تدقيق المخاطر قبل الإطلاق',
                'order': 4,
                'narrative_prompt': (
                    'One week before go-live. The risk register is built, owners are assigned, and '
                    'monitoring dashboards are live. However, the external auditor flags two open items: '
                    'the AML transaction monitoring system has not been stress-tested at scale, and the '
                    'disaster recovery plan has never been executed in a live environment. The CEO asks: '
                    '"Can we launch with these gaps, or do we delay again?"'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'conditional_launch',
                        'label': 'Launch with conditions: go live with reduced transaction limits until both items are resolved',
                        'label_ar': 'أطلق بشروط: ابدأ بحدود معاملات مخفّضة حتى يتم حل كلا البندين',
                        'description': 'Limits exposure while maintaining momentum — pragmatic risk acceptance',
                    },
                    {
                        'id': 'two_week_delay',
                        'label': 'Delay launch 2 weeks: stress-test the AML system and run a full disaster recovery drill',
                        'label_ar': 'أجّل الإطلاق أسبوعين: اختبر نظام مكافحة غسيل الأموال تحت الضغط وأجرِ تمريناً كاملاً للتعافي من الكوارث',
                        'description': 'Two weeks is a small price for avoiding a catastrophic failure at launch',
                    },
                    {
                        'id': 'accept_and_mitigate',
                        'label': 'Accept the residual risk: launch on schedule with a rapid response team on standby for the first 30 days',
                        'label_ar': 'اقبل المخاطر المتبقية: أطلق في الموعد مع فريق استجابة سريعة جاهز لأول 30 يوماً',
                        'description': 'Every launch carries residual risk — the question is whether it is tolerable',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 17,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # risk-mitigation
    # ------------------------------------------------------------------
    def _risk_mitigation(self):
        return [
            {
                'phase_id': 'project_context',
                'title': 'Mega-Project in Uncertain Territory',
                'title_ar': 'مشروع ضخم في منطقة غير مستقرة',
                'order': 0,
                'narrative_prompt': (
                    'Atlas Construction International has been awarded a $500M infrastructure project '
                    'to build a highway network in a Central African nation. Local elections are in 6 '
                    'months and the opposition party has threatened to "review all foreign contracts." '
                    'The project timeline is 4 years. Your team of 1,200 workers (400 expats, 800 local) '
                    'is mobilizing. Insurance underwriters are requesting a risk mitigation plan before '
                    'issuing the performance bond.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'political_intelligence',
                        'label': 'Hire a political risk consultancy to assess election scenarios and their impact on the contract',
                        'label_ar': 'استعِن بشركة استشارات مخاطر سياسية لتقييم سيناريوهات الانتخابات وتأثيرها على العقد',
                        'description': 'Understanding the political landscape is prerequisite to any mitigation strategy',
                    },
                    {
                        'id': 'stakeholder_mapping',
                        'label': 'Map all stakeholders: government officials, local communities, subcontractors, and opposition leaders',
                        'label_ar': 'ارسم خريطة لجميع أصحاب المصلحة: مسؤولون حكوميون، مجتمعات محلية، مقاولون فرعيون، وقادة المعارضة',
                        'description': 'You cannot mitigate what you do not understand — stakeholders are the risk map',
                    },
                    {
                        'id': 'contract_review',
                        'label': 'Review the contract for force majeure, termination, and government change clauses',
                        'label_ar': 'راجع العقد بحثاً عن بنود القوة القاهرة والإنهاء وتغيير الحكومة',
                        'description': 'The contract is your first line of defense — know what protections exist',
                    },
                ],
                'transitions': {
                    'political_intelligence': 'risk_exposure_assessment',
                    'stakeholder_mapping': 'risk_exposure_assessment',
                    'contract_review': 'risk_exposure_assessment',
                },
                'max_phase_score': 18,
            },
            {
                'phase_id': 'risk_exposure_assessment',
                'title': 'Assessing Political, Financial & Operational Exposure',
                'title_ar': 'تقييم التعرض السياسي والمالي والتشغيلي',
                'order': 1,
                'narrative_prompt': (
                    'The risk assessment reveals three critical exposure areas. Political: 40% chance '
                    'the opposition wins and attempts contract renegotiation. Financial: $80M in '
                    'equipment is already in-country and cannot be easily moved; monthly burn rate is '
                    '$12M. Operational: local subcontractors have ties to both political parties and '
                    'may refuse to work depending on the election outcome. A local community group is '
                    'demanding 30% local hiring instead of the contractual 20%.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'scenario_modeling',
                        'label': 'Build a financial scenario model: best case, base case, and worst case with probability-weighted outcomes',
                        'label_ar': 'ابنِ نموذج سيناريوهات مالية: أفضل حالة، حالة أساسية، وأسوأ حالة بنتائج مرجّحة بالاحتمالات',
                        'description': 'Quantifying exposure in dollars enables rational mitigation decisions',
                    },
                    {
                        'id': 'local_partnerships',
                        'label': 'Strengthen local partnerships: increase local hiring to 30% and partner with community leaders proactively',
                        'label_ar': 'عزّز الشراكات المحلية: ارفع التوظيف المحلي إلى 30% وتشارك مع قادة المجتمع استباقياً',
                        'description': 'Community goodwill is the best insurance against political disruption',
                    },
                    {
                        'id': 'opposition_engagement',
                        'label': 'Quietly engage with opposition leaders: ensure the project is seen as serving the people, not just the government',
                        'label_ar': 'تواصل بهدوء مع قادة المعارضة: تأكد أن المشروع يُنظر إليه كخدمة للشعب وليس للحكومة فقط',
                        'description': 'Bipartisan support makes the project survive any election outcome',
                    },
                ],
                'transitions': {
                    'scenario_modeling': 'mitigation_strategy',
                    'local_partnerships': 'mitigation_strategy',
                    'opposition_engagement': 'mitigation_strategy',
                },
                'max_phase_score': 24,
            },
            {
                'phase_id': 'mitigation_strategy',
                'title': 'Choosing Risk Mitigation Strategies',
                'title_ar': 'اختيار استراتيجيات تخفيف المخاطر',
                'order': 2,
                'narrative_prompt': (
                    'For each major risk, you must choose a strategy: transfer (insurance, guarantees), '
                    'avoid (restructure to eliminate the risk), mitigate (reduce likelihood or impact), '
                    'or accept (proceed with monitoring). Political risk insurance costs $4.2M annually. '
                    'Restructuring the contract as a BOT (Build-Operate-Transfer) could reduce political '
                    'exposure but changes the economics. Accelerating the timeline to complete critical '
                    'phases before the election is possible but would cost an extra $8M.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'transfer_insurance',
                        'label': 'Transfer via insurance: purchase political risk and performance bond insurance for $4.2M/year',
                        'label_ar': 'انقل عبر التأمين: اشترِ تأمين مخاطر سياسية وضمان أداء بـ4.2 مليون$/سنة',
                        'description': 'Financial protection but does not prevent project disruption itself',
                    },
                    {
                        'id': 'mitigate_accelerate',
                        'label': 'Mitigate by accelerating: invest $8M to complete 40% of the project before elections',
                        'label_ar': 'خفف بالتسريع: استثمر 8 ملايين$ لإنجاز 40% من المشروع قبل الانتخابات',
                        'description': 'A partially complete project is harder to cancel — creates political switching costs',
                    },
                    {
                        'id': 'avoid_restructure',
                        'label': 'Avoid by restructuring: convert to a BOT model where you retain ownership until handover',
                        'label_ar': 'تجنّب بإعادة الهيكلة: حوّل إلى نموذج BOT حيث تحتفظ بالملكية حتى التسليم',
                        'description': 'Changes the risk profile fundamentally but requires contract renegotiation',
                    },
                ],
                'transitions': {
                    'transfer_insurance': 'implementation',
                    'mitigate_accelerate': 'implementation',
                    'avoid_restructure': 'implementation',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'implementation',
                'title': 'Implementing Risk Mitigation Measures',
                'title_ar': 'تنفيذ إجراءات تخفيف المخاطر',
                'order': 3,
                'narrative_prompt': (
                    'Implementation is underway. The insurance policy is secured but has a 90-day '
                    'waiting period on political risk claims. The acceleration plan requires hiring '
                    '200 additional workers and running double shifts. Your project manager warns '
                    'that acceleration increases safety risks — two near-miss incidents occurred last '
                    'week. Meanwhile, the opposition party just announced they will "nationalize all '
                    'foreign infrastructure projects" if elected. Markets react; the local currency '
                    'drops 8% against the dollar.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'hedging_safety',
                        'label': 'Dual response: hedge currency exposure with forward contracts AND pause acceleration to address safety',
                        'label_ar': 'استجابة مزدوجة: تحوّط من تقلبات العملة بعقود آجلة وأوقف التسريع لمعالجة السلامة',
                        'description': 'Address the new financial risk without creating operational risk',
                    },
                    {
                        'id': 'evacuate_assets',
                        'label': 'Begin quietly moving movable assets to a neighboring country as a precaution',
                        'label_ar': 'ابدأ بنقل الأصول المتحركة بهدوء إلى دولة مجاورة كإجراء احترازي',
                        'description': 'Protects $80M in equipment, but if discovered, signals lack of commitment',
                    },
                    {
                        'id': 'double_down',
                        'label': 'Double down on acceleration: the best defense is making the project indispensable to voters',
                        'label_ar': 'ضاعف التسريع: أفضل دفاع هو جعل المشروع لا غنى عنه للناخبين',
                        'description': 'High risk, high reward — a visible project benefits are hard to reverse politically',
                    },
                ],
                'transitions': {'default': 'crisis_test'},
                'max_phase_score': 23,
            },
            {
                'phase_id': 'crisis_test',
                'title': 'The Crisis Tests the Plan',
                'title_ar': 'الأزمة تختبر الخطة',
                'order': 4,
                'narrative_prompt': (
                    'The opposition wins the election. Within 48 hours, the new government announces '
                    'a "review of all foreign contracts" and orders a temporary work stoppage on your '
                    'project. Your 1,200 workers are idle. The insurance company says the waiting '
                    'period has not yet elapsed. The local community, where you invested in goodwill, '
                    'organizes a public demonstration in support of the project — they need the jobs. '
                    'Your board wants a recommendation within 24 hours.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'diplomatic_channel',
                        'label': 'Activate diplomatic channels: engage your home country\'s embassy and international arbitration clause',
                        'label_ar': 'فعّل القنوات الدبلوماسية: أشرك سفارة بلدك وبند التحكيم الدولي',
                        'description': 'Formal legal and diplomatic protection — slow but authoritative',
                    },
                    {
                        'id': 'negotiate_directly',
                        'label': 'Request a direct meeting with the new minister: propose modified terms that serve the new government\'s agenda',
                        'label_ar': 'اطلب اجتماعاً مباشراً مع الوزير الجديد: اقترح شروطاً معدّلة تخدم أجندة الحكومة الجديدة',
                        'description': 'Pragmatic engagement — the new government may want to renegotiate, not cancel',
                    },
                    {
                        'id': 'leverage_community',
                        'label': 'Leverage community support: the public demonstration shows the project has local backing',
                        'label_ar': 'استفد من دعم المجتمع: المظاهرة العامة تُظهر أن المشروع يحظى بدعم محلي',
                        'description': 'Community pressure is more powerful than legal threats in a young democracy',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # crisis-management
    # ------------------------------------------------------------------
    def _crisis_management(self):
        return [
            {
                'phase_id': 'crisis_erupts',
                'title': 'The Crisis Erupts',
                'title_ar': 'اندلاع الأزمة',
                'order': 0,
                'narrative_prompt': (
                    'GreenLeaf Foods, a $2B food and beverage company, receives 14 reports of severe '
                    'allergic reactions linked to its flagship organic juice line in a single weekend. '
                    'Three hospitalizations are confirmed. A consumer posts a video of a swollen face '
                    'after drinking the juice — it has 2.3 million views and climbing. Local news picks '
                    'up the story. The company\'s social media is flooded with panicked customers. It\'s '
                    'Sunday evening and the CEO is on vacation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'activate_team',
                        'label': 'Activate the crisis management team immediately: recall the CEO, assemble legal, PR, operations, and quality',
                        'label_ar': 'فعّل فريق إدارة الأزمات فوراً: استدعِ الرئيس التنفيذي، واجمع الفرق القانونية والعلاقات العامة والعمليات والجودة',
                        'description': 'Speed of response in the first 24 hours defines the entire crisis outcome',
                    },
                    {
                        'id': 'social_response',
                        'label': 'Post an immediate social media response: "We are aware and investigating. Consumer safety is our top priority."',
                        'label_ar': 'انشر استجابة فورية على وسائل التواصل: "نحن على علم ونحقق. سلامة المستهلك أولويتنا القصوى."',
                        'description': 'Silence is interpreted as indifference — say something, even before you know everything',
                    },
                    {
                        'id': 'gather_facts',
                        'label': 'Gather facts before responding publicly: contact the hospitals, verify the reports, identify the batches',
                        'label_ar': 'اجمع الحقائق قبل الرد علنياً: تواصل مع المستشفيات، تحقق من البلاغات، حدد الدفعات',
                        'description': 'A premature statement that proves wrong will make the crisis much worse',
                    },
                ],
                'transitions': {
                    'activate_team': 'scope_determination',
                    'social_response': 'scope_determination',
                    'gather_facts': 'scope_determination',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'scope_determination',
                'title': 'Determining Scope & Root Cause',
                'title_ar': 'تحديد النطاق والسبب الجذري',
                'order': 1,
                'narrative_prompt': (
                    'Monday morning. The crisis team is assembled. Lab results from the first batch '
                    'of returned products show traces of undeclared tree nut protein — a major allergen '
                    'not listed on the label. The contamination appears to originate from a shared '
                    'production line at a third-party co-packer. Three production batches spanning 6 '
                    'weeks and an estimated 180,000 units are potentially affected. The co-packer '
                    'claims they followed GreenLeaf\'s specifications exactly.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'full_audit',
                        'label': 'Send a quality team to the co-packer immediately: audit the production line, review cleaning protocols, and test retained samples',
                        'label_ar': 'أرسل فريق جودة للمصنّع المشترك فوراً: دقق خط الإنتاج، راجع بروتوكولات التنظيف، واختبر العينات المحتفظ بها',
                        'description': 'Root cause must be confirmed before deciding recall scope',
                    },
                    {
                        'id': 'trace_distribution',
                        'label': 'Trace the distribution chain: identify exactly which retailers and regions received the affected batches',
                        'label_ar': 'تتبّع سلسلة التوزيع: حدد بدقة أي تجار التجزئة والمناطق استلمت الدفعات المتأثرة',
                        'description': 'Knowing where the product is enables targeted response instead of blanket panic',
                    },
                    {
                        'id': 'fda_notification',
                        'label': 'Proactively notify the FDA before they contact you: demonstrate transparency and responsibility',
                        'label_ar': 'أبلِغ إدارة الغذاء والدواء استباقياً قبل أن يتواصلوا معك: أظهر الشفافية والمسؤولية',
                        'description': 'Regulators penalize concealment far more harshly than the contamination itself',
                    },
                ],
                'transitions': {
                    'full_audit': 'response_strategy',
                    'trace_distribution': 'response_strategy',
                    'fda_notification': 'response_strategy',
                },
                'max_phase_score': 24,
            },
            {
                'phase_id': 'response_strategy',
                'title': 'Crisis Response Strategy',
                'title_ar': 'استراتيجية الاستجابة للأزمة',
                'order': 2,
                'narrative_prompt': (
                    'The full picture: 3 batches contaminated, 180,000 units in market, 23 confirmed '
                    'allergic reactions, 5 hospitalizations (all recovered). The media narrative is '
                    'shifting from "contamination" to "cover-up" because GreenLeaf has not yet issued '
                    'a formal statement. Your legal team advises caution — admitting fault could expose '
                    'the company to lawsuits. Your PR team says silence is destroying the brand. The '
                    'stock price dropped 11% in pre-market trading.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'full_recall',
                        'label': 'Announce a voluntary recall of all 3 batches with a CEO video apology and full transparency',
                        'label_ar': 'أعلن عن سحب طوعي لجميع الدفعات الثلاث مع فيديو اعتذار من الرئيس التنفيذي وشفافية كاملة',
                        'description': 'Maximum transparency — costly short-term but builds long-term trust',
                    },
                    {
                        'id': 'targeted_recall',
                        'label': 'Targeted recall: only the confirmed contaminated batch, with broader testing of the other two',
                        'label_ar': 'سحب مستهدف: فقط الدفعة الملوّثة المؤكدة، مع اختبارات أوسع للدفعتين الأخريين',
                        'description': 'Proportionate response — limits financial damage while protecting consumers',
                    },
                    {
                        'id': 'precautionary_all',
                        'label': 'Precautionary recall of the entire juice line (not just affected batches): nuclear option to show seriousness',
                        'label_ar': 'سحب احترازي لخط العصائر بالكامل (ليس فقط الدفعات المتأثرة): الخيار الحاسم لإظهار الجدية',
                        'description': 'Overwhelming response that controls the narrative but costs $15M+',
                    },
                ],
                'transitions': {
                    'full_recall': 'response_execution',
                    'targeted_recall': 'response_execution',
                    'precautionary_all': 'response_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'response_execution',
                'title': 'Executing the Crisis Response',
                'title_ar': 'تنفيذ خطة الاستجابة للأزمة',
                'order': 3,
                'narrative_prompt': (
                    'The recall is announced. Within hours: 4,200 retailers need product removal '
                    'instructions, a consumer hotline is overwhelmed with 800 calls per hour, a class '
                    'action lawsuit is filed, and a competing brand runs an ad saying "Our juice is '
                    'made in our own facilities — always." Your logistics team estimates full product '
                    'retrieval will take 10 days. An employee at the co-packer leaks internal emails '
                    'suggesting the cleaning protocol was skipped — the story goes viral.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'war_room',
                        'label': 'Establish a 24/7 war room: dedicated teams for logistics, communications, legal, and customer care running in parallel',
                        'label_ar': 'أنشئ غرفة عمليات على مدار الساعة: فرق مخصصة للوجستيات والاتصالات والشؤون القانونية وخدمة العملاء تعمل بالتوازي',
                        'description': 'Parallel execution with central coordination prevents bottlenecks',
                    },
                    {
                        'id': 'ceo_media_tour',
                        'label': 'Put the CEO on a media tour: morning shows, press conference, social media live Q&A',
                        'label_ar': 'أرسل الرئيس التنفيذي في جولة إعلامية: برامج صباحية، مؤتمر صحفي، جلسة أسئلة مباشرة على وسائل التواصل',
                        'description': 'The CEO is the face of accountability — hiding them signals guilt',
                    },
                    {
                        'id': 'copacker_action',
                        'label': 'Terminate the co-packer contract publicly and announce in-house production transition',
                        'label_ar': 'أنهِ عقد المصنّع المشترك علنياً وأعلن عن الانتقال للإنتاج الداخلي',
                        'description': 'Decisive action shows accountability, but takes 6+ months to build internal capacity',
                    },
                ],
                'transitions': {'default': 'brand_recovery'},
                'max_phase_score': 22,
            },
            {
                'phase_id': 'brand_recovery',
                'title': 'Brand Recovery & Post-Crisis Review',
                'title_ar': 'استعادة العلامة التجارية ومراجعة ما بعد الأزمة',
                'order': 4,
                'narrative_prompt': (
                    'Three months later. The recall is complete. All lawsuits are consolidated into '
                    'one class action with an estimated $8M settlement. Sales of the juice line are '
                    'down 34% but stabilizing. Brand trust surveys show a 22-point drop. However, '
                    'industry analysts praise GreenLeaf\'s response as "textbook crisis management." '
                    'The new in-house production facility will be ready in 4 months. The board wants '
                    'a post-crisis strategic plan.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'transparency_campaign',
                        'label': 'Launch a radical transparency campaign: live factory cameras, batch-level testing results published online, open-door tours',
                        'label_ar': 'أطلق حملة شفافية جذرية: كاميرات مباشرة من المصنع، نتائج اختبار كل دفعة تُنشر إلكترونياً، جولات مفتوحة',
                        'description': 'Turn the crisis into a competitive advantage — become the most transparent brand in the category',
                    },
                    {
                        'id': 'product_relaunch',
                        'label': 'Reformulate and relaunch with enhanced safety certifications and a new "Clean Label" guarantee',
                        'label_ar': 'أعد الصياغة وأعد الإطلاق بشهادات سلامة معززة وضمان "ملصق نظيف" جديد',
                        'description': 'A fresh start with a product that demonstrably exceeds safety standards',
                    },
                    {
                        'id': 'systemic_overhaul',
                        'label': 'Commission an independent safety overhaul of the entire supply chain and publish the findings',
                        'label_ar': 'اطلب إصلاحاً مستقلاً شاملاً لسلامة سلسلة التوريد بأكملها وانشر النتائج',
                        'description': 'Demonstrates that the crisis catalyzed real systemic change, not just PR',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 16,
                'is_terminal': True,
            },
        ]
