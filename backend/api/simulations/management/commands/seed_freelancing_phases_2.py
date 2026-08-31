"""Seed phases for Freelancing batch 2: value-based-proposals, setting-freelance-rates, rate-negotiation-freelance, raising-rates-existing-clients, project-kickoff-freelance."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Freelancing batch 2 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'value-based-proposals': self._value_based_proposals(),
            'setting-freelance-rates': self._setting_rates(),
            'rate-negotiation-freelance': self._rate_negotiation(),
            'raising-rates-existing-clients': self._raising_rates(),
            'project-kickoff-freelance': self._project_kickoff(),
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
    # value-based-proposals
    # ------------------------------------------------------------------
    def _value_based_proposals(self):
        return [
            {'phase_id': 'client_situation', 'title': 'Understanding Client Value', 'title_ar': 'فهم قيمة العميل', 'order': 0,
             'narrative_prompt': 'A growing e-commerce brand contacts you about redesigning their checkout flow. They currently have a 2.1% conversion rate on a $3M annual revenue store. Industry average is 3.5%. You normally charge $5,000 for checkout redesigns based on hours. But if your redesign moves conversion from 2.1% to even 3.0%, that is an additional $1.3M in annual revenue for the client. How do you approach the pricing conversation?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'discover_value', 'label': 'Ask probing questions to understand the full business impact: revenue, margins, growth targets, cost of the status quo', 'label_ar': 'اطرح أسئلة استقصائية لفهم التأثير الكامل على العمل: الإيرادات، الهوامش، أهداف النمو', 'description': 'You cannot price on value if you do not know the value — discovery comes first'},
                 {'id': 'anchor_roi', 'label': 'Lead with the ROI framing: "A 1% conversion improvement on your revenue equals $1.3M — let us talk about capturing that"', 'label_ar': 'قُد بإطار العائد: "تحسين التحويل 1% على إيراداتكم يساوي 1.3 مليون$ — لنتحدث عن تحقيق ذلك"', 'description': 'Framing the value early shifts the conversation from cost to investment'},
                 {'id': 'hourly_compare', 'label': 'Present both options: "I can charge $5K by the hour, or $25K tied to measurable conversion improvements"', 'label_ar': 'قدم كلا الخيارين: "يمكنني شحن 5 آلاف بالساعة، أو 25 ألفاً مرتبطة بتحسينات قابلة للقياس"', 'description': 'Showing the contrast helps clients see why value pricing makes sense for them too'},
             ],
             'transitions': {'discover_value': 'value_investigation', 'anchor_roi': 'value_investigation', 'hourly_compare': 'value_investigation'},
             'max_phase_score': 15},
            {'phase_id': 'value_investigation', 'title': 'Investigating the Full Value', 'title_ar': 'التحقيق في القيمة الكاملة', 'order': 1,
             'narrative_prompt': 'Through your discovery conversation, you learn the full picture: the checkout redesign is part of a larger initiative. The CEO has promised investors 4% conversion by year-end. The marketing team is spending $50K/month on ads driving traffic that leaks at checkout. Fixing checkout does not just improve conversion — it makes their entire $600K annual ad spend more effective. The total value is much larger than you initially estimated.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'quantify_all', 'label': 'Quantify every value layer: direct conversion lift + ad efficiency + investor milestone + team morale', 'label_ar': 'حدد كمياً كل طبقة قيمة: رفع التحويل + كفاءة الإعلانات + معلم المستثمرين + معنويات الفريق', 'description': 'The more value you can articulate, the easier it is to justify a premium price'},
                 {'id': 'benchmark_data', 'label': 'Gather benchmark data: research typical conversion improvements from checkout redesigns in similar stores', 'label_ar': 'اجمع بيانات مرجعية: ابحث في تحسينات التحويل النموذجية من إعادة تصميم الدفع', 'description': 'Third-party data makes your value claims credible, not just optimistic'},
                 {'id': 'risk_assessment', 'label': 'Assess the risk: what if the redesign does not improve conversion? How do you price when outcomes are uncertain?', 'label_ar': 'قيّم المخاطر: ماذا لو لم يحسّن إعادة التصميم التحويل؟ كيف تسعّر عندما تكون النتائج غير مؤكدة؟', 'description': 'Acknowledging risk builds trust and leads to creative pricing structures'},
             ],
             'transitions': {'quantify_all': 'proposal_structure', 'benchmark_data': 'proposal_structure', 'risk_assessment': 'proposal_structure'},
             'max_phase_score': 25},
            {'phase_id': 'proposal_structure', 'title': 'Structuring the Value-Based Proposal', 'title_ar': 'هيكلة العرض المبني على القيمة', 'order': 2,
             'narrative_prompt': 'You estimate the total value at $1.5M+ over 12 months. Standard value-based pricing suggests charging 10-20% of the value created. That puts your fee at $150K-300K — far above your normal $5K rate. But you have never charged more than $8K for a single project. The client is used to paying agencies $20-40K. How do you structure the proposal to bridge this gap?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'fixed_premium', 'label': 'Fixed premium fee: $35K for the complete checkout optimization, positioned as an investment returning 40x', 'label_ar': 'رسم ثابت متميز: 35 ألف$ لتحسين الدفع الكامل، يُقدم كاستثمار يعود 40 ضعفاً', 'description': '7x your normal rate — still a fraction of value created, within agency price range'},
                 {'id': 'performance_hybrid', 'label': 'Hybrid model: $15K base fee + 5% of incremental revenue above current baseline for 6 months', 'label_ar': 'نموذج هجين: 15 ألف$ رسم أساسي + 5% من الإيرادات الإضافية فوق الخط الأساسي لـ6 أشهر', 'description': 'Shared risk and reward — aligns your incentives with theirs'},
                 {'id': 'tiered_value', 'label': 'Three tiers: Audit Only ($8K), Redesign ($25K), Redesign + 3-Month Optimization ($45K)', 'label_ar': 'ثلاث مستويات: تدقيق فقط (8 آلاف$)، إعادة تصميم (25 ألف$)، إعادة تصميم + تحسين 3 أشهر (45 ألف$)', 'description': 'Options give the client control and the middle tier looks like the best deal'},
             ],
             'transitions': {'fixed_premium': 'handle_objections', 'performance_hybrid': 'handle_objections', 'tiered_value': 'handle_objections'},
             'max_phase_score': 25},
            {'phase_id': 'handle_objections', 'title': 'Handling Price Objections', 'title_ar': 'التعامل مع اعتراضات السعر', 'order': 3,
             'narrative_prompt': 'You present the proposal. The client responds: "This is significantly more than we expected. We got quotes from other freelancers for $4-6K for the same work." They are comparing your value-based proposal with hourly-based quotes. The CTO adds: "How do we know the conversion improvement will actually happen?" Both are valid concerns. Your response here determines whether you land a $35K project or lose it entirely.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'reframe_comparison', 'label': '"Those quotes are for a design deliverable. My proposal is for a measurable business outcome — a 40%+ conversion improvement or we iterate until we hit it"', 'label_ar': '"تلك العروض لتسليم تصميم. عرضي لنتيجة عمل قابلة للقياس — تحسين تحويل 40%+ أو نكرر حتى نحققه"', 'description': 'Differentiate the offering — you sell outcomes, competitors sell hours'},
                 {'id': 'guarantee_offer', 'label': 'Add a performance guarantee: "If conversion does not improve by at least 0.5% in 60 days, I refund half the fee"', 'label_ar': 'أضف ضمان أداء: "إذا لم يتحسن التحويل بـ0.5% على الأقل في 60 يوماً، أعيد نصف الرسوم"', 'description': 'A guarantee shifts risk and shows you stand behind your work'},
                 {'id': 'case_study_proof', 'label': 'Present a detailed case study: "Here is a similar client — their conversion went from 1.8% to 3.2%. Here are the exact changes I made"', 'label_ar': 'قدم دراسة حالة مفصلة: "إليك عميلاً مشابهاً — تحويلهم ارتفع من 1.8% إلى 3.2%"', 'description': 'Concrete proof from a comparable situation is the strongest objection handler'},
             ],
             'transitions': {'default': 'deal_outcome'},
             'max_phase_score': 20},
            {'phase_id': 'deal_outcome', 'title': 'Closing the Value-Based Deal', 'title_ar': 'إغلاق الصفقة المبنية على القيمة', 'order': 4,
             'narrative_prompt': 'The client comes back: "We like your approach, but $35K is above our approved budget. We can do $22K — take it or leave it." This is 4.4x your old rate but below your proposed fee. Walking away means going back to $5K projects. Accepting means discounting your value. A pricing mentor says: "Never just lower the price. If you reduce the fee, reduce the scope."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'scope_adjust', 'label': 'Accept $22K but reduce scope: "At $22K, I will do the redesign without the 3-month optimization phase — we can add that later"', 'label_ar': 'اقبل 22 ألف$ لكن قلل النطاق: "بـ22 ألف$، أقوم بإعادة التصميم بدون مرحلة التحسين لـ3 أشهر"', 'description': 'Protects your value positioning while accommodating budget constraints'},
                 {'id': 'performance_counter', 'label': 'Counter with a hybrid: "$18K base + 3% of incremental revenue for 6 months — we both win when conversion improves"', 'label_ar': 'اعرض هجيناً: "18 ألف$ أساسي + 3% من الإيرادات الإضافية لـ6 أشهر — نفوز معاً"', 'description': 'Lower upfront risk for the client with upside for both parties'},
                 {'id': 'walk_away', 'label': 'Walk away respectfully: "I appreciate the offer but at $22K I cannot deliver the outcome you need. Let me know if budget opens up."', 'label_ar': 'انسحب باحترام: "أقدر العرض لكن بـ22 ألف$ لا يمكنني تقديم النتيجة المطلوبة"', 'description': 'Protecting your floor rate is essential for long-term positioning'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # setting-freelance-rates
    # ------------------------------------------------------------------
    def _setting_rates(self):
        return [
            {'phase_id': 'rate_situation', 'title': 'Evaluating Your Current Rate', 'title_ar': 'تقييم سعرك الحالي', 'order': 0,
             'narrative_prompt': 'You have been freelancing as a graphic designer for 18 months, charging $40/hour. You are consistently booked (90% utilization) but barely covering expenses after accounting for taxes, insurance, software, and unpaid admin time. A freelancer calculator shows your effective rate is actually $22/hour after overhead. Your employed friends in similar roles earn $75K-90K. Something needs to change. Where do you start?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'cost_analysis', 'label': 'Calculate your true cost of freelancing: taxes, insurance, tools, unpaid time, retirement savings, vacation', 'label_ar': 'احسب تكلفتك الحقيقية للعمل الحر: ضرائب، تأمين، أدوات، وقت غير مدفوع، تقاعد، إجازات', 'description': 'You cannot set a sustainable rate without knowing your actual costs'},
                 {'id': 'market_research', 'label': 'Research market rates: survey what other graphic designers with similar experience charge', 'label_ar': 'ابحث في أسعار السوق: استطلع ما يتقاضاه مصممون بخبرة مماثلة', 'description': 'Market data gives you confidence and ammunition for rate discussions'},
                 {'id': 'income_goal', 'label': 'Set an income goal first: "I want to earn $80K/year net — what rate gets me there?"', 'label_ar': 'حدد هدف دخل أولاً: "أريد كسب 80 ألف$/سنة صافي — أي سعر يحقق ذلك؟"', 'description': 'Working backward from a goal is more motivating than calculating from costs'},
             ],
             'transitions': {'cost_analysis': 'rate_research', 'market_research': 'rate_research', 'income_goal': 'rate_research'},
             'max_phase_score': 15},
            {'phase_id': 'rate_research', 'title': 'Researching Rate Benchmarks', 'title_ar': 'البحث في معايير الأسعار', 'order': 1,
             'narrative_prompt': 'Your research reveals: freelance graphic designers with 2+ years charge $60-120/hour depending on specialization. Brand identity designers charge $80-150/hour. Your niche (social media graphics) is on the lower end: $45-75/hour. Interestingly, designers who price per project rather than per hour earn 30-50% more on average. The data suggests you are undercharging by at least 50%.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'gradual_increase', 'label': 'Plan a gradual increase: raise to $55/hour now, then $70/hour in 6 months as skills grow', 'label_ar': 'خطط لزيادة تدريجية: ارفع إلى 55$/ساعة الآن، ثم 70$/ساعة في 6 أشهر', 'description': 'Safe approach that gives you time to grow into higher rates'},
                 {'id': 'project_pricing', 'label': 'Switch to project-based pricing: charge $500-1,500 per deliverable instead of hourly', 'label_ar': 'انتقل للتسعير بالمشروع: اشحن 500-1,500$ لكل تسليم بدلاً من الساعة', 'description': 'Decouples income from time — faster work means higher effective rates'},
                 {'id': 'specialize_up', 'label': 'Specialize into a higher-paying niche: pivot from social media graphics to brand identity design', 'label_ar': 'تخصص في مجال أعلى أجراً: انتقل من رسومات التواصل الاجتماعي لتصميم هوية العلامة', 'description': 'The fastest way to higher rates is moving to a higher-value service'},
             ],
             'transitions': {'gradual_increase': 'rate_decision', 'project_pricing': 'rate_decision', 'specialize_up': 'rate_decision'},
             'max_phase_score': 25},
            {'phase_id': 'rate_decision', 'title': 'Setting Your New Rate', 'title_ar': 'تحديد سعرك الجديد', 'order': 2,
             'narrative_prompt': 'You decide to raise your rate. The math is clear: you need $65/hour minimum to match employed peers, and $80/hour to build financial security. But fear creeps in. Your inner voice says: "If I raise my rate, I will lose all my clients and get no new ones." A mentor counters: "If no one objects to your rate, you are not charging enough." You need to commit to a number.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'anchor_high', 'label': 'Set it at $85/hour — slightly above your target so you have room to offer small discounts when needed', 'label_ar': 'حدده بـ85$/ساعة — أعلى قليلاً من هدفك لتملك مساحة لخصومات صغيرة عند الحاجة', 'description': 'Starting high and negotiating down feels better for clients than starting low'},
                 {'id': 'split_test', 'label': 'A/B test: quote $65/hour to half your prospects and $80/hour to the other half for one month', 'label_ar': 'اختبر A/B: اعرض 65$/ساعة لنصف العملاء المحتملين و80$/ساعة للنصف الآخر لشهر', 'description': 'Data-driven pricing — let the market tell you what it will bear'},
                 {'id': 'value_based', 'label': 'Skip hourly entirely: define 3 fixed-price packages ($500, $1,200, $2,500) for your most common services', 'label_ar': 'تخطَّ الساعي تماماً: حدد 3 باقات بأسعار ثابتة (500$، 1,200$، 2,500$) لأكثر خدماتك شيوعاً', 'description': 'Packages simplify the buying decision and remove hourly rate anxiety'},
             ],
             'transitions': {'anchor_high': 'implement_rate', 'split_test': 'implement_rate', 'value_based': 'implement_rate'},
             'max_phase_score': 25},
            {'phase_id': 'implement_rate', 'title': 'Implementing the New Rate', 'title_ar': 'تطبيق السعر الجديد', 'order': 3,
             'narrative_prompt': 'You commit to $80/hour for new clients and project-based pricing when possible. Your first test: a new prospect asks for a social media graphics package. At your old rate, this would be $800. At your new rate, it is $1,600. You draft the quote but your hand hovers over the send button. Then you remember: you lose nothing by quoting high — if they say no, you simply negotiate. Hesitation is the only real risk.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'confident_send', 'label': 'Send the quote at $1,600 with a clear scope, deliverables, and timeline — no apology, no justification', 'label_ar': 'أرسل العرض بـ1,600$ مع نطاق واضح ومخرجات وجدول زمني — بدون اعتذار أو تبرير', 'description': 'Confidence is persuasive — if you don\'t believe in your rate, clients won\'t either'},
                 {'id': 'value_frame', 'label': 'Frame the quote around value: "This package drives consistent brand visibility that typically increases engagement by 25-40%"', 'label_ar': 'أطّر العرض حول القيمة: "هذه الباقة تحقق ظهوراً ثابتاً للعلامة يزيد التفاعل عادة 25-40%"', 'description': 'Connecting price to business outcomes shifts the conversation from cost to investment'},
                 {'id': 'options_present', 'label': 'Present three options: Basic ($1,200), Standard ($1,600), Premium ($2,400) — let them self-select', 'label_ar': 'قدم ثلاث خيارات: أساسي (1,200$)، قياسي (1,600$)، متميز (2,400$) — دعهم يختارون', 'description': 'The middle option usually wins — and even "Basic" is higher than your old rate'},
             ],
             'transitions': {'default': 'rate_results'},
             'max_phase_score': 20},
            {'phase_id': 'rate_results', 'title': 'Evaluating Rate Change Results', 'title_ar': 'تقييم نتائج تغيير السعر', 'order': 4,
             'narrative_prompt': 'After 60 days with new pricing: you lost 2 existing clients who refused the increase (they were your lowest-paying anyway). You landed 3 new clients at $80/hour without pushback. One said: "Your rate is fair for the quality." Your monthly income increased 35% while working 10 fewer hours per week. But one prospect said "$80 is steep" and chose a cheaper freelancer. That stings. How do you move forward?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'hold_firm', 'label': 'Hold firm on the rate: losing price-sensitive clients is a feature, not a bug — they are not your ideal clients', 'label_ar': 'حافظ على السعر: خسارة العملاء الحساسين للسعر ميزة وليست عيباً', 'description': 'Every "no" from a wrong client makes room for a "yes" from a right one'},
                 {'id': 'premium_positioning', 'label': 'Double down on premium positioning: improve your portfolio, get testimonials, raise again in 6 months', 'label_ar': 'ضاعف التموضع المتميز: حسّن معرض أعمالك، احصل على شهادات، ارفع مجدداً في 6 أشهر', 'description': 'Continuous improvement justifies continuous rate increases'},
                 {'id': 'productize', 'label': 'Start productizing: create a signature service at a fixed price that reflects your unique process and expertise', 'label_ar': 'ابدأ بمنتجة الخدمة: أنشئ خدمة مميزة بسعر ثابت تعكس عمليتك وخبرتك الفريدة', 'description': 'Productized services command premium pricing because they are bought, not compared'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # rate-negotiation-freelance
    # ------------------------------------------------------------------
    def _rate_negotiation(self):
        return [
            {'phase_id': 'negotiation_setup', 'title': 'The Negotiation Begins', 'title_ar': 'بداية التفاوض', 'order': 0,
             'narrative_prompt': 'You quoted $12,000 for a 6-week website development project. The client — a funded startup CTO — replies: "We love your work but our budget is $8,000. Can you make it work?" This is a 33% gap. You know the project genuinely requires $12K worth of effort. Dropping to $8K means working below your minimum rate. But this client could become a long-term relationship worth $50K+ annually.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'understand_constraint', 'label': 'Ask: "Help me understand the $8K budget — is that a hard cap, or is there flexibility if we adjust scope?"', 'label_ar': 'اسأل: "ساعدني لأفهم ميزانية 8 آلاف$ — هل هي حد صارم، أم هناك مرونة إذا عدّلنا النطاق؟"', 'description': 'Understanding the real constraint opens negotiation possibilities'},
                 {'id': 'scope_reduce', 'label': 'Propose reduced scope: "At $8K, I can deliver the core 5 pages. The remaining features become Phase 2 at $5K"', 'label_ar': 'اقترح تقليل النطاق: "بـ8 آلاف$، يمكنني تسليم 5 صفحات أساسية. الباقي يصبح المرحلة 2 بـ5 آلاف$"', 'description': 'Never discount — descope instead. Protects your rate while meeting their budget.'},
                 {'id': 'value_hold', 'label': 'Hold your price: "I understand budget constraints. At $12K the ROI is clear — let me show you the value breakdown"', 'label_ar': 'حافظ على سعرك: "أفهم قيود الميزانية. بـ12 ألف$ العائد واضح — دعني أوضح تحليل القيمة"', 'description': 'Sometimes the best negotiation is confidently restating why you are worth it'},
             ],
             'transitions': {'understand_constraint': 'investigate_leverage', 'scope_reduce': 'investigate_leverage', 'value_hold': 'investigate_leverage'},
             'max_phase_score': 15},
            {'phase_id': 'investigate_leverage', 'title': 'Finding Negotiation Leverage', 'title_ar': 'إيجاد نقاط القوة التفاوضية', 'order': 1,
             'narrative_prompt': 'The CTO reveals: "We just closed a seed round. The board wants the website live before our product launch in 8 weeks. We talked to 3 other developers but none could start immediately." You realize you have more leverage than you thought: they have a deadline, they have tried alternatives, and they need someone NOW. But you also learn their co-founder is a designer — the $8K is specifically for development, not design. The actual project is smaller than you assumed.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'urgency_premium', 'label': 'Leverage urgency: "Rush availability within 8 weeks is $12K. For a flexible 12-week timeline, I could do $9.5K"', 'label_ar': 'استثمر الإلحاح: "التوفر العاجل خلال 8 أسابيع بـ12 ألف$. لجدول مرن 12 أسبوعاً، يمكنني بـ9.5 ألف$"', 'description': 'Urgency has a price — clients who need speed expect to pay for it'},
                 {'id': 'scope_clarify', 'label': 'Reclarify scope: "If design is handled, the development-only scope is actually $9K — that is closer to your budget"', 'label_ar': 'أعد توضيح النطاق: "إذا كان التصميم جاهزاً، نطاق التطوير فقط هو 9 آلاف$ فعلياً"', 'description': 'Honest rescoping shows integrity and moves toward a fair middle ground'},
                 {'id': 'long_term_deal', 'label': 'Propose a long-term deal: "I will do this project at $9K if you commit to a 6-month retainer at $2K/month for ongoing development"', 'label_ar': 'اقترح صفقة طويلة المدى: "أنفذ هذا المشروع بـ9 آلاف$ إذا التزمتم بعقد 6 أشهر بـ2 ألف$/شهر"', 'description': 'Trade a short-term discount for long-term revenue security'},
             ],
             'transitions': {'urgency_premium': 'counter_offer', 'scope_clarify': 'counter_offer', 'long_term_deal': 'counter_offer'},
             'max_phase_score': 25},
            {'phase_id': 'counter_offer', 'title': 'Making the Counter-Offer', 'title_ar': 'تقديم العرض المضاد', 'order': 2,
             'narrative_prompt': 'After discussion, you propose $10,000 for the development-only scope with an 8-week timeline. The CTO counters: "Meet me in the middle — $9,000." You are now $1,000 apart. The CTO adds: "And can you throw in 30 days of bug fixes after launch?" This is a common tactic: negotiate the price down and then expand scope. The "free" bug fixes could be 10-20 additional hours of work.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'accept_with_limit', 'label': '"I can do $9.5K with bug fixes limited to 10 hours within 30 days of launch"', 'label_ar': '"يمكنني بـ9.5 ألف$ مع إصلاحات أخطاء محدودة بـ10 ساعات خلال 30 يوماً من الإطلاق"', 'description': 'Split the difference and put a concrete cap on the added scope'},
                 {'id': 'trade_concession', 'label': '"$9K works if we remove the API integration — that saves 15 hours. Bug fixes are $120/hour post-launch"', 'label_ar': '"9 آلاف$ تنفع إذا أزلنا تكامل API — يوفر 15 ساعة. إصلاحات الأخطاء بـ120$/ساعة بعد الإطلاق"', 'description': 'Every concession comes with a trade — never give without getting'},
                 {'id': 'package_deal', 'label': '"$10K as quoted, but I will include 30-day bug fixes AND a 1-hour website training session for your team"', 'label_ar': '"10 آلاف$ كما عُرض، لكن أضمّن إصلاحات 30 يوماً وجلسة تدريب ساعة لفريقكم"', 'description': 'Add low-cost, high-perceived-value items instead of discounting'},
             ],
             'transitions': {'accept_with_limit': 'finalize_terms', 'trade_concession': 'finalize_terms', 'package_deal': 'finalize_terms'},
             'max_phase_score': 25},
            {'phase_id': 'finalize_terms', 'title': 'Finalizing the Agreement', 'title_ar': 'إنهاء الاتفاقية', 'order': 3,
             'narrative_prompt': 'You reach a verbal agreement on price and scope. The CTO says: "Great, let us get started Monday. Just send me a quick email summary and we will begin." No contract, no deposit, just a handshake over Zoom. Your gut tells you this is risky. You have been burned before: 40 hours into a project, the client "changed direction" and disappeared. But you also do not want to seem difficult by demanding legal paperwork when they are ready to start.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'professional_contract', 'label': 'Require a signed contract: "I will send a simple agreement today — once signed with a 30% deposit, I am blocked for Monday start"', 'label_ar': 'اطلب عقداً موقعاً: "سأرسل اتفاقية بسيطة اليوم — بعد التوقيع مع عربون 30%، أحجز ليوم الإثنين"', 'description': 'Professional clients expect contracts — it protects both sides'},
                 {'id': 'milestone_payment', 'label': 'Propose milestone payments: 40% upfront, 30% at mid-project review, 30% at delivery', 'label_ar': 'اقترح دفعات مرحلية: 40% مقدماً، 30% عند المراجعة المنتصفية، 30% عند التسليم', 'description': 'Milestones create natural checkpoints and ensure continuous cash flow'},
                 {'id': 'light_agreement', 'label': 'Send a brief "statement of work" email: scope, price, timeline, payment terms — ask for written confirmation', 'label_ar': 'أرسل بريد "بيان عمل" مختصر: النطاق، السعر، الجدول، شروط الدفع — اطلب تأكيداً مكتوباً', 'description': 'Lighter than a full contract but still documented and enforceable'},
             ],
             'transitions': {'default': 'negotiation_reflection'},
             'max_phase_score': 20},
            {'phase_id': 'negotiation_reflection', 'title': 'Negotiation Reflection', 'title_ar': 'تأمل في التفاوض', 'order': 4,
             'narrative_prompt': 'The contract is signed: $9,500 for development-only scope, 50% upfront, 50% at delivery, 10 hours of post-launch support included. You started at $12K, they started at $8K, and you landed at $9.5K. You gave up $2.5K from your original quote but gained a well-funded client with retainer potential. The deposit hits your account on Friday. Looking back, what did you learn?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'document_lessons', 'label': 'Document what worked: understand their constraint first, never discount without descoping, always get paid before starting', 'label_ar': 'وثّق ما نجح: افهم قيودهم أولاً، لا تخفض بدون تقليل النطاق، احصل على الدفع قبل البدء', 'description': 'Every negotiation teaches you something — write it down for next time'},
                 {'id': 'raise_initial', 'label': 'Next time quote $14K so your "negotiated" price of $10-12K is your actual target', 'label_ar': 'في المرة القادمة اعرض 14 ألف$ ليكون سعرك "المتفاوض عليه" 10-12 ألف$ هو هدفك الفعلي', 'description': 'Build negotiation room into your initial quote — start higher to land where you want'},
                 {'id': 'qualify_better', 'label': 'Pre-qualify budget earlier: ask about budget range before investing time in detailed proposals', 'label_ar': 'تأهيل الميزانية مبكراً: اسأل عن نطاق الميزانية قبل استثمار وقت في عروض مفصلة', 'description': 'Knowing the budget upfront prevents the surprise negotiation at the end'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # raising-rates-existing-clients
    # ------------------------------------------------------------------
    def _raising_rates(self):
        return [
            {'phase_id': 'rate_review', 'title': 'Reviewing Your Client Rates', 'title_ar': 'مراجعة أسعار عملائك', 'order': 0,
             'narrative_prompt': 'You have been freelancing as a copywriter for 3 years. Your top client pays you $60/hour — a rate you set when you desperately needed work 2 years ago. Since then, your skills have grown significantly: you have completed 40+ projects, built a strong portfolio, and new clients happily pay $100/hour. But this original client accounts for 40% of your monthly income ($3,200/month at 13 hours/week). You know you need to raise the rate, but the fear of losing your biggest client is paralyzing.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'calculate_impact', 'label': 'Calculate the real cost: 13 hours/week at $60 instead of $100 = $2,080/month in lost income', 'label_ar': 'احسب التكلفة الحقيقية: 13 ساعة/أسبوع بـ60$ بدل 100$ = 2,080$/شهر دخل مفقود', 'description': 'Framing it as money you are losing makes the urgency tangible'},
                 {'id': 'replacement_plan', 'label': 'Build a replacement plan first: secure enough new clients at $100/hour to replace this income if they leave', 'label_ar': 'ابنِ خطة بديلة أولاً: أمّن عملاء جدداً كافين بـ100$/ساعة لتعويض الدخل', 'description': 'Never negotiate from a position of desperation — have alternatives ready'},
                 {'id': 'value_audit', 'label': 'Audit the value you provide: document how your copy has improved their metrics since you started', 'label_ar': 'دقق في القيمة التي تقدمها: وثّق كيف حسّنت نصوصك مقاييسهم منذ بدأت', 'description': 'When you can prove impact, the rate increase is justified by data'},
             ],
             'transitions': {'calculate_impact': 'prepare_conversation', 'replacement_plan': 'prepare_conversation', 'value_audit': 'prepare_conversation'},
             'max_phase_score': 15},
            {'phase_id': 'prepare_conversation', 'title': 'Preparing the Rate Increase Conversation', 'title_ar': 'تحضير محادثة رفع السعر', 'order': 1,
             'narrative_prompt': 'You decide to raise the rate from $60 to $90/hour — a 50% increase. You have data to back it: their email open rates improved 28% since you started, their blog traffic increased 3x, and your current market rate is $100/hour (so $90 is actually a loyalty discount). But you have never had this conversation before. You are worried about how to frame it without sounding greedy or ungrateful.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'results_frame', 'label': 'Frame around results: "Given the results we have achieved together and my current market rate, I am adjusting to $90/hour — still below what I charge new clients"', 'label_ar': 'أطّر حول النتائج: "بالنظر للنتائج التي حققناها معاً وسعري السوقي الحالي، أعدّل إلى 90$/ساعة"', 'description': 'Results + market rate + loyalty discount = a compelling and fair narrative'},
                 {'id': 'advance_notice', 'label': 'Give 60-day advance notice: "Starting [date], my rate will be $90/hour. I wanted to give you plenty of time to plan"', 'label_ar': 'أعطِ إشعاراً بـ60 يوماً: "بدءاً من [التاريخ]، سيكون سعري 90$/ساعة. أردت منحكم وقتاً كافياً"', 'description': 'Advance notice shows respect and professionalism — it is a policy, not a negotiation'},
                 {'id': 'in_person', 'label': 'Request a video call to discuss: rate conversations deserve face-to-face, not a cold email', 'label_ar': 'اطلب مكالمة فيديو للمناقشة: محادثات الأسعار تستحق وجهاً لوجه، ليس بريداً بارداً', 'description': 'Live conversations allow nuance — you can read reactions and address concerns in real time'},
             ],
             'transitions': {'results_frame': 'rate_decision', 'advance_notice': 'rate_decision', 'in_person': 'rate_decision'},
             'max_phase_score': 25},
            {'phase_id': 'rate_decision', 'title': 'Delivering the Rate Increase', 'title_ar': 'تقديم زيادة السعر', 'order': 2,
             'narrative_prompt': 'You schedule the call and deliver the message. The client responds: "I appreciate your transparency, but honestly, $90 is tough for us. We are a small team and this is a 50% jump. Can we do $75?" They seem genuinely constrained, not just negotiating. You like working with this team. But $75/hour is still 25% below your market rate. The relationship is at a crossroads.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'meet_halfway', 'label': 'Accept $80 as a compromise: "Let us meet at $80 — that works for me given our history together"', 'label_ar': 'اقبل 80$ كحل وسط: "لنلتقي عند 80$ — يناسبني بالنظر لتاريخنا معاً"', 'description': 'A reasonable middle ground that respects both sides'},
                 {'id': 'scope_restructure', 'label': '"I can stay at $75 if we reduce my hours from 13 to 9 per week — I will focus only on your highest-impact copy"', 'label_ar': '"يمكنني البقاء عند 75$ إذا خفضنا ساعاتي من 13 إلى 9 أسبوعياً — سأركز على النصوص الأكثر تأثيراً"', 'description': 'Same budget for them, higher effective value for you, freed hours for better-paying work'},
                 {'id': 'transition_plan', 'label': '"I understand your constraints. Let us do $75 for 3 months, then move to $90 — that gives you time to budget for it"', 'label_ar': '"أفهم قيودكم. لنفعل 75$ لـ3 أشهر، ثم ننتقل لـ90$ — يمنحكم وقتاً للميزانية"', 'description': 'Phased increases ease the shock while still reaching your target rate'},
             ],
             'transitions': {'meet_halfway': 'implement_increase', 'scope_restructure': 'implement_increase', 'transition_plan': 'implement_increase'},
             'max_phase_score': 25},
            {'phase_id': 'implement_increase', 'title': 'Implementing the Rate Change', 'title_ar': 'تطبيق تغيير السعر', 'order': 3,
             'narrative_prompt': 'The client agrees to $80/hour starting next month — a 33% increase that adds $1,040/month to your income. You need to formalize this professionally and also communicate the change to your other underpriced clients. You have 3 other clients at below-market rates. The confidence from this successful conversation makes the others feel less scary.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'formal_update', 'label': 'Send a professional rate update email with the new agreement, effective date, and gratitude for the partnership', 'label_ar': 'أرسل بريد تحديث سعر مهني مع الاتفاقية الجديدة والتاريخ الفعال والامتنان للشراكة', 'description': 'Written confirmation prevents future misunderstandings'},
                 {'id': 'batch_increase', 'label': 'Schedule rate increase conversations with all 3 remaining underpriced clients within 2 weeks', 'label_ar': 'جدول محادثات رفع أسعار مع العملاء الثلاثة المتبقين خلال أسبوعين', 'description': 'Momentum matters — do them all while your confidence is high'},
                 {'id': 'annual_policy', 'label': 'Create an annual rate review policy: "All rates are reviewed January 1 each year, with 60-day advance notice"', 'label_ar': 'أنشئ سياسة مراجعة سنوية: "تُراجع جميع الأسعار في 1 يناير سنوياً، مع إشعار 60 يوماً"', 'description': 'A policy makes future increases expected, not confrontational'},
             ],
             'transitions': {'default': 'long_term_strategy'},
             'max_phase_score': 20},
            {'phase_id': 'long_term_strategy', 'title': 'Long-Term Pricing Strategy', 'title_ar': 'استراتيجية التسعير طويلة المدى', 'order': 4,
             'narrative_prompt': 'One month later: the original client is still happy and actually appreciates the work more since the rate increase (a common psychological effect). One of the other 3 clients left after the rate increase — but you replaced their $50/hour work with a new client at $100/hour in less than 2 weeks. Your average effective rate across all clients went from $68/hour to $88/hour. Monthly income is up 22% while working the same hours.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'rate_ladder', 'label': 'Build a rate ladder: new clients at $110, existing at $90-100, with annual increases built into every contract', 'label_ar': 'ابنِ سلم أسعار: عملاء جدد بـ110$، حاليون بـ90-100$، مع زيادات سنوية مضمنة في كل عقد', 'description': 'Systematic pricing eliminates the emotional drama of rate increases'},
                 {'id': 'value_metrics', 'label': 'Start tracking value metrics for every client: revenue generated, leads created, engagement improved', 'label_ar': 'ابدأ بتتبع مقاييس القيمة لكل عميل: الإيرادات المتولدة، العملاء المحتملون، التفاعل', 'description': 'Value data makes every future rate conversation easy and objective'},
                 {'id': 'premium_only', 'label': 'Set a minimum engagement: no clients below $5K/month — fewer clients, higher value, better work', 'label_ar': 'حدد حداً أدنى للتعامل: لا عملاء أقل من 5 آلاف$/شهر — عملاء أقل، قيمة أعلى، عمل أفضل', 'description': 'Moving upmarket means fewer clients but higher income and less stress'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # project-kickoff-freelance
    # ------------------------------------------------------------------
    def _project_kickoff(self):
        return [
            {'phase_id': 'kickoff_preparation', 'title': 'Preparing for Project Kickoff', 'title_ar': 'التحضير لانطلاقة المشروع', 'order': 0,
             'narrative_prompt': 'You just signed a $15,000 contract to build a custom booking platform for a boutique fitness studio chain with 5 locations. The client is the CEO — energetic but not technical. During sales, they mentioned wanting "something like Mindbody but simpler." You have 10 weeks. The deposit is in your account. Before writing a single line of code, you need to set the project up for success. Most freelance projects fail not from bad execution, but from unclear expectations set at the start.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'kickoff_meeting', 'label': 'Schedule a formal 90-minute kickoff meeting with all stakeholders to align on vision, scope, and process', 'label_ar': 'جدول اجتماع انطلاقة رسمي 90 دقيقة مع جميع أصحاب المصلحة لمواءمة الرؤية والنطاق والعملية', 'description': 'A structured kickoff prevents scope creep and miscommunication later'},
                 {'id': 'requirements_doc', 'label': 'Create a detailed requirements document first: every feature, user flow, and acceptance criteria', 'label_ar': 'أنشئ وثيقة متطلبات مفصلة أولاً: كل ميزة، مسار مستخدم، ومعايير قبول', 'description': 'Writing requirements exposes assumptions and gaps before development starts'},
                 {'id': 'prototype_first', 'label': 'Build a clickable prototype of the booking flow before the kickoff — show, do not tell', 'label_ar': 'ابنِ نموذجاً أولياً قابلاً للنقر لمسار الحجز قبل الانطلاقة — أظهر لا تخبر', 'description': 'A visual prototype aligns expectations better than any document'},
             ],
             'transitions': {'kickoff_meeting': 'stakeholder_alignment', 'requirements_doc': 'stakeholder_alignment', 'prototype_first': 'stakeholder_alignment'},
             'max_phase_score': 15},
            {'phase_id': 'stakeholder_alignment', 'title': 'Aligning Stakeholders', 'title_ar': 'مواءمة أصحاب المصلحة', 'order': 1,
             'narrative_prompt': 'During the kickoff meeting, a complication emerges: the CEO wants a simple booking app, but the operations manager (who runs day-to-day scheduling) has a completely different vision — she wants instructor management, payroll integration, and automated client reminders. The CEO says "Keep it simple." The operations manager says "If it does not replace our 5 current tools, it is useless." They are both your stakeholders, and they disagree.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'facilitate_alignment', 'label': 'Facilitate an alignment exercise: "Let us list every feature, mark must-have vs. nice-to-have, and agree as a team"', 'label_ar': 'يسّر تمرين المواءمة: "لنسرد كل ميزة، نحدد ضروري مقابل مرغوب، ونتفق كفريق"', 'description': 'Force the hard conversation now so it does not derail the project later'},
                 {'id': 'phased_roadmap', 'label': 'Propose a phased roadmap: "Phase 1 is simple booking (CEO\'s vision). Phase 2 adds operations tools (manager\'s vision)"', 'label_ar': 'اقترح خارطة طريق مرحلية: "المرحلة 1 حجز بسيط (رؤية المدير). المرحلة 2 تضيف أدوات التشغيل"', 'description': 'Both visions are valid — sequence them so everyone wins'},
                 {'id': 'decision_owner', 'label': 'Clarify the decision hierarchy: "Who has final say on features? I need one decision-maker to keep the project on track"', 'label_ar': 'وضّح تسلسل القرار: "من يملك القول الفصل في الميزات؟ أحتاج صانع قرار واحد"', 'description': 'Design by committee kills projects — identify the authority early'},
             ],
             'transitions': {'facilitate_alignment': 'process_setup', 'phased_roadmap': 'process_setup', 'decision_owner': 'process_setup'},
             'max_phase_score': 25},
            {'phase_id': 'process_setup', 'title': 'Setting Up the Working Process', 'title_ar': 'إعداد عملية العمل', 'order': 2,
             'narrative_prompt': 'Stakeholders are aligned on Phase 1 scope. Now you need to establish how you will work together for 10 weeks. The CEO asks: "Just build it and show us when it is done." Your experience says this "build in silence" approach leads to reveal-day disasters. But you also do not want to over-burden a busy CEO with constant meetings.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'weekly_demo', 'label': 'Propose weekly 30-minute demos: "Every Friday I show you what was built. You give feedback. We adjust for next week."', 'label_ar': 'اقترح عروض أسبوعية 30 دقيقة: "كل جمعة أعرض ما تم بناؤه. تقدمون ملاحظات. نعدّل للأسبوع القادم."', 'description': 'Short feedback loops catch misalignment early when it is cheap to fix'},
                 {'id': 'async_updates', 'label': 'Set up async updates: a shared project board with video updates recorded each Wednesday', 'label_ar': 'أعد تحديثات غير متزامنة: لوحة مشروع مشتركة مع تحديثات فيديو كل أربعاء', 'description': 'Respects their time while keeping them informed and engaged'},
                 {'id': 'milestone_gates', 'label': 'Define 3 milestone gates: sign-off required at wireframes, mid-build review, and pre-launch — block progress without approval', 'label_ar': 'حدد 3 بوابات معالم: موافقة مطلوبة عند النماذج الأولية، مراجعة منتصف البناء، وقبل الإطلاق', 'description': 'Formal gates prevent scope creep and ensure client accountability'},
             ],
             'transitions': {'weekly_demo': 'risk_management', 'async_updates': 'risk_management', 'milestone_gates': 'risk_management'},
             'max_phase_score': 25},
            {'phase_id': 'risk_management', 'title': 'Managing Project Risks Early', 'title_ar': 'إدارة مخاطر المشروع مبكراً', 'order': 3,
             'narrative_prompt': 'Week 1 of development begins and you immediately hit two risks. First, the client wants to integrate with their existing point-of-sale system (Square), which was not in the original scope — they assumed it was included. Second, you realize the 10-week timeline is tight because the payment gateway (Stripe) approval process takes 2-3 weeks by itself. If you do not address both now, the project will either blow up in scope or miss the deadline.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'change_order', 'label': 'Issue a formal change order for Square integration: "This is additional scope. Here is the cost ($2,500) and timeline impact (+2 weeks)"', 'label_ar': 'أصدر أمر تغيير رسمي لتكامل Square: "هذا نطاق إضافي. إليك التكلفة (2,500$) وأثر الجدول (+أسبوعين)"', 'description': 'Change orders protect your scope and budget — never absorb unscoped work silently'},
                 {'id': 'parallel_track', 'label': 'Start the Stripe application immediately and build the rest of the app in parallel', 'label_ar': 'ابدأ طلب Stripe فوراً وابنِ بقية التطبيق بالتوازي', 'description': 'Identify the critical path and front-load long-lead items'},
                 {'id': 'transparent_brief', 'label': 'Send a "risks and decisions needed" brief to the client within 24 hours — no surprises policy', 'label_ar': 'أرسل ملخص "مخاطر وقرارات مطلوبة" للعميل خلال 24 ساعة — سياسة بلا مفاجآت', 'description': 'Proactive communication builds trust even when the news is difficult'},
             ],
             'transitions': {'default': 'kickoff_review'},
             'max_phase_score': 20},
            {'phase_id': 'kickoff_review', 'title': 'Week 2 Kickoff Retrospective', 'title_ar': 'مراجعة الانطلاقة في الأسبوع الثاني', 'order': 4,
             'narrative_prompt': 'End of week 2: Square integration is approved as a paid add-on ($2,500 extra), Stripe application is submitted, the first booking flow prototype is built and approved by the CEO. The operations manager is responding to your weekly updates. The project is on track. Looking back at the kickoff, you realize the upfront investment in alignment and process saved you from at least 2 major conflicts that would have surfaced mid-project.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'template_process', 'label': 'Turn your kickoff process into a reusable template: checklist, meeting agenda, scope document, communication plan', 'label_ar': 'حوّل عملية الانطلاقة لقالب قابل لإعادة الاستخدام: قائمة تحقق، جدول اجتماع، وثيقة نطاق', 'description': 'Systematize what worked so every future project starts this strong'},
                 {'id': 'client_feedback', 'label': 'Ask the client: "How is the process working for you? What would you adjust?" — iterate on your process too', 'label_ar': 'اسأل العميل: "كيف تسير العملية بالنسبة لكم؟ ماذا تعدّلون؟" — كرر عمليتك أيضاً', 'description': 'Client feedback on your process is as valuable as feedback on the product'},
                 {'id': 'scope_lock', 'label': 'Formally lock the Phase 1 scope: "From this point, any additions go into Phase 2 — this protects the October launch date"', 'label_ar': 'قفل نطاق المرحلة 1 رسمياً: "من هذه النقطة، أي إضافات تذهب للمرحلة 2 — هذا يحمي تاريخ إطلاق أكتوبر"', 'description': 'A scope freeze after kickoff prevents the slow creep that kills timelines'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
