"""Seed phases for Business Strategy templates batch 1: swot-analysis, five-forces, corporate-strategy, process-optimization, supply-chain."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Business Strategy batch 1 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'swot-analysis': self._swot_analysis(),
            'five-forces': self._five_forces(),
            'corporate-strategy': self._corporate_strategy(),
            'process-optimization': self._process_optimization(),
            'supply-chain': self._supply_chain(),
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
    # 1. SWOT Analysis — Consumer electronics company, smart home pivot
    # ------------------------------------------------------------------
    def _swot_analysis(self):
        return [
            {
                'phase_id': 'market_disruption_briefing',
                'title': 'Market Disruption Briefing',
                'title_ar': 'إحاطة حول التحول في السوق',
                'order': 0,
                'narrative_prompt': (
                    'You are the VP of Strategy at NovaTech, a mid-size consumer electronics company '
                    'known for portable audio devices. Revenue has declined 18% over two years as '
                    'Bluetooth speakers become commoditized. The CEO presents a board directive: '
                    'evaluate whether NovaTech should pivot into the smart home market. You have '
                    'six weeks and a cross-functional task force. Where do you begin your SWOT analysis?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'internal_audit',
                        'label': 'Start internally: audit existing capabilities, IP portfolio, and manufacturing assets',
                        'label_ar': 'ابدأ داخلياً: راجع القدرات الحالية ومحفظة الملكية الفكرية وأصول التصنيع',
                        'description': 'Understand what you already have before looking outside',
                    },
                    {
                        'id': 'market_scan',
                        'label': 'Start externally: map the smart home competitive landscape and growth projections',
                        'label_ar': 'ابدأ خارجياً: ارسم خريطة المنافسة في المنازل الذكية وتوقعات النمو',
                        'description': 'Size the opportunity before checking if you can capture it',
                    },
                    {
                        'id': 'customer_research',
                        'label': 'Start with customers: survey existing NovaTech buyers on smart home purchase intent',
                        'label_ar': 'ابدأ بالعملاء: استطلع مشتري NovaTech الحاليين حول نيتهم لشراء أجهزة منزل ذكي',
                        'description': 'Leverage your existing customer base as a beachhead',
                    },
                ],
                'transitions': {
                    'internal_audit': 'strengths_weaknesses',
                    'market_scan': 'strengths_weaknesses',
                    'customer_research': 'strengths_weaknesses',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'strengths_weaknesses',
                'title': 'Investigating Strengths & Weaknesses',
                'title_ar': 'تحليل نقاط القوة والضعف',
                'order': 1,
                'narrative_prompt': (
                    'Your internal audit reveals key findings. Strengths: 14 patents in acoustic '
                    'engineering, a loyal dealer network across 30 countries, and a strong brand '
                    'among audiophiles. Weaknesses: no software platform expertise, an aging '
                    'engineering team unfamiliar with IoT protocols, and thin cash reserves after '
                    'two loss-making quarters. How do you prioritize which weaknesses to address first?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'acquire_talent',
                        'label': 'Bridge the software gap by acquiring a small IoT startup for their team and platform',
                        'label_ar': 'سد فجوة البرمجيات بالاستحواذ على شركة IoT ناشئة صغيرة لفريقها ومنصتها',
                        'description': 'Fast capability gain, but costly and integration risk is high',
                    },
                    {
                        'id': 'strategic_partnership',
                        'label': 'Partner with a cloud platform provider to outsource the software layer',
                        'label_ar': 'أقم شراكة مع مزود منصة سحابية لإسناد طبقة البرمجيات خارجياً',
                        'description': 'Lower risk and cost, but reduced control and margin',
                    },
                    {
                        'id': 'upskill_internal',
                        'label': 'Invest in retraining existing engineers and hiring 10 IoT specialists',
                        'label_ar': 'استثمر في إعادة تدريب المهندسين الحاليين وتوظيف 10 متخصصين في إنترنت الأشياء',
                        'description': 'Builds long-term capability but takes 12-18 months to mature',
                    },
                ],
                'transitions': {
                    'acquire_talent': 'strategic_direction',
                    'strategic_partnership': 'strategic_direction',
                    'upskill_internal': 'strategic_direction',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'strategic_direction',
                'title': 'Deciding Strategic Direction',
                'title_ar': 'تحديد التوجه الاستراتيجي',
                'order': 2,
                'narrative_prompt': (
                    'Your SWOT matrix is complete. Opportunities: the smart home market is growing '
                    'at 27% CAGR and consumers want better audio in smart speakers. Threats: Amazon '
                    'and Google dominate with ecosystems, and price wars could erode margins. The '
                    'board demands a recommendation. Your CFO favors a cautious approach; the CMO '
                    'argues that delay means irrelevance. What strategy do you recommend?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'full_pivot',
                        'label': 'Full pivot: discontinue legacy audio and launch a NovaTech smart home line within 12 months',
                        'label_ar': 'تحول كامل: أوقف الأجهزة الصوتية القديمة وأطلق خط NovaTech للمنزل الذكي خلال 12 شهراً',
                        'description': 'Bold move that signals commitment but burns bridges',
                    },
                    {
                        'id': 'hybrid_approach',
                        'label': 'Hybrid: maintain core audio while launching a smart speaker as a bridge product',
                        'label_ar': 'نهج مزدوج: حافظ على الصوتيات الأساسية مع إطلاق مكبر صوت ذكي كمنتج جسري',
                        'description': 'Hedges risk but splits resources and may lack conviction',
                    },
                    {
                        'id': 'niche_premium',
                        'label': 'Niche premium: position as the audiophile smart home brand (high quality, high price)',
                        'label_ar': 'تخصص فاخر: تموضع كعلامة المنزل الذكي لعشاق الصوتيات (جودة عالية وسعر مرتفع)',
                        'description': 'Leverages brand strength and avoids competing on price with tech giants',
                    },
                ],
                'transitions': {
                    'full_pivot': 'execution_phase',
                    'hybrid_approach': 'execution_phase',
                    'niche_premium': 'execution_phase',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'execution_phase',
                'title': 'Executing the Strategic Pivot',
                'title_ar': 'تنفيذ التحول الاستراتيجي',
                'order': 3,
                'narrative_prompt': (
                    'The board approves your recommendation. Three months into execution, you face '
                    'a crisis: your key hardware supplier raises component prices by 22% citing '
                    'global chip shortages, and two senior engineers resign to join a competitor. '
                    'Meanwhile, early prototypes receive enthusiastic feedback from focus groups. '
                    'How do you adapt the execution plan?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'renegotiate_supply',
                        'label': 'Renegotiate supplier terms by offering a long-term volume commitment in exchange for stable pricing',
                        'label_ar': 'أعد التفاوض مع المورد بتقديم التزام طويل الأجل بالحجم مقابل تسعير مستقر',
                        'description': 'Locks in costs but increases commitment risk if demand falls short',
                    },
                    {
                        'id': 'dual_source',
                        'label': 'Dual-source components: qualify a second supplier in Southeast Asia to reduce dependency',
                        'label_ar': 'ازدواجية مصادر المكونات: أهّل مورداً ثانياً في جنوب شرق آسيا لتقليل الاعتماد',
                        'description': 'More resilient supply chain but adds 8-10 weeks of qualification time',
                    },
                    {
                        'id': 'redesign_cost',
                        'label': 'Redesign the product to use more readily available components without sacrificing audio quality',
                        'label_ar': 'أعد تصميم المنتج لاستخدام مكونات أكثر توفراً دون التضحية بجودة الصوت',
                        'description': 'Engineering-led cost reduction that could also shorten time to market',
                    },
                ],
                'transitions': {'default': 'outcome_evaluation'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'outcome_evaluation',
                'title': 'Evaluating Outcomes & Lessons',
                'title_ar': 'تقييم النتائج والدروس المستفادة',
                'order': 4,
                'narrative_prompt': (
                    'Twelve months after the pivot decision, NovaTech launches its first smart '
                    'speaker. First-quarter sales exceed forecast by 35%, but gross margin is 8% '
                    'below target due to lingering supply cost issues. Brand perception among '
                    'audiophiles strengthened, and two retail chains have requested exclusive '
                    'bundles. The board asks: what did the SWOT process teach us, and how should '
                    'we refine the strategy going forward?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'iterate_swot',
                        'label': 'Conduct a refreshed SWOT every quarter to catch shifts in the competitive landscape early',
                        'label_ar': 'أجرِ تحليل SWOT محدثاً كل ربع سنة لرصد التغيرات في المشهد التنافسي مبكراً',
                        'description': 'Makes strategic planning a continuous process, not a one-off exercise',
                    },
                    {
                        'id': 'double_down_strength',
                        'label': 'Double down on the audiophile brand as a moat and expand the premium smart home line',
                        'label_ar': 'ضاعف التركيز على علامة عشاق الصوتيات كميزة دفاعية ووسّع خط المنزل الذكي الفاخر',
                        'description': 'Exploit confirmed strengths while competitors race to the bottom on price',
                    },
                    {
                        'id': 'fix_margin',
                        'label': 'Prioritize fixing the margin gap before expanding: renegotiate supply and optimize production',
                        'label_ar': 'أعطِ الأولوية لإصلاح فجوة الهامش قبل التوسع: أعد التفاوض على التوريد وحسّن الإنتاج',
                        'description': 'Sustainable growth requires healthy unit economics first',
                    },
                ],
                'transitions': {'default': 'outcome_evaluation'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 2. Five Forces — SaaS startup entering enterprise HR software
    # ------------------------------------------------------------------
    def _five_forces(self):
        return [
            {
                'phase_id': 'market_entry_scenario',
                'title': 'New Market Entry Briefing',
                'title_ar': 'إحاطة حول دخول سوق جديد',
                'order': 0,
                'narrative_prompt': (
                    'You are the co-founder of TalentFlow, a SaaS startup that built an '
                    'AI-powered employee engagement tool for SMBs. After strong traction with '
                    '200 paying customers, your investors are pushing you to move upmarket into '
                    'enterprise HR software. The enterprise HR market is worth $24B but dominated '
                    'by Workday, SAP SuccessFactors, and Oracle HCM. Before committing, you need '
                    'to assess industry attractiveness using Porter\'s Five Forces.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'start_rivalry',
                        'label': 'Start by analyzing competitive rivalry: how intense is the fight among existing players?',
                        'label_ar': 'ابدأ بتحليل التنافس: ما مدى شدة المنافسة بين اللاعبين الحاليين؟',
                        'description': 'The most visible force — who is fighting for the same customers',
                    },
                    {
                        'id': 'start_barriers',
                        'label': 'Start with barriers to entry: what makes it hard for new players like you to enter?',
                        'label_ar': 'ابدأ بحواجز الدخول: ما الذي يصعّب دخول لاعبين جدد مثلك؟',
                        'description': 'Directly relevant to your situation as a potential entrant',
                    },
                    {
                        'id': 'start_buyers',
                        'label': 'Start with buyer power: how much leverage do enterprise HR buyers have?',
                        'label_ar': 'ابدأ بقوة المشترين: ما حجم نفوذ مشتري برامج الموارد البشرية للمؤسسات؟',
                        'description': 'Enterprise buyers have procurement teams and complex requirements',
                    },
                ],
                'transitions': {
                    'start_rivalry': 'forces_deep_dive',
                    'start_barriers': 'forces_deep_dive',
                    'start_buyers': 'forces_deep_dive',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'forces_deep_dive',
                'title': 'Analyzing the Five Competitive Forces',
                'title_ar': 'تحليل القوى التنافسية الخمس',
                'order': 1,
                'narrative_prompt': (
                    'Your analysis reveals a complex picture. Rivalry is high: Workday and SAP '
                    'spend $500M+ annually on R&D. Threat of new entrants is moderate — cloud '
                    'infrastructure lowers capital needs but enterprise sales cycles are 9-18 months. '
                    'Buyer power is high: enterprises demand customization, integrations, and '
                    'compliance certifications. Supplier power is low (commodity cloud hosting). '
                    'Substitution threat is rising: point solutions like Lattice and Culture Amp '
                    'are unbundling the HR suite. Which force concerns you most?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'rivalry_concern',
                        'label': 'Rivalry is the biggest risk: incumbents can outspend us 100-to-1 on sales and marketing',
                        'label_ar': 'التنافس هو الخطر الأكبر: المنافسون يستطيعون إنفاق 100 ضعف ميزانيتنا على المبيعات',
                        'description': 'Competing head-on with giants is usually a losing strategy',
                    },
                    {
                        'id': 'buyer_concern',
                        'label': 'Buyer power worries me: enterprise procurement will squeeze margins and slow deals',
                        'label_ar': 'قوة المشتري تقلقني: إدارات المشتريات ستضغط على الهوامش وتبطئ الصفقات',
                        'description': 'Long sales cycles burn cash — can a startup survive them?',
                    },
                    {
                        'id': 'substitution_opportunity',
                        'label': 'Substitution is actually our opportunity: unbundling the suite plays to our advantage',
                        'label_ar': 'التهديد البديل هو في الواقع فرصتنا: تفكيك الحزمة يصب في صالحنا',
                        'description': 'If the market is unbundling, a best-of-breed point solution can win',
                    },
                ],
                'transitions': {
                    'rivalry_concern': 'positioning_decision',
                    'buyer_concern': 'positioning_decision',
                    'substitution_opportunity': 'positioning_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'positioning_decision',
                'title': 'Deciding Positioning Strategy',
                'title_ar': 'تحديد استراتيجية التموضع',
                'order': 2,
                'narrative_prompt': (
                    'Based on your Five Forces analysis, you need to decide how TalentFlow enters '
                    'the enterprise segment. Your CTO argues for building a full HR suite to compete '
                    'with Workday. Your head of sales argues for staying focused on engagement — '
                    '"we win by being 10x better at one thing." A potential strategic partner '
                    '(a payroll company) offers a co-selling arrangement that would open doors but '
                    'limit your product roadmap. What positioning do you choose?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'best_of_breed',
                        'label': 'Best-of-breed: stay focused on AI engagement and integrate with existing HR suites via APIs',
                        'label_ar': 'الأفضل في فئته: ابقَ مركزاً على الارتباط الوظيفي بالذكاء الاصطناعي وتكامل مع الحزم عبر APIs',
                        'description': 'Smaller TAM but defensible position with faster sales cycles',
                    },
                    {
                        'id': 'platform_play',
                        'label': 'Platform play: expand into a lightweight HR platform targeting the mid-market gap',
                        'label_ar': 'منصة شاملة: توسع إلى منصة موارد بشرية خفيفة تستهدف فجوة السوق المتوسط',
                        'description': 'Larger opportunity but higher execution risk and longer timeline',
                    },
                    {
                        'id': 'channel_partner',
                        'label': 'Channel strategy: partner with the payroll company to enter enterprise through their sales team',
                        'label_ar': 'استراتيجية قنوات: شارك مع شركة الرواتب للدخول للمؤسسات عبر فريق مبيعاتهم',
                        'description': 'Faster distribution but dependency on a partner and shared economics',
                    },
                ],
                'transitions': {
                    'best_of_breed': 'market_entry_execution',
                    'platform_play': 'market_entry_execution',
                    'channel_partner': 'market_entry_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'market_entry_execution',
                'title': 'Executing Market Entry',
                'title_ar': 'تنفيذ خطة دخول السوق',
                'order': 3,
                'narrative_prompt': (
                    'Six months into your enterprise push, you land 3 enterprise pilots but close '
                    'zero paid contracts. The sales cycle is brutal: legal review alone takes 8 weeks. '
                    'Meanwhile, Workday announces a new AI engagement module that mirrors your core '
                    'features. Your SMB revenue is flat because the team is distracted by enterprise. '
                    'The board is nervous about burn rate. How do you adjust?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'enterprise_retreat',
                        'label': 'Pull back to SMB: enterprise was a distraction — recommit to the segment where you win',
                        'label_ar': 'ارجع للشركات الصغيرة: المؤسسات كانت تشتيتاً — عد للقطاع الذي تنجح فيه',
                        'description': 'Preserve cash and double down on proven product-market fit',
                    },
                    {
                        'id': 'split_teams',
                        'label': 'Split into two teams: a dedicated enterprise squad and an SMB growth team',
                        'label_ar': 'قسّم إلى فريقين: فريق مؤسسات مخصص وفريق نمو للشركات الصغيرة',
                        'description': 'Pursue both but risk spreading thin with limited resources',
                    },
                    {
                        'id': 'convert_pilots',
                        'label': 'Focus all effort on converting the 3 pilots: one enterprise win changes everything',
                        'label_ar': 'ركّز كل الجهد على تحويل المشاريع التجريبية الثلاثة: فوز مؤسسي واحد يغير كل شيء',
                        'description': 'High-stakes bet — if one converts, it validates the strategy',
                    },
                ],
                'transitions': {'default': 'outcome_assessment'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'outcome_assessment',
                'title': 'Market Entry Outcome Assessment',
                'title_ar': 'تقييم نتائج دخول السوق',
                'order': 4,
                'narrative_prompt': (
                    'After 12 months, TalentFlow closes its first enterprise deal worth $180K ARR — '
                    'a Fortune 500 retailer that chose you over Workday\'s engagement module because '
                    'your AI predictions were measurably better. However, SMB growth stalled and '
                    'churn increased to 6%. The Five Forces landscape has shifted: two more point '
                    'solution startups entered, but a major incumbent acquired one. What is your '
                    'revised assessment of industry attractiveness?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'forces_improved',
                        'label': 'The forces favor us now: our AI moat proved real, and consolidation reduces rivalry',
                        'label_ar': 'القوى في صالحنا الآن: خندقنا في الذكاء الاصطناعي أثبت جدواه والتوحيد يقلل التنافس',
                        'description': 'The enterprise win validates differentiation against substitution threat',
                    },
                    {
                        'id': 'mixed_signals',
                        'label': 'Mixed: enterprise is viable but we need to fix the SMB churn before it undermines our base',
                        'label_ar': 'إشارات مختلطة: المؤسسات ممكنة لكن يجب إصلاح خسارة الشركات الصغيرة قبل تآكل قاعدتنا',
                        'description': 'Balanced view that addresses both segments honestly',
                    },
                    {
                        'id': 'reassess_exit',
                        'label': 'Industry attractiveness is declining: more entrants, incumbent responses — consider acquisition offers',
                        'label_ar': 'جاذبية الصناعة تتراجع: مزيد من الداخلين واستجابة المنافسين — فكّر في عروض الاستحواذ',
                        'description': 'Sometimes the best strategic move is knowing when to sell',
                    },
                ],
                'transitions': {'default': 'outcome_assessment'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 3. Corporate Strategy — Conglomerate divest vs. double down
    # ------------------------------------------------------------------
    def _corporate_strategy(self):
        return [
            {
                'phase_id': 'board_meeting',
                'title': 'Board Meeting: Division in Decline',
                'title_ar': 'اجتماع مجلس الإدارة: قسم في تراجع',
                'order': 0,
                'narrative_prompt': (
                    'You are the Chief Strategy Officer of Meridian Holdings, a diversified '
                    'conglomerate with four divisions: industrial automation (45% of revenue), '
                    'commercial real estate (25%), consumer packaging (20%), and a legacy printing '
                    'division (10%). The printing division has posted losses for seven consecutive '
                    'quarters, and the board is demanding a resolution. The printing division '
                    'employs 2,400 people across three plants. What is your first move?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'financial_deep_dive',
                        'label': 'Commission a detailed financial analysis: unit economics, cost structure, and cash flow projections',
                        'label_ar': 'أطلق تحليلاً مالياً مفصلاً: اقتصاديات الوحدة وهيكل التكاليف وتوقعات التدفق النقدي',
                        'description': 'Numbers first — understand the true financial picture before making decisions',
                    },
                    {
                        'id': 'synergy_assessment',
                        'label': 'Map cross-division synergies: does printing provide value to other divisions that the P&L doesn\'t show?',
                        'label_ar': 'ارسم خريطة التآزر بين الأقسام: هل يوفر قسم الطباعة قيمة للأقسام الأخرى لا تظهرها الأرباح؟',
                        'description': 'Hidden synergies might justify keeping a loss-making division',
                    },
                    {
                        'id': 'market_valuation',
                        'label': 'Engage an investment bank to quietly assess what the division would be worth to a buyer',
                        'label_ar': 'كلّف بنك استثمار بتقييم سري لقيمة القسم لمشترٍ محتمل',
                        'description': 'Know your exit options before deciding to keep or sell',
                    },
                ],
                'transitions': {
                    'financial_deep_dive': 'root_cause_investigation',
                    'synergy_assessment': 'root_cause_investigation',
                    'market_valuation': 'root_cause_investigation',
                },
                'max_phase_score': 18,
            },
            {
                'phase_id': 'root_cause_investigation',
                'title': 'Investigating Root Causes & Synergies',
                'title_ar': 'التحقيق في الأسباب الجذرية والتآزرات',
                'order': 1,
                'narrative_prompt': (
                    'Your investigation reveals a complex picture. The printing division loses '
                    '$12M annually, but it shares a $40M logistics network with packaging — '
                    'divesting would increase packaging\'s shipping costs by $8M. The division '
                    'holds a valuable downtown real estate parcel worth $45M. Two of the three '
                    'plants use outdated equipment, but one plant recently won a contract for '
                    'premium packaging labels showing growth potential. The division GM insists '
                    'a turnaround is possible with a $15M modernization investment.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'turnaround_feasibility',
                        'label': 'Stress-test the GM\'s turnaround plan: what assumptions must hold for $15M to generate positive ROI?',
                        'label_ar': 'اختبر خطة مدير القسم للإنقاذ: ما الافتراضات التي يجب تحققها لتحقيق عائد إيجابي من 15 مليون$؟',
                        'description': 'Challenge the plan rigorously — turnaround plans are often optimistic',
                    },
                    {
                        'id': 'partial_divestiture',
                        'label': 'Explore partial divestiture: keep the profitable plant and real estate, sell or close the rest',
                        'label_ar': 'ادرس التخارج الجزئي: أبقِ المصنع المربح والعقار وبع أو أغلق البقية',
                        'description': 'Surgical approach that preserves value while cutting losses',
                    },
                    {
                        'id': 'logistics_restructure',
                        'label': 'Restructure the logistics network first: eliminate the shared-cost dependency before deciding',
                        'label_ar': 'أعد هيكلة شبكة اللوجستيات أولاً: أزل التبعية في التكاليف المشتركة قبل اتخاذ القرار',
                        'description': 'Remove the financial entanglement so the decision is cleaner',
                    },
                ],
                'transitions': {
                    'turnaround_feasibility': 'strategic_decision',
                    'partial_divestiture': 'strategic_decision',
                    'logistics_restructure': 'strategic_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'strategic_decision',
                'title': 'The Divest, Restructure, or Invest Decision',
                'title_ar': 'قرار التخارج أو إعادة الهيكلة أو الاستثمار',
                'order': 2,
                'narrative_prompt': (
                    'The board has narrowed the options to three. A private equity firm offers $38M '
                    'for the entire printing division (below the $45M real estate value alone, but '
                    'they assume the operational liabilities). The GM\'s turnaround plan projects '
                    'breakeven in 18 months with the $15M investment. A third option emerges: '
                    'merge printing into the packaging division, creating a combined entity. The '
                    'decision will be announced to employees, investors, and media next week.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'full_divestiture',
                        'label': 'Divest: accept the $38M offer, redeploy capital to industrial automation where ROIC is 22%',
                        'label_ar': 'تخارج كامل: اقبل عرض 38 مليون$ وأعد توزيع رأس المال للأتمتة الصناعية حيث العائد 22%',
                        'description': 'Clean exit, frees management attention, but leaves value on the table',
                    },
                    {
                        'id': 'restructure_merge',
                        'label': 'Merge into packaging: combine operations, eliminate duplicate overhead, leverage shared logistics',
                        'label_ar': 'ادمج مع التغليف: اجمع العمليات وأزل التكاليف المتكررة واستفد من اللوجستيات المشتركة',
                        'description': 'Preserves synergies and jobs, but execution risk is significant',
                    },
                    {
                        'id': 'invest_turnaround',
                        'label': 'Invest $15M in the turnaround: bet on the premium label segment and modernize one plant',
                        'label_ar': 'استثمر 15 مليون$ في الإنقاذ: راهن على قطاع الملصقات الفاخرة وحدّث مصنعاً واحداً',
                        'description': 'Highest potential return but also highest risk of throwing good money after bad',
                    },
                ],
                'transitions': {
                    'full_divestiture': 'strategy_execution',
                    'restructure_merge': 'strategy_execution',
                    'invest_turnaround': 'strategy_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'strategy_execution',
                'title': 'Executing the Corporate Strategy',
                'title_ar': 'تنفيذ الاستراتيجية المؤسسية',
                'order': 3,
                'narrative_prompt': (
                    'The board approved your recommendation. Implementation begins immediately. '
                    'The union representing plant workers threatens a strike if any layoffs occur. '
                    'A major institutional investor publicly criticizes the decision in a shareholder '
                    'letter, arguing the opposite approach would have been better. The media picks '
                    'up the story. Your CEO asks you to manage the stakeholder communications while '
                    'keeping the execution plan on track.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'transparent_comm',
                        'label': 'Full transparency: publish a detailed rationale document and hold town halls at every plant',
                        'label_ar': 'شفافية كاملة: انشر وثيقة مبررات مفصلة واعقد اجتماعات مفتوحة في كل مصنع',
                        'description': 'Builds trust but exposes strategic details to competitors and critics',
                    },
                    {
                        'id': 'phased_rollout',
                        'label': 'Phase the implementation: start with quick wins to build credibility before the hard decisions',
                        'label_ar': 'نفّذ على مراحل: ابدأ بمكاسب سريعة لبناء المصداقية قبل القرارات الصعبة',
                        'description': 'Momentum builds support, but delays may erode the financial case',
                    },
                    {
                        'id': 'investor_focus',
                        'label': 'Prioritize investor relations: present updated financial projections showing value creation timeline',
                        'label_ar': 'أولوية لعلاقات المستثمرين: قدّم توقعات مالية محدثة توضح جدول إنشاء القيمة',
                        'description': 'Stock price stability keeps the board supportive and reduces external pressure',
                    },
                ],
                'transitions': {'default': 'stakeholder_outcome'},
                'max_phase_score': 22,
            },
            {
                'phase_id': 'stakeholder_outcome',
                'title': 'Stakeholder Outcome Evaluation',
                'title_ar': 'تقييم نتائج أصحاب المصلحة',
                'order': 4,
                'narrative_prompt': (
                    'Nine months later, the corporate strategy is largely implemented. The stock '
                    'price has risen 11% as investors appreciate the strategic clarity. However, '
                    '340 employees were displaced, and the local community where one plant closed '
                    'is publicly critical. The packaging division\'s profitability improved by 6% '
                    'from logistics optimization. The board asks for a comprehensive review: was '
                    'the decision right, and what would you do differently?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'holistic_success',
                        'label': 'The decision was correct: financial outcomes improved and strategic focus sharpened',
                        'label_ar': 'القرار كان صائباً: تحسنت النتائج المالية وتعزز التركيز الاستراتيجي',
                        'description': 'Celebrate the win while acknowledging the human cost',
                    },
                    {
                        'id': 'execution_lessons',
                        'label': 'The strategy was right but execution needed more empathy: invest in workforce transition programs',
                        'label_ar': 'الاستراتيجية كانت صحيحة لكن التنفيذ احتاج مزيداً من التعاطف: استثمر في برامج انتقال القوى العاملة',
                        'description': 'Good strategy with poor stakeholder management creates reputational risk',
                    },
                    {
                        'id': 'continuous_portfolio',
                        'label': 'Establish a continuous portfolio review process so we never let a division decline this far again',
                        'label_ar': 'أنشئ عملية مراجعة مستمرة للمحفظة حتى لا ندع أي قسم يتراجع لهذا الحد مرة أخرى',
                        'description': 'The real lesson is systemic: build early warning systems for underperformance',
                    },
                ],
                'transitions': {'default': 'stakeholder_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 4. Process Optimization — Logistics warehouse inefficiency
    # ------------------------------------------------------------------
    def _process_optimization(self):
        return [
            {
                'phase_id': 'complaint_escalation',
                'title': 'Customer Complaint Escalation',
                'title_ar': 'تصعيد شكاوى العملاء',
                'order': 0,
                'narrative_prompt': (
                    'You are the Operations Director at SwiftLogistics, a regional logistics '
                    'company operating three warehouses. On-time delivery has dropped from 94% to '
                    '76% over six months. Your largest client, a national retailer representing '
                    '30% of revenue, issues an ultimatum: restore 92% on-time delivery within 90 '
                    'days or they will switch to a competitor. The CEO asks you to lead the '
                    'turnaround. Where do you start?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'gemba_walk',
                        'label': 'Go to the warehouse floor: observe operations firsthand for a full shift across all three sites',
                        'label_ar': 'اذهب لأرضية المستودع: راقب العمليات بنفسك لوردية كاملة في المواقع الثلاثة',
                        'description': 'Direct observation often reveals what reports miss',
                    },
                    {
                        'id': 'data_analysis',
                        'label': 'Pull operational data: order processing times, error rates, staffing levels, and bottleneck reports',
                        'label_ar': 'استخرج بيانات العمليات: أوقات معالجة الطلبات ومعدلات الخطأ ومستويات التوظيف وتقارير الاختناقات',
                        'description': 'Data-driven diagnosis to find where delays actually occur',
                    },
                    {
                        'id': 'frontline_interviews',
                        'label': 'Interview warehouse workers and shift supervisors: they know where the problems are',
                        'label_ar': 'قابل عمال المستودع ومشرفي الورديات: هم يعرفون أين تكمن المشاكل',
                        'description': 'Frontline workers see daily friction that management overlooks',
                    },
                ],
                'transitions': {
                    'gemba_walk': 'bottleneck_mapping',
                    'data_analysis': 'bottleneck_mapping',
                    'frontline_interviews': 'bottleneck_mapping',
                },
                'max_phase_score': 18,
            },
            {
                'phase_id': 'bottleneck_mapping',
                'title': 'Process Mapping & Bottleneck Identification',
                'title_ar': 'رسم خريطة العمليات وتحديد الاختناقات',
                'order': 1,
                'narrative_prompt': (
                    'Your investigation reveals three major bottlenecks. First, the picking process '
                    'is disorganized: workers walk an average of 4.2 km per shift because inventory '
                    'placement is not optimized by frequency. Second, the packing station has only '
                    '6 stations for 800+ daily orders, creating a queue during peak hours. Third, '
                    'the warehouse management system (WMS) is 11 years old and crashes twice weekly, '
                    'forcing manual processing. Which bottleneck do you attack first?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'picking_optimization',
                        'label': 'Fix picking first: reorganize inventory placement using ABC analysis and zone-based picking',
                        'label_ar': 'أصلح الالتقاط أولاً: أعد تنظيم وضع المخزون باستخدام تحليل ABC والالتقاط بالمناطق',
                        'description': 'Reduces walk time by 40-60%, low cost, immediate impact',
                    },
                    {
                        'id': 'packing_expansion',
                        'label': 'Expand packing capacity: add 4 stations and implement wave-based packing schedules',
                        'label_ar': 'وسّع طاقة التعبئة: أضف 4 محطات وطبّق جداول تعبئة على شكل موجات',
                        'description': 'Removes the physical constraint but requires capital investment',
                    },
                    {
                        'id': 'wms_upgrade',
                        'label': 'Replace the WMS: a modern system will improve all processes and provide real-time visibility',
                        'label_ar': 'استبدل نظام إدارة المستودع: نظام حديث سيحسن جميع العمليات ويوفر رؤية آنية',
                        'description': 'Foundational fix but takes 4-6 months to implement — too slow for the 90-day deadline',
                    },
                ],
                'transitions': {
                    'picking_optimization': 'optimization_approach',
                    'packing_expansion': 'optimization_approach',
                    'wms_upgrade': 'optimization_approach',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'optimization_approach',
                'title': 'Choosing the Optimization Methodology',
                'title_ar': 'اختيار منهجية التحسين',
                'order': 2,
                'narrative_prompt': (
                    'You need a systematic approach, not just one-off fixes. The VP of Finance '
                    'wants a formal Six Sigma project with DMAIC methodology. The warehouse '
                    'manager prefers Lean principles with daily kaizen events. A consultant '
                    'proposes a technology-first approach using automated guided vehicles (AGVs) '
                    'and conveyor systems. Your budget is $200K for immediate fixes and $800K for '
                    'a 12-month transformation. What methodology do you adopt?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'lean_kaizen',
                        'label': 'Lean + Kaizen: daily improvement events, value stream mapping, eliminate waste step by step',
                        'label_ar': 'لين + كايزن: فعاليات تحسين يومية ورسم خريطة سلسلة القيمة والقضاء على الهدر خطوة بخطوة',
                        'description': 'Engages workers, builds culture, quick wins within weeks',
                    },
                    {
                        'id': 'six_sigma',
                        'label': 'Six Sigma DMAIC: data-driven root cause analysis with statistical process control',
                        'label_ar': 'سيكس سيغما DMAIC: تحليل أسباب جذرية مبني على البيانات مع ضبط إحصائي للعمليات',
                        'description': 'Rigorous and measurable, but slower and requires trained belts',
                    },
                    {
                        'id': 'hybrid_pragmatic',
                        'label': 'Pragmatic hybrid: Lean quick wins now for the 90-day target, Six Sigma for the 12-month transformation',
                        'label_ar': 'نهج هجين عملي: مكاسب لين السريعة الآن لهدف 90 يوماً وسيكس سيغما للتحول في 12 شهراً',
                        'description': 'Best of both worlds but requires careful sequencing and resource management',
                    },
                ],
                'transitions': {
                    'lean_kaizen': 'process_execution',
                    'six_sigma': 'process_execution',
                    'hybrid_pragmatic': 'process_execution',
                },
                'max_phase_score': 22,
            },
            {
                'phase_id': 'process_execution',
                'title': 'Executing Process Changes',
                'title_ar': 'تنفيذ تغييرات العمليات',
                'order': 3,
                'narrative_prompt': (
                    'Six weeks into the 90-day transformation. Picking efficiency has improved 32% '
                    'after inventory reorganization. But a new problem surfaces: the night shift '
                    'team is not following the new procedures. Their supervisor admits he never '
                    'received training. Additionally, two experienced pickers quit because they '
                    'dislike the new zone assignments, and order accuracy has dropped 2% as workers '
                    'adjust to unfamiliar inventory locations. How do you manage the transition?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'training_blitz',
                        'label': 'Training blitz: mandatory sessions for all shifts, with hands-on practice and written SOPs',
                        'label_ar': 'حملة تدريب مكثفة: جلسات إلزامية لجميع الورديات مع تدريب عملي وإجراءات تشغيل مكتوبة',
                        'description': 'Ensures consistency across shifts but temporarily reduces throughput',
                    },
                    {
                        'id': 'champion_network',
                        'label': 'Create a champion network: train 2 top performers per shift to coach their peers',
                        'label_ar': 'أنشئ شبكة أبطال: درّب أفضل عاملَيْن في كل وردية لتدريب زملائهم',
                        'description': 'Peer coaching is more effective than top-down training',
                    },
                    {
                        'id': 'incentive_system',
                        'label': 'Introduce a performance incentive: bonus for teams that hit accuracy and speed targets',
                        'label_ar': 'قدّم نظام حوافز أداء: مكافآت للفرق التي تحقق أهداف الدقة والسرعة',
                        'description': 'Aligns worker motivation with operational goals',
                    },
                ],
                'transitions': {'default': 'continuous_improvement'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'continuous_improvement',
                'title': 'Measuring Outcomes & Continuous Improvement',
                'title_ar': 'قياس النتائج والتحسين المستمر',
                'order': 4,
                'narrative_prompt': (
                    'Day 85 of the 90-day deadline. On-time delivery has recovered to 91.4% — just '
                    'below the 92% target. Order accuracy improved to 99.1%. Walking distance per '
                    'shift dropped from 4.2 km to 2.6 km. The national retailer is cautiously '
                    'optimistic but wants to see sustained performance. Your team is exhausted '
                    'from the intensity. How do you sustain the gains and set up the 12-month '
                    'transformation phase?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'kpi_dashboards',
                        'label': 'Install real-time KPI dashboards on the warehouse floor: make performance visible to everyone',
                        'label_ar': 'ثبّت لوحات مؤشرات أداء آنية في المستودع: اجعل الأداء مرئياً للجميع',
                        'description': 'Visibility creates accountability and catches regressions early',
                    },
                    {
                        'id': 'standard_work',
                        'label': 'Document and standardize all new processes: standard work + regular audits prevent backsliding',
                        'label_ar': 'وثّق وقيّس جميع العمليات الجديدة: العمل المعياري والمراجعات المنتظمة تمنع التراجع',
                        'description': 'Codifies improvement so it persists when the project team moves on',
                    },
                    {
                        'id': 'team_empowerment',
                        'label': 'Empower warehouse teams to run weekly improvement cycles: give them ownership of the metrics',
                        'label_ar': 'مكّن فرق المستودع من تنفيذ دورات تحسين أسبوعية: امنحهم ملكية المؤشرات',
                        'description': 'Sustainable improvement comes from the bottom up, not top-down directives',
                    },
                ],
                'transitions': {'default': 'continuous_improvement'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 5. Supply Chain — Global manufacturer facing disruptions
    # ------------------------------------------------------------------
    def _supply_chain(self):
        return [
            {
                'phase_id': 'component_shortage',
                'title': 'Critical Component Shortage Alert',
                'title_ar': 'تنبيه نقص المكونات الحرجة',
                'order': 0,
                'narrative_prompt': (
                    'You are the VP of Supply Chain at GlobalTech Manufacturing, which produces '
                    'industrial sensors for the automotive and aerospace sectors. Your sole '
                    'supplier of a critical semiconductor component, based in a geopolitically '
                    'unstable region, has just notified you of a 60-day production halt due to '
                    'export restrictions. You have 23 days of inventory remaining. Production '
                    'lines serving $4.2M in monthly orders are at risk. What is your immediate '
                    'response?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'emergency_sourcing',
                        'label': 'Launch emergency sourcing: contact every qualified alternative supplier globally within 48 hours',
                        'label_ar': 'أطلق توريداً طارئاً: تواصل مع كل مورد بديل مؤهل عالمياً خلال 48 ساعة',
                        'description': 'Speed is critical — cast a wide net before inventory runs out',
                    },
                    {
                        'id': 'customer_triage',
                        'label': 'Triage customer orders: prioritize highest-margin and contractually obligated shipments first',
                        'label_ar': 'أعد ترتيب أولويات طلبات العملاء: قدّم الشحنات ذات الهامش الأعلى والالتزامات التعاقدية',
                        'description': 'Stretch existing inventory by allocating it strategically',
                    },
                    {
                        'id': 'engineering_workaround',
                        'label': 'Ask engineering to evaluate substitute components that could work with minor redesign',
                        'label_ar': 'اطلب من الهندسة تقييم مكونات بديلة يمكن أن تعمل مع تعديل بسيط في التصميم',
                        'description': 'Technical substitution could eliminate the dependency entirely',
                    },
                ],
                'transitions': {
                    'emergency_sourcing': 'supplier_risk_analysis',
                    'customer_triage': 'supplier_risk_analysis',
                    'engineering_workaround': 'supplier_risk_analysis',
                },
                'max_phase_score': 18,
            },
            {
                'phase_id': 'supplier_risk_analysis',
                'title': 'Investigating Alternative Suppliers & Risks',
                'title_ar': 'دراسة الموردين البدلاء والمخاطر',
                'order': 1,
                'narrative_prompt': (
                    'Your sourcing team identifies three alternatives. Supplier A in South Korea '
                    'can deliver in 35 days but at 40% higher cost. Supplier B in Germany offers '
                    'competitive pricing but requires a 12-month minimum purchase agreement. '
                    'Supplier C in Mexico is cheapest but has never produced to your specification '
                    'and needs 8 weeks for qualification testing. Meanwhile, your original supplier '
                    'hints they might resume in 45 days if sanctions are partially lifted. How do '
                    'you evaluate these options?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'total_cost_model',
                        'label': 'Build a total cost model: factor in price, logistics, quality risk, lead time, and opportunity cost',
                        'label_ar': 'ابنِ نموذج تكلفة شاملة: أدرج السعر واللوجستيات ومخاطر الجودة ووقت التسليم وتكلفة الفرصة',
                        'description': 'Price is not cost — the cheapest option may be the most expensive',
                    },
                    {
                        'id': 'risk_scoring',
                        'label': 'Create a risk scorecard: rate each supplier on geopolitical, quality, financial, and capacity risk',
                        'label_ar': 'أنشئ بطاقة تقييم مخاطر: صنّف كل مورد حسب المخاطر الجيوسياسية والجودة والمالية والطاقة',
                        'description': 'Structured risk assessment prevents decisions based on only one factor',
                    },
                    {
                        'id': 'dual_track',
                        'label': 'Run dual tracks: order from Supplier A immediately while qualifying Supplier C as a long-term source',
                        'label_ar': 'اتبع مسارَيْن: اطلب من المورد أ فوراً مع تأهيل المورد ج كمصدر طويل الأجل',
                        'description': 'Solves the short-term crisis while building long-term resilience',
                    },
                ],
                'transitions': {
                    'total_cost_model': 'restructuring_decision',
                    'risk_scoring': 'restructuring_decision',
                    'dual_track': 'restructuring_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'restructuring_decision',
                'title': 'Supply Chain Restructuring Strategy',
                'title_ar': 'استراتيجية إعادة هيكلة سلسلة التوريد',
                'order': 2,
                'narrative_prompt': (
                    'The crisis is stabilized with emergency orders, but the CEO demands a '
                    'structural fix: "Never again should one supplier hold us hostage." You must '
                    'present a supply chain restructuring strategy to the executive committee. The '
                    'options range from expensive but resilient to lean but vulnerable. Your COO '
                    'warns that over-diversification increases complexity and quality variability. '
                    'What is your recommended restructuring approach?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'regional_diversification',
                        'label': 'Regional diversification: maintain primary supplier but qualify one backup per critical component per region',
                        'label_ar': 'تنويع إقليمي: أبقِ المورد الأساسي لكن أهّل بديلاً واحداً لكل مكون حرج في كل منطقة',
                        'description': 'Balanced resilience without excessive complexity or cost',
                    },
                    {
                        'id': 'vertical_integration',
                        'label': 'Vertical integration: acquire or build in-house capability for the most critical components',
                        'label_ar': 'تكامل رأسي: استحوذ أو ابنِ قدرة داخلية للمكونات الأكثر أهمية',
                        'description': 'Maximum control but massive capital investment and new operational risk',
                    },
                    {
                        'id': 'strategic_inventory',
                        'label': 'Strategic buffer: increase safety stock to 90 days for critical components while keeping current suppliers',
                        'label_ar': 'مخزون احتياطي استراتيجي: ارفع مخزون الأمان إلى 90 يوماً للمكونات الحرجة مع الإبقاء على الموردين',
                        'description': 'Quick to implement but ties up working capital and does not address root cause',
                    },
                ],
                'transitions': {
                    'regional_diversification': 'diversification_execution',
                    'vertical_integration': 'diversification_execution',
                    'strategic_inventory': 'diversification_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'diversification_execution',
                'title': 'Executing Supplier Diversification',
                'title_ar': 'تنفيذ تنويع الموردين',
                'order': 3,
                'narrative_prompt': (
                    'Four months into restructuring. You have qualified two new suppliers and are '
                    'building a supplier risk monitoring system. However, the new Supplier C in '
                    'Mexico fails its first production audit — defect rate is 4.8% versus your '
                    '0.5% tolerance. Supplier A in South Korea is reliable but your procurement '
                    'manager discovers they supply your largest competitor with the same component. '
                    'Your original supplier has resumed production and offers a 15% discount for '
                    'an exclusive 3-year contract. How do you proceed?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'reject_exclusive',
                        'label': 'Reject the exclusivity offer: single-source dependency is what caused this crisis in the first place',
                        'label_ar': 'ارفض عرض الحصرية: الاعتماد على مصدر واحد هو ما سبب هذه الأزمة أصلاً',
                        'description': 'Principled stance that maintains strategic flexibility',
                    },
                    {
                        'id': 'negotiate_middle',
                        'label': 'Negotiate a middle path: take 60% volume from the original supplier with no exclusivity, diversify the rest',
                        'label_ar': 'تفاوض على حل وسط: خذ 60% من الحجم من المورد الأصلي بدون حصرية ونوّع البقية',
                        'description': 'Captures the discount while maintaining diversification',
                    },
                    {
                        'id': 'invest_in_c',
                        'label': 'Invest in Supplier C: send your quality engineers to help them meet spec — build a loyal partner',
                        'label_ar': 'استثمر في المورد ج: أرسل مهندسي الجودة لمساعدتهم على تلبية المواصفات — ابنِ شريكاً مخلصاً',
                        'description': 'Supplier development builds a dedicated partner, but requires patience and investment',
                    },
                ],
                'transitions': {'default': 'resilience_assessment'},
                'max_phase_score': 22,
            },
            {
                'phase_id': 'resilience_assessment',
                'title': 'Supply Chain Resilience Assessment',
                'title_ar': 'تقييم مرونة سلسلة التوريد',
                'order': 4,
                'narrative_prompt': (
                    'One year after the initial crisis, you present the supply chain resilience '
                    'report to the board. Key metrics: single-source dependencies reduced from '
                    '34% to 12% of components. Average lead time increased by 5 days due to '
                    'multi-sourcing logistics. Component costs rose 8% but production downtime '
                    'dropped 62%. A new geopolitical event disrupts shipping lanes — but this '
                    'time, your diversified supply chain absorbs the shock with only a 3-day '
                    'delay. What is the key lesson for the organization?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'resilience_roi',
                        'label': 'Resilience has a quantifiable ROI: the cost of diversification is far less than the cost of disruption',
                        'label_ar': 'المرونة لها عائد استثمار قابل للقياس: تكلفة التنويع أقل بكثير من تكلفة الاضطراب',
                        'description': 'Frame resilience as an investment, not an expense',
                    },
                    {
                        'id': 'continuous_monitoring',
                        'label': 'Supply chain risk is dynamic: invest in continuous monitoring and scenario planning capabilities',
                        'label_ar': 'مخاطر سلسلة التوريد ديناميكية: استثمر في المراقبة المستمرة وقدرات تخطيط السيناريوهات',
                        'description': 'The next disruption will come from an unexpected direction',
                    },
                    {
                        'id': 'relationship_capital',
                        'label': 'Supplier relationships are strategic assets: invest in partnerships, not just transactions',
                        'label_ar': 'علاقات الموردين أصول استراتيجية: استثمر في الشراكات وليس فقط المعاملات التجارية',
                        'description': 'Strong relationships provide flexibility and priority access in crises',
                    },
                ],
                'transitions': {'default': 'resilience_assessment'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]
