"""Seed phases for Freelancing batch 1: freelance-profile-optimization, cold-outreach-clients, niche-positioning-strategy, discovery-call-freelance, winning-proposal-writing."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Freelancing batch 1 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'freelance-profile-optimization': self._profile_optimization(),
            'cold-outreach-clients': self._cold_outreach(),
            'niche-positioning-strategy': self._niche_positioning(),
            'discovery-call-freelance': self._discovery_call(),
            'winning-proposal-writing': self._winning_proposal(),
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
    # freelance-profile-optimization
    # ------------------------------------------------------------------
    def _profile_optimization(self):
        return [
            {'phase_id': 'profile_audit', 'title': 'Profile Audit', 'title_ar': 'تدقيق الملف الشخصي', 'order': 0,
             'narrative_prompt': 'You are a freelance web developer with 3 years of experience. Your Upwork profile has a 4.2-star rating and $12K in total earnings, but you have not received a new invitation in 6 weeks. Your profile headline reads "Web Developer" and your overview is a generic paragraph about your skills. A successful freelancer friend tells you: "Your profile is invisible because it speaks to everyone and resonates with no one." Where do you start the optimization?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'headline_rewrite', 'label': 'Rewrite your headline to target a specific client pain point', 'label_ar': 'أعد كتابة العنوان لاستهداف مشكلة محددة للعميل', 'description': 'The headline is the first thing clients see in search results — it must hook them instantly'},
                 {'id': 'portfolio_overhaul', 'label': 'Rebuild your portfolio with case studies showing measurable results', 'label_ar': 'أعد بناء معرض أعمالك بدراسات حالة تُظهر نتائج قابلة للقياس', 'description': 'Proof of impact matters more than a list of technologies'},
                 {'id': 'competitor_analysis', 'label': 'Study the top 10 freelancers in your category and reverse-engineer their profiles', 'label_ar': 'ادرس أفضل 10 مستقلين في فئتك وحلل ملفاتهم الشخصية', 'description': 'Learn what works before guessing — model success patterns'},
             ],
             'transitions': {'headline_rewrite': 'investigate_positioning', 'portfolio_overhaul': 'investigate_positioning', 'competitor_analysis': 'investigate_positioning'},
             'max_phase_score': 15},
            {'phase_id': 'investigate_positioning', 'title': 'Positioning Investigation', 'title_ar': 'التحقيق في التموضع', 'order': 1,
             'narrative_prompt': 'You study top-earning freelancers in your niche and discover a pattern: the best profiles do not list skills — they describe transformations. One reads: "I help SaaS startups increase trial-to-paid conversion by redesigning their onboarding flows." Another: "E-commerce stores hire me to fix the checkout bugs costing them $10K+/month." Meanwhile, your overview says "Proficient in React, Node.js, MongoDB, and AWS." How do you reposition?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'outcome_focused', 'label': 'Rewrite around outcomes: "I build landing pages that convert 2-3x above industry average"', 'label_ar': 'أعد الكتابة حول النتائج: "أبني صفحات هبوط تحقق معدل تحويل 2-3 أضعاف المتوسط"', 'description': 'Speaks the client\'s language — they buy results, not technologies'},
                 {'id': 'niche_signal', 'label': 'Signal a niche: "I exclusively build for healthcare startups navigating HIPAA compliance"', 'label_ar': 'أشر لتخصص: "أعمل حصرياً مع شركات الرعاية الصحية الناشئة"', 'description': 'Narrowing your market paradoxically increases demand from that segment'},
                 {'id': 'social_proof', 'label': 'Lead with social proof: feature your best client testimonials and metrics prominently', 'label_ar': 'قدّم الإثبات الاجتماعي: أبرز أفضل شهادات العملاء والمقاييس', 'description': 'Let past clients sell you — their words carry more weight than yours'},
             ],
             'transitions': {'outcome_focused': 'decide_changes', 'niche_signal': 'decide_changes', 'social_proof': 'decide_changes'},
             'max_phase_score': 20},
            {'phase_id': 'decide_changes', 'title': 'Deciding on Profile Changes', 'title_ar': 'تحديد التغييرات على الملف الشخصي', 'order': 2,
             'narrative_prompt': 'You have drafted a new profile positioning yourself as a "Conversion-Focused Web Developer for SaaS Startups." But a dilemma arises: your 3 best-paying past projects were for e-commerce stores, not SaaS. If you niche into SaaS, you lose the ability to reference your strongest case studies. A mentor says: "Pick one lane and own it, or stay mediocre in both."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'commit_saas', 'label': 'Commit to SaaS: reframe e-commerce work as transferable conversion optimization experience', 'label_ar': 'التزم بـSaaS: أعد تأطير عمل التجارة الإلكترونية كخبرة قابلة للنقل', 'description': 'The underlying skill (conversion optimization) transfers across industries'},
                 {'id': 'stay_broad', 'label': 'Stay broad but specialize in the skill: "Conversion optimization for web apps — SaaS and e-commerce"', 'label_ar': 'ابقَ واسعاً لكن تخصص في المهارة: "تحسين التحويل لتطبيقات الويب"', 'description': 'Keep your options open while still sounding specialized'},
                 {'id': 'dual_profile', 'label': 'Create two separate profiles: one for SaaS, one for e-commerce', 'label_ar': 'أنشئ ملفين منفصلين: واحد لـSaaS وآخر للتجارة الإلكترونية', 'description': 'Test which niche attracts better clients — platform rules may limit this'},
             ],
             'transitions': {'commit_saas': 'execute_optimization', 'stay_broad': 'execute_optimization', 'dual_profile': 'execute_optimization'},
             'max_phase_score': 25},
            {'phase_id': 'execute_optimization', 'title': 'Executing the Optimization', 'title_ar': 'تنفيذ التحسين', 'order': 3,
             'narrative_prompt': 'You finalize your new profile and publish it. Within the first week, you notice search impressions increased by 40% but invitations only went up slightly. Your profile is being seen but not converting visitors into leads. Analytics show clients view your profile for an average of 18 seconds. You need to make those seconds count.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'above_fold', 'label': 'Optimize the "above the fold" — put your strongest proof in the first 2 lines of the overview', 'label_ar': 'حسّن الجزء العلوي — ضع أقوى إثبات في أول سطرين من النبذة', 'description': 'Most clients never click "read more" — front-load the value'},
                 {'id': 'video_intro', 'label': 'Record a 60-second video introduction showing your personality and expertise', 'label_ar': 'سجل فيديو تعريفي 60 ثانية يُظهر شخصيتك وخبرتك', 'description': 'Video builds trust faster than text — few freelancers do it'},
                 {'id': 'specialized_portfolio', 'label': 'Replace generic portfolio items with 3 detailed case studies including ROI metrics', 'label_ar': 'استبدل عناصر المعرض العامة بـ3 دراسات حالة تفصيلية مع مقاييس العائد', 'description': 'Case studies with numbers are the most persuasive portfolio format'},
             ],
             'transitions': {'default': 'measure_results'},
             'max_phase_score': 20},
            {'phase_id': 'measure_results', 'title': 'Measuring Results & Iterating', 'title_ar': 'قياس النتائج والتكرار', 'order': 4,
             'narrative_prompt': 'After 30 days with the optimized profile: search impressions up 65%, profile views up 110%, invitations up from 0 to 4 per week, and you landed 2 new clients at rates 30% higher than before. One client said: "I hired you because your case study was exactly what we needed." But you also notice you are getting irrelevant invitations from clients outside your niche. How do you refine?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'tighten_niche', 'label': 'Tighten the niche signals: add industry keywords, decline off-niche invitations publicly', 'label_ar': 'شدد إشارات التخصص: أضف كلمات مفتاحية للصناعة، ارفض الدعوات خارج التخصص', 'description': 'Declining mismatched work reinforces your positioning'},
                 {'id': 'raise_rate', 'label': 'Raise your rate by 20% — increased demand means your pricing was too low', 'label_ar': 'ارفع سعرك 20% — زيادة الطلب تعني أن تسعيرك كان منخفضاً', 'description': 'Price is a signal of quality; higher rates attract better clients'},
                 {'id': 'content_strategy', 'label': 'Start publishing articles about SaaS conversion to reinforce your expert positioning', 'label_ar': 'ابدأ بنشر مقالات عن تحويل SaaS لتعزيز تموضعك كخبير', 'description': 'Thought leadership creates inbound leads beyond the platform'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 20, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # cold-outreach-clients
    # ------------------------------------------------------------------
    def _cold_outreach(self):
        return [
            {'phase_id': 'target_identification', 'title': 'Identifying Outreach Targets', 'title_ar': 'تحديد أهداف التواصل', 'order': 0,
             'narrative_prompt': 'You are a freelance UX designer tired of competing on platforms. You want to land premium clients directly through cold outreach. Your goal: book 5 discovery calls in the next 30 days. You have no existing client network in your target market (B2B SaaS companies with 10-50 employees). Where do you find and research potential clients?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'linkedin_research', 'label': 'Use LinkedIn Sales Navigator to build a list of 100 SaaS founders and product leads', 'label_ar': 'استخدم LinkedIn Sales Navigator لبناء قائمة من 100 مؤسس SaaS ومدير منتج', 'description': 'Targeted and professional, but requires a paid subscription'},
                 {'id': 'product_hunt', 'label': 'Browse Product Hunt for recently launched SaaS products with obvious UX problems', 'label_ar': 'تصفح Product Hunt للمنتجات المطلقة حديثاً مع مشاكل UX واضحة', 'description': 'Fresh launches need UX help, and you can reference specific issues'},
                 {'id': 'job_boards', 'label': 'Monitor job boards for companies hiring full-time UX designers — they have the need and budget', 'label_ar': 'راقب مواقع التوظيف للشركات التي توظف مصممي UX بدوام كامل', 'description': 'Proven budget and need; pitch freelance as faster and more flexible'},
             ],
             'transitions': {'linkedin_research': 'research_personalize', 'product_hunt': 'research_personalize', 'job_boards': 'research_personalize'},
             'max_phase_score': 15},
            {'phase_id': 'research_personalize', 'title': 'Deep Research & Personalization', 'title_ar': 'البحث المعمق والتخصيص', 'order': 1,
             'narrative_prompt': 'You have a list of 50 prospects. Before reaching out, you need to personalize. Generic messages get 1-2% response rates; personalized ones get 15-20%. But deep research takes 20-30 minutes per prospect. At 50 prospects, that is 25 hours of research before sending a single email. How do you balance depth and volume?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'tiered_research', 'label': 'Tier the list: 10 "dream clients" get deep research, 40 get lightweight personalization', 'label_ar': 'رتب القائمة: 10 "عملاء أحلام" يحصلون على بحث عميق، 40 يحصلون على تخصيص خفيف', 'description': 'Invest disproportionately in the highest-value targets'},
                 {'id': 'audit_approach', 'label': 'Create a quick UX audit template: spend 10 min per prospect noting 3 specific issues', 'label_ar': 'أنشئ قالب تدقيق UX سريع: اقضِ 10 دقائق لكل عميل محتمل مع ملاحظة 3 مشاكل', 'description': 'A specific audit shows expertise and gives them actionable value'},
                 {'id': 'trigger_events', 'label': 'Focus on trigger events: recently funded, launched new feature, got bad app reviews', 'label_ar': 'ركز على الأحداث المحفزة: تمويل حديث، إطلاق ميزة جديدة، مراجعات سيئة', 'description': 'Timing your outreach to a trigger event doubles response rates'},
             ],
             'transitions': {'tiered_research': 'craft_message', 'audit_approach': 'craft_message', 'trigger_events': 'craft_message'},
             'max_phase_score': 25},
            {'phase_id': 'craft_message', 'title': 'Crafting the Outreach Message', 'title_ar': 'صياغة رسالة التواصل', 'order': 2,
             'narrative_prompt': 'Time to write the actual outreach message. You have detailed notes on each prospect. Your instinct is to write a long email explaining your background, services, and pricing. A cold outreach expert reviews your draft and says: "This is a brochure, not a conversation starter. Your email should be 4 sentences max. The only goal is to get a reply, not to sell."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'value_first', 'label': 'Lead with a specific observation about their product and a suggestion: "I noticed X — here is how to fix it"', 'label_ar': 'ابدأ بملاحظة محددة عن منتجهم واقتراح: "لاحظت X — إليك كيف تصلحه"', 'description': 'Demonstrates expertise immediately and gives free value'},
                 {'id': 'mutual_connection', 'label': 'Reference a mutual connection or shared experience: "I saw your talk at [conference]..."', 'label_ar': 'أشر لمعرفة مشتركة أو تجربة مشتركة: "رأيت حديثك في [مؤتمر]..."', 'description': 'Warm context lowers the guard — but requires genuine connections'},
                 {'id': 'case_study_hook', 'label': 'Share a mini case study: "I helped [similar company] increase signups by 40% — happy to share how"', 'label_ar': 'شارك دراسة حالة مصغرة: "ساعدت [شركة مشابهة] بزيادة الاشتراكات 40%"', 'description': 'Social proof from a similar company is the strongest hook'},
             ],
             'transitions': {'value_first': 'execute_campaign', 'mutual_connection': 'execute_campaign', 'case_study_hook': 'execute_campaign'},
             'max_phase_score': 25},
            {'phase_id': 'execute_campaign', 'title': 'Executing the Campaign', 'title_ar': 'تنفيذ الحملة', 'order': 3,
             'narrative_prompt': 'You send the first batch of 15 emails on Monday. By Friday: 2 replies (13% response rate), 1 interested in a call, 1 says "not now but maybe next quarter." 13 did not respond. Your instinct is to send a follow-up, but you are not sure about timing or tone. Many freelancers give up after one message, but data shows 60% of positive replies come from follow-ups.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'value_followup', 'label': 'Follow up with additional value: share a relevant article or insight about their industry', 'label_ar': 'تابع بقيمة إضافية: شارك مقالاً أو رؤية ذات صلة بصناعتهم', 'description': 'Each touchpoint should give, not ask — build goodwill over time'},
                 {'id': 'breakup_email', 'label': 'Send a "breakup email" after 2 follow-ups: "I will not reach out again — here is my info if you ever need help"', 'label_ar': 'أرسل "بريد وداع" بعد متابعتين: "لن أتواصل مجدداً — إليك معلوماتي"', 'description': 'Scarcity and closure often trigger a response from busy people'},
                 {'id': 'channel_switch', 'label': 'Switch channels: connect on LinkedIn, comment on their posts, then follow up by email', 'label_ar': 'غيّر القناة: تواصل على LinkedIn، علق على منشوراتهم، ثم تابع بالبريد', 'description': 'Multi-channel touchpoints build familiarity before the ask'},
             ],
             'transitions': {'default': 'evaluate_refine'},
             'max_phase_score': 20},
            {'phase_id': 'evaluate_refine', 'title': 'Evaluating & Refining the System', 'title_ar': 'تقييم وتحسين النظام', 'order': 4,
             'narrative_prompt': 'After 30 days: 50 initial emails sent, 8 replies (16% response rate), 5 discovery calls booked, 2 proposals sent, 1 signed client at $5,000 — a project that would never have come through a freelancing platform. Total time invested: 40 hours. The ROI is clear, but you need to systematize this for consistency. What do you optimize?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'systemize', 'label': 'Build a repeatable system: weekly prospecting block, email templates, CRM tracking', 'label_ar': 'ابنِ نظاماً قابلاً للتكرار: وقت أسبوعي للبحث، قوالب بريد، تتبع CRM', 'description': 'Consistency beats intensity — make outreach a habit, not a campaign'},
                 {'id': 'referral_loop', 'label': 'Ask your new client for introductions: turn one cold win into warm referrals', 'label_ar': 'اطلب من عميلك الجديد تعريفك بآخرين: حوّل فوزاً بارداً لإحالات دافئة', 'description': 'The best outreach is outreach you never have to do — let clients refer you'},
                 {'id': 'content_inbound', 'label': 'Combine outreach with content: publish UX teardowns that attract inbound leads', 'label_ar': 'اجمع بين التواصل والمحتوى: انشر تحليلات UX تجذب عملاء محتملين', 'description': 'Cold outreach for now, content marketing for the long term'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # niche-positioning-strategy
    # ------------------------------------------------------------------
    def _niche_positioning(self):
        return [
            {'phase_id': 'generalist_crisis', 'title': 'The Generalist Crisis', 'title_ar': 'أزمة العموميّة', 'order': 0,
             'narrative_prompt': 'You have been freelancing as a "full-stack developer" for 2 years. You can build anything: WordPress sites, React apps, mobile apps, even some data work. But your average project is $2,000, clients haggle on price constantly, and you are competing with hundreds of freelancers on every proposal. A business coach tells you: "You are a commodity. Specialists earn 3-5x more than generalists." But niching down feels risky — what if you pick the wrong niche?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'analyze_history', 'label': 'Analyze your past projects: which type of work was most profitable and enjoyable?', 'label_ar': 'حلل مشاريعك السابقة: أي نوع عمل كان الأكثر ربحية ومتعة؟', 'description': 'Your history contains signals about your natural strengths and best-fit clients'},
                 {'id': 'market_demand', 'label': 'Research market demand: which specializations have high demand and low competition?', 'label_ar': 'ابحث في طلب السوق: أي التخصصات لديها طلب عالٍ ومنافسة منخفضة؟', 'description': 'Follow the money — demand-driven positioning reduces risk'},
                 {'id': 'passion_test', 'label': 'Take the passion test: which technical problems could you happily solve for the next 5 years?', 'label_ar': 'اختبر الشغف: أي المشاكل التقنية يمكنك حلها بسعادة للسنوات الخمس القادمة؟', 'description': 'Sustainability matters — passion prevents burnout in a specialized niche'},
             ],
             'transitions': {'analyze_history': 'niche_investigation', 'market_demand': 'niche_investigation', 'passion_test': 'niche_investigation'},
             'max_phase_score': 15},
            {'phase_id': 'niche_investigation', 'title': 'Niche Investigation', 'title_ar': 'التحقيق في التخصص', 'order': 1,
             'narrative_prompt': 'Your analysis reveals 3 promising niches: (A) Shopify app development — booming market, you built 2 Shopify apps before; (B) Healthcare web portals — high rates, complex compliance (HIPAA), steep learning curve; (C) Real-time dashboards for fintech — technically exciting, you have no fintech experience. Each has trade-offs between demand, competition, your existing skills, and earning potential.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'validate_shopify', 'label': 'Validate Shopify: interview 5 Shopify store owners about their unmet development needs', 'label_ar': 'تحقق من Shopify: قابل 5 أصحاب متاجر Shopify عن احتياجاتهم غير الملباة', 'description': 'Closest to your existing skills — fastest path to revenue'},
                 {'id': 'validate_healthcare', 'label': 'Validate healthcare: research HIPAA compliance costs and interview a healthcare startup founder', 'label_ar': 'تحقق من الرعاية الصحية: ابحث في تكاليف الامتثال لـHIPAA وقابل مؤسس شركة صحية', 'description': 'High barriers to entry protect you from competition'},
                 {'id': 'validate_fintech', 'label': 'Validate fintech: build a small real-time dashboard prototype and share it in fintech communities', 'label_ar': 'تحقق من التكنولوجيا المالية: ابنِ نموذج لوحة معلومات حية وشاركه في مجتمعات fintech', 'description': 'Show, don\'t tell — a prototype demonstrates capability better than a resume'},
             ],
             'transitions': {'validate_shopify': 'positioning_decision', 'validate_healthcare': 'positioning_decision', 'validate_fintech': 'positioning_decision'},
             'max_phase_score': 25},
            {'phase_id': 'positioning_decision', 'title': 'Making the Positioning Decision', 'title_ar': 'اتخاذ قرار التموضع', 'order': 2,
             'narrative_prompt': 'Validation results: Shopify store owners are hungry for custom app development but expect low prices ($1,500-3,000). Healthcare startups pay $15,000-30,000 per project but sales cycles are 3-6 months. Fintech companies love your prototype but want full-time hires, not freelancers. None is a perfect fit. You must decide with imperfect information.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'shopify_premium', 'label': 'Choose Shopify but position as premium: "I build custom Shopify apps that increase AOV by 20%+"', 'label_ar': 'اختر Shopify لكن تموضع كمتميز: "أبني تطبيقات Shopify مخصصة تزيد متوسط الطلب 20%+"', 'description': 'Big market, reposition above the commodity pricing with results focus'},
                 {'id': 'healthcare_long', 'label': 'Choose healthcare: accept the long sales cycle, invest in HIPAA certification', 'label_ar': 'اختر الرعاية الصحية: اقبل دورة المبيعات الطويلة، استثمر في شهادة HIPAA', 'description': 'High barriers mean high margins once established'},
                 {'id': 'hybrid_transition', 'label': 'Hybrid: take Shopify projects now for cash flow while building healthcare credentials over 6 months', 'label_ar': 'هجين: خذ مشاريع Shopify الآن للتدفق النقدي أثناء بناء مؤهلات الرعاية الصحية', 'description': 'Pragmatic transition that does not sacrifice income'},
             ],
             'transitions': {'shopify_premium': 'execute_positioning', 'healthcare_long': 'execute_positioning', 'hybrid_transition': 'execute_positioning'},
             'max_phase_score': 25},
            {'phase_id': 'execute_positioning', 'title': 'Executing the Niche Positioning', 'title_ar': 'تنفيذ التموضع المتخصص', 'order': 3,
             'narrative_prompt': 'You commit to your niche. Now you must rebuild your entire freelance presence around it: profile, portfolio, content, outreach, and pricing. A generalist friend warns: "What about all the other opportunities you will miss?" Meanwhile, within the first week of niche-focused outreach, you get a reply from a prospect who says: "Finally, someone who actually understands our space." The signal is encouraging.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'full_rebrand', 'label': 'Full rebrand in one weekend: new profile, new portfolio, new website, all focused on the niche', 'label_ar': 'إعادة تسمية كاملة في عطلة نهاية أسبوع واحدة: ملف جديد، معرض جديد، موقع جديد', 'description': 'Go all-in — half measures send mixed signals to clients'},
                 {'id': 'content_authority', 'label': 'Build authority through content: write 4 blog posts solving common problems in your niche', 'label_ar': 'ابنِ سلطة من خلال المحتوى: اكتب 4 مقالات تحل مشاكل شائعة في تخصصك', 'description': 'Content marketing attracts clients who already trust your expertise'},
                 {'id': 'community_embed', 'label': 'Embed in the niche community: join Slack groups, attend meetups, answer questions freely', 'label_ar': 'انغمس في مجتمع التخصص: انضم لمجموعات Slack، احضر لقاءات، أجب عن الأسئلة', 'description': 'Become a known face before pitching — relationships precede transactions'},
             ],
             'transitions': {'default': 'niche_results'},
             'max_phase_score': 20},
            {'phase_id': 'niche_results', 'title': 'Niche Positioning Results', 'title_ar': 'نتائج التموضع المتخصص', 'order': 4,
             'narrative_prompt': 'After 90 days of niche positioning: your average project value increased from $2,000 to $6,500, proposal win rate went from 8% to 22%, and you no longer compete on price. Two clients found you through your content. However, you turned away 4 projects outside your niche worth a combined $12,000. A colleague says you are leaving money on the table. How do you evaluate the strategy?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'stay_focused', 'label': 'Stay focused: the $12K in lost revenue is less than the $13.5K increase from higher-value niche projects', 'label_ar': 'ابقَ مركزاً: خسارة 12 ألف أقل من زيادة 13.5 ألف من مشاريع التخصص', 'description': 'Opportunity cost is real but the math favors specialization'},
                 {'id': 'selective_exception', 'label': 'Allow selective exceptions: take off-niche work only if it pays 2x your niche rate', 'label_ar': 'اسمح باستثناءات انتقائية: اقبل عملاً خارج التخصص فقط إذا دفع ضعف سعرك', 'description': 'Pragmatic — do not leave large windfalls on the table'},
                 {'id': 'deepen_niche', 'label': 'Deepen the niche further: become THE expert, raise rates another 30%, create a productized service', 'label_ar': 'عمّق التخصص أكثر: كن الخبير الأول، ارفع الأسعار 30%، أنشئ خدمة منتجة', 'description': 'The deeper you go, the less competition and the higher the margins'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # discovery-call-freelance
    # ------------------------------------------------------------------
    def _discovery_call(self):
        return [
            {'phase_id': 'call_preparation', 'title': 'Preparing for the Discovery Call', 'title_ar': 'التحضير لمكالمة الاستكشاف', 'order': 0,
             'narrative_prompt': 'A potential client — the marketing director of a mid-size e-commerce company — has agreed to a 30-minute discovery call. They found you through your portfolio and mentioned they need "a website redesign." You have no other details. The call is tomorrow morning. Most freelancers show up and ask "So, what do you need?" — that is a missed opportunity. How do you prepare?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'deep_research', 'label': 'Research their company deeply: website audit, competitor analysis, recent press, LinkedIn profiles of stakeholders', 'label_ar': 'ابحث عن شركتهم بعمق: تدقيق الموقع، تحليل المنافسين، أخبار حديثة', 'description': 'Walking in informed shows professionalism and earns trust immediately'},
                 {'id': 'question_framework', 'label': 'Prepare a structured question framework: goals, constraints, timeline, decision process, budget signals', 'label_ar': 'حضّر إطار أسئلة منظم: الأهداف، القيود، الجدول الزمني، عملية القرار', 'description': 'Good questions position you as a consultant, not a task executor'},
                 {'id': 'portfolio_custom', 'label': 'Customize your portfolio presentation: select 3 projects most relevant to their industry and size', 'label_ar': 'خصص عرض معرض أعمالك: اختر 3 مشاريع أكثر صلة بصناعتهم وحجمهم', 'description': 'Generic portfolios bore clients — tailored examples create "that is exactly what we need" moments'},
             ],
             'transitions': {'deep_research': 'opening_rapport', 'question_framework': 'opening_rapport', 'portfolio_custom': 'opening_rapport'},
             'max_phase_score': 15},
            {'phase_id': 'opening_rapport', 'title': 'Opening & Building Rapport', 'title_ar': 'الافتتاح وبناء العلاقة', 'order': 1,
             'narrative_prompt': 'The call begins. After brief introductions, the client jumps straight in: "So, we need a website redesign. Our current site is outdated and our bounce rate is terrible. Can you give me a quote?" They clearly want a number fast. But quoting without understanding the full picture is a trap — you might underprice a complex project or overprice a simple one. How do you steer the conversation?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'redirect_goals', 'label': '"I\'d love to give you an accurate number. To do that, can I ask a few questions about your goals first?"', 'label_ar': '"أود تقديم رقم دقيق. لذلك، هل يمكنني طرح بعض الأسئلة عن أهدافكم أولاً؟"', 'description': 'Reframes the conversation from cost to value without refusing to answer'},
                 {'id': 'share_insight', 'label': 'Share an insight: "I looked at your site — the bounce rate issue might be page speed, not design. Let me show you."', 'label_ar': 'شارك رؤية: "اطلعت على موقعكم — مشكلة معدل الارتداد قد تكون سرعة الصفحة، ليس التصميم"', 'description': 'Demonstrate expertise immediately — change the client\'s perception of the problem'},
                 {'id': 'range_anchor', 'label': 'Give a broad range: "Projects like this typically range from $8K to $25K depending on scope — let\'s figure out where yours falls"', 'label_ar': 'قدم نطاقاً واسعاً: "مشاريع كهذه تتراوح عادة بين 8 و25 ألف$ حسب النطاق"', 'description': 'Anchors expectations high while showing flexibility'},
             ],
             'transitions': {'redirect_goals': 'needs_discovery', 'share_insight': 'needs_discovery', 'range_anchor': 'needs_discovery'},
             'max_phase_score': 20},
            {'phase_id': 'needs_discovery', 'title': 'Uncovering Real Needs', 'title_ar': 'اكتشاف الاحتياجات الحقيقية', 'order': 2,
             'narrative_prompt': 'Through your questions, you uncover the real situation: the "redesign" is actually driven by a rebranding initiative. The CEO wants the site to reflect a new premium positioning. The marketing director is under pressure to launch in 6 weeks. They have tried hiring an agency before but felt "they did not listen to us." The real need is not just a redesign — it is a partner who understands their brand transformation.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'mirror_back', 'label': 'Mirror their pain back: "It sounds like the real challenge is aligning the website with a brand transformation, under a tight deadline, with a team that has been burned before"', 'label_ar': 'اعكس ألمهم: "يبدو أن التحدي الحقيقي هو مواءمة الموقع مع تحول العلامة التجارية، بموعد ضيق، مع فريق أُحبط سابقاً"', 'description': 'Feeling understood is the most powerful sales technique'},
                 {'id': 'scope_clarify', 'label': 'Clarify scope precisely: ask about pages, features, integrations, content — build a mental spec', 'label_ar': 'وضّح النطاق بدقة: اسأل عن الصفحات، الميزات، التكاملات، المحتوى', 'description': 'Detailed scoping prevents surprises and demonstrates thoroughness'},
                 {'id': 'stakeholder_map', 'label': 'Map the stakeholders: "Who else is involved in the decision? What does success look like for the CEO vs. for you?"', 'label_ar': 'حدد أصحاب المصلحة: "من آخر يشارك في القرار؟ كيف يبدو النجاح للمدير التنفيذي مقابلك؟"', 'description': 'Understanding the decision process prevents stalled deals'},
             ],
             'transitions': {'mirror_back': 'close_next_steps', 'scope_clarify': 'close_next_steps', 'stakeholder_map': 'close_next_steps'},
             'max_phase_score': 25},
            {'phase_id': 'close_next_steps', 'title': 'Closing & Setting Next Steps', 'title_ar': 'الإغلاق وتحديد الخطوات التالية', 'order': 3,
             'narrative_prompt': 'The call went well. The client seems engaged and says: "This was really helpful. Can you send me a proposal?" This is a good sign, but vague. "Send me a proposal" often means "I will compare you with 3 other freelancers and pick the cheapest." You need to secure commitment and differentiate yourself before the proposal stage.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'verbal_agreement', 'label': 'Seek verbal alignment: "Before the proposal, let me confirm — if the scope and price align, are you ready to start next week?"', 'label_ar': 'اطلب اتفاقاً شفهياً: "قبل العرض، دعني أؤكد — إذا توافق النطاق والسعر، هل أنتم مستعدون للبدء الأسبوع القادم؟"', 'description': 'Test buying intent before investing time in a proposal'},
                 {'id': 'paid_discovery', 'label': 'Propose a paid discovery phase: "$500 for a detailed UX audit and project roadmap — then decide if you want to proceed"', 'label_ar': 'اقترح مرحلة استكشاف مدفوعة: "500$ لتدقيق UX مفصل وخارطة طريق — ثم قرروا"', 'description': 'A paid first step filters serious clients and reduces proposal waste'},
                 {'id': 'deadline_clarity', 'label': 'Set a clear timeline: "I will send the proposal by Wednesday. Can we schedule a 15-minute call Thursday to discuss it?"', 'label_ar': 'حدد جدولاً واضحاً: "سأرسل العرض الأربعاء. هل يمكننا جدولة مكالمة 15 دقيقة الخميس لمناقشته؟"', 'description': 'A scheduled follow-up prevents the proposal from disappearing into a black hole'},
             ],
             'transitions': {'default': 'post_call_strategy'},
             'max_phase_score': 25},
            {'phase_id': 'post_call_strategy', 'title': 'Post-Call Strategy', 'title_ar': 'استراتيجية ما بعد المكالمة', 'order': 4,
             'narrative_prompt': 'The call ended positively. The client agreed to a follow-up on Thursday. You now have 48 hours to create a proposal that stands out. You know their real pain (brand transformation under time pressure, burned by agencies), their budget range ($15-20K from signals during the call), and their decision timeline (CEO wants to approve by end of month). How do you maximize your chances?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'custom_proposal', 'label': 'Create a custom proposal with a visual mockup of one key page — show, do not just tell', 'label_ar': 'أنشئ عرضاً مخصصاً مع نموذج مرئي لصفحة رئيسية — أظهر لا تخبر فقط', 'description': 'A sample design proves capability and makes the vision tangible'},
                 {'id': 'recap_email', 'label': 'Send an immediate recap email summarizing what you heard, confirming alignment, and building anticipation for the proposal', 'label_ar': 'أرسل بريد ملخص فوري يلخص ما سمعته، يؤكد التوافق، ويبني ترقباً للعرض', 'description': 'Professionalism signal — most freelancers skip this step'},
                 {'id': 'reference_offer', 'label': 'Offer to connect them with a past client for a reference before the proposal call', 'label_ar': 'اعرض ربطهم بعميل سابق كمرجع قبل مكالمة العرض', 'description': 'Third-party validation is more powerful than anything you can say'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # winning-proposal-writing
    # ------------------------------------------------------------------
    def _winning_proposal(self):
        return [
            {'phase_id': 'proposal_assessment', 'title': 'Assessing the Opportunity', 'title_ar': 'تقييم الفرصة', 'order': 0,
             'narrative_prompt': 'A startup founder posts a detailed project brief: "We need a custom CRM built for our real estate agency. Budget: $10-15K. Timeline: 8 weeks." The brief is well-written, which means they probably sent it to multiple freelancers. You estimate 20-30 proposals will be submitted. Your last 10 proposals had a 10% win rate. Before writing, you need to decide if this opportunity is worth the 3-4 hours a quality proposal requires.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'qualify_first', 'label': 'Qualify the opportunity: message the client with 2-3 clarifying questions before writing the full proposal', 'label_ar': 'تأهيل الفرصة: راسل العميل بـ2-3 أسئلة توضيحية قبل كتابة العرض الكامل', 'description': 'A brief exchange tests responsiveness and starts a relationship'},
                 {'id': 'go_all_in', 'label': 'Go all in: write a detailed proposal immediately while the job post is fresh', 'label_ar': 'ادخل بالكامل: اكتب عرضاً مفصلاً فوراً بينما المنشور جديد', 'description': 'Speed matters — early proposals get more attention from clients'},
                 {'id': 'portfolio_check', 'label': 'Assess your fit: do you have relevant CRM or real estate project experience to reference?', 'label_ar': 'قيّم ملاءمتك: هل لديك خبرة ذات صلة بـCRM أو العقارات للإشارة إليها؟', 'description': 'Proposing without relevant proof is a long shot — know your odds first'},
             ],
             'transitions': {'qualify_first': 'structure_proposal', 'go_all_in': 'structure_proposal', 'portfolio_check': 'structure_proposal'},
             'max_phase_score': 15},
            {'phase_id': 'structure_proposal', 'title': 'Structuring the Proposal', 'title_ar': 'هيكلة العرض', 'order': 1,
             'narrative_prompt': 'You decide to write the proposal. Most competing proposals will be generic templates with rate cards. You want yours to stand out. A proposal writing expert advises: "The best proposals are not about you. They are a mirror that reflects the client\'s problem back to them, with your solution as the clear path forward." You have the client\'s brief and 2 replies to your clarifying questions. How do you structure it?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'problem_first', 'label': 'Open with the problem: restate their challenge in your words, showing you truly understand their business', 'label_ar': 'افتتح بالمشكلة: أعد صياغة تحديهم بكلماتك مظهراً فهمك لعملهم', 'description': 'Clients hire the freelancer who understands their problem best, not the cheapest'},
                 {'id': 'solution_roadmap', 'label': 'Lead with a visual solution roadmap: phases, milestones, and deliverables in a clear timeline', 'label_ar': 'قُد بخارطة طريق بصرية: مراحل، معالم، ومخرجات في جدول زمني واضح', 'description': 'Visual proposals reduce anxiety about scope and timeline'},
                 {'id': 'results_proof', 'label': 'Lead with results: "Here is how I built a similar CRM that increased agent productivity by 35%"', 'label_ar': 'قُد بالنتائج: "إليك كيف بنيت CRM مشابه زاد إنتاجية الوكلاء 35%"', 'description': 'Social proof from a similar project is the strongest opener'},
             ],
             'transitions': {'problem_first': 'pricing_strategy', 'solution_roadmap': 'pricing_strategy', 'results_proof': 'pricing_strategy'},
             'max_phase_score': 25},
            {'phase_id': 'pricing_strategy', 'title': 'Pricing Strategy in the Proposal', 'title_ar': 'استراتيجية التسعير في العرض', 'order': 2,
             'narrative_prompt': 'The client stated a budget of $10-15K. Your honest estimate for the work is $14,000. You could bid at $10K to win on price, at $14K to be honest, or at $12K as a compromise. But a pricing consultant you follow says: "Never compete on price. Compete on value and structure. How you present the price matters more than the number itself."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'tiered_options', 'label': 'Offer 3 tiers: Basic ($10K), Standard ($14K), Premium ($18K) — let the client choose their investment level', 'label_ar': 'قدم 3 مستويات: أساسي (10 آلاف$)، قياسي (14 ألف$)، متميز (18 ألف$)', 'description': 'Anchoring effect makes the middle option look reasonable; gives client control'},
                 {'id': 'value_justify', 'label': 'Price at $14K but justify every dollar: break down ROI showing the CRM saves 20+ hours/week across the team', 'label_ar': 'سعّر بـ14 ألف$ لكن برر كل دولار: حلل العائد موضحاً توفير 20+ ساعة أسبوعياً', 'description': 'When the value clearly exceeds the cost, price becomes secondary'},
                 {'id': 'phased_pricing', 'label': 'Phase the pricing: $5K for Phase 1 (core CRM, 4 weeks), then $9K for Phase 2 (advanced features, 4 weeks)', 'label_ar': 'قسّم التسعير: 5 آلاف$ للمرحلة 1 (CRM أساسي)، ثم 9 آلاف$ للمرحلة 2 (ميزات متقدمة)', 'description': 'Lower initial commitment reduces risk for the client; builds trust incrementally'},
             ],
             'transitions': {'tiered_options': 'differentiation', 'value_justify': 'differentiation', 'phased_pricing': 'differentiation'},
             'max_phase_score': 25},
            {'phase_id': 'differentiation', 'title': 'Differentiating Your Proposal', 'title_ar': 'تمييز عرضك', 'order': 3,
             'narrative_prompt': 'Your proposal is nearly complete. But you know that 20+ other freelancers are also submitting proposals, many with lower prices and more reviews. You need one element that makes yours impossible to ignore. Something that creates an "aha moment" for the client and proves you are different.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'prototype', 'label': 'Include a clickable prototype: spend 3 hours building a basic mockup of their CRM dashboard', 'label_ar': 'أرفق نموذجاً قابلاً للنقر: اقضِ 3 ساعات في بناء نموذج أولي للوحة CRM', 'description': 'No other freelancer will do this — it transforms your proposal from words to a tangible vision'},
                 {'id': 'video_walkthrough', 'label': 'Record a 5-minute Loom video walking through your proposal and demonstrating past work', 'label_ar': 'سجل فيديو 5 دقائق تشرح فيه عرضك وتعرض أعمالاً سابقة', 'description': 'Personal video builds trust and shows communication skills'},
                 {'id': 'risk_reversal', 'label': 'Add a guarantee: "If you are not satisfied after Phase 1, I will refund 50% — no questions asked"', 'label_ar': 'أضف ضماناً: "إذا لم تكونوا راضين بعد المرحلة 1، أعيد 50% — بدون أسئلة"', 'description': 'Shifting risk from client to freelancer demonstrates confidence'},
             ],
             'transitions': {'default': 'proposal_followup'},
             'max_phase_score': 20},
            {'phase_id': 'proposal_followup', 'title': 'Following Up After Submission', 'title_ar': 'المتابعة بعد تقديم العرض', 'order': 4,
             'narrative_prompt': 'You submitted a strong proposal 3 days ago. The client viewed it (the platform shows "proposal viewed") but has not responded. You see the job post is still open and accepting new proposals. Silence is the most common proposal outcome. Most freelancers either wait passively or send a desperate "Just checking in" message. Neither works. How do you follow up strategically?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'add_value', 'label': 'Send a value-add follow-up: "I was thinking about your project and realized X could save you 2 weeks — here is a quick sketch"', 'label_ar': 'أرسل متابعة بقيمة مضافة: "كنت أفكر بمشروعكم وأدركت أن X يوفر أسبوعين — إليك رسماً سريعاً"', 'description': 'Shows you are already thinking about their project — adds value instead of pressure'},
                 {'id': 'social_proof', 'label': 'Share a relevant case study: "Just published a case study about a similar CRM build — thought you might find it useful"', 'label_ar': 'شارك دراسة حالة ذات صلة: "نشرت للتو دراسة حالة عن بناء CRM مشابه"', 'description': 'Additional proof that does not feel like a sales follow-up'},
                 {'id': 'deadline_create', 'label': 'Create gentle urgency: "I have another project starting in 2 weeks — wanted to check if timing still works for you"', 'label_ar': 'اخلق إلحاحاً لطيفاً: "لدي مشروع آخر يبدأ خلال أسبوعين — أردت التأكد من التوقيت"', 'description': 'Honest scarcity motivates action without being pushy'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
