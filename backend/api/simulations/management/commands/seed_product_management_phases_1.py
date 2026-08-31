"""Seed phases for Product Management templates batch 1: user-interviews, market-research, product-market-fit, feature-prioritization, roadmap-planning."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Product Management batch 1 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'user-interviews': self._user_interviews(),
            'market-research': self._market_research(),
            'product-market-fit': self._product_market_fit(),
            'feature-prioritization': self._feature_prioritization(),
            'roadmap-planning': self._roadmap_planning(),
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

    def _user_interviews(self):
        return [
            {'phase_id': 'interview_planning', 'title': 'Interview Planning', 'title_ar': 'التخطيط للمقابلات', 'order': 0,
             'narrative_prompt': 'You are a PM at a B2B SaaS company. Support tickets show a troubling pattern: three enterprise customers churned last month, and two more have flagged "unmet needs" in their QBRs. Your VP of Product wants answers fast. You need to plan a user interview study to uncover why enterprise customers are leaving and what gaps exist in the product.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'recruit_churned', 'label': 'Recruit recently churned customers through the CS team for exit interviews', 'label_ar': 'تجنيد العملاء المنسحبين مؤخرا عبر فريق نجاح العملاء لمقابلات خروج', 'description': 'Direct signal from the people who left — hardest to recruit but highest value'},
                 {'id': 'active_at_risk', 'label': 'Interview active enterprise customers showing early churn signals', 'label_ar': 'مقابلة العملاء النشطين الذين تظهر عليهم إشارات انسحاب مبكرة', 'description': 'Catch problems before they cause churn — easier to recruit, still engaged'},
                 {'id': 'broad_survey_then_interview', 'label': 'Send a broad survey first, then interview respondents with strong opinions', 'label_ar': 'أرسل استبيانا واسعا أولا ثم قابل المستجيبين ذوي الآراء القوية', 'description': 'Quantitative screening filters to the most informative participants'},
             ],
             'transitions': {'recruit_churned': 'conducting_interviews', 'active_at_risk': 'conducting_interviews', 'broad_survey_then_interview': 'conducting_interviews'},
             'max_phase_score': 20},
            {'phase_id': 'conducting_interviews', 'title': 'Conducting Interviews', 'title_ar': 'إجراء المقابلات', 'order': 1,
             'narrative_prompt': 'You are mid-way through your interview sessions. After eight interviews, a surprising pattern emerges: customers are not churning because of missing features. Instead, they describe a painful onboarding experience for new team members and say the product "works great once you know it, but getting there takes weeks." This contradicts the engineering team\'s assumption that competitors are winning on features.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'pivot_questions', 'label': 'Pivot the remaining interviews to deep-dive on onboarding pain points', 'label_ar': 'حول المقابلات المتبقية للتعمق في مشكلات الإعداد', 'description': 'Follow the signal — onboarding may be the root cause, not features'},
                 {'id': 'stick_to_guide', 'label': 'Stick to the original interview guide to maintain consistency across all 20 sessions', 'label_ar': 'التزم بدليل المقابلة الأصلي للحفاظ على الاتساق في جميع الجلسات', 'description': 'Methodological rigor — changing questions mid-study weakens comparisons'},
                 {'id': 'split_approach', 'label': 'Split remaining sessions: half follow the original guide, half explore onboarding', 'label_ar': 'قسم الجلسات المتبقية: نصف يتبع الدليل الأصلي ونصف يستكشف الإعداد', 'description': 'Balance discovery with consistency — covers both hypotheses'},
             ],
             'transitions': {'pivot_questions': 'synthesis_patterns', 'stick_to_guide': 'synthesis_patterns', 'split_approach': 'synthesis_patterns'},
             'max_phase_score': 20},
            {'phase_id': 'synthesis_patterns', 'title': 'Synthesis & Pattern Finding', 'title_ar': 'التوليف واكتشاف الأنماط', 'order': 2,
             'narrative_prompt': 'All 20 interviews are complete and transcribed. You have over 15 hours of recordings and 200 pages of notes. Clear themes are emerging but they are messy and overlapping. You need to transform this qualitative data into structured insights your team can act on before next week\'s product strategy meeting.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'affinity_mapping', 'label': 'Run an affinity mapping workshop with PM and design teams', 'label_ar': 'أجر ورشة رسم خرائط التقارب مع فرق المنتج والتصميم', 'description': 'Collaborative synthesis builds shared understanding and buy-in across teams'},
                 {'id': 'thematic_coding', 'label': 'Apply thematic coding solo and present a polished insight report', 'label_ar': 'طبق الترميز الموضوعي منفردا وقدم تقرير رؤى مصقولا', 'description': 'Rigorous qualitative analysis — slower but more defensible findings'},
                 {'id': 'jobs_to_be_done', 'label': 'Structure findings using the Jobs-to-be-Done framework', 'label_ar': 'هيكل النتائج باستخدام إطار المهام المطلوب إنجازها', 'description': 'Maps insights directly to user needs and desired outcomes'},
             ],
             'transitions': {'affinity_mapping': 'insight_validation', 'thematic_coding': 'insight_validation', 'jobs_to_be_done': 'insight_validation'},
             'max_phase_score': 25},
            {'phase_id': 'insight_validation', 'title': 'Insight Validation', 'title_ar': 'التحقق من الرؤى', 'order': 3,
             'narrative_prompt': 'Your synthesis reveals three top insights: (1) onboarding new team members takes 3x longer than competitors, (2) enterprise admins lack granular permissions controls, and (3) the reporting module does not meet compliance requirements. Before committing engineering resources for the next quarter, you need to validate that these insights represent the broader customer base, not just the 20 people you interviewed.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'quantitative_survey', 'label': 'Run a quantitative survey across 500 enterprise accounts to validate the top 3 insights', 'label_ar': 'أجر استبيانا كميا عبر 500 حساب مؤسسي للتحقق من أهم 3 رؤى', 'description': 'Statistical validation — gives confidence intervals on how widespread each problem is'},
                 {'id': 'usage_data', 'label': 'Validate with product analytics: measure onboarding time, permissions usage, report exports', 'label_ar': 'تحقق من بيانات الاستخدام: قس وقت الإعداد واستخدام الصلاحيات وتصدير التقارير', 'description': 'Behavioral data confirms whether what people say matches what they do'},
                 {'id': 'customer_advisory', 'label': 'Present insights to a customer advisory board of 10 strategic accounts', 'label_ar': 'اعرض الرؤى على مجلس استشاري من 10 حسابات استراتيجية', 'description': 'Direct stakeholder validation — also builds customer relationships and trust'},
             ],
             'transitions': {'quantitative_survey': 'communicating_findings', 'usage_data': 'communicating_findings', 'customer_advisory': 'communicating_findings'},
             'max_phase_score': 20},
            {'phase_id': 'communicating_findings', 'title': 'Communicating Findings', 'title_ar': 'توصيل النتائج', 'order': 4,
             'narrative_prompt': 'Your validated findings are ready: enterprise onboarding is the top churn driver, confirmed by both qualitative interviews and product analytics. But the engineering leadership team is skeptical. The VP of Engineering says "we\'ve heard this before — show me the numbers, not quotes from 20 customers." They want quantitative proof before reallocating a team of 8 engineers for a quarter.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'mixed_methods', 'label': 'Present a mixed-methods case: pair each qualitative theme with supporting analytics data', 'label_ar': 'قدم حالة متعددة المناهج: اقرن كل موضوع نوعي ببيانات تحليلية داعمة', 'description': 'Triangulation — qualitative explains why, quantitative proves how widespread'},
                 {'id': 'revenue_impact', 'label': 'Lead with revenue impact: calculate ARR at risk from onboarding-related churn', 'label_ar': 'ابدأ بالأثر المالي: احسب الإيرادات السنوية المعرضة للخطر من الانسحاب بسبب الإعداد', 'description': 'Translate user pain into financial urgency engineering leadership cares about'},
                 {'id': 'prototype_test', 'label': 'Build a lightweight onboarding prototype and run a 1-week usability test', 'label_ar': 'ابن نموذجا أوليا خفيفا للإعداد وأجر اختبار قابلية استخدام لأسبوع', 'description': 'Show, don\'t tell — demonstrate the solution is feasible before asking for resources'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _market_research(self):
        return [
            {'phase_id': 'market_landscape', 'title': 'Market Landscape', 'title_ar': 'المشهد السوقي', 'order': 0,
             'narrative_prompt': 'You are a PM at a fintech startup that has found success in consumer payments. The CEO wants to explore entering the SMB lending market, a space with large revenue potential but heavy regulation. You have 3 weeks to deliver a market research report that will inform the go/no-go decision. The board meeting is in 4 weeks.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'top_down', 'label': 'Start with top-down industry analysis: TAM, growth rates, regulatory landscape', 'label_ar': 'ابدأ بتحليل صناعي من الأعلى: حجم السوق الكلي ومعدلات النمو والمشهد التنظيمي', 'description': 'Broad market sizing first — understand if the opportunity is worth pursuing at all'},
                 {'id': 'bottom_up', 'label': 'Start with bottom-up customer discovery: interview 15 SMB owners about lending pain points', 'label_ar': 'ابدأ باكتشاف العملاء من الأسفل: قابل 15 صاحب مشروع صغير حول نقاط الألم في الإقراض', 'description': 'Customer-first approach — understand real needs before market sizing'},
                 {'id': 'competitive_first', 'label': 'Map the competitive landscape first to identify gaps and white space', 'label_ar': 'ارسم خريطة المنافسة أولا لتحديد الفجوات والمساحات البيضاء', 'description': 'Understand what already exists before deciding where to play'},
             ],
             'transitions': {'top_down': 'competitive_analysis', 'bottom_up': 'competitive_analysis', 'competitive_first': 'competitive_analysis'},
             'max_phase_score': 20},
            {'phase_id': 'competitive_analysis', 'title': 'Competitive Analysis', 'title_ar': 'التحليل التنافسي', 'order': 1,
             'narrative_prompt': 'Your initial research reveals a crowded market. Three well-funded competitors dominate: one raised $200M and owns the fast-approval segment, another has exclusive bank partnerships for low-rate loans, and a third is backed by a major tech company with distribution advantages. Each has been in market for 3+ years. Your startup has strong technology but no lending infrastructure or regulatory licenses.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'differentiation', 'label': 'Analyze each competitor\'s weaknesses and find underserved niches they ignore', 'label_ar': 'حلل نقاط ضعف كل منافس وابحث عن المجالات المهملة التي يتجاهلونها', 'description': 'Find the gap in the market rather than competing head-to-head'},
                 {'id': 'partnership', 'label': 'Evaluate partnership or white-label opportunities with existing lenders', 'label_ar': 'قيم فرص الشراكة أو العلامة البيضاء مع مقرضين حاليين', 'description': 'Enter the market faster by leveraging existing infrastructure'},
                 {'id': 'adjacent_play', 'label': 'Research adjacent opportunities: lending tools/analytics rather than direct lending', 'label_ar': 'ابحث في الفرص المجاورة: أدوات وتحليلات الإقراض بدلا من الإقراض المباشر', 'description': 'Lower risk entry — serve the ecosystem without taking on loan risk'},
             ],
             'transitions': {'differentiation': 'customer_segmentation', 'partnership': 'customer_segmentation', 'adjacent_play': 'customer_segmentation'},
             'max_phase_score': 25},
            {'phase_id': 'customer_segmentation', 'title': 'Customer Segmentation', 'title_ar': 'تقسيم العملاء', 'order': 2,
             'narrative_prompt': 'Customer interviews reveal that "SMB lending" is not one market. Micro-businesses (1-5 employees) need quick cash advances under $25K and care most about speed. Small businesses (6-50 employees) need growth capital of $25K-$500K and care about rates. Medium businesses (51-200 employees) need lines of credit and care about flexibility. Each segment has different economics, risk profiles, and competitive dynamics.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'micro_focus', 'label': 'Target micro-businesses: highest volume, simplest product, leverages your tech speed advantage', 'label_ar': 'استهدف المشاريع المتناهية الصغر: أعلى حجم وأبسط منتج ويستفيد من سرعتك التقنية', 'description': 'Fast approvals are your differentiator — play to your strength'},
                 {'id': 'medium_focus', 'label': 'Target medium businesses: highest revenue per customer, fewer competitors in this segment', 'label_ar': 'استهدف المشاريع المتوسطة: أعلى إيراد لكل عميل ومنافسون أقل في هذا القطاع', 'description': 'Higher value relationships but longer sales cycles and more complex needs'},
                 {'id': 'multi_segment', 'label': 'Build a platform that serves all three segments with tiered products', 'label_ar': 'ابن منصة تخدم القطاعات الثلاثة بمنتجات متدرجة', 'description': 'Maximizes addressable market but spreads resources thin across different needs'},
             ],
             'transitions': {'micro_focus': 'market_sizing', 'medium_focus': 'market_sizing', 'multi_segment': 'market_sizing'},
             'max_phase_score': 20},
            {'phase_id': 'market_sizing', 'title': 'Market Sizing', 'title_ar': 'تحديد حجم السوق', 'order': 3,
             'narrative_prompt': 'You need to size the addressable market for the board. The challenge: government data says there are 30 million SMBs in the US, but industry reports range from $300B to $800B in total lending volume. Your bottom-up analysis from customer interviews suggests a smaller but more specific number. The CEO wants to present the biggest defensible number to maximize fundraising potential.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'conservative_tam', 'label': 'Present three scenarios (conservative/base/optimistic) with clear assumptions for each', 'label_ar': 'قدم ثلاثة سيناريوهات (متحفظ/أساسي/متفائل) مع افتراضات واضحة لكل منها', 'description': 'Intellectually honest — shows range of outcomes, builds board credibility'},
                 {'id': 'bottoms_up_sam', 'label': 'Focus on SAM (Serviceable Addressable Market) using your bottom-up customer data', 'label_ar': 'ركز على السوق القابل للخدمة باستخدام بيانات العملاء من الأسفل', 'description': 'Smaller number but highly defensible — boards respect rigorous bottom-up analysis'},
                 {'id': 'competitor_revenue', 'label': 'Benchmark against competitor revenue to triangulate realistic market capture', 'label_ar': 'قارن مع إيرادات المنافسين لتثليث حصة السوق الواقعية', 'description': 'What competitors actually earn is the best proof of market size'},
             ],
             'transitions': {'conservative_tam': 'go_no_go', 'bottoms_up_sam': 'go_no_go', 'competitor_revenue': 'go_no_go'},
             'max_phase_score': 25},
            {'phase_id': 'go_no_go', 'title': 'Go/No-Go Recommendation', 'title_ar': 'توصية الدخول أو عدم الدخول', 'order': 4,
             'narrative_prompt': 'Board day has arrived. Your research shows: the market is large but competitive, regulatory barriers are high, customer acquisition costs are 3x your current business, and it would take 18 months to break even. However, the micro-business segment has a clear gap that aligns with your technology. Two board members are enthusiastic, one is skeptical, and the CEO is leaning toward "go" but wants your honest recommendation.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'conditional_go', 'label': 'Recommend a conditional go: enter micro-business lending only, with a 6-month pilot and kill criteria', 'label_ar': 'أوص بدخول مشروط: إقراض المشاريع المتناهية الصغر فقط بتجربة 6 أشهر ومعايير إيقاف', 'description': 'De-risk the decision with defined milestones and an exit ramp'},
                 {'id': 'no_go_pivot', 'label': 'Recommend no-go on direct lending, but pivot to lending infrastructure/tools', 'label_ar': 'أوص بعدم الدخول في الإقراض المباشر مع التحول لأدوات البنية التحتية للإقراض', 'description': 'Capture market value without regulatory risk — lower upside but safer'},
                 {'id': 'full_go', 'label': 'Recommend full market entry with aggressive hiring and a regulatory license application', 'label_ar': 'أوص بدخول كامل للسوق مع توظيف مكثف وطلب ترخيص تنظيمي', 'description': 'First-mover advantage in the gap — high risk, high reward'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _product_market_fit(self):
        return [
            {'phase_id': 'pmf_assessment', 'title': 'PMF Assessment', 'title_ar': 'تقييم ملاءمة المنتج للسوق', 'order': 0,
             'narrative_prompt': 'You are a PM at an early-stage startup that built an MVP project management tool. After 3 months, the metrics are confusing: 2,000 signups, but only 15% activate (complete onboarding). Of those who activate, 40% become daily users — an unusually high number. Week-1 retention is 20% overall but 80% for activated users. The Sean Ellis survey shows 35% would be "very disappointed" if the product disappeared, but only from the activated cohort.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'fix_activation', 'label': 'Focus on fixing the activation funnel: 15% activation is the bottleneck killing growth', 'label_ar': 'ركز على إصلاح قمع التنشيط: 15% تنشيط هو العائق الذي يقتل النمو', 'description': 'The product works for those who get through — remove the friction'},
                 {'id': 'understand_power_users', 'label': 'Deep-dive into the 40% daily active users to understand what makes them stick', 'label_ar': 'تعمق في المستخدمين النشطين يوميا بنسبة 40% لفهم ما يجعلهم يستمرون', 'description': 'Understand your core value before trying to scale it'},
                 {'id': 'redefine_audience', 'label': 'Analyze who the activated users are — you may be targeting the wrong audience', 'label_ar': 'حلل من هم المستخدمون المنشطون — قد تكون تستهدف الجمهور الخاطئ', 'description': 'Product-market fit might exist for a different market than you planned'},
             ],
             'transitions': {'fix_activation': 'power_user_analysis', 'understand_power_users': 'power_user_analysis', 'redefine_audience': 'power_user_analysis'},
             'max_phase_score': 20},
            {'phase_id': 'power_user_analysis', 'title': 'Power User Analysis', 'title_ar': 'تحليل المستخدمين المتميزين', 'order': 1,
             'narrative_prompt': 'Your analysis reveals a sharp profile: the power users are almost exclusively small agency teams (5-15 people) managing client projects. They love the real-time collaboration features and the client-facing portal. Meanwhile, the users who churn are solo freelancers and large enterprise teams. The product accidentally found a niche: agency project management. But your pitch deck says "project management for everyone."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'niche_down', 'label': 'Fully commit to the agency niche: rebrand, re-position, and build agency-specific features', 'label_ar': 'التزم كليا بمكانة الوكالات: أعد العلامة التجارية والتموضع وابن ميزات خاصة بالوكالات', 'description': 'Double down on what works — narrower market but much stronger PMF signal'},
                 {'id': 'expand_use_case', 'label': 'Keep the broad positioning but optimize onboarding for agency-like team workflows', 'label_ar': 'حافظ على التموضع العام لكن حسن الإعداد لسير عمل الفرق الشبيهة بالوكالات', 'description': 'Agencies might be the beachhead, but don\'t close the door on a bigger market'},
                 {'id': 'parallel_tracks', 'label': 'Run two parallel tracks: agency features for retention, broad onboarding fix for growth', 'label_ar': 'شغل مسارين متوازيين: ميزات الوكالات للاحتفاظ وإصلاح الإعداد العام للنمو', 'description': 'Address both problems — risky with limited resources at early stage'},
             ],
             'transitions': {'niche_down': 'pivot_decision', 'expand_use_case': 'pivot_decision', 'parallel_tracks': 'pivot_decision'},
             'max_phase_score': 25},
            {'phase_id': 'pivot_decision', 'title': 'Pivot Decision', 'title_ar': 'قرار التحول', 'order': 2,
             'narrative_prompt': 'The founding team is split. The CEO wants to stay broad ("agencies are too small a market"), while the CTO wants to niche down ("we have PMF with agencies, don\'t throw it away"). Your investor weighs in: "You have 8 months of runway. You can\'t afford to be wrong." The agency market is $12B but growing slowly. The broad PM market is $15B and growing fast. You need to make a recommendation that could determine the company\'s survival.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'agency_first', 'label': 'Recommend agency-first: dominate the niche, then expand from a position of strength', 'label_ar': 'أوص بالوكالات أولا: سيطر على المكانة ثم توسع من موقع قوة', 'description': 'Classic beachhead strategy — own a segment before going broad'},
                 {'id': 'broad_with_templates', 'label': 'Stay broad but launch vertical templates starting with agencies', 'label_ar': 'ابق عاما لكن أطلق قوالب قطاعية بدءا بالوكالات', 'description': 'Platform play — agencies are a use case, not the identity'},
                 {'id': 'time_boxed_test', 'label': 'Run a 4-week time-boxed experiment: agency landing page and ads, measure conversion vs broad', 'label_ar': 'أجر تجربة محددة بأربعة أسابيع: صفحة هبوط وإعلانات للوكالات وقارن التحويل مع العام', 'description': 'Let data decide — small investment, clear signal before committing'},
             ],
             'transitions': {'agency_first': 'rapid_iteration', 'broad_with_templates': 'rapid_iteration', 'time_boxed_test': 'rapid_iteration'},
             'max_phase_score': 20},
            {'phase_id': 'rapid_iteration', 'title': 'Rapid Iteration', 'title_ar': 'التكرار السريع', 'order': 3,
             'narrative_prompt': 'The team agrees on the agency-first approach with a 2-week sprint to validate. You need to ship three things: a streamlined agency onboarding flow, a client portal improvement the power users keep requesting, and an agency-specific pricing page. Engineering estimates 3 weeks for all three. You have 2 weeks. Something has to be cut or scoped down.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'cut_pricing', 'label': 'Ship onboarding and client portal; use a simple Typeform for agency pricing validation', 'label_ar': 'أطلق الإعداد وبوابة العميل واستخدم نموذج Typeform بسيطا للتحقق من تسعير الوكالات', 'description': 'Fake the pricing page with a form — test willingness to pay without building it'},
                 {'id': 'cut_portal', 'label': 'Ship onboarding and pricing page; defer the client portal to the next sprint', 'label_ar': 'أطلق الإعداد وصفحة التسعير وأجل بوابة العميل للسباق التالي', 'description': 'Acquisition first — get agency signups flowing before improving retention features'},
                 {'id': 'mvp_all_three', 'label': 'Ship MVP versions of all three: reduce scope on each to fit 2 weeks', 'label_ar': 'أطلق نسخا أولية من الثلاثة: قلل النطاق لكل منها ليناسب أسبوعين', 'description': 'Cover all bases with minimal versions — risk of nothing being polished enough'},
             ],
             'transitions': {'cut_pricing': 'pmf_measurement', 'cut_portal': 'pmf_measurement', 'mvp_all_three': 'pmf_measurement'},
             'max_phase_score': 15},
            {'phase_id': 'pmf_measurement', 'title': 'PMF Measurement', 'title_ar': 'قياس ملاءمة المنتج للسوق', 'order': 4,
             'narrative_prompt': 'Two weeks later, results are in. Agency-targeted signups are up 3x, activation jumped from 15% to 45% for agency teams, and week-1 retention is 65%. The Sean Ellis score hit 52% "very disappointed." But total user numbers are flat because you stopped marketing to non-agency audiences. Your investors are asking for growth metrics ahead of a potential Series A in 3 months.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'pmf_narrative', 'label': 'Build the PMF narrative: show per-cohort improvements and unit economics for agency segment', 'label_ar': 'ابن سردية ملاءمة المنتج للسوق: أظهر تحسينات كل مجموعة واقتصاديات الوحدة لقطاع الوكالات', 'description': 'Sophisticated investors care about retention and LTV, not vanity signups'},
                 {'id': 'growth_experiment', 'label': 'Launch 3 agency-specific growth experiments to show trajectory before Series A', 'label_ar': 'أطلق 3 تجارب نمو خاصة بالوكالات لإظهار المسار قبل السلسلة أ', 'description': 'Prove the niche can scale — referral programs, agency directories, partnerships'},
                 {'id': 'hybrid_metrics', 'label': 'Present a hybrid dashboard: PMF depth metrics alongside a credible growth plan', 'label_ar': 'قدم لوحة مقاييس هجينة: مقاييس عمق ملاءمة المنتج جنبا إلى جنب مع خطة نمو موثوقة', 'description': 'Show you have PMF AND a path to growth — investors need both signals'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 20, 'is_terminal': True},
        ]

    def _feature_prioritization(self):
        return [
            {'phase_id': 'request_triage', 'title': 'Request Triage', 'title_ar': 'فرز الطلبات', 'order': 0,
             'narrative_prompt': 'You are a PM at a mid-stage B2B SaaS company. It is Monday morning, and quarterly planning kicks off in 2 weeks. You have inherited a backlog of 40 feature requests from Sales, Customer Success, Engineering, and direct customer feedback. Some are one-line requests ("add dark mode"), others are multi-page PRDs from enterprise customers. Your 3-engineer team can realistically ship 6-8 features per quarter.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'categorize_first', 'label': 'Categorize all 40 requests by theme, effort, and source before evaluating any', 'label_ar': 'صنف جميع الطلبات الأربعين حسب الموضوع والجهد والمصدر قبل تقييم أي منها', 'description': 'Structure before evaluation — avoids recency bias and loudest-voice-wins'},
                 {'id': 'quick_filter', 'label': 'Quick filter: remove obvious duplicates and out-of-scope requests to get to a manageable list', 'label_ar': 'تصفية سريعة: أزل المكررات الواضحة والطلبات خارج النطاق للوصول لقائمة معقولة', 'description': 'Cut the noise fast — go from 40 to 15-20 serious candidates'},
                 {'id': 'revenue_sort', 'label': 'Sort by revenue impact: attach deal sizes and churn risk to each request', 'label_ar': 'رتب حسب الأثر المالي: أرفق أحجام الصفقات ومخاطر الانسحاب لكل طلب', 'description': 'Money talks — let revenue potential drive the first cut'},
             ],
             'transitions': {'categorize_first': 'stakeholder_input', 'quick_filter': 'stakeholder_input', 'revenue_sort': 'stakeholder_input'},
             'max_phase_score': 15},
            {'phase_id': 'stakeholder_input', 'title': 'Stakeholder Input', 'title_ar': 'مدخلات أصحاب المصلحة', 'order': 1,
             'narrative_prompt': 'Your triage narrows the list to 18 serious candidates. Now the stakeholder politics begin. The VP of Sales says "Feature X is blocking a $500K deal — it must be in Q1 or we lose the account." The Head of CS says "Feature Y is the #1 churn driver — 12 customers mentioned it in exit surveys." The Engineering Lead says "We need to address tech debt Z or the platform becomes unstable — two incidents last month." All three believe their priority is non-negotiable.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'structured_input', 'label': 'Run a structured prioritization session: each stakeholder scores their top 5 on impact and urgency', 'label_ar': 'أجر جلسة أولويات منظمة: كل صاحب مصلحة يقيم أفضل 5 على الأثر والإلحاح', 'description': 'Democratic but structured — gives everyone a voice within a framework'},
                 {'id': 'data_challenge', 'label': 'Challenge each claim with data: verify the $500K deal, quantify churn risk, audit incident severity', 'label_ar': 'تحد كل ادعاء بالبيانات: تحقق من صفقة الـ500 ألف وكمم مخاطر الانسحاب ودقق خطورة الحوادث', 'description': 'Separate facts from feelings — some "urgent" requests collapse under scrutiny'},
                 {'id': 'executive_alignment', 'label': 'Escalate to the CPO: get top-down strategic priorities before bottom-up stakeholder input', 'label_ar': 'صعد لمسؤول المنتج الأعلى: احصل على أولويات استراتيجية من الأعلى قبل مدخلات الأسفل', 'description': 'Strategic alignment first — stakeholder input should fit within guardrails'},
             ],
             'transitions': {'structured_input': 'framework_selection', 'data_challenge': 'framework_selection', 'executive_alignment': 'framework_selection'},
             'max_phase_score': 25},
            {'phase_id': 'framework_selection', 'title': 'Framework Selection', 'title_ar': 'اختيار إطار العمل', 'order': 2,
             'narrative_prompt': 'You apply RICE scoring (Reach, Impact, Confidence, Effort) to the top 18 candidates. The results are frustrating: 7 features cluster between scores of 45-55, making them nearly indistinguishable. The $500K deal feature scores high on Impact but low on Reach. The churn-prevention feature scores high on Reach but lower on Confidence. The tech debt scores low on everything except long-term risk. RICE alone is not giving you a clear answer.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'weighted_rice', 'label': 'Adjust RICE weights: increase the Confidence multiplier to penalize uncertain bets', 'label_ar': 'عدل أوزان RICE: زد مضاعف الثقة لمعاقبة الرهانات غير المؤكدة', 'description': 'Tuning the framework to favor de-risked features over speculative ones'},
                 {'id': 'opportunity_score', 'label': 'Layer in Opportunity Scoring: measure satisfaction gap between importance and current satisfaction', 'label_ar': 'أضف طبقة تقييم الفرص: قس فجوة الرضا بين الأهمية والرضا الحالي', 'description': 'ODI-inspired — features solving underserved needs score highest'},
                 {'id': 'strategic_buckets', 'label': 'Abandon pure scoring: allocate capacity to strategic buckets (growth/retention/platform) then prioritize within', 'label_ar': 'تخل عن التقييم الصرف: وزع السعة على دلاء استراتيجية (نمو/احتفاظ/منصة) ثم رتب داخلها', 'description': 'Top-down allocation ensures balance — no single dimension dominates'},
             ],
             'transitions': {'weighted_rice': 'tradeoff_negotiation', 'opportunity_score': 'tradeoff_negotiation', 'strategic_buckets': 'tradeoff_negotiation'},
             'max_phase_score': 25},
            {'phase_id': 'tradeoff_negotiation', 'title': 'Trade-off Negotiation', 'title_ar': 'التفاوض على المقايضات', 'order': 3,
             'narrative_prompt': 'Your analysis produces a clear top 8, but engineering estimates total them at 16 weeks of work — double your 3-engineer team\'s quarterly capacity of 8 weeks. You must cut or descope. The VP of Sales threatens to escalate if the $500K deal feature is cut. The Engineering Lead says tech debt will cause outages within 2 months if ignored. There is no scenario where everyone is happy.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'phased_delivery', 'label': 'Propose phased delivery: ship MVP versions of the top 5 in Q1, full versions in Q2', 'label_ar': 'اقترح تسليما مرحليا: أطلق نسخا أولية لأفضل 5 في الربع الأول ونسخا كاملة في الثاني', 'description': 'Deliver partial value to everyone rather than full value to half'},
                 {'id': 'negotiate_scope', 'label': 'Negotiate scope: work with engineering to find 40% solutions for the $500K deal and churn features', 'label_ar': 'تفاوض على النطاق: اعمل مع الهندسة لإيجاد حلول بنسبة 40% لميزتي الصفقة والانسحاب', 'description': 'Find creative shortcuts — maybe a workaround satisfies the deal without a full feature'},
                 {'id': 'hard_no', 'label': 'Make the hard call: commit fully to the top 4 features and formally defer the rest with a written rationale', 'label_ar': 'اتخذ القرار الصعب: التزم كليا بأفضل 4 ميزات وأجل الباقي رسميا مع مبرر مكتوب', 'description': 'Underpromise and overdeliver — spreading thin means shipping nothing well'},
             ],
             'transitions': {'phased_delivery': 'communicating_roadmap', 'negotiate_scope': 'communicating_roadmap', 'hard_no': 'communicating_roadmap'},
             'max_phase_score': 20},
            {'phase_id': 'communicating_roadmap', 'title': 'Communicating the Roadmap', 'title_ar': 'توصيل خارطة الطريق', 'order': 4,
             'narrative_prompt': 'The quarterly plan is finalized. Now you must announce it to the company. The Sales team will see that their $500K deal feature was descoped to an MVP. The CS team got 2 of their 4 requested features. Engineering got 1 sprint of tech debt instead of 3. Several customer-facing teams have already informally promised features to customers that did not make the cut. The announcement email could either build trust or create a firestorm.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'transparent_rationale', 'label': 'Share the full prioritization rationale: show the framework, data, and trade-offs that led to each decision', 'label_ar': 'شارك المبرر الكامل للأولويات: أظهر الإطار والبيانات والمقايضات التي أدت لكل قرار', 'description': 'Radical transparency — people accept hard decisions when they understand the logic'},
                 {'id': 'stakeholder_preview', 'label': 'Preview with each stakeholder privately before the all-hands announcement', 'label_ar': 'راجع مع كل صاحب مصلحة على حدة قبل الإعلان العام', 'description': 'No surprises — give people time to process before the public forum'},
                 {'id': 'future_commitment', 'label': 'Pair every "no" with a "when": show the Q2 backlog so deferred items have a visible future slot', 'label_ar': 'اقرن كل "لا" بـ"متى": أظهر قائمة الربع الثاني ليكون للعناصر المؤجلة مكان مرئي', 'description': 'Deferred is not rejected — showing the path forward reduces frustration'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _roadmap_planning(self):
        return [
            {'phase_id': 'strategic_alignment', 'title': 'Strategic Alignment', 'title_ar': 'المواءمة الاستراتيجية', 'order': 0,
             'narrative_prompt': 'You are a PM at a growth-stage company tasked with creating the annual product roadmap. The CEO shared company OKRs last week, but they are aspirational and vague: "Become the #1 platform in our category" and "Achieve best-in-class NPS." Your roadmap needs concrete strategic pillars, but translating these into product themes requires interpretation. Different leaders have already started lobbying for their interpretation of what "#1 platform" means.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'strategy_workshop', 'label': 'Facilitate a strategy workshop with CEO and leadership to define measurable product pillars', 'label_ar': 'نظم ورشة استراتيجية مع الرئيس التنفيذي والقيادة لتحديد ركائز منتج قابلة للقياس', 'description': 'Align at the top before building — prevents rework when leaders disagree later'},
                 {'id': 'propose_pillars', 'label': 'Draft 3-4 product pillars yourself based on data, then validate with leadership', 'label_ar': 'صغ 3-4 ركائز منتج بنفسك بناء على البيانات ثم تحقق مع القيادة', 'description': 'Faster — bring a strawman to react to rather than starting from a blank page'},
                 {'id': 'competitive_anchoring', 'label': 'Anchor pillars in competitive gaps: define "#1" by where competitors beat you today', 'label_ar': 'ثبت الركائز في فجوات المنافسة: عرف "الأول" من حيث يتفوق المنافسون عليك اليوم', 'description': 'Externally grounded — hard to argue with competitive evidence'},
             ],
             'transitions': {'strategy_workshop': 'capacity_assessment', 'propose_pillars': 'capacity_assessment', 'competitive_anchoring': 'capacity_assessment'},
             'max_phase_score': 20},
            {'phase_id': 'capacity_assessment', 'title': 'Capacity Assessment', 'title_ar': 'تقييم السعة', 'order': 1,
             'narrative_prompt': 'Strategic pillars are set: Platform Reliability, Enterprise Features, and New Market Expansion. Now you need to map engineering capacity. HR says you have 40 engineers. But when you dig deeper: 8 are on the on-call rotation (20% of capacity lost), 5 are supporting legacy integrations that can\'t be sunset yet, and the platform team needs 3 sprints of mandatory infrastructure upgrades. Real available capacity is roughly 60% of what leadership assumed when they set the OKRs.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'transparent_capacity', 'label': 'Present the real capacity numbers to leadership and renegotiate OKR scope', 'label_ar': 'قدم أرقام السعة الحقيقية للقيادة وأعد التفاوض على نطاق الأهداف', 'description': 'Honest but uncomfortable — leadership may push back on "excuses"'},
                 {'id': 'efficiency_gains', 'label': 'Identify efficiency gains: reduce on-call burden, automate legacy support, parallelize infra work', 'label_ar': 'حدد مكاسب الكفاءة: قلل عبء المناوبة وأتمت دعم الأنظمة القديمة ووزع عمل البنية التحتية', 'description': 'Solve the capacity problem rather than just reporting it'},
                 {'id': 'phased_hiring', 'label': 'Propose phased hiring: backfill capacity gaps in Q1 to unlock Q2-Q4 roadmap ambition', 'label_ar': 'اقترح توظيفا مرحليا: سد فجوات السعة في الربع الأول لتمكين طموح خارطة الربع الثاني للرابع', 'description': 'Invest early to expand capacity — delays near-term delivery for long-term throughput'},
             ],
             'transitions': {'transparent_capacity': 'roadmap_architecture', 'efficiency_gains': 'roadmap_architecture', 'phased_hiring': 'roadmap_architecture'},
             'max_phase_score': 25},
            {'phase_id': 'roadmap_architecture', 'title': 'Roadmap Architecture', 'title_ar': 'هندسة خارطة الطريق', 'order': 2,
             'narrative_prompt': 'With realistic capacity mapped, you need to structure the roadmap. The CEO wants "moonshot" bets on new markets visible on the roadmap. Engineering wants a "stability quarter" with no new features. Customer Success has 15 committed features promised to enterprise customers with contractual deadlines. You need a roadmap architecture that balances short-term commitments with long-term vision across a 12-month horizon.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'now_next_later', 'label': 'Use Now/Next/Later framework: committed items in Now, high-confidence in Next, exploratory in Later', 'label_ar': 'استخدم إطار الآن/التالي/لاحقا: العناصر الملتزمة في الآن والعالية الثقة في التالي والاستكشافية في لاحقا', 'description': 'Decreasing commitment over time — honest about uncertainty in outer quarters'},
                 {'id': 'dual_track', 'label': 'Dual-track roadmap: 70% committed delivery track, 30% discovery/innovation track', 'label_ar': 'خارطة مسارين: 70% مسار تسليم ملتزم و30% مسار اكتشاف وابتكار', 'description': 'Protects innovation capacity from being consumed by commitments'},
                 {'id': 'theme_based', 'label': 'Theme-based roadmap without specific timelines: group by strategic pillar, not quarter', 'label_ar': 'خارطة قائمة على الموضوعات بدون جداول زمنية محددة: صنف حسب الركيزة الاستراتيجية لا الربع', 'description': 'Avoids false precision — but stakeholders may demand dates'},
             ],
             'transitions': {'now_next_later': 'dependency_mapping', 'dual_track': 'dependency_mapping', 'theme_based': 'dependency_mapping'},
             'max_phase_score': 25},
            {'phase_id': 'dependency_mapping', 'title': 'Dependency Mapping', 'title_ar': 'رسم خريطة التبعيات', 'order': 3,
             'narrative_prompt': 'The roadmap draft is taking shape when you discover a critical dependency: the flagship Q2 initiative (Enterprise SSO) requires a platform authentication overhaul that the infrastructure team planned for Q3. Without it, SSO cannot ship. Moving the infra work to Q2 means delaying the API v2 migration that 8 enterprise customers are waiting on. The infrastructure team lead says they cannot do both — the authentication overhaul alone is a 6-week project.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'negotiate_sequence', 'label': 'Negotiate with the infra team to split the auth overhaul: do the SSO-critical parts in Q2, rest in Q3', 'label_ar': 'تفاوض مع فريق البنية التحتية لتقسيم إصلاح المصادقة: الأجزاء الحرجة لـSSO في الربع الثاني والباقي في الثالث', 'description': 'Surgical scoping — find the minimum viable dependency to unblock SSO'},
                 {'id': 'swap_initiatives', 'label': 'Swap Q2 and Q3 initiatives: move API v2 to Q2 (no dependency) and SSO to Q3 (after infra work)', 'label_ar': 'بدل مبادرات الربعين: انقل واجهة API v2 للربع الثاني (بدون تبعية) وSSO للربع الثالث (بعد عمل البنية)', 'description': 'Simplest resolution — but SSO was positioned as the flagship for a key sales push'},
                 {'id': 'add_capacity', 'label': 'Request a contractor team to handle the API v2 migration, freeing infra for the auth overhaul in Q2', 'label_ar': 'اطلب فريق متعاقدين للتعامل مع ترحيل API v2 لتحرير البنية لإصلاح المصادقة في الربع الثاني', 'description': 'Solve with resources — costs money but keeps the original timeline intact'},
             ],
             'transitions': {'negotiate_sequence': 'roadmap_presentation', 'swap_initiatives': 'roadmap_presentation', 'add_capacity': 'roadmap_presentation'},
             'max_phase_score': 20},
            {'phase_id': 'roadmap_presentation', 'title': 'Roadmap Presentation', 'title_ar': 'عرض خارطة الطريق', 'order': 4,
             'narrative_prompt': 'It is all-hands week. Your roadmap is finalized, but complications arose: someone on the sales team shared a draft version to a key customer last week promising SSO in Q1. An engineering manager posted in Slack that "leadership is forcing moonshot projects nobody asked for." Two product managers on adjacent teams say their roadmaps conflict with yours on shared resources. You need to present a coherent, credible roadmap to 200 people in a room full of preconceptions.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'address_elephants', 'label': 'Address the leaked drafts and rumors head-on in the opening, then present the final plan with context', 'label_ar': 'عالج التسريبات والشائعات مباشرة في المقدمة ثم اعرض الخطة النهائية مع السياق', 'description': 'Transparency builds trust — ignoring the rumors makes them worse'},
                 {'id': 'vision_first', 'label': 'Lead with the strategic vision and customer impact, then walk through the timeline and trade-offs', 'label_ar': 'ابدأ بالرؤية الاستراتيجية وأثر العميل ثم امش عبر الجدول الزمني والمقايضات', 'description': 'Inspire before informing — get buy-in on the "why" before the "what and when"'},
                 {'id': 'interactive_qa', 'label': 'Present a concise 10-minute overview then open 30 minutes of structured Q&A to surface concerns', 'label_ar': 'قدم نظرة عامة موجزة لـ10 دقائق ثم افتح 30 دقيقة من الأسئلة المنظمة لإبراز المخاوف', 'description': 'Let people be heard — concerns aired publicly are easier to address than hallway complaints'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
