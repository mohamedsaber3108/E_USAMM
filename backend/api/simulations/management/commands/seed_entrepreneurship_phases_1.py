"""Seed phases for Entrepreneurship batch 1: problem-discovery, startup-idea-evaluation, market-sizing-tam-sam-som, mvp-definition, early-customer-acquisition."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Entrepreneurship batch 1 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'problem-discovery': self._problem_discovery(),
            'startup-idea-evaluation': self._idea_eval(),
            'market-sizing-tam-sam-som': self._market_sizing(),
            'mvp-definition': self._mvp_definition(),
            'early-customer-acquisition': self._early_acquisition(),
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

    def _problem_discovery(self):
        return [
            {'phase_id': 'observation', 'title': 'Problem Observation', 'title_ar': 'ملاحظة المشكلة', 'order': 0,
             'narrative_prompt': 'You quit your job to start a company but don\'t have an idea yet. You\'ve saved 12 months of runway. A mentor tells you: "Fall in love with the problem, not the solution." You need to systematically discover a problem worth solving. Where do you start looking?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'personal_pain', 'label': 'Start with your own frustrations: what problems do you face daily?', 'label_ar': 'ابدأ بإحباطاتك الشخصية: ما المشاكل التي تواجهها يومياً؟', 'description': 'Authentic insight, but your problems may not be widespread'},
                 {'id': 'industry_immersion', 'label': 'Immerse in an industry: shadow workers, attend conferences, join forums', 'label_ar': 'انغمس في صناعة: رافق العاملين، احضر مؤتمرات، انضم لمنتديات', 'description': 'Deep understanding of real workflows and pain points'},
                 {'id': 'trend_analysis', 'label': 'Analyze macro trends: what\'s changing that creates new problems?', 'label_ar': 'حلل الاتجاهات الكبرى: ما الذي يتغير ويخلق مشاكل جديدة؟', 'description': 'Ride a wave — regulatory changes, tech shifts, demographic changes'},
             ],
             'transitions': {'personal_pain': 'validation_interviews', 'industry_immersion': 'validation_interviews', 'trend_analysis': 'validation_interviews'},
             'max_phase_score': 15},
            {'phase_id': 'validation_interviews', 'title': 'Problem Validation Interviews', 'title_ar': 'مقابلات التحقق من المشكلة', 'order': 1,
             'narrative_prompt': 'You\'ve identified a candidate problem: small restaurant owners spend 8+ hours/week managing inventory manually, leading to 15% food waste. Before building anything, you need to validate this with actual restaurant owners. You have no connections in the restaurant industry.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'cold_outreach', 'label': 'Cold-visit 20 local restaurants and ask to chat for 15 minutes', 'label_ar': 'زيارة 20 مطعماً محلياً بدون موعد واطلب محادثة 15 دقيقة', 'description': 'Direct, high rejection rate, authentic responses'},
                 {'id': 'online_communities', 'label': 'Join restaurant owner communities on Reddit/Facebook and listen', 'label_ar': 'انضم لمجتمعات أصحاب المطاعم على Reddit/Facebook واستمع', 'description': 'Scale observation, but conversations may not go deep enough'},
                 {'id': 'warm_intros', 'label': 'Ask your network for introductions to restaurant owners', 'label_ar': 'اطلب من شبكتك تعريفك بأصحاب المطاعم', 'description': 'Warmer conversations, slower to start, potential bias'},
             ],
             'transitions': {'cold_outreach': 'problem_sizing', 'online_communities': 'problem_sizing', 'warm_intros': 'problem_sizing'},
             'max_phase_score': 25},
            {'phase_id': 'problem_sizing', 'title': 'Problem Sizing & Prioritization', 'title_ar': 'تحجيم المشكلة وتحديد الأولويات', 'order': 2,
             'narrative_prompt': 'After 30 interviews, you learn: inventory is painful (confirmed), but the BIGGEST pain is actually staff scheduling (mentioned unprompted by 80% of owners). Food waste is real but owners see it as "cost of doing business." Scheduling causes daily emergencies. Do you pivot your focus?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'follow_data', 'label': 'Follow the data: pivot to scheduling — that\'s where the pain is', 'label_ar': 'اتبع البيانات: انتقل للجدولة — هنا يكمن الألم', 'description': 'Listen to customers, not your original hypothesis'},
                 {'id': 'dig_deeper', 'label': 'Dig deeper: maybe food waste is painful but owners accept it — reframe the value', 'label_ar': 'تعمق أكثر: ربما هدر الطعام مؤلم لكن الملاك يقبلونه — أعد صياغة القيمة', 'description': 'Sometimes customers don\'t know what they need'},
                 {'id': 'both', 'label': 'Explore both: scheduling and inventory are probably connected', 'label_ar': 'استكشف كليهما: الجدولة والمخزون مرتبطان على الأرجح', 'description': 'Look for the root cause that connects both symptoms'},
             ],
             'transitions': {'follow_data': 'willingness_to_pay', 'dig_deeper': 'willingness_to_pay', 'both': 'willingness_to_pay'},
             'max_phase_score': 25},
            {'phase_id': 'willingness_to_pay', 'title': 'Willingness to Pay', 'title_ar': 'الاستعداد للدفع', 'order': 3,
             'narrative_prompt': 'The problem is validated. Now the critical question: will restaurant owners PAY for a solution? Many have tried free tools and stopped using them. When you ask "Would you pay $99/month for a solution?", everyone says yes. But your mentor warns: "What people say they\'ll pay and what they actually pay are very different."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'pre_sell', 'label': 'Try to collect pre-orders: "Pay $49 now, get 3 months when we launch"', 'label_ar': 'حاول جمع طلبات مسبقة: "ادفع 49$ الآن، احصل على 3 أشهر عند الإطلاق"', 'description': 'Money talks — a paid commitment is the strongest signal'},
                 {'id': 'landing_page', 'label': 'Build a landing page with pricing and measure signup conversion', 'label_ar': 'أنشئ صفحة هبوط بالتسعير وقس معدل التسجيل', 'description': 'Quick test of demand, lower commitment than payment'},
                 {'id': 'competitor_analysis', 'label': 'Analyze competitor pricing: what do restaurant owners already pay for similar tools?', 'label_ar': 'حلل تسعير المنافسين: ماذا يدفع الملاك فعلاً لأدوات مشابهة؟', 'description': 'Existing spend proves willingness, informs your pricing'},
             ],
             'transitions': {'default': 'problem_statement'},
             'max_phase_score': 20},
            {'phase_id': 'problem_statement', 'title': 'Problem Statement Crystallization', 'title_ar': 'بلورة بيان المشكلة', 'order': 4,
             'narrative_prompt': 'Research complete. Crystallize your findings into a clear problem statement that will guide everything: product development, marketing messaging, investor pitches, and hiring. The best problem statements are specific, measurable, and describe the pain in the customer\'s words.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'jobs_to_be_done', 'label': 'Frame as Jobs to Be Done: "When [situation], I want to [job], so I can [outcome]"', 'label_ar': 'أطّر كوظائف يجب إنجازها: "عندما [الموقف]، أريد [الوظيفة]، لأتمكن من [النتيجة]"', 'description': 'Focuses on the desired outcome, not the solution'},
                 {'id': 'pain_gain', 'label': 'Pain/Gain format: quantify the cost of the problem and the value of solving it', 'label_ar': 'تنسيق الألم/المكسب: حدد كمياً تكلفة المشكلة وقيمة حلها', 'description': 'Numbers make the problem tangible and fundable'},
                 {'id': 'customer_voice', 'label': 'Use a real customer quote as the foundation: "I spend 10 hours on schedules that break by Tuesday"', 'label_ar': 'استخدم اقتباساً حقيقياً من العميل كأساس', 'description': 'Authenticity resonates with investors and team members'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _idea_eval(self):
        return [
            {'phase_id': 'initial_screen', 'title': 'Idea Initial Screening', 'title_ar': 'الفحص الأولي للفكرة', 'order': 0,
             'narrative_prompt': 'You have 3 startup ideas after months of exploration: (A) AI-powered restaurant scheduling, (B) a marketplace for freelance chefs, (C) a food waste tracking SaaS for restaurant chains. Each has potential. You have resources to pursue only one. How do you evaluate systematically?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'scorecard', 'label': 'Create a weighted scorecard: market size, founder-market fit, defensibility, timing', 'label_ar': 'إنشاء بطاقة أداء مرجحة: حجم السوق، ملاءمة المؤسس، القابلية للدفاع، التوقيت', 'description': 'Structured comparison, but quantifying intuition is tricky'},
                 {'id': 'quick_tests', 'label': 'Run 1-week validation sprints for each: landing pages, interviews, competitor analysis', 'label_ar': 'تشغيل سباقات تحقق لأسبوع لكل فكرة: صفحات هبوط، مقابلات', 'description': 'Data beats opinions — let the market tell you'},
                 {'id': 'founder_fit', 'label': 'Start with founder-market fit: which industry do YOU have an unfair advantage in?', 'label_ar': 'ابدأ بملاءمة المؤسس: في أي صناعة لديك ميزة غير عادلة؟', 'description': 'The best idea for YOU, not objectively the best idea'},
             ],
             'transitions': {'scorecard': 'market_analysis', 'quick_tests': 'market_analysis', 'founder_fit': 'market_analysis'},
             'max_phase_score': 20},
            {'phase_id': 'market_analysis', 'title': 'Market & Competitive Analysis', 'title_ar': 'تحليل السوق والمنافسة', 'order': 1,
             'narrative_prompt': 'You narrow to the restaurant scheduling idea. Research reveals: 5 competitors already exist (2 well-funded), the market is fragmented (1M+ restaurants in the US), and restaurant tech adoption is notoriously slow. Is this a red flag or an opportunity?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'differentiation', 'label': 'Find differentiation: what do existing solutions do poorly?', 'label_ar': 'اعثر على التمايز: ما الذي تفعله الحلول الموجودة بشكل سيء؟', 'description': 'Competition validates the market — win by being 10x better at one thing'},
                 {'id': 'niche', 'label': 'Find a niche: target a specific restaurant type competitors ignore', 'label_ar': 'اعثر على مكان متخصص: استهدف نوعاً محدداً من المطاعم يتجاهله المنافسون', 'description': 'Dominate a small pond before jumping to the ocean'},
                 {'id': 'timing', 'label': 'Analyze timing: why NOW? What\'s changed that makes this moment right?', 'label_ar': 'حلل التوقيت: لماذا الآن؟ ما الذي تغير ويجعل هذه اللحظة مناسبة؟', 'description': 'Great ideas at the wrong time fail. What tailwind exists?'},
             ],
             'transitions': {'differentiation': 'business_model', 'niche': 'business_model', 'timing': 'business_model'},
             'max_phase_score': 25},
            {'phase_id': 'business_model', 'title': 'Business Model Design', 'title_ar': 'تصميم نموذج العمل', 'order': 2,
             'narrative_prompt': 'The idea has merit. Now design the business model. Restaurants have thin margins (3-5% net profit). They\'re price-sensitive and have high churn with SaaS tools. Competitors charge $99-299/month. You need a model that restaurants can afford and that builds a sustainable business.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'freemium', 'label': 'Freemium: free basic scheduling, paid for AI predictions and analytics', 'label_ar': 'فريميوم: جدولة أساسية مجانية، مدفوع للتنبؤات والتحليلات', 'description': 'Low barrier to adoption, monetize power users'},
                 {'id': 'usage_based', 'label': 'Usage-based: charge per employee scheduled ($2/employee/month)', 'label_ar': 'مبني على الاستخدام: رسوم لكل موظف مجدول (2$/موظف/شهر)', 'description': 'Scales with the restaurant, feels fair'},
                 {'id': 'value_based', 'label': 'Value-based: take a % of labor cost savings the tool generates', 'label_ar': 'مبني على القيمة: خذ نسبة من توفير تكلفة العمالة التي تولدها الأداة', 'description': 'Aligned incentives, hard to measure and trust'},
             ],
             'transitions': {'freemium': 'risk_assessment', 'usage_based': 'risk_assessment', 'value_based': 'risk_assessment'},
             'max_phase_score': 25},
            {'phase_id': 'risk_assessment', 'title': 'Risk Assessment', 'title_ar': 'تقييم المخاطر', 'order': 3,
             'narrative_prompt': 'Before committing, list the risks. Your mentor asks: "What has to be TRUE for this to work? And which of those assumptions are you least sure about?" Key assumptions: restaurants will adopt digital tools, AI scheduling meaningfully reduces labor costs, you can acquire restaurants affordably.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'riskiest_first', 'label': 'Identify and test the riskiest assumption first (cheapest to validate)', 'label_ar': 'حدد واختبر أخطر افتراض أولاً (الأرخص للتحقق)', 'description': 'Kill the idea fast if the key assumption is wrong'},
                 {'id': 'pre_mortem', 'label': 'Run a pre-mortem: "It\'s 2 years later and we failed. Why?"', 'label_ar': 'تشغيل تحليل ما قبل الفشل: "بعد سنتين فشلنا. لماذا؟"', 'description': 'Imagination exercise that surfaces hidden risks'},
                 {'id': 'plan_b', 'label': 'Develop pivot options: if this doesn\'t work, what adjacent ideas can we try?', 'label_ar': 'تطوير خيارات التحول: إذا لم ينجح هذا، ما الأفكار المجاورة؟', 'description': 'Reduces binary risk — you\'re not betting everything on one path'},
             ],
             'transitions': {'default': 'go_no_go'},
             'max_phase_score': 20},
            {'phase_id': 'go_no_go', 'title': 'Go/No-Go Decision', 'title_ar': 'قرار المضي أو التوقف', 'order': 4,
             'narrative_prompt': 'You\'ve done the analysis. The idea scores well on market size and timing, medium on differentiation, and low on founder-market fit (you\'ve never worked in restaurants). Your co-founder has restaurant experience but limited tech skills. Make the final decision.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'go', 'label': 'Go: commit fully, resign from backup plans, go all-in for 6 months', 'label_ar': 'المضي: التزام كامل، استقل من الخطط البديلة، ادخل بالكامل لـ6 أشهر', 'description': 'Conviction + urgency. Set a clear decision point at 6 months.'},
                 {'id': 'conditional_go', 'label': 'Conditional go: pursue for 8 weeks with specific milestones to hit', 'label_ar': 'مضي مشروط: تابع لـ8 أسابيع بمعالم محددة يجب تحقيقها', 'description': 'Structured experimentation with clear kill criteria'},
                 {'id': 'no_go', 'label': 'No-go: founder-market fit is too weak, go back to idea generation', 'label_ar': 'لا تمضِ: ملاءمة المؤسس ضعيفة جداً، عد لتوليد الأفكار', 'description': 'Intellectual honesty — a brave and often correct decision'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _market_sizing(self):
        return [
            {'phase_id': 'tam_definition', 'title': 'Defining the TAM', 'title_ar': 'تحديد السوق الإجمالي القابل للعنونة', 'order': 0,
             'narrative_prompt': 'An investor asks: "What\'s your market size?" You\'re building a scheduling tool for independent restaurants. The temptation is to say "the $900B restaurant industry." But that\'s not YOUR market. You need to define TAM (Total Addressable Market) honestly and defensibly.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'top_down', 'label': 'Top-down: start with total restaurants × average SaaS spend on scheduling', 'label_ar': 'من أعلى لأسفل: ابدأ بإجمالي المطاعم × متوسط إنفاق SaaS على الجدولة', 'description': 'Quick estimate using industry reports and assumptions'},
                 {'id': 'bottom_up', 'label': 'Bottom-up: count restaurants that match your ICP × your pricing', 'label_ar': 'من أسفل لأعلى: عدّ المطاعم المطابقة لملف عميلك × تسعيرك', 'description': 'More credible — based on your actual product and pricing'},
                 {'id': 'value_theory', 'label': 'Value-theory: calculate total labor cost savings your tool could deliver', 'label_ar': 'نظرية القيمة: احسب إجمالي توفير تكلفة العمالة الذي يمكن لأداتك تقديمه', 'description': 'Sizes the opportunity by the value created, not just spend'},
             ],
             'transitions': {'top_down': 'sam_refinement', 'bottom_up': 'sam_refinement', 'value_theory': 'sam_refinement'},
             'max_phase_score': 20},
            {'phase_id': 'sam_refinement', 'title': 'Refining to SAM', 'title_ar': 'تنقيح السوق القابل للخدمة', 'order': 1,
             'narrative_prompt': 'TAM = $4.2B (1M US restaurants × $350/month average scheduling SaaS spend). But you\'re initially building for English-speaking independent restaurants with 10-50 employees who currently use manual scheduling. That\'s your SAM (Serviceable Addressable Market). Apply realistic filters.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'filter_chain', 'label': 'Apply sequential filters: geography → segment → tech readiness → willingness to pay', 'label_ar': 'تطبيق مرشحات تسلسلية: الجغرافيا ← الشريحة ← الجاهزية التقنية ← الاستعداد للدفع', 'description': 'Systematic reduction with cited percentages at each step'},
                 {'id': 'proxy_data', 'label': 'Use proxy data: how many restaurants use similar SaaS tools already?', 'label_ar': 'استخدم بيانات بديلة: كم مطعم يستخدم أدوات SaaS مشابهة؟', 'description': 'Market adoption rates are more credible than assumptions'},
                 {'id': 'competitor_revenue', 'label': 'Estimate from competitor revenues: total market ≈ sum of all player revenues × 3-5x', 'label_ar': 'تقدير من إيرادات المنافسين: السوق ≈ مجموع إيرادات جميع اللاعبين × 3-5', 'description': 'Grounded in real revenue data, available from fundraising announcements'},
             ],
             'transitions': {'filter_chain': 'som_reality', 'proxy_data': 'som_reality', 'competitor_revenue': 'som_reality'},
             'max_phase_score': 25},
            {'phase_id': 'som_reality', 'title': 'SOM — Your Realistic Share', 'title_ar': 'حصتك الواقعية من السوق', 'order': 2,
             'narrative_prompt': 'SAM = $480M. Now the hardest part: SOM (Serviceable Obtainable Market) — what you can realistically capture in 3 years. You\'re a 2-person startup competing against funded players. The investor has seen too many pitches claiming "We just need 1% of the market."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'growth_model', 'label': 'Build a bottoms-up growth model: month 1 customers × growth rate × retention', 'label_ar': 'بناء نموذج نمو من أسفل لأعلى: عملاء الشهر 1 × معدل النمو × الاحتفاظ', 'description': 'Most credible — shows you understand unit economics'},
                 {'id': 'comparable', 'label': 'Use comparable company growth rates: "Toast grew from $X to $Y in year 1-3"', 'label_ar': 'استخدم معدلات نمو شركات مماثلة', 'description': 'Anchored to real company trajectories'},
                 {'id': 'beachhead', 'label': 'Define a beachhead: "We\'ll own 30% of pizza restaurants in 3 cities first"', 'label_ar': 'حدد رأس جسر: "سنملك 30% من مطاعم البيتزا في 3 مدن أولاً"', 'description': 'Focused and credible — shows you know your first customers'},
             ],
             'transitions': {'growth_model': 'investor_presentation', 'comparable': 'investor_presentation', 'beachhead': 'investor_presentation'},
             'max_phase_score': 25},
            {'phase_id': 'investor_presentation', 'title': 'Presenting Market Size to Investors', 'title_ar': 'عرض حجم السوق للمستثمرين', 'order': 3,
             'narrative_prompt': 'You present: TAM $4.2B → SAM $480M → SOM $12M (year 3). The lead investor challenges: "Your SAM assumes 100% of independent restaurants adopt scheduling software. Current adoption is only 15%. Your real SAM is $72M, which makes your SOM target aggressive." They\'re right. How do you respond?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'market_creation', 'label': 'Argue market creation: "We\'ll expand adoption from 15% to 40% by making it 10x easier"', 'label_ar': 'حاجج بإنشاء السوق: "سنوسع التبني من 15% إلى 40% بجعلها أسهل 10 مرات"', 'description': 'Ambitious but needs evidence that your product is truly different'},
                 {'id': 'honest_revision', 'label': 'Accept the feedback and revise: "You\'re right — here\'s our updated model"', 'label_ar': 'اقبل الملاحظة وراجع: "أنت محق — إليك نموذجنا المحدث"', 'description': 'Intellectual honesty builds investor trust'},
                 {'id': 'expand_tam', 'label': 'Expand the vision: "Scheduling is the wedge. We\'ll expand to full restaurant operations."', 'label_ar': 'وسّع الرؤية: "الجدولة هي المدخل. سنتوسع لعمليات المطعم الكاملة."', 'description': 'Land and expand strategy — bigger TAM over time'},
             ],
             'transitions': {'default': 'market_dynamics'},
             'max_phase_score': 20},
            {'phase_id': 'market_dynamics', 'title': 'Market Dynamics & Timing', 'title_ar': 'ديناميكيات السوق والتوقيت', 'order': 4,
             'narrative_prompt': 'The investor asks one final market question: "Why will this market be bigger in 5 years than it is today?" Static markets are unattractive. Growing markets lift all boats. What market dynamics support growth?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'labor_trends', 'label': 'Labor shortage trends: restaurants MUST optimize scheduling as workers get scarcer', 'label_ar': 'اتجاهات نقص العمالة: المطاعم يجب أن تحسن الجدولة مع ندرة العمال', 'description': 'Macro trend forcing digital adoption'},
                 {'id': 'regulatory', 'label': 'Regulatory tailwinds: new labor laws require predictive scheduling in major cities', 'label_ar': 'رياح تنظيمية مواتية: قوانين عمل جديدة تتطلب جدولة تنبؤية', 'description': 'Compliance creates demand — powerful and defensible'},
                 {'id': 'ai_capability', 'label': 'AI capability growth: what\'s impossible today in scheduling will be standard in 3 years', 'label_ar': 'نمو قدرات AI: ما هو مستحيل اليوم في الجدولة سيكون معياراً في 3 سنوات', 'description': 'Technology unlocks new value — the product gets better over time'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _mvp_definition(self):
        return [
            {'phase_id': 'scope_decision', 'title': 'MVP Scope Decision', 'title_ar': 'قرار نطاق المنتج الأدنى', 'order': 0,
             'narrative_prompt': 'Problem validated, market sized. Time to build the MVP. Your co-founder (the engineer) wants to build the AI scheduling algorithm first — "that\'s our differentiator." Your advisor says "Ship in 4 weeks or you\'re overthinking it." You have a list of 20 features from customer interviews. Define the MVP scope.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'one_workflow', 'label': 'One complete workflow: create a weekly schedule for one restaurant', 'label_ar': 'سير عمل واحد كامل: إنشاء جدول أسبوعي لمطعم واحد', 'description': 'End-to-end value for one use case, no AI yet'},
                 {'id': 'wizard_of_oz', 'label': 'Wizard of Oz: pretend there\'s AI, manually optimize schedules behind the scenes', 'label_ar': 'ساحر أوز: تظاهر بوجود AI، حسّن الجداول يدوياً خلف الكواليس', 'description': 'Test the value proposition before building the technology'},
                 {'id': 'concierge', 'label': 'Concierge MVP: you personally do scheduling for 5 restaurants using spreadsheets', 'label_ar': 'MVP شخصي: أنت تقوم بالجدولة شخصياً لـ5 مطاعم باستخدام جداول بيانات', 'description': 'Maximum learning, zero code, doesn\'t scale'},
             ],
             'transitions': {'one_workflow': 'tech_decisions', 'wizard_of_oz': 'tech_decisions', 'concierge': 'tech_decisions'},
             'max_phase_score': 20},
            {'phase_id': 'tech_decisions', 'title': 'Technology Decisions', 'title_ar': 'القرارات التقنية', 'order': 1,
             'narrative_prompt': 'MVP scope defined: a simple web app where restaurant managers input staff availability and the app generates a schedule (initially rule-based, not AI). Your co-founder wants to build a custom backend in Rust "for performance." You have 4 weeks and $0 budget.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'no_code', 'label': 'No-code/low-code: Bubble or Retool for the app, Airtable for data', 'label_ar': 'بدون كود: Bubble أو Retool للتطبيق، Airtable للبيانات', 'description': 'Ship in 1 week, ugly but functional, hard to customize later'},
                 {'id': 'standard_stack', 'label': 'Standard stack: Next.js + Django/Rails + PostgreSQL', 'label_ar': 'مجموعة تقنية قياسية: Next.js + Django/Rails + PostgreSQL', 'description': 'Proven stack, 4-week build, good foundation to iterate on'},
                 {'id': 'firebase', 'label': 'Serverless: React + Firebase/Supabase for zero ops overhead', 'label_ar': 'بدون خادم: React + Firebase/Supabase بدون عبء تشغيلي', 'description': 'Fast development, low costs at small scale, potential scaling issues'},
             ],
             'transitions': {'no_code': 'user_testing', 'standard_stack': 'user_testing', 'firebase': 'user_testing'},
             'max_phase_score': 25},
            {'phase_id': 'user_testing', 'title': 'MVP User Testing', 'title_ar': 'اختبار المستخدم للمنتج الأدنى', 'order': 2,
             'narrative_prompt': 'MVP is live with 5 pilot restaurants. Week 1 feedback: "The app works but entering availability takes too long" (15 min per employee). "I need to see labor cost projections." "Can my employees submit their own availability?" Feature requests flood in. The urge to build is strong.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'resist_build', 'label': 'Resist building: ask "Would this make you pay? How much?" for each request', 'label_ar': 'قاوم البناء: اسأل "هل سيجعلك هذا تدفع؟ كم؟" لكل طلب', 'description': 'Separate nice-to-have from must-have by tying to payment'},
                 {'id': 'usage_data', 'label': 'Analyze usage data: what do they actually USE vs what they SAY they want?', 'label_ar': 'حلل بيانات الاستخدام: ماذا يستخدمون فعلاً مقابل ما يقولون إنهم يريدون؟', 'description': 'Behavior > stated preferences'},
                 {'id': 'quick_fix', 'label': 'Fix the #1 friction point (availability entry) — it\'s blocking adoption', 'label_ar': 'أصلح نقطة الاحتكاك الأولى (إدخال التوفر) — إنها تعيق التبني', 'description': 'Unblock the critical path before adding new features'},
             ],
             'transitions': {'resist_build': 'iteration', 'usage_data': 'iteration', 'quick_fix': 'iteration'},
             'max_phase_score': 25},
            {'phase_id': 'iteration', 'title': 'MVP Iteration', 'title_ar': 'تكرار المنتج الأدنى', 'order': 3,
             'narrative_prompt': 'After 3 iterations: 3 of 5 pilot restaurants use the app weekly. 2 stopped using it (one said "too complicated," one said "my paper system works fine"). The 3 active users love it but haven\'t agreed to pay yet — they\'re getting it free. Is this enough signal to continue?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'paywall', 'label': 'Turn on the paywall: free trial ends, $49/month to continue', 'label_ar': 'فعّل جدار الدفع: الفترة التجريبية تنتهي، 49$/شهر للمتابعة', 'description': 'The ultimate validation — will they pay when free ends?'},
                 {'id': 'expand_free', 'label': 'Keep it free, add 10 more restaurants to get more learning', 'label_ar': 'أبقِه مجاناً، أضف 10 مطاعم أخرى لمزيد من التعلم', 'description': 'More data, but delays revenue validation'},
                 {'id': 'interview_churned', 'label': 'Deep-dive on the 2 who left: what would it take to bring them back?', 'label_ar': 'تعمق في الاثنين الذين غادروا: ما الذي يعيدهم؟', 'description': 'Understanding failure is as valuable as understanding success'},
             ],
             'transitions': {'default': 'mvp_retrospective'},
             'max_phase_score': 20},
            {'phase_id': 'mvp_retrospective', 'title': 'MVP Retrospective', 'title_ar': 'استعراض المنتج الأدنى', 'order': 4,
             'narrative_prompt': 'Paywall results: 2 of 3 restaurants convert to paid ($49/month each). One leaves. That\'s a 40% conversion from free to paid — strong signal. But $98/month MRR won\'t sustain a company. Reflect on what you\'ve learned and plan the path from MVP to product.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'growth_focus', 'label': 'Focus on customer acquisition: the product works, now scale distribution', 'label_ar': 'ركز على اكتساب العملاء: المنتج يعمل، الآن وسّع التوزيع', 'description': 'Product-market fit signal is there — pour fuel on the fire'},
                 {'id': 'product_deepen', 'label': 'Deepen the product: add the features that make users love it, then grow', 'label_ar': 'عمّق المنتج: أضف الميزات التي تجعل المستخدمين يحبونه، ثم انمُ', 'description': 'Retention before acquisition — make the product stickier'},
                 {'id': 'fundraise', 'label': 'Use the data to raise a pre-seed round and hire a small team', 'label_ar': 'استخدم البيانات لجمع جولة ما قبل البذرة وتوظيف فريق صغير', 'description': '2 paying customers + 40% conversion is a compelling story'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _early_acquisition(self):
        return [
            {'phase_id': 'channel_selection', 'title': 'First Customer Channel', 'title_ar': 'قناة العميل الأول', 'order': 0,
             'narrative_prompt': 'You have a working product with 2 paying customers. Your goal: get to 20 paying customers in 90 days. No marketing budget. Your advantages: deep knowledge of the problem, 2 happy reference customers, and personal energy. Which customer acquisition channel do you start with?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'referrals', 'label': 'Ask your 2 customers to refer friends (restaurant owners know each other)', 'label_ar': 'اطلب من عميليك إحالة أصدقاء (أصحاب المطاعم يعرفون بعضهم)', 'description': 'Warmest leads, limited scale, depends on customer enthusiasm'},
                 {'id': 'direct_outreach', 'label': 'Direct outreach: email/call 200 restaurants in your city', 'label_ar': 'تواصل مباشر: أرسل بريداً/اتصل بـ200 مطعم في مدينتك', 'description': 'Numbers game — 5% response rate = 10 conversations'},
                 {'id': 'community', 'label': 'Become visible in restaurant owner communities (Facebook groups, local associations)', 'label_ar': 'كن مرئياً في مجتمعات أصحاب المطاعم (مجموعات فيسبوك، جمعيات محلية)', 'description': 'Build trust before selling, slower but warmer leads'},
             ],
             'transitions': {'referrals': 'messaging', 'direct_outreach': 'messaging', 'community': 'messaging'},
             'max_phase_score': 20},
            {'phase_id': 'messaging', 'title': 'Customer Messaging', 'title_ar': 'رسائل العملاء', 'order': 1,
             'narrative_prompt': 'You\'re reaching out to prospects but getting low response rates (3%). Your current message: "Hi, we built an AI scheduling tool for restaurants. Want a demo?" A mentor reads it and says: "This is about you, not them. Lead with their problem."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'pain_lead', 'label': '"Spending 8+ hours on schedules this week? Our pilot restaurants cut that to 30 minutes."', 'label_ar': '"تقضي 8+ ساعات على الجداول هذا الأسبوع؟ مطاعمنا التجريبية خفضتها لـ30 دقيقة."', 'description': 'Problem-first, specific, credible with social proof'},
                 {'id': 'result_lead', 'label': '"How Maria at [Restaurant] saved $800/month on labor costs with one change"', 'label_ar': '"كيف وفرت ماريا في [مطعم] 800$/شهر في تكاليف العمالة بتغيير واحد"', 'description': 'Story-driven, specific result, creates curiosity'},
                 {'id': 'question_lead', 'label': '"Quick question: how do you handle last-minute schedule changes right now?"', 'label_ar': '"سؤال سريع: كيف تتعامل مع تغييرات الجدول اللحظية حالياً؟"', 'description': 'Opens a conversation, doesn\'t pitch yet'},
             ],
             'transitions': {'pain_lead': 'conversion', 'result_lead': 'conversion', 'question_lead': 'conversion'},
             'max_phase_score': 25},
            {'phase_id': 'conversion', 'title': 'Converting Prospects to Customers', 'title_ar': 'تحويل المحتملين إلى عملاء', 'order': 2,
             'narrative_prompt': 'Response rates improve to 12%. You have 15 demo calls booked this month. But conversion from demo to paid is only 13% (2 of 15). Common objections: "I need to think about it" (8), "Too expensive" (3), "I\'m happy with my current process" (2). Improve your sales process.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'trial_first', 'label': 'Offer a free 2-week trial instead of asking for commitment on the call', 'label_ar': 'قدم تجربة مجانية لأسبوعين بدلاً من طلب الالتزام في المكالمة', 'description': 'Lower barrier, let the product sell itself'},
                 {'id': 'objection_handling', 'label': 'Prepare specific objection handling scripts with data', 'label_ar': 'أعد نصوص معالجة اعتراضات محددة مع بيانات', 'description': '"Too expensive" → "You spend $X on overtime that our tool eliminates"'},
                 {'id': 'onboarding', 'label': 'Offer white-glove onboarding: "I\'ll set up your first schedule personally"', 'label_ar': 'قدم تهيئة شخصية: "سأُعد جدولك الأول شخصياً"', 'description': 'Remove adoption friction, costly but builds relationships'},
             ],
             'transitions': {'trial_first': 'retention', 'objection_handling': 'retention', 'onboarding': 'retention'},
             'max_phase_score': 25},
            {'phase_id': 'retention', 'title': 'Early Customer Retention', 'title_ar': 'الاحتفاظ بالعملاء المبكرين', 'order': 3,
             'narrative_prompt': 'You hit 15 customers in month 2. But 4 churned: 2 stopped logging in after week 1, 1 said the schedule suggestions were "wrong" for their restaurant type (fast food vs. fine dining), 1 switched to a competitor. Churn at this stage is a product problem, not a sales problem.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'activation_fix', 'label': 'Fix activation: call every new customer on day 1 and day 7 to ensure success', 'label_ar': 'أصلح التنشيط: اتصل بكل عميل جديد في اليوم 1 و7 لضمان النجاح', 'description': 'Hands-on but catches at-risk customers before they leave'},
                 {'id': 'segment_product', 'label': 'Create restaurant-type templates: fast food, casual, fine dining presets', 'label_ar': 'إنشاء قوالب حسب نوع المطعم: وجبات سريعة، عادية، فاخرة', 'description': 'One-size-fits-all doesn\'t work — personalize the defaults'},
                 {'id': 'feedback_loop', 'label': 'Weekly 15-min check-in calls with all customers for the first month', 'label_ar': 'مكالمات تحقق أسبوعية 15 دقيقة مع جميع العملاء في الشهر الأول', 'description': 'Expensive but creates feedback loop and builds loyalty'},
             ],
             'transitions': {'default': 'scaling_signal'},
             'max_phase_score': 20},
            {'phase_id': 'scaling_signal', 'title': 'Scaling Signals', 'title_ar': 'إشارات التوسع', 'order': 4,
             'narrative_prompt': 'Month 3: 22 paying customers, $1,078 MRR, churn stabilized at 8%/month. Your best acquisition channel is referrals (40% of new customers). The question: is this enough signal to start scaling, or do you need to keep iterating on the product and sales process?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'double_down', 'label': 'Double down on what works: systemize referrals, hire a part-time salesperson', 'label_ar': 'ضاعف ما ينجح: نظّم الإحالات، وظف مندوب مبيعات بدوام جزئي', 'description': 'Referrals are working — build a machine around it'},
                 {'id': 'new_channels', 'label': 'Test new channels: content marketing, local restaurant associations, partnerships', 'label_ar': 'اختبر قنوات جديدة: تسويق المحتوى، جمعيات المطاعم المحلية، شراكات', 'description': 'Referrals won\'t scale forever — diversify early'},
                 {'id': 'product_first', 'label': 'Pause acquisition, fix the 8% churn first — a leaky bucket doesn\'t scale', 'label_ar': 'أوقف الاكتساب، أصلح خسارة 8% أولاً — الدلو المثقوب لا يتوسع', 'description': 'Retention is the foundation of sustainable growth'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

