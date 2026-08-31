"""Seed phases for Data Analysis templates batch 1: eda-basics, statistical-analysis, causal-inference, dashboard-basics, kpi-design."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Data Analysis templates batch 1 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'eda-basics': self._eda_basics(),
            'statistical-analysis': self._statistical_analysis(),
            'causal-inference': self._causal_inference(),
            'dashboard-basics': self._dashboard_basics(),
            'kpi-design': self._kpi_design(),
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

    def _eda_basics(self):
        return [
            {'phase_id': 'data_intake', 'title': 'Data Intake & First Look', 'title_ar': 'استلام البيانات والنظرة الأولى', 'order': 0,
             'narrative_prompt': 'You just received a messy CSV with 50K rows of e-commerce transaction data. The stakeholder wants to understand "why revenue dropped last quarter." Before diving into analysis, you need to understand the data: shape, types, missing values, and obvious issues.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'profile', 'label': 'Run a data profiling report (pandas-profiling)', 'label_ar': 'تشغيل تقرير توصيف البيانات', 'description': 'Automated overview of distributions, missing values, correlations'},
                 {'id': 'head_tail', 'label': 'Inspect head, tail, dtypes, and describe()', 'label_ar': 'فحص البداية والنهاية والأنواع والوصف', 'description': 'Quick manual inspection, good starting point'},
                 {'id': 'schema_doc', 'label': 'Ask the data engineering team for a schema document', 'label_ar': 'اطلب وثيقة المخطط من فريق هندسة البيانات', 'description': 'Understand intended structure before looking at actual data'},
             ],
             'transitions': {'profile': 'cleaning', 'head_tail': 'cleaning', 'schema_doc': 'cleaning'},
             'max_phase_score': 15},
            {'phase_id': 'cleaning', 'title': 'Data Cleaning Decisions', 'title_ar': 'قرارات تنظيف البيانات', 'order': 1,
             'narrative_prompt': 'Your profiling reveals: 12% of rows have null revenue values, 3% have negative quantities (likely returns mixed with sales), date column has 4 different formats, and there are 200 duplicate order IDs. Each cleaning decision affects your analysis. How do you handle the nulls?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'drop_nulls', 'label': 'Drop rows with null revenue', 'label_ar': 'حذف الصفوف ذات الإيرادات الفارغة', 'description': 'Simple but loses 12% of data — could bias results'},
                 {'id': 'impute', 'label': 'Impute nulls using median revenue per product category', 'label_ar': 'استبدال القيم الفارغة بمتوسط الفئة', 'description': 'Preserves data volume, introduces estimation error'},
                 {'id': 'flag_analyze', 'label': 'Flag nulls as a separate category and analyze patterns', 'label_ar': 'تحديد القيم الفارغة كفئة منفصلة وتحليل الأنماط', 'description': 'Nulls might BE the insight — are they from a specific channel?'},
             ],
             'transitions': {'drop_nulls': 'visualization', 'impute': 'visualization', 'flag_analyze': 'visualization'},
             'max_phase_score': 25},
            {'phase_id': 'visualization', 'title': 'Exploratory Visualization', 'title_ar': 'التصور الاستكشافي', 'order': 2,
             'narrative_prompt': 'Data is clean. Now explore visually. You have time to create 3-4 key charts for the stakeholder meeting tomorrow. Revenue trend shows a clear drop in March, but you need to dig deeper. What visualization approach helps you find the root cause?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'segmented', 'label': 'Segment revenue by channel, category, and region over time', 'label_ar': 'تقسيم الإيرادات حسب القناة والفئة والمنطقة', 'description': 'Find which segment drove the drop'},
                 {'id': 'correlation', 'label': 'Build a correlation matrix and pair plots for all numeric columns', 'label_ar': 'بناء مصفوفة ارتباط ورسوم بيانية مزدوجة', 'description': 'Discover unexpected relationships between variables'},
                 {'id': 'anomaly', 'label': 'Plot distributions before/after the drop to spot anomalies', 'label_ar': 'رسم التوزيعات قبل/بعد الانخفاض لاكتشاف الشذوذ', 'description': 'Statistical comparison of the two periods'},
             ],
             'transitions': {'segmented': 'hypothesis', 'correlation': 'hypothesis', 'anomaly': 'hypothesis'},
             'max_phase_score': 25},
            {'phase_id': 'hypothesis', 'title': 'Hypothesis Formation', 'title_ar': 'تكوين الفرضيات', 'order': 3,
             'narrative_prompt': 'Your visualizations reveal: mobile channel revenue dropped 40% in March while desktop stayed flat. Mobile traffic actually increased 10%. So conversion rate crashed on mobile. The product team shipped a mobile redesign on March 1. Coincidence? Form a testable hypothesis.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'ab_compare', 'label': 'Compare mobile conversion funnels: Feb vs March step by step', 'label_ar': 'مقارنة قمع تحويل الجوال: فبراير مقابل مارس خطوة بخطوة', 'description': 'Pinpoint exactly where users drop off in the new design'},
                 {'id': 'cohort', 'label': 'Cohort analysis: new vs returning users on mobile', 'label_ar': 'تحليل المجموعات: مستخدمون جدد مقابل عائدون', 'description': 'Maybe returning users are confused by the new UI'},
                 {'id': 'external', 'label': 'Check for external factors: competitor promotions, seasonality', 'label_ar': 'فحص العوامل الخارجية: عروض المنافسين، الموسمية', 'description': 'Rule out confounding variables before blaming the redesign'},
             ],
             'transitions': {'default': 'presentation'},
             'max_phase_score': 20},
            {'phase_id': 'presentation', 'title': 'Findings Presentation', 'title_ar': 'عرض النتائج', 'order': 4,
             'narrative_prompt': 'Analysis confirms: the mobile redesign broke the checkout flow for Android users (iOS was fine). You need to present this to the VP of Product who championed the redesign. The data is clear but the politics are delicate.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'data_story', 'label': 'Build a data story: situation → finding → recommendation', 'label_ar': 'بناء قصة بيانات: الموقف ← النتيجة ← التوصية', 'description': 'Structured narrative that leads to the conclusion naturally'},
                 {'id': 'interactive', 'label': 'Create an interactive dashboard they can explore themselves', 'label_ar': 'إنشاء لوحة تفاعلية يمكنهم استكشافها بأنفسهم', 'description': 'Let the stakeholder discover the insight — more buy-in'},
                 {'id': 'impact_quant', 'label': 'Lead with revenue impact: "$X lost per day the bug remains"', 'label_ar': 'قُد بالأثر المالي: "X$ خسارة يومياً ما دام الخلل موجوداً"', 'description': 'Creates urgency, focuses on action not blame'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _statistical_analysis(self):
        return [
            {'phase_id': 'problem_framing', 'title': 'Statistical Problem Framing', 'title_ar': 'تأطير المشكلة الإحصائية', 'order': 0,
             'narrative_prompt': 'The marketing team ran an email campaign with two subject lines and claims version B had a "much higher" open rate (22% vs 20%). They want to roll out B to all 500K subscribers. Before that decision, you need to determine if the difference is statistically significant or just noise.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'sample_check', 'label': 'Check sample sizes and calculate statistical power', 'label_ar': 'فحص أحجام العينات وحساب القوة الإحصائية', 'description': 'Ensure the test was properly sized to detect a real effect'},
                 {'id': 'hypothesis_test', 'label': 'Run a two-proportion z-test immediately', 'label_ar': 'تشغيل اختبار z للنسبتين فوراً', 'description': 'Quick significance check — the standard approach'},
                 {'id': 'bayesian', 'label': 'Use Bayesian analysis with informative priors from past campaigns', 'label_ar': 'استخدام التحليل البايزي مع معلومات سابقة', 'description': 'More nuanced — gives probability B is better, not just yes/no'},
             ],
             'transitions': {'sample_check': 'test_design', 'hypothesis_test': 'test_design', 'bayesian': 'test_design'},
             'max_phase_score': 20},
            {'phase_id': 'test_design', 'title': 'Test Design & Assumptions', 'title_ar': 'تصميم الاختبار والافتراضات', 'order': 1,
             'narrative_prompt': 'Sample sizes: A got 5,000 sends, B got 500 sends. The test was wildly unbalanced — the marketing manager sent B to their "best" segment first. This violates random assignment. The 2% difference might reflect segment quality, not subject line effectiveness.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'rerun', 'label': 'Recommend rerunning with proper randomization and equal split', 'label_ar': 'أوصِ بإعادة التشغيل مع تعيين عشوائي سليم وتقسيم متساوٍ', 'description': 'Only way to get a clean causal result — delays the rollout'},
                 {'id': 'stratify', 'label': 'Control for segment differences using stratified analysis', 'label_ar': 'التحكم في اختلافات الشرائح باستخدام تحليل طبقي', 'description': 'Statistical adjustment — saves time, imperfect control'},
                 {'id': 'regression', 'label': 'Build a logistic regression controlling for known confounders', 'label_ar': 'بناء انحدار لوجستي يتحكم في المتغيرات المربكة', 'description': 'Most rigorous approach with existing data'},
             ],
             'transitions': {'rerun': 'analysis_execution', 'stratify': 'analysis_execution', 'regression': 'analysis_execution'},
             'max_phase_score': 25},
            {'phase_id': 'analysis_execution', 'title': 'Running the Analysis', 'title_ar': 'تنفيذ التحليل', 'order': 2,
             'narrative_prompt': 'You rerun the test with proper randomization: 10K each group. Results: A = 20.1% open rate, B = 21.3% open rate. p-value = 0.04. The marketing team says "p < 0.05, it\'s significant, ship it!" But you notice the confidence interval for the difference is [0.1%, 2.3%]. Is a potential 0.1% lift worth changing the subject line?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'effect_size', 'label': 'Focus on effect size and practical significance, not just p-value', 'label_ar': 'ركز على حجم التأثير والأهمية العملية، وليس فقط قيمة p', 'description': 'Statistical significance ≠ practical importance'},
                 {'id': 'ci_analysis', 'label': 'Present the confidence interval and let leadership decide', 'label_ar': 'قدم فترة الثقة ودع القيادة تقرر', 'description': 'Uncertainty quantification helps decision-makers'},
                 {'id': 'revenue_model', 'label': 'Model the revenue impact: what does 1.2% more opens mean in $?', 'label_ar': 'نمذجة الأثر المالي: ماذا يعني 1.2% زيادة بالدولار؟', 'description': 'Translate statistics into business language'},
             ],
             'transitions': {'effect_size': 'multiple_testing', 'ci_analysis': 'multiple_testing', 'revenue_model': 'multiple_testing'},
             'max_phase_score': 25},
            {'phase_id': 'multiple_testing', 'title': 'Multiple Testing & Pitfalls', 'title_ar': 'الاختبارات المتعددة والمزالق', 'order': 3,
             'narrative_prompt': 'The marketing team now wants to test 10 more subject lines "since testing works." They plan to run all 10 simultaneously and pick the winner. You realize this is a multiple testing problem — with 10 comparisons at α=0.05, the probability of at least one false positive is 40%.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'bonferroni', 'label': 'Apply Bonferroni correction: use α = 0.005 per test', 'label_ar': 'تطبيق تصحيح Bonferroni: استخدم α = 0.005 لكل اختبار', 'description': 'Conservative but simple — may miss real effects'},
                 {'id': 'mab', 'label': 'Use multi-armed bandit instead of fixed A/B tests', 'label_ar': 'استخدام خوارزمية اللصوص متعددة الأذرع بدلاً من A/B ثابت', 'description': 'Explore and exploit — automatically allocates traffic to winners'},
                 {'id': 'sequential', 'label': 'Sequential testing with early stopping rules', 'label_ar': 'اختبار تسلسلي مع قواعد إيقاف مبكر', 'description': 'Stop each test when significance is reached, save time'},
             ],
             'transitions': {'default': 'reporting'},
             'max_phase_score': 20},
            {'phase_id': 'reporting', 'title': 'Statistical Reporting', 'title_ar': 'التقرير الإحصائي', 'order': 4,
             'narrative_prompt': 'Present your findings to the marketing VP who has a business background and is skeptical of "complicated statistics." They want a clear recommendation, not a lecture on p-values.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'plain_english', 'label': 'Translate to plain English: "We\'re 96% confident B is better by 0.1-2.3%"', 'label_ar': 'ترجم للغة بسيطة: "نحن واثقون 96% أن B أفضل بـ0.1-2.3%"', 'description': 'Accessible but may oversimplify nuances'},
                 {'id': 'decision_framework', 'label': 'Frame as decision: "Here are the risks of shipping vs not shipping"', 'label_ar': 'أطّر كقرار: "هنا مخاطر الإطلاق مقابل عدم الإطلاق"', 'description': 'Business-friendly framing focused on action'},
                 {'id': 'visual_story', 'label': 'Use visualizations: show the overlap in distributions', 'label_ar': 'استخدم التصورات: أظهر التداخل في التوزيعات', 'description': 'A picture is worth a thousand p-values'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _causal_inference(self):
        return [
            {'phase_id': 'causal_question', 'title': 'Defining the Causal Question', 'title_ar': 'تحديد السؤال السببي', 'order': 0,
             'narrative_prompt': 'The product team launched a premium feature 3 months ago. Users who use the premium feature have 40% higher retention. The CEO concludes: "The premium feature causes better retention — make everyone use it." You suspect this is correlation, not causation. Users who pay for premium are already more engaged.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'dag', 'label': 'Draw a causal DAG to map confounders and selection bias', 'label_ar': 'ارسم رسماً بيانياً سببياً لرسم المتغيرات المربكة', 'description': 'Formal causal reasoning framework'},
                 {'id': 'natural_experiment', 'label': 'Look for a natural experiment in the rollout data', 'label_ar': 'ابحث عن تجربة طبيعية في بيانات الإطلاق', 'description': 'If some users got the feature randomly, that\'s gold'},
                 {'id': 'counterfactual', 'label': 'Frame as counterfactual: what would retention be without the feature?', 'label_ar': 'أطّر كسيناريو مضاد: ما الاحتفاظ بدون الميزة؟', 'description': 'The fundamental question of causal inference'},
             ],
             'transitions': {'dag': 'method_selection', 'natural_experiment': 'method_selection', 'counterfactual': 'method_selection'},
             'max_phase_score': 20},
            {'phase_id': 'method_selection', 'title': 'Causal Method Selection', 'title_ar': 'اختيار الطريقة السببية', 'order': 1,
             'narrative_prompt': 'No randomized experiment exists. You need an observational causal inference method. The premium feature launched to all users at once (no staggered rollout), but adoption was voluntary. You have rich user behavioral data from before and after launch.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'psm', 'label': 'Propensity Score Matching: match adopters with similar non-adopters', 'label_ar': 'مطابقة درجة الميل: مطابقة المتبنين مع غير المتبنين المشابهين', 'description': 'Creates a pseudo-control group from observational data'},
                 {'id': 'did', 'label': 'Difference-in-Differences: compare trends before/after adoption', 'label_ar': 'الفرق في الفروقات: مقارنة الاتجاهات قبل/بعد التبني', 'description': 'Controls for time trends, needs parallel trends assumption'},
                 {'id': 'iv', 'label': 'Instrumental Variables: find something that predicts adoption but not retention', 'label_ar': 'المتغيرات الأداتية: ابحث عن شيء يتنبأ بالتبني وليس الاحتفاظ', 'description': 'Strongest causal claim, hardest to find a valid instrument'},
             ],
             'transitions': {'psm': 'analysis', 'did': 'analysis', 'iv': 'analysis'},
             'max_phase_score': 25},
            {'phase_id': 'analysis', 'title': 'Causal Analysis Execution', 'title_ar': 'تنفيذ التحليل السببي', 'order': 2,
             'narrative_prompt': 'Your propensity score matching reveals: after matching on 15 pre-treatment covariates, the retention difference drops from 40% to 8%. The premium feature helps, but most of the apparent effect was selection bias. However, balance diagnostics show poor overlap for power users — your matched sample excludes them.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'trim', 'label': 'Trim the sample to the region of common support and report honestly', 'label_ar': 'قص العينة لمنطقة الدعم المشترك وأبلغ بصدق', 'description': 'Internally valid but only for a subset of users'},
                 {'id': 'doubly_robust', 'label': 'Use doubly robust estimation (IPW + outcome model)', 'label_ar': 'استخدم التقدير المتين مزدوجاً (IPW + نموذج النتيجة)', 'description': 'More robust to model misspecification'},
                 {'id': 'sensitivity', 'label': 'Run sensitivity analysis: how strong would unmeasured confounding need to be?', 'label_ar': 'تحليل حساسية: ما قوة المتغيرات غير المقاسة المطلوبة؟', 'description': 'Quantify how much hidden bias could explain away the result'},
             ],
             'transitions': {'trim': 'interpretation', 'doubly_robust': 'interpretation', 'sensitivity': 'interpretation'},
             'max_phase_score': 25},
            {'phase_id': 'interpretation', 'title': 'Causal Interpretation', 'title_ar': 'التفسير السببي', 'order': 3,
             'narrative_prompt': 'Results: the premium feature causally improves 30-day retention by 6-10% (depending on method), not 40% as the CEO believed. Sensitivity analysis shows the result is robust — an unmeasured confounder would need to be very strong to explain it away. But the CEO is disappointed: "So it\'s only 8%, not 40%?"',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'reframe', 'label': 'Reframe: 8% causal lift on 500K users = 40K retained users', 'label_ar': 'إعادة صياغة: 8% رفع سببي على 500 ألف مستخدم = 40 ألف مستخدم محتفظ', 'description': 'Absolute numbers are more impactful than percentages'},
                 {'id': 'heterogeneity', 'label': 'Show treatment heterogeneity: the effect is 15% for mid-tier users', 'label_ar': 'أظهر تباين التأثير: التأثير 15% للمستخدمين المتوسطين', 'description': 'Target the feature push where it matters most'},
                 {'id': 'roi', 'label': 'Calculate ROI: cost of feature development vs retained revenue', 'label_ar': 'احسب عائد الاستثمار: تكلفة التطوير مقابل الإيرادات المحتفظة', 'description': 'Even 8% lift is enormously profitable'},
             ],
             'transitions': {'default': 'recommendations'},
             'max_phase_score': 20},
            {'phase_id': 'recommendations', 'title': 'Causal Recommendations', 'title_ar': 'التوصيات السببية', 'order': 4,
             'narrative_prompt': 'Present your causal analysis to the data science leadership team. They want to build a culture of causal thinking — not just running correlations and calling them insights. What organizational recommendation do you make?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'experiment_culture', 'label': 'Build an experimentation platform for A/B tests on all features', 'label_ar': 'بناء منصة تجريب لاختبارات A/B على جميع الميزات', 'description': 'Gold standard: randomize when you can'},
                 {'id': 'causal_review', 'label': 'Add "causal validity" as a review step for all analytics insights', 'label_ar': 'إضافة "الصلاحية السببية" كخطوة مراجعة لجميع التحليلات', 'description': 'Every claim of "X causes Y" gets scrutinized'},
                 {'id': 'training', 'label': 'Train the analytics team on causal inference methods', 'label_ar': 'تدريب فريق التحليلات على طرق الاستدلال السببي', 'description': 'Build the muscle — not everyone needs to be an expert'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _dashboard_basics(self):
        return [
            {'phase_id': 'requirements', 'title': 'Dashboard Requirements Gathering', 'title_ar': 'جمع متطلبات لوحة المعلومات', 'order': 0,
             'narrative_prompt': 'The VP of Sales asks you to build "a dashboard." When you ask what they want to see, they say "everything — revenue, pipeline, team performance, customer health." A dashboard that shows everything shows nothing. You need to narrow the scope.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'decisions', 'label': 'Ask: "What decisions will this dashboard help you make?"', 'label_ar': 'اسأل: "ما القرارات التي ستساعدك هذه اللوحة على اتخاذها؟"', 'description': 'Decision-first design — every metric earns its place'},
                 {'id': 'audience', 'label': 'Define the audience: who looks at this daily/weekly/monthly?', 'label_ar': 'حدد الجمهور: من ينظر لهذا يومياً/أسبوعياً/شهرياً؟', 'description': 'Different audiences need different views'},
                 {'id': 'existing', 'label': 'Audit existing reports: what do they already use?', 'label_ar': 'تدقيق التقارير الموجودة: ماذا يستخدمون حالياً؟', 'description': 'Build on what works, replace what doesn\'t'},
             ],
             'transitions': {'decisions': 'design', 'audience': 'design', 'existing': 'design'},
             'max_phase_score': 20},
            {'phase_id': 'design', 'title': 'Dashboard Layout Design', 'title_ar': 'تصميم تخطيط لوحة المعلومات', 'order': 1,
             'narrative_prompt': 'Requirements gathered: the VP checks pipeline health every morning (5 min), reviews team performance weekly, and presents to the board monthly. You need a dashboard that serves all three use cases without overwhelming the viewer. Design the information hierarchy.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'progressive', 'label': 'Progressive disclosure: summary → details on click/drill-down', 'label_ar': 'إفصاح تدريجي: ملخص ← تفاصيل عند النقر', 'description': 'Clean top-level, depth when needed'},
                 {'id': 'tabs', 'label': 'Tabbed layout: Daily Pulse / Weekly Review / Board View', 'label_ar': 'تخطيط بعلامات تبويب: يومي / أسبوعي / شهري', 'description': 'Clear separation of use cases'},
                 {'id': 'single_page', 'label': 'Single-page with visual hierarchy: big numbers on top, details below', 'label_ar': 'صفحة واحدة مع تسلسل بصري: أرقام كبيرة أعلى وتفاصيل أسفل', 'description': 'Everything visible at once, risks information overload'},
             ],
             'transitions': {'progressive': 'data_modeling', 'tabs': 'data_modeling', 'single_page': 'data_modeling'},
             'max_phase_score': 25},
            {'phase_id': 'data_modeling', 'title': 'Data Modeling for Dashboards', 'title_ar': 'نمذجة البيانات للوحات', 'order': 2,
             'narrative_prompt': 'Design approved. Now build the data layer. The dashboard needs data from Salesforce (pipeline), the data warehouse (revenue), and a Google Sheet (targets). Salesforce API is slow (30s queries), the warehouse is fast, and the Google Sheet changes weekly. How do you architect the data pipeline?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'etl', 'label': 'ETL everything into the warehouse, dashboard reads from one source', 'label_ar': 'نقل كل شيء للمستودع، اللوحة تقرأ من مصدر واحد', 'description': 'Single source of truth, added latency from ETL'},
                 {'id': 'live_cache', 'label': 'Live connections with caching layer (Redis/Memcached)', 'label_ar': 'اتصالات مباشرة مع طبقة تخزين مؤقت', 'description': 'Real-time data, complexity in cache invalidation'},
                 {'id': 'hybrid', 'label': 'Warehouse for historical, live API for today\'s pipeline', 'label_ar': 'المستودع للتاريخي، API مباشر لخط الأنابيب اليومي', 'description': 'Balance of freshness and performance'},
             ],
             'transitions': {'etl': 'iteration', 'live_cache': 'iteration', 'hybrid': 'iteration'},
             'max_phase_score': 25},
            {'phase_id': 'iteration', 'title': 'Dashboard Iteration', 'title_ar': 'تكرار لوحة المعلومات', 'order': 3,
             'narrative_prompt': 'Dashboard v1 launches. Feedback: the VP loves the daily view but the board view "needs more context." Sales reps say the team performance view "makes it feel like surveillance." The data refreshes hourly but users expect real-time. Classic dashboard challenges.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'annotations', 'label': 'Add annotations and narrative context to the board view', 'label_ar': 'إضافة تعليقات وسياق سردي لعرض مجلس الإدارة', 'description': 'Numbers need stories to be meaningful'},
                 {'id': 'self_serve', 'label': 'Add self-serve filtering so reps can see their own data only', 'label_ar': 'إضافة تصفية ذاتية ليرى المندوبون بياناتهم فقط', 'description': 'Privacy + empowerment, less surveillance feeling'},
                 {'id': 'alerts', 'label': 'Replace real-time expectations with smart alerts for anomalies', 'label_ar': 'استبدال توقعات الوقت الحقيقي بتنبيهات ذكية للشذوذ', 'description': 'Push important changes, don\'t make people pull'},
             ],
             'transitions': {'default': 'adoption'},
             'max_phase_score': 20},
            {'phase_id': 'adoption', 'title': 'Driving Dashboard Adoption', 'title_ar': 'تعزيز تبني لوحة المعلومات', 'order': 4,
             'narrative_prompt': 'Dashboard v2 is polished. But analytics show only 3 people use it regularly (out of a 40-person sales team). The VP uses it daily, but hasn\'t mandated it. Most reps still use their own spreadsheets. How do you drive adoption?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'embed_workflow', 'label': 'Embed dashboard data into existing workflow (Slack daily digest)', 'label_ar': 'دمج بيانات اللوحة في سير العمل الحالي (ملخص Slack يومي)', 'description': 'Go where the users are, don\'t make them come to you'},
                 {'id': 'champion', 'label': 'Find 3 dashboard champions on the sales team for peer promotion', 'label_ar': 'ابحث عن 3 أبطال للوحة في فريق المبيعات للترويج', 'description': 'Peer influence beats top-down mandates'},
                 {'id': 'gamify', 'label': 'Add team leaderboard with gamification elements', 'label_ar': 'إضافة لوحة متصدرين مع عناصر تلعيب', 'description': 'Competition drives engagement, risk of toxic culture'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _kpi_design(self):
        return [
            {'phase_id': 'north_star', 'title': 'Defining the North Star Metric', 'title_ar': 'تحديد المقياس النجمي الشمالي', 'order': 0,
             'narrative_prompt': 'You are a data analyst at a two-sided marketplace (think Airbnb-like). The CEO says: "Revenue is our KPI." But revenue is a lagging indicator — by the time it drops, the problem started months ago. You need to identify a North Star metric that predicts long-term success.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'bookings', 'label': 'Weekly bookings completed (transactions)', 'label_ar': 'الحجوزات المكتملة أسبوعياً (المعاملات)', 'description': 'Direct proxy for marketplace health'},
                 {'id': 'activation', 'label': 'New user activation rate (first booking within 7 days)', 'label_ar': 'معدل تنشيط المستخدمين الجدد (أول حجز خلال 7 أيام)', 'description': 'Leading indicator of growth quality'},
                 {'id': 'supply_health', 'label': 'Active listings with availability (supply health)', 'label_ar': 'القوائم النشطة مع التوفر (صحة العرض)', 'description': 'Marketplace fails without supply — measure it directly'},
             ],
             'transitions': {'bookings': 'metric_tree', 'activation': 'metric_tree', 'supply_health': 'metric_tree'},
             'max_phase_score': 20},
            {'phase_id': 'metric_tree', 'title': 'Building a Metric Tree', 'title_ar': 'بناء شجرة المقاييس', 'order': 1,
             'narrative_prompt': 'North Star chosen. Now decompose it into a metric tree that different teams can own. The product team needs input metrics (search → view → book funnel), the supply team needs listing quality metrics, the marketing team needs acquisition metrics. Each branch should be actionable by one team.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'funnel', 'label': 'Decompose by user funnel: awareness → activation → retention → revenue', 'label_ar': 'تفكيك حسب قمع المستخدم: وعي ← تنشيط ← احتفاظ ← إيرادات', 'description': 'Clean journey-based decomposition'},
                 {'id': 'driver', 'label': 'Use driver analysis: statistically identify what moves the North Star', 'label_ar': 'استخدام تحليل المحركات: حدد إحصائياً ما يحرك المقياس', 'description': 'Data-driven, might reveal unexpected drivers'},
                 {'id': 'aarrr', 'label': 'Apply AARRR pirate metrics framework', 'label_ar': 'تطبيق إطار مقاييس AARRR', 'description': 'Industry-standard framework, easy to communicate'},
             ],
             'transitions': {'funnel': 'counter_metrics', 'driver': 'counter_metrics', 'aarrr': 'counter_metrics'},
             'max_phase_score': 25},
            {'phase_id': 'counter_metrics', 'title': 'Counter-Metrics & Gaming Prevention', 'title_ar': 'المقاييس المضادة ومنع التلاعب', 'order': 2,
             'narrative_prompt': 'The supply team starts gaming their KPI: they incentivize hosts to create more listings, but listing quality drops. Bookings go up short-term (more options) but cancellation rates spike 3x (because listings misrepresent properties). Goodhart\'s Law in action: "When a measure becomes a target, it ceases to be a good measure."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'quality_guardrails', 'label': 'Add quality counter-metrics: cancel rate, review scores', 'label_ar': 'إضافة مقاييس جودة مضادة: معدل الإلغاء، التقييمات', 'description': 'KPI targets only count if quality stays above threshold'},
                 {'id': 'composite', 'label': 'Create a composite score blending quantity and quality', 'label_ar': 'إنشاء درجة مركبة تمزج الكمية والجودة', 'description': 'Single number that can\'t be gamed by optimizing one axis'},
                 {'id': 'input_output', 'label': 'Pair each input metric with an output metric (listings × booking rate)', 'label_ar': 'إقران كل مقياس مدخل بمقياس مخرج (قوائم × معدل حجز)', 'description': 'Ensures activity translates to outcomes'},
             ],
             'transitions': {'quality_guardrails': 'operationalize', 'composite': 'operationalize', 'input_output': 'operationalize'},
             'max_phase_score': 25},
            {'phase_id': 'operationalize', 'title': 'Operationalizing KPIs', 'title_ar': 'تفعيل مؤشرات الأداء', 'order': 3,
             'narrative_prompt': 'Metrics are defined. Now operationalize them: who reviews what, how often, and what actions are triggered. The weekly business review has 15 metrics on the slide deck. People stare at numbers but rarely take action. How do you make KPIs drive behavior?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'thresholds', 'label': 'Set traffic-light thresholds: green/yellow/red with escalation rules', 'label_ar': 'حدد عتبات إشارة المرور: أخضر/أصفر/أحمر مع قواعد تصعيد', 'description': 'Clear action triggers, reduces "dashboard staring"'},
                 {'id': 'owner_accountability', 'label': 'Assign each metric to an owner who presents trends weekly', 'label_ar': 'تعيين كل مقياس لمسؤول يقدم الاتجاهات أسبوعياً', 'description': 'Accountability drives attention and action'},
                 {'id': 'automated_alerts', 'label': 'Build automated anomaly detection with Slack alerts', 'label_ar': 'بناء كشف شذوذ آلي مع تنبيهات Slack', 'description': 'Real-time awareness, reduces review meeting burden'},
             ],
             'transitions': {'default': 'review_cadence'},
             'max_phase_score': 20},
            {'phase_id': 'review_cadence', 'title': 'KPI Review & Evolution', 'title_ar': 'مراجعة وتطوير المؤشرات', 'order': 4,
             'narrative_prompt': 'Six months later: the North Star metric is up 25%, the team is data-driven, but the business context changed — a new competitor entered with a different business model. Some KPIs that mattered 6 months ago are now irrelevant. How do you evolve the KPI framework?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'quarterly_refresh', 'label': 'Quarterly KPI refresh aligned with strategy planning', 'label_ar': 'تحديث ربع سنوي للمؤشرات بالتوافق مع التخطيط الاستراتيجي', 'description': 'Regular cadence prevents metric staleness'},
                 {'id': 'competitive', 'label': 'Add competitive benchmarking metrics to track relative position', 'label_ar': 'إضافة مقاييس قياس تنافسية لتتبع الموقع النسبي', 'description': 'Internal metrics can look great while you lose market share'},
                 {'id': 'leading_review', 'label': 'Validate leading indicators: do they still predict the lagging outcomes?', 'label_ar': 'التحقق من المؤشرات الرائدة: هل لا تزال تتنبأ بالنتائج المتأخرة؟', 'description': 'The relationship between leading and lagging metrics can break'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
