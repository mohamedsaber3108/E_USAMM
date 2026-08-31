"""Seed phases for Business Strategy templates batch 2: lean-six-sigma, budgeting, financial-analysis, investment-analysis, partnership-id."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Business Strategy batch 2 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'lean-six-sigma': self._lean_six_sigma(),
            'budgeting': self._budgeting(),
            'financial-analysis': self._financial_analysis(),
            'investment-analysis': self._investment_analysis(),
            'partnership-id': self._partnership_id(),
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
    # lean-six-sigma: Hospital ER with long wait times and triage errors
    # ------------------------------------------------------------------
    def _lean_six_sigma(self):
        return [
            {
                'phase_id': 'er_crisis_briefing',
                'title': 'ER Crisis Briefing',
                'title_ar': 'إحاطة أزمة قسم الطوارئ',
                'order': 0,
                'narrative_prompt': (
                    'You are the newly appointed Chief of Emergency Medicine at a 400-bed urban hospital. '
                    'The ER director presents alarming data: average patient wait time has ballooned to 4 hours and 12 minutes, '
                    'patient satisfaction scores have dropped to the 15th percentile nationally, and triage error rates '
                    'have doubled over the past year. Three patients left without being seen yesterday alone. '
                    'The hospital CEO wants a turnaround plan within 30 days.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'form_lss_team',
                        'label': 'Assemble a cross-functional Lean Six Sigma project team with ER staff, nurses, and an external Black Belt',
                        'label_ar': 'شكّل فريق مشروع لين سيكس سيجما متعدد التخصصات من طاقم الطوارئ والتمريض وحزام أسود خارجي',
                        'description': 'Structured DMAIC approach with dedicated resources and expertise',
                    },
                    {
                        'id': 'quick_wins',
                        'label': 'Implement immediate quick wins: add a fast-track lane for low-acuity patients',
                        'label_ar': 'نفّذ تحسينات سريعة فورية: أضف مساراً سريعاً للمرضى منخفضي الخطورة',
                        'description': 'Visible improvements quickly but may not address root causes',
                    },
                    {
                        'id': 'benchmark_study',
                        'label': 'Conduct a benchmarking study against top-performing ERs in the region',
                        'label_ar': 'أجرِ دراسة مقارنة معيارية مع أفضل أقسام الطوارئ أداءً في المنطقة',
                        'description': 'Learn from those who solved similar problems before committing to an approach',
                    },
                ],
                'transitions': {
                    'form_lss_team': 'define_and_measure',
                    'quick_wins': 'define_and_measure',
                    'benchmark_study': 'define_and_measure',
                },
                'max_phase_score': 18,
            },
            {
                'phase_id': 'define_and_measure',
                'title': 'Define & Measure (DMAIC)',
                'title_ar': 'التعريف والقياس (DMAIC)',
                'order': 1,
                'narrative_prompt': (
                    'Your Lean Six Sigma team begins the Define and Measure phases. A Gemba walk through the ER reveals '
                    'shocking waste: patients are moved between 5 stations before seeing a physician, nurses spend 40% of their '
                    'time on documentation instead of care, and the triage system uses an outdated paper-based protocol. '
                    'Value stream mapping shows that only 22 minutes of a 4-hour visit are actual value-added clinical time. '
                    'You need to pinpoint the biggest bottleneck to attack first.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'process_flow',
                        'label': 'Build a detailed process flow map and identify the constraint using Theory of Constraints',
                        'label_ar': 'ابنِ خريطة تدفق عمليات مفصّلة وحدّد القيد باستخدام نظرية القيود',
                        'description': 'Systematic identification of the single biggest bottleneck in the patient journey',
                    },
                    {
                        'id': 'statistical_analysis',
                        'label': 'Collect 30 days of timestamped data and run statistical analysis on wait time variation',
                        'label_ar': 'اجمع بيانات 30 يوماً بطوابع زمنية وأجرِ تحليلاً إحصائياً لتباين أوقات الانتظار',
                        'description': 'Data-driven approach reveals patterns invisible to observation alone',
                    },
                    {
                        'id': 'staff_interviews',
                        'label': 'Conduct structured interviews with 20 frontline staff to identify the root causes they see daily',
                        'label_ar': 'أجرِ مقابلات منظمة مع 20 موظفاً في الخط الأمامي لتحديد الأسباب الجذرية التي يرونها يومياً',
                        'description': 'Frontline workers often know exactly where the system breaks down',
                    },
                ],
                'transitions': {
                    'process_flow': 'analyze_and_improve',
                    'statistical_analysis': 'analyze_and_improve',
                    'staff_interviews': 'analyze_and_improve',
                },
                'max_phase_score': 22,
            },
            {
                'phase_id': 'analyze_and_improve',
                'title': 'Analyze & Choose Intervention',
                'title_ar': 'التحليل واختيار التدخل',
                'order': 2,
                'narrative_prompt': (
                    'Analysis reveals three root causes: (1) the triage process itself takes 25 minutes because nurses '
                    'manually complete a 3-page paper form, (2) physician assignment is first-come-first-served rather than '
                    'acuity-based, causing critical patients to wait behind minor cases, and (3) lab results take 90 minutes '
                    'because samples are batch-transported to the lab every hour. A Pareto chart shows that triage delays '
                    'account for 45% of total wait time. You must choose the primary intervention strategy.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'digital_triage',
                        'label': 'Implement a digital triage system with tablet-based ESI scoring that auto-assigns acuity levels',
                        'label_ar': 'طبّق نظام فرز رقمي بتسجيل ESI على أجهزة لوحية يحدد مستويات الخطورة تلقائياً',
                        'description': 'Eliminates paper waste and reduces triage time from 25 to 8 minutes',
                    },
                    {
                        'id': 'split_flow',
                        'label': 'Adopt a Split-Flow model: separate high-acuity and low-acuity patients at the door',
                        'label_ar': 'اعتمد نموذج التدفق المنقسم: افصل مرضى الخطورة العالية والمنخفضة عند الباب',
                        'description': 'Low-acuity patients see a PA in a fast-track area; critical patients go directly to beds',
                    },
                    {
                        'id': 'kaizen_blitz',
                        'label': 'Run a 5-day Kaizen blitz targeting all three root causes simultaneously',
                        'label_ar': 'نفّذ هجمة كايزن لمدة 5 أيام تستهدف الأسباب الجذرية الثلاثة في وقت واحد',
                        'description': 'Rapid improvement event with intensive cross-functional collaboration',
                    },
                ],
                'transitions': {
                    'digital_triage': 'implementation',
                    'split_flow': 'implementation',
                    'kaizen_blitz': 'implementation',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'implementation',
                'title': 'Implementing the Improvement Initiative',
                'title_ar': 'تنفيذ مبادرة التحسين',
                'order': 3,
                'narrative_prompt': (
                    'Week 1 of implementation hits resistance. Senior nurses complain that the new digital triage workflow '
                    'is slower for them than the paper forms they have used for 15 years. Two attending physicians refuse '
                    'to follow the new acuity-based assignment protocol, calling it "micromanagement." '
                    'Meanwhile, the lab director says pneumatic tube installation for faster sample transport will take 8 weeks, '
                    'not the 2 weeks promised. Your CEO is watching daily metrics.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'change_champions',
                        'label': 'Appoint nurse and physician change champions who model the new workflow and coach peers',
                        'label_ar': 'عيّن أبطال تغيير من التمريض والأطباء يُظهرون سير العمل الجديد ويدربون زملاءهم',
                        'description': 'Peer influence is more effective than top-down mandates for clinical staff',
                    },
                    {
                        'id': 'parallel_run',
                        'label': 'Run paper and digital triage in parallel for 2 weeks with mandatory switch-over date',
                        'label_ar': 'شغّل الفرز الورقي والرقمي بالتوازي لأسبوعين مع تاريخ تحويل إلزامي',
                        'description': 'Reduces anxiety while maintaining a hard deadline for adoption',
                    },
                    {
                        'id': 'executive_mandate',
                        'label': 'Escalate to the CMO: make the new protocol a patient safety mandate with compliance tracking',
                        'label_ar': 'صعّد للمدير الطبي: اجعل البروتوكول الجديد تكليفاً لسلامة المرضى مع تتبع الالتزام',
                        'description': 'Framing it as patient safety rather than efficiency removes the option to opt out',
                    },
                ],
                'transitions': {'default': 'control_and_sustain'},
                'max_phase_score': 22,
            },
            {
                'phase_id': 'control_and_sustain',
                'title': 'Control Phase: Measuring Results',
                'title_ar': 'مرحلة الضبط: قياس النتائج',
                'order': 4,
                'narrative_prompt': (
                    'Three months after full implementation, the data tells a compelling story. Average wait time dropped '
                    'from 4 hours 12 minutes to 1 hour 48 minutes. Triage errors decreased by 62%. Patient satisfaction '
                    'jumped from the 15th to the 58th percentile. However, the gains are fragile: when two champion nurses '
                    'were on vacation last week, wait times crept back up to 2 hours 40 minutes. '
                    'The Control phase must ensure these improvements are permanent.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'control_charts',
                        'label': 'Install real-time control charts on the ER dashboard with automated alerts for process drift',
                        'label_ar': 'ركّب مخططات ضبط آنية على لوحة الطوارئ مع تنبيهات تلقائية لانحراف العمليات',
                        'description': 'Statistical process control makes deviations visible immediately',
                    },
                    {
                        'id': 'standard_work',
                        'label': 'Document standard work procedures and build them into the onboarding program for all new ER staff',
                        'label_ar': 'وثّق إجراءات العمل المعيارية وادمجها في برنامج تهيئة جميع موظفي الطوارئ الجدد',
                        'description': 'Sustainability depends on the process surviving staff turnover',
                    },
                    {
                        'id': 'continuous_improvement',
                        'label': 'Establish a monthly Lean huddle where ER staff identify and solve new waste using A3 problem-solving',
                        'label_ar': 'أنشئ اجتماع لين شهري حيث يحدد طاقم الطوارئ ويحل هدراً جديداً باستخدام حل مشكلات A3',
                        'description': 'Build a culture of continuous improvement, not a one-time project',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 18,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # budgeting: Fast-growing startup burning through Series B funding
    # ------------------------------------------------------------------
    def _budgeting(self):
        return [
            {
                'phase_id': 'cash_burn_crisis',
                'title': 'Cash Burn Crisis',
                'title_ar': 'أزمة حرق السيولة',
                'order': 0,
                'narrative_prompt': (
                    'You are the CFO of a fast-growing SaaS startup that raised a $12M Series B nine months ago. '
                    'At the current burn rate of $800K/month, you have burned through $7.2M — 60% of the round — '
                    'with only 10 months of runway remaining instead of the planned 18. Revenue is $180K MRR but growing '
                    'only 8% month-over-month, far below the 15% target. In today\'s leadership meeting, '
                    'the CEO asks you to present the financial reality and a path forward.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'transparent_data',
                        'label': 'Present a brutally honest cash flow waterfall showing exactly when the company runs out of money',
                        'label_ar': 'قدّم شلال تدفق نقدي صريح بقسوة يُظهر بالضبط متى تنفد أموال الشركة',
                        'description': 'Transparency creates urgency but may cause panic among the leadership team',
                    },
                    {
                        'id': 'scenario_planning',
                        'label': 'Present three scenarios: aggressive cuts (24-month runway), moderate cuts (16 months), status quo (10 months)',
                        'label_ar': 'قدّم ثلاثة سيناريوهات: تخفيضات حادة (24 شهراً)، تخفيضات معتدلة (16 شهراً)، الوضع الحالي (10 أشهر)',
                        'description': 'Gives leadership choices rather than a single alarming number',
                    },
                    {
                        'id': 'board_first',
                        'label': 'Brief the board chair privately before the leadership meeting to align on the message',
                        'label_ar': 'أطلع رئيس مجلس الإدارة بشكل خاص قبل اجتماع القيادة للتوافق على الرسالة',
                        'description': 'Board alignment prevents surprise and ensures leadership gets consistent direction',
                    },
                ],
                'transitions': {
                    'transparent_data': 'spending_analysis',
                    'scenario_planning': 'spending_analysis',
                    'board_first': 'spending_analysis',
                },
                'max_phase_score': 18,
            },
            {
                'phase_id': 'spending_analysis',
                'title': 'Spending Category Analysis',
                'title_ar': 'تحليل فئات الإنفاق',
                'order': 1,
                'narrative_prompt': (
                    'You pull a detailed spending breakdown. The $800K monthly burn splits into: Engineering salaries $320K (40%), '
                    'Sales & Marketing $200K (25%), Cloud infrastructure $120K (15%), G&A/Office $96K (12%), and R&D tools/licenses $64K (8%). '
                    'Revenue per employee is $6K/month — well below the SaaS benchmark of $15K. '
                    'The sales team of 8 reps is closing only 4 deals/month at $5K ACV, meaning a CAC payback of 14 months. '
                    'You need to identify where the budget is misallocated.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'sales_efficiency',
                        'label': 'Deep-dive into sales efficiency: analyze pipeline conversion rates and rep-level performance',
                        'label_ar': 'تعمّق في كفاءة المبيعات: حلّل معدلات تحويل خط الأنابيب وأداء كل مندوب',
                        'description': 'Sales is the largest non-engineering cost and may have underperforming reps',
                    },
                    {
                        'id': 'cloud_audit',
                        'label': 'Audit cloud infrastructure: $120K/month for a startup at $180K MRR suggests massive over-provisioning',
                        'label_ar': 'دقّق البنية السحابية: 120 ألف$/شهر لشركة ناشئة بـ180 ألف$ MRR يشير لإفراط هائل في التخصيص',
                        'description': 'Cloud costs are often 2-3x what they should be due to idle resources',
                    },
                    {
                        'id': 'headcount_roi',
                        'label': 'Calculate ROI per headcount across all departments to find the lowest-impact roles',
                        'label_ar': 'احسب العائد على الاستثمار لكل موظف عبر جميع الأقسام لإيجاد الأدوار الأقل تأثيراً',
                        'description': 'People are 65% of spend — even small headcount changes have outsized impact',
                    },
                ],
                'transitions': {
                    'sales_efficiency': 'budget_approach',
                    'cloud_audit': 'budget_approach',
                    'headcount_roi': 'budget_approach',
                },
                'max_phase_score': 23,
            },
            {
                'phase_id': 'budget_approach',
                'title': 'Choosing a Budgeting Approach',
                'title_ar': 'اختيار نهج الميزانية',
                'order': 2,
                'narrative_prompt': (
                    'The analysis reveals that 3 of 8 sales reps have closed zero deals in the past 60 days, '
                    'cloud costs include $45K/month in unused reserved instances, and the engineering team has 4 projects '
                    'in progress but none shipping within 90 days. The CEO wants a new budgeting framework — '
                    'not just cuts, but a system that prevents this from happening again. '
                    'You must recommend a budgeting methodology.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'zero_based',
                        'label': 'Adopt zero-based budgeting: every dollar must be re-justified from scratch each quarter',
                        'label_ar': 'اعتمد الميزانية الصفرية: كل دولار يجب تبريره من الصفر كل ربع سنة',
                        'description': 'Eliminates legacy spending but is time-intensive and can feel demoralizing',
                    },
                    {
                        'id': 'rolling_forecast',
                        'label': 'Implement a 13-week rolling cash forecast updated weekly with variance analysis',
                        'label_ar': 'طبّق توقعات نقدية متجددة لمدة 13 أسبوعاً تُحدّث أسبوعياً مع تحليل الانحرافات',
                        'description': 'Real-time visibility into cash position prevents surprises',
                    },
                    {
                        'id': 'okr_budget',
                        'label': 'Tie budgets to OKRs: each team gets funding proportional to their measurable impact on revenue',
                        'label_ar': 'اربط الميزانيات بالأهداف والنتائج: كل فريق يحصل على تمويل متناسب مع تأثيره القابل للقياس على الإيرادات',
                        'description': 'Aligns spending with outcomes but requires mature goal-setting',
                    },
                ],
                'transitions': {
                    'zero_based': 'cuts_and_controls',
                    'rolling_forecast': 'cuts_and_controls',
                    'okr_budget': 'cuts_and_controls',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'cuts_and_controls',
                'title': 'Implementing Budget Cuts & Controls',
                'title_ar': 'تنفيذ التخفيضات والضوابط المالية',
                'order': 3,
                'narrative_prompt': (
                    'The board approves a plan to reduce monthly burn from $800K to $550K. Specific actions: '
                    'let go of the 3 underperforming sales reps (saves $45K/month), right-size cloud infrastructure '
                    '(saves $50K/month), pause 2 of 4 engineering projects (reallocates 6 engineers to the shipping product), '
                    'renegotiate the office lease (saves $25K/month), and freeze all non-essential tool subscriptions. '
                    'This extends runway from 10 to 18 months. Now you must execute without destroying morale.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'all_hands',
                        'label': 'Hold an all-hands meeting: explain the situation honestly, share the plan, and take questions live',
                        'label_ar': 'اعقد اجتماعاً عاماً: اشرح الوضع بصراحة، شارك الخطة، وأجب على الأسئلة مباشرة',
                        'description': 'Transparency builds trust but the message must be carefully crafted',
                    },
                    {
                        'id': 'manager_cascade',
                        'label': 'Brief managers first, then have them communicate to their teams with tailored context',
                        'label_ar': 'أطلع المديرين أولاً، ثم اجعلهم يتواصلون مع فرقهم بسياق مخصص',
                        'description': 'Allows nuanced communication but risks inconsistent messaging',
                    },
                    {
                        'id': 'swift_execution',
                        'label': 'Execute all cuts in a single day: layoffs in the morning, restructure announced by afternoon',
                        'label_ar': 'نفّذ جميع التخفيضات في يوم واحد: تسريح في الصباح، إعلان إعادة الهيكلة بعد الظهر',
                        'description': 'Ripping the bandaid off prevents weeks of uncertainty and rumor',
                    },
                ],
                'transitions': {'default': 'financial_health_check'},
                'max_phase_score': 22,
            },
            {
                'phase_id': 'financial_health_check',
                'title': 'Six-Month Financial Health Check',
                'title_ar': 'فحص الصحة المالية بعد ستة أشهر',
                'order': 4,
                'narrative_prompt': (
                    'Six months later, the results are in. Monthly burn is $520K (slightly below the $550K target). '
                    'MRR grew from $180K to $310K — the focused engineering team shipped the key product, and '
                    'the remaining 5 sales reps are each closing 3 deals/month at higher ACV. Runway is now 14 months. '
                    'The board is cautiously optimistic. The question now: is this the right time to start thinking about '
                    'the next fundraise, or should you push toward profitability?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'path_to_profit',
                        'label': 'Target default-alive: project a path to cash-flow breakeven within 12 months at current growth',
                        'label_ar': 'استهدف البقاء الافتراضي: ارسم مساراً للتعادل النقدي خلال 12 شهراً بالنمو الحالي',
                        'description': 'Profitability gives you infinite runway and negotiating power for future raises',
                    },
                    {
                        'id': 'series_c_prep',
                        'label': 'Begin Series C preparation: you need 3 quarters of strong metrics to command a good valuation',
                        'label_ar': 'ابدأ التحضير للجولة C: تحتاج 3 أرباع من المقاييس القوية للحصول على تقييم جيد',
                        'description': 'Start fundraising conversations early from a position of strength',
                    },
                    {
                        'id': 'strategic_invest',
                        'label': 'Reinvest savings into growth: hire 3 more reps now that unit economics are proven',
                        'label_ar': 'أعد استثمار المدخرات في النمو: وظّف 3 مندوبين إضافيين الآن بعد إثبات اقتصاديات الوحدة',
                        'description': 'Proven sales efficiency justifies increasing spend on what works',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 17,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # financial-analysis: Retail chain considering acquiring a competitor
    # ------------------------------------------------------------------
    def _financial_analysis(self):
        return [
            {
                'phase_id': 'acquisition_briefing',
                'title': 'Acquisition Target Identified',
                'title_ar': 'تحديد هدف الاستحواذ',
                'order': 0,
                'narrative_prompt': (
                    'You are the VP of Corporate Development at RetailCo, a publicly-traded retail chain with 280 stores '
                    'and $1.8B in annual revenue. The CEO has identified ValueMart, a smaller competitor with 65 stores '
                    'and $420M in revenue, as an acquisition target. ValueMart\'s stock is trading at a 52-week low after '
                    'a disappointing earnings report. The board wants a comprehensive financial due diligence before '
                    'making an offer. You have 6 weeks and a team of 4 analysts.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'public_filings',
                        'label': 'Start with ValueMart\'s public SEC filings: 10-K, 10-Q, proxy statements for the last 3 years',
                        'label_ar': 'ابدأ بملفات ValueMart العامة لدى SEC: 10-K و10-Q وبيانات التوكيل لآخر 3 سنوات',
                        'description': 'Publicly available data provides the foundation before requesting confidential information',
                    },
                    {
                        'id': 'industry_context',
                        'label': 'Commission an industry analysis: competitive positioning, market share trends, and sector outlook',
                        'label_ar': 'اطلب تحليل صناعة: التموضع التنافسي، اتجاهات حصة السوق، ونظرة القطاع',
                        'description': 'Understanding the macro context determines whether the acquisition thesis is sound',
                    },
                    {
                        'id': 'nda_request',
                        'label': 'Approach ValueMart\'s board with an NDA to access confidential financials and a data room',
                        'label_ar': 'تواصل مع مجلس إدارة ValueMart باتفاقية سرية للوصول إلى البيانات المالية السرية وغرفة البيانات',
                        'description': 'Direct approach gets you the real numbers but signals your intent to the market',
                    },
                ],
                'transitions': {
                    'public_filings': 'ratio_analysis',
                    'industry_context': 'ratio_analysis',
                    'nda_request': 'ratio_analysis',
                },
                'max_phase_score': 17,
            },
            {
                'phase_id': 'ratio_analysis',
                'title': 'Financial Statement Analysis',
                'title_ar': 'تحليل القوائم المالية',
                'order': 1,
                'narrative_prompt': (
                    'Your team digs into ValueMart\'s financials. Key findings: gross margin is 28% (vs. RetailCo\'s 34%), '
                    'operating margin has declined from 6.2% to 3.1% over 3 years, same-store sales are negative for 5 consecutive '
                    'quarters, and debt-to-equity is 1.8x (industry average is 0.9x). However, ValueMart owns 40 of its 65 '
                    'store locations outright — a hidden real estate asset worth an estimated $180M. '
                    'The numbers tell a story of decline, but there may be value beneath the surface.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'margin_bridge',
                        'label': 'Build a margin bridge analysis: what specific factors explain the 6-point gross margin gap?',
                        'label_ar': 'ابنِ تحليل جسر الهامش: ما العوامل المحددة التي تفسر فجوة هامش الربح الإجمالي البالغة 6 نقاط؟',
                        'description': 'If the margin gap is fixable (supply chain, pricing), the upside is enormous',
                    },
                    {
                        'id': 'cash_flow_quality',
                        'label': 'Analyze quality of earnings: reconcile reported EBITDA with actual free cash flow',
                        'label_ar': 'حلّل جودة الأرباح: طابق الأرباح المُبلغ عنها مع التدفق النقدي الحر الفعلي',
                        'description': 'Reported earnings can mask cash flow problems through accounting choices',
                    },
                    {
                        'id': 'real_estate_value',
                        'label': 'Commission independent appraisals of the 40 owned store properties',
                        'label_ar': 'اطلب تقييمات مستقلة للعقارات الأربعين المملوكة للمتاجر',
                        'description': 'Real estate may be the real value proposition in this acquisition',
                    },
                ],
                'transitions': {
                    'margin_bridge': 'valuation_decision',
                    'cash_flow_quality': 'valuation_decision',
                    'real_estate_value': 'valuation_decision',
                },
                'max_phase_score': 24,
            },
            {
                'phase_id': 'valuation_decision',
                'title': 'Valuation & Deal Structure',
                'title_ar': 'التقييم وهيكل الصفقة',
                'order': 2,
                'narrative_prompt': (
                    'Your team produces three valuations. DCF model: $340M (assuming margin improvement to 5% operating margin). '
                    'Comparable transactions: $380M (based on recent retail M&A multiples of 0.9x revenue). '
                    'Asset-based valuation: $310M (real estate + inventory + brand - liabilities). '
                    'ValueMart\'s current market cap is $290M. Any offer needs a premium to convince shareholders, '
                    'but overpaying destroys value for RetailCo shareholders. The board wants your recommendation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'premium_offer',
                        'label': 'Offer $360M (24% premium): split the difference between DCF and comps, funded 70% cash / 30% stock',
                        'label_ar': 'اعرض 360 مليون$ (علاوة 24%): قسّم الفرق بين DCF والمقارنات، مموّل 70% نقداً / 30% أسهم',
                        'description': 'Competitive offer likely to succeed, but cash component requires debt financing',
                    },
                    {
                        'id': 'conservative_bid',
                        'label': 'Start at $320M (10% premium) with room to negotiate up to $350M',
                        'label_ar': 'ابدأ بـ320 مليون$ (علاوة 10%) مع مجال للتفاوض حتى 350 مليون$',
                        'description': 'Lower risk to RetailCo but may be rejected by ValueMart\'s board',
                    },
                    {
                        'id': 'structured_deal',
                        'label': 'Propose a $340M deal with $40M in earnouts tied to post-acquisition performance milestones',
                        'label_ar': 'اقترح صفقة بـ340 مليون$ مع 40 مليون$ مكافآت أداء مرتبطة بمعالم ما بعد الاستحواذ',
                        'description': 'Protects RetailCo if ValueMart underperforms while offering upside to sellers',
                    },
                ],
                'transitions': {
                    'premium_offer': 'board_presentation',
                    'conservative_bid': 'board_presentation',
                    'structured_deal': 'board_presentation',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'board_presentation',
                'title': 'Board Presentation & Approval',
                'title_ar': 'عرض مجلس الإدارة والموافقة',
                'order': 3,
                'narrative_prompt': (
                    'You present the acquisition case to RetailCo\'s board. The CFO supports the deal but wants a lower price. '
                    'Two independent directors worry about integration risk — RetailCo\'s last acquisition in 2021 was poorly '
                    'integrated and destroyed $50M in value. The board chair asks: "What makes this time different?" '
                    'You need to address their concerns while maintaining the strategic conviction.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'integration_plan',
                        'label': 'Present a detailed 100-day integration plan with clear milestones, owners, and risk mitigations',
                        'label_ar': 'قدّم خطة تكامل مفصلة لمدة 100 يوم بمعالم واضحة ومسؤولين وتخفيف للمخاطر',
                        'description': 'Demonstrates you learned from the 2021 failure with concrete planning',
                    },
                    {
                        'id': 'synergy_model',
                        'label': 'Present a conservative synergy model: $35M in annual savings from supply chain consolidation alone',
                        'label_ar': 'قدّم نموذج تآزر متحفظ: 35 مليون$ وفورات سنوية من توحيد سلسلة الإمداد وحدها',
                        'description': 'Hard-dollar synergies that are achievable in year 1 build credibility',
                    },
                    {
                        'id': 'walk_away_price',
                        'label': 'Define a clear walk-away price of $365M and commit to disciplined bidding',
                        'label_ar': 'حدّد سعراً واضحاً للانسحاب عند 365 مليون$ والتزم بتقديم عروض منضبطة',
                        'description': 'A hard ceiling prevents winner\'s curse and reassures the board',
                    },
                ],
                'transitions': {'default': 'post_acquisition'},
                'max_phase_score': 23,
            },
            {
                'phase_id': 'post_acquisition',
                'title': 'Post-Acquisition Financial Integration',
                'title_ar': 'التكامل المالي بعد الاستحواذ',
                'order': 4,
                'narrative_prompt': (
                    'The deal closes at $350M. Six months into integration, results are mixed. Supply chain synergies '
                    'are on track ($18M realized of $35M target). However, 12 ValueMart stores are underperforming and '
                    'may need to close, same-store sales at converted locations are 5% below plan, and integration costs '
                    'are running 20% over budget. RetailCo\'s stock has dropped 8% since the acquisition announcement. '
                    'The market is skeptical. How do you course-correct?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'close_underperformers',
                        'label': 'Close the 12 underperforming stores, take a one-time write-down, and focus resources on winners',
                        'label_ar': 'أغلق المتاجر الـ12 ضعيفة الأداء، اتخذ شطباً لمرة واحدة، وركّز الموارد على الرابحة',
                        'description': 'Painful but decisive action shows the market you will not throw good money after bad',
                    },
                    {
                        'id': 'turnaround_plan',
                        'label': 'Give underperforming stores a 90-day turnaround plan with clear KPIs before deciding on closures',
                        'label_ar': 'امنح المتاجر ضعيفة الأداء خطة إنعاش لمدة 90 يوماً بمؤشرات واضحة قبل اتخاذ قرار الإغلاق',
                        'description': 'Some stores may respond to RetailCo\'s better merchandising and supply chain',
                    },
                    {
                        'id': 'sell_real_estate',
                        'label': 'Sell and lease back the owned real estate: monetize $180M in property to fund the integration',
                        'label_ar': 'بِع العقارات المملوكة وأعد تأجيرها: حوّل 180 مليون$ عقارية لتمويل التكامل',
                        'description': 'Unlocks the hidden asset value to offset integration costs and boost cash flow',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # investment-analysis: VC evaluating Series A in AI healthcare startup
    # ------------------------------------------------------------------
    def _investment_analysis(self):
        return [
            {
                'phase_id': 'startup_pitch',
                'title': 'Startup Pitch Review',
                'title_ar': 'مراجعة عرض الشركة الناشئة',
                'order': 0,
                'narrative_prompt': (
                    'You are a Partner at a $200M venture capital fund specializing in healthcare technology. '
                    'MedAI, an AI healthcare startup, pitches you on their Series A. Their product uses deep learning '
                    'to detect early-stage diabetic retinopathy from retinal scans with 94% accuracy — outperforming '
                    'the average ophthalmologist. The founding team includes a Stanford AI researcher and a former hospital CMO. '
                    'However, the company is pre-revenue with only 3 pilot hospital contracts. '
                    'They are seeking $8M at a $32M pre-money valuation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'clinical_validation',
                        'label': 'Request the clinical validation data: peer-reviewed studies, FDA pathway status, and pilot results',
                        'label_ar': 'اطلب بيانات التحقق السريري: الدراسات المحكّمة، حالة مسار FDA، ونتائج البرامج التجريبية',
                        'description': 'In healthcare AI, clinical evidence is the foundation of everything else',
                    },
                    {
                        'id': 'team_deep_dive',
                        'label': 'Schedule deep-dive meetings with each co-founder: assess technical depth and healthcare domain knowledge',
                        'label_ar': 'حدد اجتماعات معمّقة مع كل مؤسس: قيّم العمق التقني ومعرفة مجال الرعاية الصحية',
                        'description': 'In pre-revenue startups, you are primarily investing in the team',
                    },
                    {
                        'id': 'market_sizing',
                        'label': 'Build a bottom-up market size model for AI-assisted diagnostic imaging in ophthalmology',
                        'label_ar': 'ابنِ نموذج حجم سوق تصاعدي للتصوير التشخيصي المدعوم بالذكاء الاصطناعي في طب العيون',
                        'description': 'A $32M valuation needs a path to $1B+ market to justify Series A economics',
                    },
                ],
                'transitions': {
                    'clinical_validation': 'due_diligence',
                    'team_deep_dive': 'due_diligence',
                    'market_sizing': 'due_diligence',
                },
                'max_phase_score': 18,
            },
            {
                'phase_id': 'due_diligence',
                'title': 'Market & Competitive Due Diligence',
                'title_ar': 'العناية الواجبة للسوق والمنافسة',
                'order': 1,
                'narrative_prompt': (
                    'Your due diligence reveals a complex picture. The total addressable market for AI-powered diabetic '
                    'retinopathy screening is $2.8B globally, growing 22% annually. However, two well-funded competitors '
                    'exist: one with FDA clearance already (IDx-DR) and another backed by Google Health. MedAI\'s advantage '
                    'is a proprietary dataset of 2M retinal images from their hospital partners and a model that works '
                    'on low-cost portable cameras — not just expensive clinical-grade equipment. '
                    'Pilot hospitals report 40% faster screening and $18 savings per patient.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'competitive_moat',
                        'label': 'Assess the competitive moat: is the proprietary dataset a durable advantage or a temporary head start?',
                        'label_ar': 'قيّم الخندق التنافسي: هل مجموعة البيانات الخاصة ميزة دائمة أم تقدّم مؤقت؟',
                        'description': 'Data moats in AI erode quickly if competitors can build equivalent datasets',
                    },
                    {
                        'id': 'regulatory_risk',
                        'label': 'Map the full FDA 510(k) pathway: timeline, cost, and risk of rejection for AI diagnostics',
                        'label_ar': 'ارسم مسار FDA 510(k) الكامل: الجدول الزمني والتكلفة وخطر الرفض للتشخيصات بالذكاء الاصطناعي',
                        'description': 'Regulatory approval is the single biggest risk for AI healthcare startups',
                    },
                    {
                        'id': 'reference_calls',
                        'label': 'Conduct reference calls with 3 pilot hospital administrators and 5 ophthalmologists who used the product',
                        'label_ar': 'أجرِ مكالمات مرجعية مع 3 مسؤولي مستشفيات تجريبية و5 أطباء عيون استخدموا المنتج',
                        'description': 'Direct user feedback reveals whether the clinical workflow actually improves',
                    },
                ],
                'transitions': {
                    'competitive_moat': 'investment_decision',
                    'regulatory_risk': 'investment_decision',
                    'reference_calls': 'investment_decision',
                },
                'max_phase_score': 24,
            },
            {
                'phase_id': 'investment_decision',
                'title': 'Investment Decision',
                'title_ar': 'قرار الاستثمار',
                'order': 2,
                'narrative_prompt': (
                    'Your investment committee meeting is tomorrow. The case: strong team, large market, real clinical value, '
                    'but pre-revenue with significant regulatory risk. Your associate models three scenarios. '
                    'Bull case: FDA approval in 12 months, $5M ARR by year 2, Series B at $120M valuation (3.75x return). '
                    'Base case: FDA in 18 months, $2M ARR by year 2, Series B at $60M (1.9x). '
                    'Bear case: FDA delayed or rejected, pivot needed, 50% loss of capital. '
                    'The partner next to you says: "I love the team but hate the risk profile."'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'full_investment',
                        'label': 'Invest the full $8M: the risk-reward ratio is favorable given the team quality and market size',
                        'label_ar': 'استثمر كامل الـ8 مليون$: نسبة المخاطر-العائد مواتية بالنظر لجودة الفريق وحجم السوق',
                        'description': 'Conviction bet — if you believe the team can navigate FDA, the upside justifies the risk',
                    },
                    {
                        'id': 'conditional_term',
                        'label': 'Offer $5M now with $3M milestone tranche released upon FDA submission acceptance',
                        'label_ar': 'اعرض 5 مليون$ الآن مع شريحة 3 مليون$ تُفرج عند قبول تقديم FDA',
                        'description': 'De-risks the investment by tying capital to the biggest uncertainty',
                    },
                    {
                        'id': 'pass',
                        'label': 'Pass for now but offer to lead the Series B after FDA clearance with a guaranteed allocation',
                        'label_ar': 'امتنع الآن لكن اعرض قيادة الجولة B بعد موافقة FDA مع تخصيص مضمون',
                        'description': 'Wait for de-risking but you will pay a much higher valuation',
                    },
                ],
                'transitions': {
                    'full_investment': 'deal_structuring',
                    'conditional_term': 'deal_structuring',
                    'pass': 'deal_structuring',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'deal_structuring',
                'title': 'Structuring the Deal',
                'title_ar': 'هيكلة الصفقة',
                'order': 3,
                'narrative_prompt': (
                    'The investment committee approves a conditional investment. You enter term sheet negotiations. '
                    'MedAI\'s founders push back on the milestone tranche: "We need the full $8M upfront to hire '
                    'the regulatory team and run the pivotal clinical trial." Their lawyer argues the milestone structure '
                    'creates cash flow uncertainty that could delay FDA submission. Meanwhile, another VC firm has expressed '
                    'interest. You need to structure a deal that protects your fund while keeping the founders motivated.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'board_governance',
                        'label': 'Offer $7M upfront in exchange for a board seat and quarterly milestone review with protective provisions',
                        'label_ar': 'اعرض 7 مليون$ مقدماً مقابل مقعد في مجلس الإدارة ومراجعة معالم ربعية مع أحكام حماية',
                        'description': 'Compromise on capital while maintaining governance oversight',
                    },
                    {
                        'id': 'syndicate',
                        'label': 'Bring in a healthcare-specialist co-investor to share risk: $5M from your fund, $3M from them',
                        'label_ar': 'أشرك مستثمراً مشاركاً متخصصاً في الرعاية الصحية لتقاسم المخاطر: 5 مليون$ من صندوقك، 3 مليون$ منهم',
                        'description': 'Syndication reduces concentration risk and adds domain expertise to the cap table',
                    },
                    {
                        'id': 'anti_dilution',
                        'label': 'Accept full $8M upfront but negotiate strong anti-dilution protection and a 2x liquidation preference',
                        'label_ar': 'اقبل 8 مليون$ كاملة مقدماً لكن فاوض على حماية قوية ضد التخفيف وأفضلية تصفية ضعفين',
                        'description': 'Full capital commitment with downside protection — aggressive but market-standard for risky deals',
                    },
                ],
                'transitions': {'default': 'portfolio_review'},
                'max_phase_score': 22,
            },
            {
                'phase_id': 'portfolio_review',
                'title': 'Portfolio Review: 18 Months Later',
                'title_ar': 'مراجعة المحفظة: بعد 18 شهراً',
                'order': 4,
                'narrative_prompt': (
                    'Eighteen months post-investment, MedAI has made significant progress but faces a crossroads. '
                    'The FDA granted Breakthrough Device Designation, accelerating the review timeline. The pivotal trial '
                    'enrolled 5,000 patients with results expected in 3 months. Revenue is $800K ARR from expanded pilot '
                    'programs. However, cash is running low — they have 6 months of runway — and the competitive landscape '
                    'has intensified with Google Health launching a competing product. MedAI needs a bridge round or '
                    'must accelerate the Series B timeline.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'bridge_round',
                        'label': 'Lead a $3M bridge round at a flat valuation to extend runway until FDA decision',
                        'label_ar': 'قُد جولة جسر بـ3 مليون$ بتقييم ثابت لتمديد مسار الاستمرار حتى قرار FDA',
                        'description': 'Protect your investment by ensuring the company survives to the value-creating event',
                    },
                    {
                        'id': 'accelerate_series_b',
                        'label': 'Help MedAI launch Series B now: use the Breakthrough Designation as the fundraising narrative',
                        'label_ar': 'ساعد MedAI بإطلاق الجولة B الآن: استخدم تصنيف الاختراق كسردية لجمع التمويل',
                        'description': 'Raising before FDA clears is harder but avoids bridge-round dilution',
                    },
                    {
                        'id': 'strategic_options',
                        'label': 'Explore strategic options: a large medical device company has approached MedAI about a partnership or acquisition',
                        'label_ar': 'استكشف خيارات استراتيجية: شركة أجهزة طبية كبيرة تواصلت مع MedAI حول شراكة أو استحواذ',
                        'description': 'An acquisition could provide a strong return without the FDA timing risk',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 16,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # partnership-id: E-commerce company expanding through partnerships
    # ------------------------------------------------------------------
    def _partnership_id(self):
        return [
            {
                'phase_id': 'growth_plateau',
                'title': 'Growth Plateau Assessment',
                'title_ar': 'تقييم ثبات النمو',
                'order': 0,
                'narrative_prompt': (
                    'You are the Chief Strategy Officer of ShopNova, a mid-size e-commerce company with $85M in annual revenue '
                    'selling home furnishings direct-to-consumer. After 5 years of 40% annual growth, the past 2 years have '
                    'slowed to 12% and 8% respectively. Customer acquisition costs have tripled as the domestic market saturates. '
                    'The board has mandated international expansion, but building a standalone global presence would require '
                    '$30M in investment. The leadership team believes strategic partnerships could be a faster, less capital-intensive path.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'market_analysis',
                        'label': 'Commission a market-entry analysis for 5 target regions: identify where ShopNova\'s brand resonates most',
                        'label_ar': 'اطلب تحليل دخول أسواق لخمس مناطق مستهدفة: حدّد أين يتردد صدى علامة ShopNova أكثر',
                        'description': 'Data-driven approach to selecting which markets to enter first',
                    },
                    {
                        'id': 'partnership_landscape',
                        'label': 'Map the global partnership landscape: identify potential partners by type (marketplace, retailer, distributor)',
                        'label_ar': 'ارسم خريطة المشهد العالمي للشراكات: حدّد الشركاء المحتملين حسب النوع (سوق، تاجر، موزع)',
                        'description': 'Understanding who is available before defining what type of partnership you need',
                    },
                    {
                        'id': 'internal_readiness',
                        'label': 'Audit internal readiness: supply chain capacity, product localization, and team capabilities for partnership management',
                        'label_ar': 'دقّق الجاهزية الداخلية: قدرة سلسلة الإمداد، توطين المنتج، وقدرات الفريق لإدارة الشراكات',
                        'description': 'Partnerships fail when companies are not internally ready to support them',
                    },
                ],
                'transitions': {
                    'market_analysis': 'partner_evaluation',
                    'partnership_landscape': 'partner_evaluation',
                    'internal_readiness': 'partner_evaluation',
                },
                'max_phase_score': 17,
            },
            {
                'phase_id': 'partner_evaluation',
                'title': 'Identifying & Evaluating Partners',
                'title_ar': 'تحديد وتقييم الشركاء',
                'order': 1,
                'narrative_prompt': (
                    'Your team identifies three promising partnership opportunities. Partner A: a leading European online '
                    'marketplace with 15M monthly visitors and an existing home furnishings category — they want exclusive products. '
                    'Partner B: a Japanese retail conglomerate with 200 physical stores seeking to add western DTC brands — '
                    'they offer warehousing and logistics but want a 35% revenue share. Partner C: a Middle Eastern e-commerce '
                    'platform growing 60% year-over-year with strong logistics but thin product selection — '
                    'they propose a white-label arrangement. Each partner offers different strategic value.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'scorecard_method',
                        'label': 'Build a weighted scorecard: rank partners on market size, strategic fit, revenue potential, and risk',
                        'label_ar': 'ابنِ بطاقة أداء مرجّحة: صنّف الشركاء حسب حجم السوق والتوافق الاستراتيجي وإمكانات الإيرادات والمخاطر',
                        'description': 'Structured evaluation prevents emotional decision-making and creates alignment',
                    },
                    {
                        'id': 'pilot_all_three',
                        'label': 'Propose a 90-day pilot with all three partners simultaneously to test real-world performance',
                        'label_ar': 'اقترح تجربة 90 يوماً مع الشركاء الثلاثة في وقت واحد لاختبار الأداء الفعلي',
                        'description': 'Real data beats projections, but running 3 pilots strains resources',
                    },
                    {
                        'id': 'reference_check',
                        'label': 'Conduct deep reference checks: talk to other brands who have partnered with each candidate',
                        'label_ar': 'أجرِ فحوصات مرجعية عميقة: تحدث مع علامات أخرى شاركت مع كل مرشح',
                        'description': 'Past partnership behavior is the best predictor of future partnership behavior',
                    },
                ],
                'transitions': {
                    'scorecard_method': 'partnership_selection',
                    'pilot_all_three': 'partnership_selection',
                    'reference_check': 'partnership_selection',
                },
                'max_phase_score': 24,
            },
            {
                'phase_id': 'partnership_selection',
                'title': 'Selecting Partnership Type & Partner',
                'title_ar': 'اختيار نوع الشراكة والشريك',
                'order': 2,
                'narrative_prompt': (
                    'Evaluation results are in. Partner A (European marketplace) scores highest on market size and speed-to-revenue '
                    'but lowest on brand control — your products would be listed among competitors. Partner B (Japanese retail) '
                    'offers the strongest brand positioning with dedicated in-store displays but requires $2M upfront investment '
                    'in product localization. Partner C (Middle East platform) has the fastest-growing market but the white-label '
                    'model means your brand is invisible to end consumers. The board wants a single partnership to start.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'european_marketplace',
                        'label': 'Choose Partner A: fastest path to revenue, negotiate for a branded storefront within the marketplace',
                        'label_ar': 'اختر الشريك A: أسرع مسار للإيرادات، فاوض على واجهة مميزة داخل السوق',
                        'description': 'Low investment, fast results, but you compete for attention within the marketplace',
                    },
                    {
                        'id': 'japanese_retail',
                        'label': 'Choose Partner B: invest in the long game — Japan is a $40B home furnishings market with high loyalty',
                        'label_ar': 'اختر الشريك B: استثمر في اللعبة الطويلة — اليابان سوق مفروشات بـ40 مليار$ مع ولاء عالٍ',
                        'description': 'Higher investment but stronger brand building and customer relationship ownership',
                    },
                    {
                        'id': 'middle_east_hybrid',
                        'label': 'Choose Partner C but renegotiate: co-branded model instead of white-label to build brand awareness',
                        'label_ar': 'اختر الشريك C لكن أعد التفاوض: نموذج مشترك العلامة بدلاً من العلامة البيضاء لبناء الوعي',
                        'description': 'Fastest-growing market with a compromise that protects brand equity',
                    },
                ],
                'transitions': {
                    'european_marketplace': 'negotiation',
                    'japanese_retail': 'negotiation',
                    'middle_east_hybrid': 'negotiation',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'negotiation',
                'title': 'Negotiating the Partnership Agreement',
                'title_ar': 'التفاوض على اتفاقية الشراكة',
                'order': 3,
                'narrative_prompt': (
                    'Negotiations begin with the selected partner. Three critical terms are on the table: '
                    '(1) Exclusivity — the partner wants a 3-year exclusive for their region, but your board is uncomfortable '
                    'locking out other opportunities that long. (2) Revenue share — the partner proposes 30% of gross revenue, '
                    'which would make ShopNova\'s margins paper-thin on most products. (3) Data sharing — the partner wants '
                    'full access to customer data, but your DTC brand depends on owning the customer relationship. '
                    'Each term requires a strategic trade-off.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'tiered_terms',
                        'label': 'Propose tiered terms: 18-month exclusive (renewable on performance), 22% revenue share, shared customer insights but not raw data',
                        'label_ar': 'اقترح شروطاً متدرجة: حصرية 18 شهراً (قابلة للتجديد بناءً على الأداء)، 22% حصة إيرادات، رؤى عملاء مشتركة بدون بيانات خام',
                        'description': 'Balanced compromise that protects core interests while offering the partner enough value',
                    },
                    {
                        'id': 'performance_triggers',
                        'label': 'Accept 3-year exclusive but with performance triggers: if the partner misses revenue targets by 25%, exclusivity drops',
                        'label_ar': 'اقبل الحصرية 3 سنوات لكن بمحفزات أداء: إذا أخطأ الشريك أهداف الإيرادات بـ25%، تسقط الحصرية',
                        'description': 'The partner earns exclusivity through performance rather than receiving it as a gift',
                    },
                    {
                        'id': 'jv_structure',
                        'label': 'Propose a joint venture structure: both parties invest capital and share profits 50/50, aligning incentives fully',
                        'label_ar': 'اقترح هيكل مشروع مشترك: كلا الطرفين يستثمران رأس مال ويتقاسمان الأرباح 50/50 لمواءمة الحوافز بالكامل',
                        'description': 'Deepest alignment but highest complexity and commitment from both sides',
                    },
                ],
                'transitions': {'default': 'performance_evaluation'},
                'max_phase_score': 23,
            },
            {
                'phase_id': 'performance_evaluation',
                'title': 'Partnership Performance: Year One',
                'title_ar': 'أداء الشراكة: السنة الأولى',
                'order': 4,
                'narrative_prompt': (
                    'One year into the partnership, the results are a mix of wins and lessons. International revenue '
                    'reached $8.2M (target was $12M). Customer acquisition cost through the partner channel is 60% lower '
                    'than ShopNova\'s domestic CAC. However, product returns are 18% — triple the domestic rate — '
                    'due to sizing differences and shipping damage. The partner is pushing to expand the product catalog from '
                    '200 to 500 SKUs, but your operations team is already stretched. The partnership has proven the concept '
                    'but needs strategic adjustments to scale.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'fix_then_scale',
                        'label': 'Fix the return rate problem first: invest in localized sizing guides and better packaging before adding SKUs',
                        'label_ar': 'أصلح مشكلة معدل الإرجاع أولاً: استثمر في أدلة مقاسات محلية وتغليف أفضل قبل إضافة منتجات',
                        'description': 'An 18% return rate at 500 SKUs would be catastrophic — solve the root cause first',
                    },
                    {
                        'id': 'expand_cautiously',
                        'label': 'Expand to 350 SKUs focused on best-sellers with low return rates, hire a dedicated partnership manager',
                        'label_ar': 'توسّع إلى 350 منتجاً مركّزاً على الأكثر مبيعاً بمعدلات إرجاع منخفضة، ووظّف مدير شراكات مخصصاً',
                        'description': 'Grow what works while addressing what does not, with dedicated resources',
                    },
                    {
                        'id': 'second_partnership',
                        'label': 'Use lessons learned to launch a second partnership in another region while optimizing the first',
                        'label_ar': 'استخدم الدروس المستفادة لإطلاق شراكة ثانية في منطقة أخرى مع تحسين الأولى',
                        'description': 'The playbook is proven — diversifying geographically reduces single-partner risk',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 16,
                'is_terminal': True,
            },
        ]
