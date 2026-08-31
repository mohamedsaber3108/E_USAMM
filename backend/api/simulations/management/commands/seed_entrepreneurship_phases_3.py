"""Seed phases for Entrepreneurship batch 3: unit-economics-optimization, scaling-team-culture, pivot-or-persevere, competitive-response-strategy, acquisition-offer-evaluation."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Entrepreneurship batch 3 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'unit-economics-optimization': self._unit_economics(),
            'scaling-team-culture': self._scaling_culture(),
            'pivot-or-persevere': self._pivot_persevere(),
            'competitive-response-strategy': self._competitive_response(),
            'acquisition-offer-evaluation': self._acquisition_eval(),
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

    def _unit_economics(self):
        return [
            {'phase_id': 'metric_baseline', 'title': 'Unit Economics Baseline', 'title_ar': 'خط أساس اقتصاديات الوحدة', 'order': 0,
             'narrative_prompt': 'Your restaurant scheduling SaaS is at $42K MRR. The board wants to see a path to profitability. Current metrics: CAC = $140, ARPU = $49/month, gross margin = 82%, monthly churn = 6%. LTV = $49 × 0.82 / 0.06 = $670. LTV:CAC = 4.8:1. Looks good on paper — but you\'re still burning $35K/month. Why?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'fully_loaded_cac', 'label': 'Calculate fully-loaded CAC: include sales salaries, tools, onboarding costs', 'label_ar': 'احسب CAC الكامل: شمل رواتب المبيعات والأدوات وتكاليف التهيئة', 'description': 'Blended CAC often hides the true cost — segment by channel'},
                 {'id': 'burn_breakdown', 'label': 'Break down the $35K burn: what\'s growth investment vs. structural overhead?', 'label_ar': 'فصّل خسارة 35 ألف$: ما هو استثمار النمو مقابل النفقات الهيكلية؟', 'description': 'Healthy burn is growth investment; unhealthy burn is waste'},
                 {'id': 'cohort_ltv', 'label': 'Calculate LTV by customer cohort: is LTV improving or declining over time?', 'label_ar': 'احسب LTV حسب المجموعة: هل LTV يتحسن أم يتراجع مع الوقت؟', 'description': 'If newer cohorts have lower LTV, your economics are worsening'},
             ],
             'transitions': {'fully_loaded_cac': 'churn_reduction', 'burn_breakdown': 'churn_reduction', 'cohort_ltv': 'churn_reduction'},
             'max_phase_score': 20},
            {'phase_id': 'churn_reduction', 'title': 'Churn Reduction Strategy', 'title_ar': 'استراتيجية تقليل الخسارة', 'order': 1,
             'narrative_prompt': '6% monthly churn means you lose half your customers every year. Analysis shows: 40% of churn happens in month 1 (onboarding failure), 30% at month 3-4 (value not realized), 30% after 6+ months (switched to competitor or closed restaurant). Each type needs a different fix.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'onboarding_fix', 'label': 'Fix month-1 churn: redesign onboarding with guided setup + success milestones', 'label_ar': 'أصلح خسارة الشهر الأول: أعد تصميم التهيئة مع إعداد موجه + معالم نجاح', 'description': 'Biggest impact: saving 40% of churners drops total churn to 3.6%'},
                 {'id': 'value_realization', 'label': 'Attack month 3-4: automated ROI reports showing time and money saved', 'label_ar': 'عالج الشهر 3-4: تقارير عائد استثمار آلية تظهر الوقت والمال الموفرين', 'description': 'Remind customers of the value before they start questioning it'},
                 {'id': 'loyalty_program', 'label': 'Build switching costs: annual plans with discount, data exports, integrations', 'label_ar': 'بناء تكاليف تبديل: خطط سنوية بخصم، تصدير بيانات، تكاملات', 'description': 'Make it hard to leave — but ensure value, not lock-in'},
             ],
             'transitions': {'onboarding_fix': 'arpu_expansion', 'value_realization': 'arpu_expansion', 'loyalty_program': 'arpu_expansion'},
             'max_phase_score': 25},
            {'phase_id': 'arpu_expansion', 'title': 'ARPU Expansion', 'title_ar': 'توسيع متوسط الإيراد لكل مستخدم', 'order': 2,
             'narrative_prompt': 'Churn improved to 4%. Now increase ARPU (currently $49/month). Options: raise prices, add premium tiers, or sell additional products to existing customers. Your customer success manager reports that customers frequently ask about time tracking and tip distribution — features you don\'t offer yet.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'add_on', 'label': 'Build time tracking as a $20/month add-on module', 'label_ar': 'بناء تتبع الوقت كوحدة إضافية بـ20$/شهر', 'description': 'Expand without raising the base price — customer choice'},
                 {'id': 'tiered_pricing', 'label': 'Introduce 3 tiers: Basic $39, Pro $79, Enterprise $149', 'label_ar': 'أدخل 3 مستويات: أساسي 39$، احترافي 79$، مؤسسات 149$', 'description': 'Capture more value from power users, risk of downgrade'},
                 {'id': 'price_increase', 'label': 'Raise the price to $69 for new customers (grandfather existing)', 'label_ar': 'ارفع السعر لـ69$ للعملاء الجدد (أبقِ السعر القديم للحاليين)', 'description': 'Simplest — if no one cancels, the price was too low'},
             ],
             'transitions': {'add_on': 'efficiency', 'tiered_pricing': 'efficiency', 'price_increase': 'efficiency'},
             'max_phase_score': 25},
            {'phase_id': 'efficiency', 'title': 'Operational Efficiency', 'title_ar': 'الكفاءة التشغيلية', 'order': 3,
             'narrative_prompt': 'Revenue optimization is working: ARPU increased to $68. But COGS is growing too — server costs scale with customers, and support tickets per customer haven\'t decreased. Gross margin slipped from 82% to 75%. At $60K MRR, you need to think about operational efficiency.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'automate_support', 'label': 'Build self-serve support: help center, chatbot, in-app guidance', 'label_ar': 'بناء دعم ذاتي: مركز مساعدة، روبوت دردشة، إرشاد داخل التطبيق', 'description': 'Reduce support tickets 40% — each ticket costs $15 to handle'},
                 {'id': 'infra_optimization', 'label': 'Optimize infrastructure: right-size servers, implement caching', 'label_ar': 'تحسين البنية التحتية: تحجيم الخوادم، تنفيذ التخزين المؤقت', 'description': 'Cloud costs are the silent margin killer'},
                 {'id': 'process_automation', 'label': 'Automate internal processes: onboarding emails, billing, churn outreach', 'label_ar': 'أتمتة العمليات الداخلية: رسائل التهيئة، الفوترة، تواصل الخسارة', 'description': 'Do more with the same team — invest in tooling'},
             ],
             'transitions': {'default': 'profitability_path'},
             'max_phase_score': 20},
            {'phase_id': 'profitability_path', 'title': 'Path to Profitability', 'title_ar': 'الطريق إلى الربحية', 'order': 4,
             'narrative_prompt': 'Month 10: $72K MRR, churn at 3.5%, ARPU $68, gross margin back to 80%, burn reduced to $12K/month. At this trajectory, you\'ll be cash-flow positive in 3 months — without needing more funding. The board is impressed. What\'s the strategy: profitability or raise more to grow faster?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'profitable_growth', 'label': 'Reach profitability, then raise from a position of strength', 'label_ar': 'الوصول للربحية، ثم اجمع تمويلاً من موقع قوة', 'description': 'A profitable company can negotiate better terms'},
                 {'id': 'raise_now', 'label': 'Raise a Series A now: the metrics are strong, strike while the iron is hot', 'label_ar': 'اجمع جولة Series A الآن: المقاييس قوية، اضرب الحديد وهو حامي', 'description': 'Fundraising markets change — lock in capital now'},
                 {'id': 'hybrid', 'label': 'Hit default alive (break-even), then explore raising for expansion', 'label_ar': 'الوصول لنقطة البقاء (التعادل)، ثم استكشف التمويل للتوسع', 'description': 'Best of both: you don\'t NEED the money, you choose it'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _scaling_culture(self):
        return [
            {'phase_id': 'first_hires', 'title': 'First Critical Hires', 'title_ar': 'أول التوظيفات الحاسمة', 'order': 0,
             'narrative_prompt': 'Your startup is you and your co-founder. Revenue justifies 2 hires. You need: an engineer (to build features), a salesperson (to grow revenue), a customer success person (to reduce churn), and a marketer (to generate leads). You can only hire 2. Which 2 do you prioritize?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'eng_sales', 'label': 'Engineer + salesperson: build the product AND sell it', 'label_ar': 'مهندس + مندوب مبيعات: ابنِ المنتج وبعه', 'description': 'Classic growth combo — product + distribution'},
                 {'id': 'eng_cs', 'label': 'Engineer + customer success: build better product AND retain customers', 'label_ar': 'مهندس + نجاح عملاء: ابنِ منتجاً أفضل واحتفظ بالعملاء', 'description': 'Retention before acquisition — fix the leaky bucket'},
                 {'id': 'generalists', 'label': 'Hire 2 generalists who can wear multiple hats', 'label_ar': 'وظف شخصين متعددي المهارات يمكنهم أداء أدوار متعددة', 'description': 'Flexibility at early stage, but jack of all trades risk'},
             ],
             'transitions': {'eng_sales': 'culture_definition', 'eng_cs': 'culture_definition', 'generalists': 'culture_definition'},
             'max_phase_score': 20},
            {'phase_id': 'culture_definition', 'title': 'Culture Definition', 'title_ar': 'تحديد الثقافة', 'order': 1,
             'narrative_prompt': 'Your advisor says: "Define your culture now, while you\'re small. At 50 people, it\'s too late." But culture feels abstract. Your co-founder wants to write company values. You\'re skeptical — most company values are generic platitudes ("We value excellence and integrity"). How do you create a culture that actually means something?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'behaviors', 'label': 'Define 3-5 specific behaviors, not abstract values: "We ship weekly, not monthly"', 'label_ar': 'حدد 3-5 سلوكيات محددة، وليس قيماً مجردة: "نشحن أسبوعياً، لا شهرياً"', 'description': 'Behaviors are testable — you can see if people follow them'},
                 {'id': 'anti_values', 'label': 'Define what you are NOT: "We don\'t do politics, we don\'t hide bad news"', 'label_ar': 'حدد ما لستَ عليه: "لا نمارس السياسة، لا نخفي الأخبار السيئة"', 'description': 'Anti-values are clearer than positive values'},
                 {'id': 'organic', 'label': 'Don\'t write values — let culture emerge from how you work together', 'label_ar': 'لا تكتب قيماً — دع الثقافة تنبثق من طريقة عملكم معاً', 'description': 'Authentic but risks drift as new people join'},
             ],
             'transitions': {'behaviors': 'growing_pains', 'anti_values': 'growing_pains', 'organic': 'growing_pains'},
             'max_phase_score': 25},
            {'phase_id': 'growing_pains', 'title': 'Growing Pains at 10 People', 'title_ar': 'آلام النمو عند 10 أشخاص', 'order': 2,
             'narrative_prompt': 'You\'re now 10 people. Problems emerge: the engineer you hired is brilliant but dismissive to the customer success team. Two people are confused about who makes product decisions. Communication that worked with 4 people breaks down — things fall through cracks. Your co-founder says "We need processes." You worry about becoming bureaucratic.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'lightweight_process', 'label': 'Add lightweight processes: weekly all-hands, clear decision owners, shared Slack channels', 'label_ar': 'أضف عمليات خفيفة: اجتماع أسبوعي شامل، أصحاب قرار واضحين، قنوات Slack مشتركة', 'description': 'Structure without bureaucracy — just enough to prevent chaos'},
                 {'id': 'address_toxicity', 'label': 'Address the toxic behavior directly: the brilliant-but-dismissive engineer gets a warning', 'label_ar': 'عالج السلوك السام مباشرة: المهندس الذكي-لكن-المستهين يحصل على تحذير', 'description': 'Culture is defined by who you tolerate — act on it'},
                 {'id': 'roles_clarity', 'label': 'Define roles and responsibilities: who owns what, who decides what', 'label_ar': 'حدد الأدوار والمسؤوليات: من يملك ماذا، من يقرر ماذا', 'description': 'Ambiguity is the enemy of execution at this size'},
             ],
             'transitions': {'lightweight_process': 'hiring_at_scale', 'address_toxicity': 'hiring_at_scale', 'roles_clarity': 'hiring_at_scale'},
             'max_phase_score': 25},
            {'phase_id': 'hiring_at_scale', 'title': 'Hiring at Scale', 'title_ar': 'التوظيف على نطاق واسع', 'order': 3,
             'narrative_prompt': 'Series A is closed. You need to hire from 10 to 25 people in 6 months. Hiring speed vs. hiring quality is the classic tension. Your co-founder wants to move fast: "Every week without an engineer is a week of lost product velocity." Your head of ops wants rigor: "One bad hire at this stage poisons the culture."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'structured', 'label': 'Build a structured hiring process: scorecard, work trial, culture interview', 'label_ar': 'بناء عملية توظيف منظمة: بطاقة أداء، تجربة عمل، مقابلة ثقافة', 'description': 'Slower but consistent quality — protect the culture'},
                 {'id': 'referral_heavy', 'label': 'Go referral-heavy: each team member refers 2 people, you vet quality', 'label_ar': 'ركز على الإحالات: كل عضو فريق يحيل شخصين، وأنت تدقق الجودة', 'description': 'Faster pipeline, better culture fit, risk of homogeneity'},
                 {'id': 'agency', 'label': 'Use a recruiting agency for speed, keep founder interviews for culture fit', 'label_ar': 'استخدم وكالة توظيف للسرعة، أبقِ مقابلات المؤسس للملاءمة الثقافية', 'description': 'Expensive (20% of salary) but gets candidates fast'},
             ],
             'transitions': {'default': 'culture_scaling'},
             'max_phase_score': 20},
            {'phase_id': 'culture_scaling', 'title': 'Culture at Scale', 'title_ar': 'الثقافة على نطاق واسع', 'order': 4,
             'narrative_prompt': 'You\'re at 22 people. The original culture is diluting — new hires from big companies bring "corporate" habits. Your weekly all-hands feels less personal. Remote employees feel disconnected. But morale is high and the team is executing well. Is culture change inevitable or fixable?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'culture_rituals', 'label': 'Create culture rituals: demo Fridays, founder AMAs, team retros, celebration Slack', 'label_ar': 'إنشاء طقوس ثقافية: عروض الجمعة، جلسات أسئلة مع المؤسس، استعراضات فريق', 'description': 'Rituals encode culture — they scale when values alone don\'t'},
                 {'id': 'accept_evolution', 'label': 'Accept that culture evolves: define what MUST stay vs. what can change', 'label_ar': 'اقبل أن الثقافة تتطور: حدد ما يجب أن يبقى مقابل ما يمكن أن يتغير', 'description': 'Protect the core principles, let practices adapt'},
                 {'id': 'culture_hire', 'label': 'Hire a Head of People/Culture to own this professionally', 'label_ar': 'وظف رئيس الأفراد/الثقافة لامتلاك هذا مهنياً', 'description': 'At 25 people, someone needs to own employee experience full-time'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _pivot_persevere(self):
        return [
            {'phase_id': 'warning_signs', 'title': 'Recognizing Warning Signs', 'title_ar': 'التعرف على علامات التحذير', 'order': 0,
             'narrative_prompt': 'Month 14: MRR plateaued at $38K for 3 months. New customer acquisition slowed (CAC doubled to $280). Churn increased to 7%. The product roadmap feels directionless — you\'re building features customers ask for but nothing moves the needle. Your co-founder is demoralized. Is this a temporary plateau or a fundamental problem?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'data_diagnosis', 'label': 'Diagnose with data: segment performance by customer type, channel, and cohort', 'label_ar': 'تشخيص بالبيانات: تقسيم الأداء حسب نوع العميل والقناة والمجموعة', 'description': 'Numbers don\'t lie — find where exactly growth stalled'},
                 {'id': 'customer_interviews', 'label': 'Go back to customers: 10 deep interviews with churned + active customers', 'label_ar': 'عد للعملاء: 10 مقابلات عميقة مع عملاء مفقودين + نشطين', 'description': 'Has the problem you\'re solving changed? Has the market shifted?'},
                 {'id': 'competitive_review', 'label': 'Audit the competitive landscape: what changed in the last 6 months?', 'label_ar': 'تدقيق المشهد التنافسي: ما الذي تغير في الأشهر الستة الماضية؟', 'description': 'Maybe a competitor launched something that changed the game'},
             ],
             'transitions': {'data_diagnosis': 'pivot_options', 'customer_interviews': 'pivot_options', 'competitive_review': 'pivot_options'},
             'max_phase_score': 20},
            {'phase_id': 'pivot_options', 'title': 'Evaluating Pivot Options', 'title_ar': 'تقييم خيارات التحول', 'order': 1,
             'narrative_prompt': 'Diagnosis reveals: casual dining (your core segment) is being crushed by inflation — 15% of your customers closed their restaurants. The remaining customers are cutting all software costs. But an unexpected signal: 5 chain restaurants found your product through word of mouth and are willing to pay $500/month. Chains weren\'t your target market.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'pivot_upmarket', 'label': 'Pivot upmarket: rebuild for chain restaurants ($500 ARPU vs $49)', 'label_ar': 'تحول للسوق العلوي: أعد البناء لسلاسل المطاعم (500$ ARPU مقابل 49$)', 'description': '10x revenue per customer, but different product needs, longer sales cycles'},
                 {'id': 'persevere_adapt', 'label': 'Persevere but adapt: reduce pricing, add value (tip management, compliance)', 'label_ar': 'استمر لكن تكيف: خفض التسعير، أضف قيمة (إدارة البقشيش، الامتثال)', 'description': 'Double down on the segment you know, fight through the downturn'},
                 {'id': 'dual_track', 'label': 'Dual-track: serve both segments with different product tiers', 'label_ar': 'مسار مزدوج: خدمة كلا الشريحتين بمستويات منتج مختلفة', 'description': 'Hedge your bets, but splits engineering focus'},
             ],
             'transitions': {'pivot_upmarket': 'stakeholder_alignment', 'persevere_adapt': 'stakeholder_alignment', 'dual_track': 'stakeholder_alignment'},
             'max_phase_score': 25},
            {'phase_id': 'stakeholder_alignment', 'title': 'Stakeholder Alignment on Direction', 'title_ar': 'توافق أصحاب المصلحة على الاتجاه', 'order': 2,
             'narrative_prompt': 'Your decision affects everyone: your co-founder (who built the product for indie restaurants), your investor (who funded the indie restaurant thesis), your team of 12 (who joined for the mission), and your 180 existing customers. The co-founder resists the pivot: "Chains are soulless — we started this to help independent restaurants."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'data_driven', 'label': 'Present the data: survival requires revenue, and chains offer 10x ARPU', 'label_ar': 'قدم البيانات: البقاء يتطلب إيرادات، والسلاسل تقدم 10 أضعاف ARPU', 'description': 'Let numbers make the case, not emotions'},
                 {'id': 'vision_reframe', 'label': 'Reframe the mission: "We help restaurant workers, wherever they are"', 'label_ar': 'أعد صياغة المهمة: "نحن نساعد عمال المطاعم، أينما كانوا"', 'description': 'The mission stays, the market changes'},
                 {'id': 'trial_period', 'label': 'Propose a 90-day experiment: try chains without abandoning indie customers', 'label_ar': 'اقترح تجربة 90 يوماً: جرب السلاسل بدون التخلي عن العملاء المستقلين', 'description': 'Low commitment, data-driven decision at the end'},
             ],
             'transitions': {'data_driven': 'execution', 'vision_reframe': 'execution', 'trial_period': 'execution'},
             'max_phase_score': 25},
            {'phase_id': 'execution', 'title': 'Executing the Pivot', 'title_ar': 'تنفيذ التحول', 'order': 3,
             'narrative_prompt': 'Decision made: pivot to chains with a 90-day trial. But chain restaurants need: multi-location management, corporate reporting, compliance features, and API integrations with their existing POS/payroll systems. That\'s 6 months of engineering. You have runway for 8 months. It\'s tight.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'minimum_viable_pivot', 'label': 'Minimum viable pivot: build only what the 5 interested chains need NOW', 'label_ar': 'أدنى تحول قابل للتطبيق: ابنِ فقط ما تحتاجه السلاسل الخمس المهتمة الآن', 'description': 'Same MVP discipline — don\'t build for hypothetical chains, build for real ones'},
                 {'id': 'raise_bridge', 'label': 'Raise a small bridge round ($300K) to extend runway while pivoting', 'label_ar': 'اجمع جولة جسر صغيرة (300 ألف$) لتمديد المدرج أثناء التحول', 'description': 'Buy more time — but dilutive and signals distress'},
                 {'id': 'revenue_bridge', 'label': 'Sign annual contracts with chains upfront for cash flow', 'label_ar': 'وقّع عقوداً سنوية مع السلاسل مقدماً للتدفق النقدي', 'description': 'Customer-funded development — the best kind of financing'},
             ],
             'transitions': {'default': 'pivot_outcome'},
             'max_phase_score': 20},
            {'phase_id': 'pivot_outcome', 'title': 'Pivot Outcome Assessment', 'title_ar': 'تقييم نتيجة التحول', 'order': 4,
             'narrative_prompt': 'Day 90: 3 of the 5 chains signed annual contracts ($6K/year each = $18K immediate revenue). 2 more are in pipeline. MRR from chains: $4.5K (growing fast). Indie MRR: $32K (slowly declining). Total MRR: $36.5K — still below the $38K peak, but the trajectory changed. Was the pivot right?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'commit_chains', 'label': 'Fully commit: shift all engineering to chain features, sunset indie-only features', 'label_ar': 'التزم بالكامل: حوّل كل الهندسة لميزات السلاسل، أوقف ميزات المستقلين فقط', 'description': 'Clear direction, painful for indie customers'},
                 {'id': 'maintain_both', 'label': 'Maintain both: keep indie product stable while building chain features', 'label_ar': 'حافظ على كليهما: أبقِ منتج المستقلين مستقراً أثناء بناء ميزات السلاسل', 'description': 'No customers left behind, engineering spread thin'},
                 {'id': 'spin_off', 'label': 'Spin off the indie product as a self-serve tool, focus human effort on chains', 'label_ar': 'افصل منتج المستقلين كأداة ذاتية الخدمة، ركز الجهد البشري على السلاسل', 'description': 'Elegant solution: indie customers keep their tool, you focus where value is highest'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _competitive_response(self):
        return [
            {'phase_id': 'threat_assessment', 'title': 'Competitive Threat Assessment', 'title_ar': 'تقييم التهديد التنافسي', 'order': 0,
             'narrative_prompt': 'A well-funded competitor ($30M Series B) just launched a feature that directly copies your core differentiator: AI-generated schedules. Their implementation isn\'t as good, but their marketing budget is 50x yours. They\'re running ads targeting your brand keywords. Three customers ask: "Why shouldn\'t we switch?"',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'assess_calmly', 'label': 'Assess calmly: how many customers are actually at risk? What\'s the real threat?', 'label_ar': 'قيّم بهدوء: كم عميلاً فعلاً في خطر؟ ما التهديد الحقيقي؟', 'description': 'Panic is the enemy — data before action'},
                 {'id': 'customer_check', 'label': 'Call your top 20 customers: gauge their awareness and concern', 'label_ar': 'اتصل بأفضل 20 عميل: قِس وعيهم وقلقهم', 'description': 'Direct pulse on the ground — are customers actually considering switching?'},
                 {'id': 'product_analysis', 'label': 'Deep-dive their product: sign up, test it, understand their strengths and weaknesses', 'label_ar': 'تعمق في منتجهم: سجّل، اختبره، افهم نقاط قوتهم وضعفهم', 'description': 'Know your enemy — their weaknesses become your talking points'},
             ],
             'transitions': {'assess_calmly': 'response_strategy', 'customer_check': 'response_strategy', 'product_analysis': 'response_strategy'},
             'max_phase_score': 20},
            {'phase_id': 'response_strategy', 'title': 'Response Strategy Selection', 'title_ar': 'اختيار استراتيجية الاستجابة', 'order': 1,
             'narrative_prompt': 'Assessment: their AI scheduling is 70% as good as yours (good enough for basic use cases). They have 30,000 customers who will get it free as an update. Your advantage: depth of AI (better for complex schedules), customer service (they have none), and restaurant-specific features. Their advantage: price (free as part of a broader suite) and brand.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'differentiate_deeper', 'label': 'Double down on differentiation: build features they can\'t easily copy', 'label_ar': 'ضاعف التمايز: ابنِ ميزات لا يمكنهم نسخها بسهولة', 'description': 'Stay ahead by running faster — but can you outrun a $30M company?'},
                 {'id': 'niche_down', 'label': 'Niche down further: own one segment so completely they can\'t compete', 'label_ar': 'تخصص أكثر: امتلك شريحة واحدة بشكل كامل لا يمكنهم المنافسة', 'description': 'Be the best for YOUR customer, not every customer'},
                 {'id': 'community_moat', 'label': 'Build a community moat: make switching cost emotional, not just functional', 'label_ar': 'ابنِ خندقاً مجتمعياً: اجعل تكلفة التبديل عاطفية، وليست وظيفية فقط', 'description': 'People don\'t leave communities, they leave products'},
             ],
             'transitions': {'differentiate_deeper': 'retention_defense', 'niche_down': 'retention_defense', 'community_moat': 'retention_defense'},
             'max_phase_score': 25},
            {'phase_id': 'retention_defense', 'title': 'Defending Existing Customers', 'title_ar': 'الدفاع عن العملاء الحاليين', 'order': 2,
             'narrative_prompt': 'One of your top 5 customers calls: "We love your product, but [Competitor] is offering us their full suite free for a year if we switch. My boss is pushing me to take the deal. What can you offer?" This customer pays $500/month. Matching their offer would set a dangerous precedent.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'value_not_price', 'label': 'Compete on value: "Here\'s what you\'d lose: X, Y, Z. Here\'s what we\'re building next"', 'label_ar': 'نافس على القيمة: "هذا ما ستخسره: X، Y، Z. هذا ما نبنيه لاحقاً"', 'description': 'Don\'t enter a price war you can\'t win — win on product'},
                 {'id': 'strategic_discount', 'label': 'Offer a targeted retention deal: 3 months free + annual lock-in', 'label_ar': 'قدم عرض احتفاظ مستهدف: 3 أشهر مجانية + قفل سنوي', 'description': 'Selective discounting for high-value at-risk accounts only'},
                 {'id': 'let_them_go', 'label': 'Wish them well: if price is their priority, they were never your ideal customer', 'label_ar': 'تمنَّ لهم الخير: إذا كان السعر أولويتهم، فلم يكونوا عميلك المثالي أبداً', 'description': 'Painful but honest — some battles aren\'t worth fighting'},
             ],
             'transitions': {'value_not_price': 'offensive_moves', 'strategic_discount': 'offensive_moves', 'let_them_go': 'offensive_moves'},
             'max_phase_score': 25},
            {'phase_id': 'offensive_moves', 'title': 'Going on Offense', 'title_ar': 'الانتقال للهجوم', 'order': 3,
             'narrative_prompt': 'Defense is necessary but insufficient. You need offensive moves that turn the competitive threat into an opportunity. Your advisor says: "When a big player validates your category, it\'s a gift. Use their marketing to grow the market and capture share."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'comparison_content', 'label': 'Create honest comparison content: "[Competitor] vs Us" landing page', 'label_ar': 'إنشاء محتوى مقارنة صادق: صفحة "[المنافس] مقابلنا"', 'description': 'Capture search traffic from people evaluating them'},
                 {'id': 'win_back', 'label': 'Target their unhappy customers: monitor review sites and social complaints', 'label_ar': 'استهدف عملاءهم غير الراضين: راقب مواقع المراجعات والشكاوى', 'description': 'Big companies always have unhappy customers — be their alternative'},
                 {'id': 'partnership_attack', 'label': 'Partner with complementary tools they don\'t integrate with', 'label_ar': 'شراكة مع أدوات تكميلية لا يتكاملون معها', 'description': 'Build an ecosystem they can\'t match'},
             ],
             'transitions': {'default': 'competitive_review'},
             'max_phase_score': 20},
            {'phase_id': 'competitive_review', 'title': 'Competitive Position Review', 'title_ar': 'مراجعة الموقف التنافسي', 'order': 4,
             'narrative_prompt': 'Three months after the competitive threat: you lost 8 customers (5% churn spike), gained 15 new ones (some specifically because they wanted the "underdog alternative"), and your NPS actually increased. The competitor\'s scheduling feature turned out to be buggy. Lessons learned?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'build_moat', 'label': 'Invest in defensibility: integrations, data moat, community — things that take time to copy', 'label_ar': 'استثمر في القابلية للدفاع: تكاملات، خندق بيانات، مجتمع — أشياء تستغرق وقتاً لنسخها', 'description': 'Features can be copied in months, moats take years'},
                 {'id': 'accelerate', 'label': 'Use the competitive urgency to accelerate product development', 'label_ar': 'استخدم الإلحاح التنافسي لتسريع تطوير المنتج', 'description': 'Competition is fuel — channel fear into productivity'},
                 {'id': 'focus_customers', 'label': 'Ignore competitors, obsess over customers: build what THEY need, not what competitors do', 'label_ar': 'تجاهل المنافسين، كن مهووساً بالعملاء: ابنِ ما يحتاجونه هم، وليس ما يفعله المنافسون', 'description': 'Customer-back, not competitor-back thinking'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _acquisition_eval(self):
        return [
            {'phase_id': 'initial_offer', 'title': 'The Acquisition Offer', 'title_ar': 'عرض الاستحواذ', 'order': 0,
             'narrative_prompt': 'A large HR tech company offers to acquire your restaurant scheduling startup for $8M. You have $5.5M in ARR, growing 30% YoY, with 18 months of runway. The offer is 1.5x revenue. Your investor says "That\'s low — but it\'s real money." Your co-founder says "We should hold out for more." What\'s your first move?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'explore', 'label': 'Take the meeting: "We\'re not actively looking to sell, but we\'re open to conversations"', 'label_ar': 'خذ الاجتماع: "لا نسعى بنشاط للبيع، لكننا منفتحون على المحادثات"', 'description': 'Non-committal — learn their interest without signaling desperation'},
                 {'id': 'hire_banker', 'label': 'Hire an investment banker to run a proper process and find competing offers', 'label_ar': 'وظف مصرفي استثماري لتشغيل عملية سليمة وإيجاد عروض منافسة', 'description': 'Competition drives up price, banker costs 3-5% of deal value'},
                 {'id': 'set_price', 'label': 'Counter immediately: "$15M or we\'re not interested"', 'label_ar': 'عرض مضاد فوري: "15 مليون$ أو لسنا مهتمين"', 'description': 'Anchor high, but might scare them off if too aggressive'},
             ],
             'transitions': {'explore': 'due_diligence', 'hire_banker': 'due_diligence', 'set_price': 'due_diligence'},
             'max_phase_score': 20},
            {'phase_id': 'due_diligence', 'title': 'Due Diligence Preparation', 'title_ar': 'إعداد العناية الواجبة', 'order': 1,
             'narrative_prompt': 'The acquirer is serious. They want to start due diligence: financial records, customer contracts, code review, employee agreements, IP ownership. Your books are messy (you\'re a startup). One engineer was a contractor and IP assignment is unclear. Two customer contracts have unusual terms. How do you prepare?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'clean_house', 'label': 'Hire a lawyer to clean up: fix IP assignments, standardize contracts, organize financials', 'label_ar': 'وظف محامياً للتنظيف: أصلح تعيينات الملكية الفكرية، وحّد العقود، نظّم المالية', 'description': 'Necessary — messy due diligence kills deals or reduces price'},
                 {'id': 'transparent', 'label': 'Be transparent: share everything and explain the context proactively', 'label_ar': 'كن شفافاً: شارك كل شيء واشرح السياق بشكل استباقي', 'description': 'Trust builds value — surprises during DD destroy it'},
                 {'id': 'virtual_data_room', 'label': 'Set up a virtual data room with organized folders before they ask', 'label_ar': 'أنشئ غرفة بيانات افتراضية بمجلدات منظمة قبل أن يطلبوا', 'description': 'Professionalism signals a well-run company'},
             ],
             'transitions': {'clean_house': 'deal_structure', 'transparent': 'deal_structure', 'virtual_data_room': 'deal_structure'},
             'max_phase_score': 25},
            {'phase_id': 'deal_structure', 'title': 'Deal Structure Negotiation', 'title_ar': 'مفاوضة هيكل الصفقة', 'order': 2,
             'narrative_prompt': 'The acquirer revised their offer to $10M: $6M cash at closing + $4M in earnout over 2 years (contingent on hitting revenue targets). Earnouts are risky — you\'d be working for the acquirer for 2 years to earn the full amount. Your lawyer says "Earnouts are where sellers get screwed."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'more_cash', 'label': 'Counter: $8M cash + $2M earnout — front-load the guaranteed portion', 'label_ar': 'عرض مضاد: 8 مليون$ نقداً + 2 مليون$ أرباح — حمّل الجزء المضمون مقدماً', 'description': 'Reduce earnout risk, may require lowering the total number'},
                 {'id': 'earnout_terms', 'label': 'Accept the split but negotiate favorable earnout terms: achievable targets, protection against integration sabotage', 'label_ar': 'اقبل التقسيم لكن فاوض على شروط أرباح مواتية: أهداف قابلة للتحقيق، حماية ضد التخريب', 'description': 'If you must take earnout, make the terms founder-friendly'},
                 {'id': 'stock', 'label': 'Request acquirer stock instead of earnout: participate in upside', 'label_ar': 'اطلب أسهم المستحوذ بدلاً من الأرباح: شارك في الارتفاع', 'description': 'If you believe in their company, stock could be worth more'},
             ],
             'transitions': {'more_cash': 'team_impact', 'earnout_terms': 'team_impact', 'stock': 'team_impact'},
             'max_phase_score': 25},
            {'phase_id': 'team_impact', 'title': 'Team & Cultural Considerations', 'title_ar': 'اعتبارات الفريق والثقافة', 'order': 3,
             'narrative_prompt': 'Deal terms are close. But your team of 22 will be affected. The acquirer plans to keep your engineering team (they need the talent) but might lay off customer success (they have their own team). Key employees aren\'t in the loop yet. Your lead engineer has been with you from day 1 — they\'ll be devastated if they find out from a press release.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'retention_packages', 'label': 'Negotiate retention packages for key employees as part of the deal', 'label_ar': 'فاوض على حزم احتفاظ للموظفين الرئيسيين كجزء من الصفقة', 'description': 'Protect your people — their golden handcuffs are your deal protection'},
                 {'id': 'no_layoff_clause', 'label': 'Push for a no-layoff period: 12 months, all employees retained', 'label_ar': 'ادفع لفترة بدون تسريح: 12 شهراً، جميع الموظفين يُحتفظ بهم', 'description': 'Protects the team, may reduce the offer price'},
                 {'id': 'transparent_comms', 'label': 'Plan communication carefully: tell leadership team first, all-hands after signing', 'label_ar': 'خطط التواصل بعناية: أخبر فريق القيادة أولاً، اجتماع شامل بعد التوقيع', 'description': 'How you handle this defines your reputation as a leader forever'},
             ],
             'transitions': {'default': 'final_decision'},
             'max_phase_score': 20},
            {'phase_id': 'final_decision', 'title': 'The Final Decision', 'title_ar': 'القرار النهائي', 'order': 4,
             'narrative_prompt': 'Final offer: $10.5M ($7.5M cash + $3M earnout over 18 months with achievable targets). Key employees get retention bonuses. No guaranteed job protection for the customer success team. Your co-founder is now in favor. Your investor gets 2.8x return. You personally get $3.2M after preferences. The alternative: keep building independently toward a $30M+ exit in 3-4 years.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'accept', 'label': 'Accept: $3.2M is life-changing money, and the earnout is achievable', 'label_ar': 'اقبل: 3.2 مليون$ أموال تغير الحياة، والأرباح قابلة للتحقيق', 'description': 'Certain money now vs. uncertain bigger money later'},
                 {'id': 'decline', 'label': 'Decline: you believe the company is worth $30M+ in 3 years', 'label_ar': 'ارفض: أنت تعتقد أن الشركة تستحق 30 مليون$+ في 3 سنوات', 'description': 'Conviction in the vision, accepting the risk of zero'},
                 {'id': 'counter_final', 'label': 'Final counter: $12M with $9M cash — your walk-away number', 'label_ar': 'عرض مضاد نهائي: 12 مليون$ مع 9 مليون$ نقداً — رقم انسحابك', 'description': 'One more push — if they say no, you keep building'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
