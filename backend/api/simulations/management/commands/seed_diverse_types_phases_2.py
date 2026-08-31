"""Seed phases for Diverse Types batch 2: mission-product-launch, mission-social-media-campaign, case-study-market-entry, case-study-merger-analysis."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Diverse Types batch 2 (4 templates, 20 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'mission-product-launch': self._mission_product_launch(),
            'mission-social-media-campaign': self._mission_social_media_campaign(),
            'case-study-market-entry': self._case_study_market_entry(),
            'case-study-merger-analysis': self._case_study_merger_analysis(),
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
    # mission-product-launch
    # ------------------------------------------------------------------
    def _mission_product_launch(self):
        return [
            {
                'phase_id': 'launch_situation',
                'title': 'Launch Situation Assessment',
                'title_ar': 'تقييم وضع الإطلاق',
                'order': 0,
                'narrative_prompt': (
                    'Your company is launching a new AI-powered analytics feature in 6 weeks. '
                    'The product is functional but the marketing site is not ready, there are no '
                    'case studies yet, and the sales team has not been trained. A competitor announced '
                    'a similar feature last week with a launch date 2 weeks before yours. The CEO '
                    'wants to know: do we accelerate, hold the date, or delay for polish?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'accelerate',
                        'label': 'Accelerate to launch 1 week before the competitor with an MVP marketing package',
                        'label_ar': 'سرّع الإطلاق ليكون قبل المنافس بأسبوع مع حزمة تسويق أساسية',
                        'description': 'First-mover advantage. Risk: unpolished launch may damage perception.',
                    },
                    {
                        'id': 'hold_date',
                        'label': 'Hold the original date and differentiate on quality and completeness',
                        'label_ar': 'التزم بالتاريخ الأصلي وتميّز بالجودة والاكتمال',
                        'description': 'Balanced approach. The competitor launches first but you launch better.',
                    },
                    {
                        'id': 'soft_launch',
                        'label': 'Do a quiet soft launch to beta customers now, full launch on the original date',
                        'label_ar': 'أطلق إطلاقاً تجريبياً هادئاً لعملاء البيتا الآن وإطلاقاً كاملاً بالتاريخ الأصلي',
                        'description': 'Get real usage data and testimonials before the public launch. Low-risk.',
                    },
                ],
                'transitions': {
                    'accelerate': 'go_to_market_investigation',
                    'hold_date': 'go_to_market_investigation',
                    'soft_launch': 'go_to_market_investigation',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'go_to_market_investigation',
                'title': 'Go-to-Market Investigation',
                'title_ar': 'التحقيق في استراتيجية الذهاب للسوق',
                'order': 1,
                'narrative_prompt': (
                    'You investigate the competitive landscape more deeply. The competitor\'s feature '
                    'is priced at $99/month and targets mid-market companies. Your feature is more '
                    'powerful but you have not finalized pricing. Internal data shows your existing '
                    'customers would pay $150/month, but new customer acquisition at that price point '
                    'is uncertain. The product team wants premium pricing; the sales team wants aggressive '
                    'penetration pricing to win market share.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'value_pricing',
                        'label': 'Price at $149/month, positioned as the premium alternative with superior capabilities',
                        'label_ar': 'سعّر بـ149$/شهر كبديل متميز بقدرات فائقة',
                        'description': 'Higher revenue per customer. Risk: hard to compete on price if features converge.',
                    },
                    {
                        'id': 'match_pricing',
                        'label': 'Match at $99/month to remove price as a differentiator and compete on features',
                        'label_ar': 'طابق بـ99$/شهر لإزالة السعر كعامل تمييز والمنافسة على الميزات',
                        'description': 'Removes a sales objection. Sacrifices margin but maximizes adoption.',
                    },
                    {
                        'id': 'tiered_pricing',
                        'label': 'Launch a three-tier model: Free trial, $79 Starter, $179 Pro with advanced AI',
                        'label_ar': 'أطلق نموذج ثلاث طبقات: تجربة مجانية و79$ مبتدئ و179$ محترف مع ذكاء اصطناعي متقدم',
                        'description': 'Captures both price-sensitive and premium segments. More complex to sell.',
                    },
                ],
                'transitions': {
                    'value_pricing': 'launch_execution_decision',
                    'match_pricing': 'launch_execution_decision',
                    'tiered_pricing': 'launch_execution_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'launch_execution_decision',
                'title': 'Launch Execution Decision',
                'title_ar': 'قرار تنفيذ الإطلاق',
                'order': 2,
                'narrative_prompt': (
                    'Launch week arrives. The marketing site is ready, sales training is complete, '
                    'and beta customers gave positive feedback. But a critical bug surfaced in the '
                    'AI model — it produces inaccurate results for datasets with more than 100K rows, '
                    'which affects about 15% of potential customers. The engineering team says a fix '
                    'needs 5 more days. The press embargo lifts in 48 hours.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'launch_with_limit',
                        'label': 'Launch on schedule with a documented 100K row limit; fix in a fast-follow update',
                        'label_ar': 'أطلق في الموعد مع حد 100 ألف صف موثّق وأصلح في تحديث لاحق سريع',
                        'description': 'Keeps the timeline. Transparent about the limitation. 85% of users unaffected.',
                    },
                    {
                        'id': 'delay_five_days',
                        'label': 'Delay launch 5 days to ship the fix; notify press of the schedule change',
                        'label_ar': 'أخّر الإطلاق 5 أيام لإصلاح الخلل وأبلغ الصحافة بتغيير الجدول',
                        'description': 'Ship it right. Risk: competitor gets 5 more days of unchallenged market presence.',
                    },
                    {
                        'id': 'staged_rollout',
                        'label': 'Launch to small-dataset customers first, expand to large-dataset customers after the fix',
                        'label_ar': 'أطلق لعملاء البيانات الصغيرة أولاً ثم وسّع لعملاء البيانات الكبيرة بعد الإصلاح',
                        'description': 'Controlled rollout reduces risk. Creates two launch moments for PR.',
                    },
                ],
                'transitions': {
                    'launch_with_limit': 'post_launch_execution',
                    'delay_five_days': 'post_launch_execution',
                    'staged_rollout': 'post_launch_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'post_launch_execution',
                'title': 'Post-Launch Execution',
                'title_ar': 'تنفيذ ما بعد الإطلاق',
                'order': 3,
                'narrative_prompt': (
                    'Launch day metrics: 2,400 sign-ups for the free trial, 180 media mentions, '
                    'and 12 inbound enterprise demo requests. But social media sentiment is mixed — '
                    'some power users found the row limitation and are vocal about it. A tech journalist '
                    'published a comparison saying "Feature X is promising but not ready for enterprise." '
                    'The sales team is nervous about the enterprise deals.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'rapid_response',
                        'label': 'Publish a transparent roadmap post acknowledging the limitation and showing the fix timeline',
                        'label_ar': 'انشر منشور خريطة طريق شفاف يعترف بالقيد ويظهر جدول الإصلاح',
                        'description': 'Transparency builds trust. Shows the team is responsive and customer-focused.',
                    },
                    {
                        'id': 'enterprise_fast_track',
                        'label': 'Offer enterprise prospects a private beta with the fix already applied',
                        'label_ar': 'قدّم لعملاء المؤسسات بيتا خاصة مع الإصلاح مطبقاً مسبقاً',
                        'description': 'Protect the high-value deals. Risk: creates a two-tier product experience.',
                    },
                    {
                        'id': 'influencer_outreach',
                        'label': 'Reach out to the journalist for an updated review once the fix ships',
                        'label_ar': 'تواصل مع الصحفي لمراجعة محدثة بمجرد شحن الإصلاح',
                        'description': 'Control the narrative. The updated review could reverse the perception.',
                    },
                ],
                'transitions': {
                    'rapid_response': 'launch_outcome',
                    'enterprise_fast_track': 'launch_outcome',
                    'influencer_outreach': 'launch_outcome',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'launch_outcome',
                'title': 'Launch Outcome',
                'title_ar': 'نتائج الإطلاق',
                'order': 4,
                'narrative_prompt': (
                    'One month post-launch: 8,200 trial sign-ups (target was 5,000), 340 paying customers, '
                    'and 3 enterprise contracts signed. The competitor\'s launch got less traction despite '
                    'being first — analysts credit your stronger product positioning. The board wants to '
                    'understand what worked, what did not, and the plan for scaling.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'growth_playbook',
                        'label': 'Create a repeatable launch playbook documenting every step for future product launches',
                        'label_ar': 'أنشئ دليل إطلاق قابلاً للتكرار يوثق كل خطوة لإطلاقات المنتجات المستقبلية',
                        'description': 'Institutional knowledge. The next launch will be smoother and faster.',
                    },
                    {
                        'id': 'double_down',
                        'label': 'Propose doubling the marketing budget for Q2 based on the proven CAC and LTV ratios',
                        'label_ar': 'اقترح مضاعفة ميزانية التسويق للربع الثاني بناءً على نسب التكلفة والقيمة المثبتة',
                        'description': 'Scale what works. Risk: doubling spend may not double results.',
                    },
                    {
                        'id': 'product_led',
                        'label': 'Shift to product-led growth: invest in self-serve onboarding and viral sharing features',
                        'label_ar': 'انتقل لنمو قائم على المنتج: استثمر في تسجيل دخول ذاتي وميزات مشاركة فيروسية',
                        'description': 'Reduce CAC over time. Slower ramp but more sustainable growth engine.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # mission-social-media-campaign
    # ------------------------------------------------------------------
    def _mission_social_media_campaign(self):
        return [
            {
                'phase_id': 'brief_intake',
                'title': 'Brief Intake',
                'title_ar': 'استلام الموجز',
                'order': 0,
                'narrative_prompt': (
                    'A direct-to-consumer skincare brand wants to launch a social media campaign for '
                    'their new product line targeting Gen Z consumers (ages 18-25). Budget is $45K for '
                    '6 weeks. The brand has 28K Instagram followers and 5K TikTok followers. Their '
                    'previous campaigns relied on polished studio content that performed below industry '
                    'benchmarks. The founder insists on "viral content" but has no UGC strategy.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'ugc_first',
                        'label': 'Pitch a UGC-first strategy: recruit 20 micro-influencers for authentic content',
                        'label_ar': 'اقترح استراتيجية محتوى المستخدمين أولاً: وظّف 20 مؤثراً صغيراً لمحتوى أصيل',
                        'description': 'Authentic content resonates with Gen Z. Lower production cost, higher engagement.',
                    },
                    {
                        'id': 'tiktok_native',
                        'label': 'Go TikTok-native: create trend-jacking content and launch a branded hashtag challenge',
                        'label_ar': 'انطلق بأسلوب تيك توك أصلي: أنشئ محتوى يركب الترندات وأطلق تحدي هاشتاج',
                        'description': 'Maximum Gen Z reach on TikTok. High variance — could go viral or flop.',
                    },
                    {
                        'id': 'multi_platform',
                        'label': 'Build a multi-platform strategy: TikTok for awareness, Instagram for conversion, YouTube for education',
                        'label_ar': 'ابنِ استراتيجية متعددة المنصات: تيك توك للوعي وإنستغرام للتحويل ويوتيوب للتعليم',
                        'description': 'Covers the full funnel. Risk: $45K spread thin across 3 platforms.',
                    },
                ],
                'transitions': {
                    'ugc_first': 'content_investigation',
                    'tiktok_native': 'content_investigation',
                    'multi_platform': 'content_investigation',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'content_investigation',
                'title': 'Content & Audience Investigation',
                'title_ar': 'التحقيق في المحتوى والجمهور',
                'order': 1,
                'narrative_prompt': (
                    'Audience research reveals: Gen Z skincare consumers trust "skinfluencers" who show '
                    'real routines over polished ads. Top-performing content in the niche features '
                    'before/after transformations, ingredient education, and "get ready with me" formats. '
                    'The brand\'s current content library is 90% studio shots that feel "too corporate." '
                    'You need to bridge the gap between the founder\'s aesthetic vision and what actually '
                    'performs on social.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'creator_program',
                        'label': 'Build a creator program: send free product to 50 creators with loose creative briefs',
                        'label_ar': 'ابنِ برنامج صناع محتوى: أرسل منتجاً مجانياً لـ50 صانعاً مع ملخصات إبداعية مرنة',
                        'description': 'Volume approach — some content will hit, most will not. Authentic by nature.',
                    },
                    {
                        'id': 'hybrid_content',
                        'label': 'Produce hybrid content: brand-directed concepts filmed in UGC style',
                        'label_ar': 'أنتج محتوى هجيناً: مفاهيم موجهة من العلامة مصورة بأسلوب المستخدمين',
                        'description': 'Controlled quality with authentic feel. Satisfies the founder and the algorithm.',
                    },
                    {
                        'id': 'founder_led',
                        'label': 'Make the founder the face: daily stories showing the product development journey',
                        'label_ar': 'اجعل المؤسس الوجه: قصص يومية تُظهر رحلة تطوير المنتج',
                        'description': 'Founder-led brands perform well with Gen Z authenticity expectations.',
                    },
                ],
                'transitions': {
                    'creator_program': 'campaign_decision',
                    'hybrid_content': 'campaign_decision',
                    'founder_led': 'campaign_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'campaign_decision',
                'title': 'Campaign Launch Decision',
                'title_ar': 'قرار إطلاق الحملة',
                'order': 2,
                'narrative_prompt': (
                    'Week 1 content is ready. The first batch of creator content came in: 3 videos '
                    'are excellent (authentic, engaging, on-brand), 5 are mediocre, and 2 are unusable '
                    '(wrong messaging). The best-performing creator has only 8K followers but their '
                    'test post got 340K views organically. Do you amplify organically or put paid '
                    'spend behind the winners?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'boost_winners',
                        'label': 'Put 60% of paid budget behind the top 3 creator videos as Spark Ads',
                        'label_ar': 'ضع 60% من الميزانية المدفوعة خلف أفضل 3 فيديوهات كإعلانات Spark',
                        'description': 'Amplify proven content. Spark Ads keep the organic feel while scaling reach.',
                    },
                    {
                        'id': 'organic_first',
                        'label': 'Let winning content run organically for 72 hours to build social proof before boosting',
                        'label_ar': 'دع المحتوى الفائز يعمل عضوياً لـ72 ساعة لبناء إثبات اجتماعي قبل التعزيز',
                        'description': 'Organic engagement signals boost paid performance. Patient but strategic.',
                    },
                    {
                        'id': 'scale_creator',
                        'label': 'Sign the 8K-follower creator to an exclusive 6-week partnership and build a content series',
                        'label_ar': 'وقّع مع صانع الـ8 آلاف متابع شراكة حصرية لـ6 أسابيع وابنِ سلسلة محتوى',
                        'description': 'Bet on the breakout creator. Risk: single point of failure if they underperform.',
                    },
                ],
                'transitions': {
                    'boost_winners': 'crisis_execution',
                    'organic_first': 'crisis_execution',
                    'scale_creator': 'crisis_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'crisis_execution',
                'title': 'Crisis Execution',
                'title_ar': 'تنفيذ إدارة الأزمة',
                'order': 3,
                'narrative_prompt': (
                    'Week 3 crisis: one of the paid creators posted a competitor\'s product in their '
                    'personal story, and followers are calling out the "inauthenticity." Meanwhile, '
                    'a viral TikTok from an unrelated user claims the product caused a skin reaction '
                    '(unverified, likely fake). The video has 800K views and growing. Comments on the '
                    'brand\'s posts are filling with "is this safe?" questions.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'transparent_response',
                        'label': 'Post a rapid video response with ingredient safety data and dermatologist endorsement',
                        'label_ar': 'انشر فيديو استجابة سريعة مع بيانات سلامة المكونات وتأييد طبيب جلدية',
                        'description': 'Fight misinformation with facts. Professional and calm. Shows the brand cares.',
                    },
                    {
                        'id': 'community_defense',
                        'label': 'Mobilize existing happy customers to share their positive experiences organically',
                        'label_ar': 'حشد العملاء السعداء الحاليين لمشاركة تجاربهم الإيجابية عضوياً',
                        'description': 'Peer voices are more credible than brand statements. Takes time to coordinate.',
                    },
                    {
                        'id': 'legal_and_report',
                        'label': 'Report the fake claim to the platform and have legal send a cease-and-desist',
                        'label_ar': 'أبلغ المنصة عن الادعاء الكاذب واجعل القانونية ترسل إنذاراً بالتوقف',
                        'description': 'Removes the source. Risk: Streisand effect if the takedown itself goes viral.',
                    },
                ],
                'transitions': {
                    'transparent_response': 'campaign_outcome',
                    'community_defense': 'campaign_outcome',
                    'legal_and_report': 'campaign_outcome',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'campaign_outcome',
                'title': 'Campaign Outcome',
                'title_ar': 'نتائج الحملة',
                'order': 4,
                'narrative_prompt': (
                    'Week 6 results: TikTok followers grew from 5K to 47K. Instagram grew from 28K to '
                    '39K. Total impressions: 12.4M. Website traffic from social: +340%. Sales attributed '
                    'to the campaign: $128K (2.8x ROAS). The crisis was contained — the dermatologist '
                    'video got 1.2M views and became the brand\'s top-performing content ever. The founder '
                    'wants to scale the model.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'always_on',
                        'label': 'Propose an always-on creator program with monthly cohorts replacing campaign bursts',
                        'label_ar': 'اقترح برنامج صناع محتوى دائم بمجموعات شهرية بدلاً من حملات متقطعة',
                        'description': 'Consistent content pipeline. Higher ongoing cost but steadier growth.',
                    },
                    {
                        'id': 'community_building',
                        'label': 'Shift from campaign thinking to community building: launch a private skincare community',
                        'label_ar': 'انتقل من تفكير الحملات لبناء المجتمع: أطلق مجتمع عناية بالبشرة خاصاً',
                        'description': 'Long-term brand loyalty engine. Lower direct ROAS but higher LTV.',
                    },
                    {
                        'id': 'scale_paid',
                        'label': 'Triple the paid budget and replicate the UGC + Spark Ads formula across new product lines',
                        'label_ar': 'ضاعف الميزانية المدفوعة ثلاثاً وكرر صيغة المحتوى + إعلانات Spark عبر خطوط إنتاج جديدة',
                        'description': 'Aggressive growth. Risk: creative fatigue and rising CPMs.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # case-study-market-entry
    # ------------------------------------------------------------------
    def _case_study_market_entry(self):
        return [
            {
                'phase_id': 'market_situation',
                'title': 'Market Situation Analysis',
                'title_ar': 'تحليل وضع السوق',
                'order': 0,
                'narrative_prompt': (
                    'A European fintech company with 2 million users wants to enter the Middle East '
                    'market, starting with Saudi Arabia and the UAE. Their product is a digital payments '
                    'app competing with established local players. The region has high smartphone '
                    'penetration (98%) but strong regulatory requirements including local data residency '
                    'and central bank licensing. You are the strategy consultant advising on entry approach.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'greenfield',
                        'label': 'Recommend a greenfield launch: build local operations from scratch with a dedicated team',
                        'label_ar': 'أوصِ بإطلاق مباشر: ابنِ عمليات محلية من الصفر بفريق مخصص',
                        'description': 'Full control over brand and product. Slow: 12-18 months to launch. High cost.',
                    },
                    {
                        'id': 'partnership',
                        'label': 'Enter through a partnership with a local bank that has existing licenses and infrastructure',
                        'label_ar': 'ادخل عبر شراكة مع بنك محلي لديه تراخيص وبنية تحتية قائمة',
                        'description': 'Fast regulatory path. Risk: dependence on partner and shared economics.',
                    },
                    {
                        'id': 'acquisition',
                        'label': 'Acquire a small local fintech that already has the license and a user base',
                        'label_ar': 'استحوذ على شركة تقنية مالية محلية صغيرة لديها الترخيص وقاعدة مستخدمين',
                        'description': 'Instant market presence. Expensive and integration risks are significant.',
                    },
                ],
                'transitions': {
                    'greenfield': 'deep_investigation',
                    'partnership': 'deep_investigation',
                    'acquisition': 'deep_investigation',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'deep_investigation',
                'title': 'Deep Market Investigation',
                'title_ar': 'تحقيق عميق في السوق',
                'order': 1,
                'narrative_prompt': (
                    'Your investigation reveals critical findings: (1) The Saudi market has 3 dominant '
                    'payment apps with 80% market share. (2) UAE is more fragmented with room for new '
                    'entrants. (3) Both markets require Arabic-first UX — the company\'s app is English-only. '
                    '(4) Local data residency means building a regional data center or partnering with a '
                    'cloud provider with in-country presence. (5) The regulatory approval process takes '
                    '6-9 months minimum. Which market do you prioritize?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'uae_first',
                        'label': 'Launch in the UAE first — less concentrated market, more expat population comfortable with English',
                        'label_ar': 'أطلق في الإمارات أولاً — سوق أقل تركزاً وسكان أجانب أكثر راحة بالإنجليزية',
                        'description': 'Lower barrier to entry. Can use UAE as a beachhead before expanding to Saudi.',
                    },
                    {
                        'id': 'saudi_first',
                        'label': 'Go directly to Saudi Arabia — larger market, higher long-term revenue potential',
                        'label_ar': 'توجّه مباشرة للسعودية — سوق أكبر وإمكانات إيرادات طويلة المدى أعلى',
                        'description': 'Bigger prize. Harder entry but Vision 2030 is creating fintech-friendly policies.',
                    },
                    {
                        'id': 'simultaneous',
                        'label': 'Enter both simultaneously with a unified GCC strategy and shared infrastructure',
                        'label_ar': 'ادخل كليهما معاً باستراتيجية خليجية موحدة وبنية تحتية مشتركة',
                        'description': 'Maximizes speed to market. Risk: spreading resources too thin.',
                    },
                ],
                'transitions': {
                    'uae_first': 'strategy_decision',
                    'saudi_first': 'strategy_decision',
                    'simultaneous': 'strategy_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'strategy_decision',
                'title': 'Localization Strategy Decision',
                'title_ar': 'قرار استراتيجية التوطين',
                'order': 2,
                'narrative_prompt': (
                    'The board approves the market entry. Now you need to decide the localization depth. '
                    'Simply translating the app to Arabic is insufficient — payment habits, trust signals, '
                    'and user expectations differ fundamentally. Local competitors offer features like '
                    'salary advance (common in GCC), bill splitting for group dining, and integration with '
                    'government services (Absher in Saudi, UAE Pass). How deep do you localize?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'deep_localization',
                        'label': 'Full cultural localization: rebuild the UX for Arabic, add local payment features, integrate with government IDs',
                        'label_ar': 'توطين ثقافي كامل: أعد بناء تجربة المستخدم بالعربية وأضف ميزات دفع محلية ودمج مع الهوية الحكومية',
                        'description': 'Best product-market fit. Expensive: 6+ months of development.',
                    },
                    {
                        'id': 'progressive_localization',
                        'label': 'Launch with Arabic translation and basic features; add local features based on user feedback',
                        'label_ar': 'أطلق بترجمة عربية وميزات أساسية ثم أضف ميزات محلية بناءً على ملاحظات المستخدمين',
                        'description': 'Faster time to market. Data-driven feature additions. Risk: first impression matters.',
                    },
                    {
                        'id': 'dual_track',
                        'label': 'Target the expat segment first with the current English app; build the Arabic version in parallel',
                        'label_ar': 'استهدف شريحة المغتربين أولاً بالتطبيق الإنجليزي الحالي وابنِ النسخة العربية بالتوازي',
                        'description': 'Quick revenue from expats. Builds local data while the Arabic version develops.',
                    },
                ],
                'transitions': {
                    'deep_localization': 'execution_phase',
                    'progressive_localization': 'execution_phase',
                    'dual_track': 'execution_phase',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'execution_phase',
                'title': 'Market Entry Execution',
                'title_ar': 'تنفيذ دخول السوق',
                'order': 3,
                'narrative_prompt': (
                    'Six months into execution: regulatory license approved, local team of 15 hired, '
                    'and the Arabic app is in beta. But an unexpected challenge emerges: the local payment '
                    'network has integration requirements that force a redesign of the transaction processing '
                    'layer. This will delay launch by 2 months. Meanwhile, a well-funded local competitor '
                    'just raised $50M and is aggressively offering cashback promotions.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'accept_delay',
                        'label': 'Accept the 2-month delay and launch with full payment network integration',
                        'label_ar': 'اقبل التأخير شهرين وأطلق بتكامل كامل مع شبكة الدفع',
                        'description': 'Complete product at launch. The competitor gains ground but you launch right.',
                    },
                    {
                        'id': 'partial_launch',
                        'label': 'Launch with card payments only and add local network support post-launch',
                        'label_ar': 'أطلق بمدفوعات البطاقات فقط وأضف دعم الشبكة المحلية بعد الإطلاق',
                        'description': 'Get to market faster. Limited functionality may frustrate users.',
                    },
                    {
                        'id': 'counter_promotion',
                        'label': 'Match the competitor cashback with a sign-up bonus funded by a strategic investor',
                        'label_ar': 'طابق عرض المنافس بمكافأة تسجيل ممولة من مستثمر استراتيجي',
                        'description': 'Aggressive market entry. Burns cash but builds user base quickly.',
                    },
                ],
                'transitions': {
                    'accept_delay': 'market_outcome',
                    'partial_launch': 'market_outcome',
                    'counter_promotion': 'market_outcome',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'market_outcome',
                'title': 'Market Entry Outcome',
                'title_ar': 'نتائج دخول السوق',
                'order': 4,
                'narrative_prompt': (
                    'One year post-entry: 85K users in the UAE (target was 100K), 4.2-star app rating, '
                    'and the local team has grown to 35 people. Revenue is at 60% of projections — the '
                    'cashback war with the competitor hurt margins. However, user retention is the highest '
                    'in the market (72% 30-day retention vs industry average of 45%). The board wants to '
                    'decide: double down on the current market or expand to Saudi Arabia as planned?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'consolidate',
                        'label': 'Consolidate the UAE position first — reach profitability before expanding',
                        'label_ar': 'عزز موقف الإمارات أولاً — حقق الربحية قبل التوسع',
                        'description': 'Proves the model works. Slower but financially disciplined.',
                    },
                    {
                        'id': 'expand_now',
                        'label': 'Expand to Saudi now — use the UAE learnings to accelerate the Saudi launch',
                        'label_ar': 'توسّع للسعودية الآن — استخدم دروس الإمارات لتسريع إطلاق السعودية',
                        'description': 'Aggressive growth. 72% retention proves product-market fit — scale it.',
                    },
                    {
                        'id': 'raise_and_expand',
                        'label': 'Raise a regional funding round to finance simultaneous UAE growth and Saudi launch',
                        'label_ar': 'اجمع جولة تمويل إقليمية لتمويل نمو الإمارات وإطلاق السعودية معاً',
                        'description': 'Capital-intensive approach. Strong retention metrics make fundraising feasible.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # case-study-merger-analysis
    # ------------------------------------------------------------------
    def _case_study_merger_analysis(self):
        return [
            {
                'phase_id': 'deal_situation',
                'title': 'Deal Situation Overview',
                'title_ar': 'نظرة عامة على وضع الصفقة',
                'order': 0,
                'narrative_prompt': (
                    'A mid-size e-commerce company (500 employees, $80M annual revenue) is considering '
                    'acquiring a logistics startup (120 employees, $15M revenue) to vertically integrate '
                    'its delivery operations. Currently the company spends $22M annually on third-party '
                    'logistics. The acquisition price is $45M. The CEO believes bringing logistics in-house '
                    'will save money and improve delivery speed. You are the analyst evaluating the deal.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'financial_model',
                        'label': 'Build a DCF model comparing acquisition cost vs continued outsourcing over 5 years',
                        'label_ar': 'ابنِ نموذج تدفقات نقدية مخصومة يقارن تكلفة الاستحواذ مع الاستعانة بمصادر خارجية لـ5 سنوات',
                        'description': 'Rigorous financial comparison. The $45M price vs $22M/year savings math seems simple but is not.',
                    },
                    {
                        'id': 'strategic_fit',
                        'label': 'Assess strategic fit: does owning logistics create competitive advantages beyond cost savings?',
                        'label_ar': 'قيّم التوافق الاستراتيجي: هل يخلق امتلاك اللوجستيات مزايا تنافسية تتجاوز توفير التكاليف؟',
                        'description': 'Amazon owns logistics for strategic reasons, not just cost. Does this apply here?',
                    },
                    {
                        'id': 'risk_assessment',
                        'label': 'Start with a risk assessment: integration risks, culture clash, operational complexity',
                        'label_ar': 'ابدأ بتقييم المخاطر: مخاطر الدمج وصدام الثقافات والتعقيد التشغيلي',
                        'description': '70% of acquisitions fail to deliver expected value. Understand why before modeling.',
                    },
                ],
                'transitions': {
                    'financial_model': 'due_diligence',
                    'strategic_fit': 'due_diligence',
                    'risk_assessment': 'due_diligence',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'due_diligence',
                'title': 'Due Diligence Deep Dive',
                'title_ar': 'العناية الواجبة المعمقة',
                'order': 1,
                'narrative_prompt': (
                    'Due diligence reveals surprises: (1) The logistics startup\'s fleet of 200 vehicles '
                    'is leased, not owned — lease payments are $3.2M/year with 3 years remaining. '
                    '(2) Their top 3 engineers (who built the route optimization AI) have retention clauses '
                    'that expire 6 months post-acquisition. (3) 40% of their revenue comes from one '
                    'client that is a direct competitor to your company. (4) Their tech stack is a monolith '
                    'that would need $5M+ to modernize for your scale.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'renegotiate',
                        'label': 'Use the findings to renegotiate: reduce the offer to $32M citing hidden liabilities',
                        'label_ar': 'استخدم النتائج لإعادة التفاوض: خفّض العرض إلى 32 مليون دولار بسبب الالتزامات المخفية',
                        'description': 'Fair adjustment. Risk: the seller may walk away or find another buyer.',
                    },
                    {
                        'id': 'restructure_deal',
                        'label': 'Restructure as an earn-out: $30M upfront + $15M over 3 years tied to retention and performance',
                        'label_ar': 'أعد هيكلة كصفقة مشروطة: 30 مليون مقدماً + 15 مليون على 3 سنوات مرتبطة بالأداء',
                        'description': 'Aligns incentives. Key engineers stay motivated. Seller shares the integration risk.',
                    },
                    {
                        'id': 'walk_away',
                        'label': 'Recommend walking away — build logistics capabilities organically instead',
                        'label_ar': 'أوصِ بالانسحاب — ابنِ القدرات اللوجستية عضوياً بدلاً من ذلك',
                        'description': 'Avoids acquisition risks entirely. Slower but cheaper if executed well.',
                    },
                ],
                'transitions': {
                    'renegotiate': 'integration_decision',
                    'restructure_deal': 'integration_decision',
                    'walk_away': 'integration_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'integration_decision',
                'title': 'Integration Planning Decision',
                'title_ar': 'قرار التخطيط للدمج',
                'order': 2,
                'narrative_prompt': (
                    'The deal closes at $35M with an earn-out structure. Now comes the hardest part: '
                    'integration. The e-commerce company runs on modern microservices while the logistics '
                    'startup uses a PHP monolith. The cultures are starkly different — the startup is '
                    'scrappy and fast-moving while the parent company has formal processes. The competing '
                    'client that represents 40% of the startup\'s revenue must be transitioned off within '
                    '12 months per the deal terms.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'big_bang',
                        'label': 'Full integration: migrate the logistics system to your microservices platform in one push',
                        'label_ar': 'دمج كامل: انقل نظام اللوجستيات لمنصة خدماتك المصغرة دفعة واحدة',
                        'description': 'Clean architecture. Very risky — big-bang migrations fail frequently.',
                    },
                    {
                        'id': 'strangler_fig',
                        'label': 'Strangler fig pattern: gradually replace monolith components while keeping it running',
                        'label_ar': 'نمط الخنق التدريجي: استبدل مكونات الهيكل الأحادي تدريجياً مع إبقائه يعمل',
                        'description': 'Lower risk. Takes 18+ months but maintains service continuity.',
                    },
                    {
                        'id': 'parallel_run',
                        'label': 'Run both systems in parallel: use the startup for last-mile, keep 3PL for overflow',
                        'label_ar': 'شغّل النظامين بالتوازي: استخدم الشركة الناشئة للتوصيل الأخير واحتفظ بالطرف الثالث للفائض',
                        'description': 'Gradual transition reduces risk. Higher operational cost during the overlap.',
                    },
                ],
                'transitions': {
                    'big_bang': 'execution_challenges',
                    'strangler_fig': 'execution_challenges',
                    'parallel_run': 'execution_challenges',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'execution_challenges',
                'title': 'Execution Challenges',
                'title_ar': 'تحديات التنفيذ',
                'order': 3,
                'narrative_prompt': (
                    'Six months into integration: one of the three key engineers left despite the retention '
                    'clause (they returned the bonus). The competitor client transitioned 60% of their '
                    'volume off but the remaining 40% generates $2.4M in revenue that your company now '
                    'depends on. The tech migration is 40% complete and delivery times have improved '
                    '15% for orders using the in-house system. The CEO is impatient with the pace.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'accelerate_hiring',
                        'label': 'Backfill the departed engineer with two senior hires and accelerate the migration',
                        'label_ar': 'عوّض المهندس المغادر بتوظيف كبيرين وسرّع الترحيل',
                        'description': 'Maintains the timeline. New hires need ramp-up time and may not match domain expertise.',
                    },
                    {
                        'id': 'keep_competitor_client',
                        'label': 'Renegotiate with the competitor client: keep them at reduced terms as a revenue bridge',
                        'label_ar': 'أعد التفاوض مع عميل المنافس: احتفظ به بشروط مخفضة كجسر إيرادات',
                        'description': 'Pragmatic. Preserves revenue. Risk: conflict of interest complicates operations.',
                    },
                    {
                        'id': 'refocus_scope',
                        'label': 'Reduce integration scope: keep the route optimization AI and outsource everything else',
                        'label_ar': 'قلّص نطاق الدمج: احتفظ بذكاء تحسين المسارات وأسند كل شيء آخر للخارج',
                        'description': 'The AI was the real value. Extracting it is simpler than full integration.',
                    },
                ],
                'transitions': {
                    'accelerate_hiring': 'merger_outcome',
                    'keep_competitor_client': 'merger_outcome',
                    'refocus_scope': 'merger_outcome',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'merger_outcome',
                'title': 'Merger Outcome Assessment',
                'title_ar': 'تقييم نتائج الاندماج',
                'order': 4,
                'narrative_prompt': (
                    'Eighteen months post-acquisition: in-house delivery now handles 70% of orders '
                    '(target was 90%). Delivery speed improved 22%. Logistics costs dropped from $22M '
                    'to $16.5M — a $5.5M annual saving. However, the total investment including acquisition, '
                    'integration, and tech modernization reached $52M. At current savings rate, payback '
                    'period is 9.5 years. The board questions whether the acquisition created shareholder value.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'reframe_value',
                        'label': 'Reframe the analysis: include strategic value — delivery speed drives customer retention worth $8M/year',
                        'label_ar': 'أعد صياغة التحليل: أدرج القيمة الاستراتيجية — سرعة التوصيل تحفز احتفاظاً بالعملاء بقيمة 8 ملايين$/سنة',
                        'description': 'Correct framing — cost savings alone understate the value. Include revenue impact.',
                    },
                    {
                        'id': 'operational_audit',
                        'label': 'Commission an operational audit to find the remaining 30% efficiency gap',
                        'label_ar': 'كلّف بتدقيق تشغيلي لإيجاد فجوة الكفاءة المتبقية 30%',
                        'description': 'There is unrealized value. Achieving 90% in-house would improve the payback to 6 years.',
                    },
                    {
                        'id': 'lessons_learned',
                        'label': 'Present an honest lessons-learned: what the company would do differently in its next acquisition',
                        'label_ar': 'قدّم دروساً مستفادة صريحة: ما ستفعله الشركة بشكل مختلف في استحواذها القادم',
                        'description': 'Build institutional M&A knowledge. The next deal will be executed better.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]
