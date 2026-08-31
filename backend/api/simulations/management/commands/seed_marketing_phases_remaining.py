"""
Seed phases for 9 Marketing templates not covered by seed_marketing_phases.py.
Covers: multi-touch-attribution, retargeting-campaign-strategy, channel-mix-optimization,
content-strategy-planning, seo-content-optimization, viral-content-creation,
social-media-strategy, influencer-partnership-campaign, social-media-crisis-management.
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for remaining Marketing templates (9 templates, 45 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0

        templates_phases = {
            'multi-touch-attribution': self._multi_touch_attribution(),
            'retargeting-campaign-strategy': self._retargeting(),
            'channel-mix-optimization': self._channel_mix(),
            'content-strategy-planning': self._content_strategy(),
            'seo-content-optimization': self._seo_content(),
            'viral-content-creation': self._viral_content(),
            'social-media-strategy': self._social_media_strategy(),
            'influencer-partnership-campaign': self._influencer_partnership(),
            'social-media-crisis-management': self._crisis_management(),
        }

        for slug, phases_data in templates_phases.items():
            try:
                template = SimulationTemplate.objects.get(slug=slug)
            except SimulationTemplate.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'  Template "{slug}" not found — skipping'))
                continue
            existing = template.phases.count()
            if existing > 0:
                self.stdout.write(f'  "{slug}" already has {existing} phases — skipping')
                continue
            if dry_run:
                self.stdout.write(f'  [DRY RUN] Would create {len(phases_data)} phases for "{slug}"')
                total += len(phases_data)
                continue
            for pd in phases_data:
                pd['template'] = template
                SimulationPhase.objects.create(**pd)
            total += len(phases_data)
            self.stdout.write(self.style.SUCCESS(f'  Created {len(phases_data)} phases for "{template.title}"'))

        self.stdout.write(self.style.SUCCESS(f'\nDone! Total phases created: {total}'))

    def _multi_touch_attribution(self):
        return [
            {
                'phase_id': 'attribution_challenge', 'title': 'Attribution Model Selection',
                'title_ar': 'اختيار نموذج الإسناد', 'order': 0,
                'narrative_prompt': 'You are a marketing analyst at a D2C fashion brand. The CMO is frustrated: "We spend $120K/month across 6 channels but have no idea which ones actually drive sales." Current attribution is last-click, which gives all credit to branded search. Your job: recommend a better attribution model.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'linear', 'label': 'Linear attribution (equal credit)', 'label_ar': 'إسناد خطي (رصيد متساوٍ)', 'description': 'Simple and fair but treats all touchpoints equally'},
                    {'id': 'data_driven', 'label': 'Data-driven attribution (ML-based)', 'label_ar': 'إسناد مبني على البيانات (تعلم آلي)', 'description': 'Most accurate but needs significant conversion volume'},
                    {'id': 'position_based', 'label': 'Position-based (40/20/40 U-shape)', 'label_ar': 'مبني على الموقع (40/20/40)', 'description': 'Weights first and last touch, good compromise'},
                ],
                'transitions': {'linear': 'data_collection', 'data_driven': 'data_collection', 'position_based': 'data_collection'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'data_collection', 'title': 'Cross-Channel Data Integration',
                'title_ar': 'تكامل البيانات عبر القنوات', 'order': 1,
                'narrative_prompt': 'To build accurate attribution, you need unified tracking across channels. Currently: Google Analytics tracks web, Facebook has its own pixel, email uses UTM parameters, and offline events (pop-up shop) have no digital tracking. You need to connect these data sources into a single customer journey view.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'cdp', 'label': 'Implement a CDP (Segment/mParticle)', 'label_ar': 'تنفيذ منصة بيانات العملاء (Segment)', 'description': 'Unified identity resolution, expensive ($2K/month)'},
                    {'id': 'ga4_enhanced', 'label': 'GA4 with enhanced conversions + server-side tagging', 'label_ar': 'GA4 مع تحويلات محسنة + تتبع خادمي', 'description': 'Google-centric but covers most digital touchpoints'},
                    {'id': 'manual_merge', 'label': 'Manual data merge in BigQuery', 'label_ar': 'دمج يدوي في BigQuery', 'description': 'Most flexible, requires ongoing engineering effort'},
                ],
                'transitions': {'cdp': 'model_testing', 'ga4_enhanced': 'model_testing', 'manual_merge': 'model_testing'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'model_testing', 'title': 'Model Validation',
                'title_ar': 'التحقق من النموذج', 'order': 2,
                'narrative_prompt': 'Your attribution model is running. Initial results show social media contributes 35% of conversions (was 8% under last-click), while branded search drops from 52% to 18%. The paid search manager pushes back hard: "These numbers are wrong — I can see my campaigns converting." You need to validate the model.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'incrementality', 'label': 'Run incrementality tests (geo holdouts)', 'label_ar': 'تشغيل اختبارات التزايد (مناطق محجوبة)', 'description': 'Gold standard for causal proof, takes 4-6 weeks'},
                    {'id': 'mmm', 'label': 'Build a Marketing Mix Model for comparison', 'label_ar': 'بناء نموذج مزيج تسويقي للمقارنة', 'description': 'Top-down validation, needs 2+ years of data'},
                    {'id': 'ab_budget', 'label': 'A/B budget shift: move 20% from search to social for 2 weeks', 'label_ar': 'تحويل ميزانية A/B: انقل 20% من البحث للتواصل', 'description': 'Quick directional signal, risk of revenue dip'},
                ],
                'transitions': {'incrementality': 'budget_reallocation', 'mmm': 'budget_reallocation', 'ab_budget': 'budget_reallocation'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'budget_reallocation', 'title': 'Budget Reallocation',
                'title_ar': 'إعادة توزيع الميزانية', 'order': 3,
                'narrative_prompt': 'Validation confirms social is underinvested. You now recommend reallocating $30K from branded search to social and email. The CFO wants a projected ROI before approving. The paid search team is concerned about losing their budget.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'gradual', 'label': 'Gradual shift: move $10K/month over 3 months', 'label_ar': 'تحويل تدريجي: 10 آلاف/شهر على 3 أشهر', 'description': 'Low risk, slower to realize gains'},
                    {'id': 'aggressive', 'label': 'Full $30K shift immediately', 'label_ar': 'تحويل كامل 30 ألف فوراً', 'description': 'Faster ROI, higher risk if model is wrong'},
                    {'id': 'test_budget', 'label': 'Use incremental budget for test, don\'t cut search', 'label_ar': 'استخدم ميزانية إضافية للاختبار بدون خفض البحث', 'description': 'No political risk, needs CFO to approve extra spend'},
                ],
                'transitions': {'default': 'results_reporting'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'results_reporting', 'title': 'Results & Stakeholder Report',
                'title_ar': 'النتائج وتقرير أصحاب المصلحة', 'order': 4,
                'narrative_prompt': 'After 6 weeks, the new attribution-informed budget allocation shows a 22% improvement in overall ROAS. Social CPA decreased 35% with higher volume. Present the findings to leadership and recommend next steps for the attribution program.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'dashboard', 'label': 'Build a live attribution dashboard for the team', 'label_ar': 'بناء لوحة إسناد مباشرة للفريق', 'description': 'Ongoing visibility, self-serve insights'},
                    {'id': 'quarterly_reviews', 'label': 'Set quarterly model recalibration cadence', 'label_ar': 'جدولة إعادة معايرة ربع سنوية', 'description': 'Keeps model accurate as channels evolve'},
                    {'id': 'expand_offline', 'label': 'Expand to include offline touchpoints next', 'label_ar': 'التوسع ليشمل نقاط الاتصال غير المتصلة', 'description': 'Close the last attribution gap'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15, 'is_terminal': True,
            },
        ]

    def _retargeting(self):
        return [
            {
                'phase_id': 'audience_segmentation', 'title': 'Retargeting Audience Design',
                'title_ar': 'تصميم جمهور إعادة الاستهداف', 'order': 0,
                'narrative_prompt': 'You manage retargeting for an e-commerce store with 50K monthly visitors but only 2% conversion rate. The existing retargeting shows all visitors the same generic ad. You need to segment the audience for personalized retargeting. Available data: page views, cart activity, past purchases, time since last visit.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'funnel_based', 'label': 'Segment by funnel stage (viewed → carted → abandoned)', 'label_ar': 'تقسيم حسب مرحلة القمع (شاهد ← أضاف ← تخلى)', 'description': 'Different messages for different intent levels'},
                    {'id': 'recency', 'label': 'Segment by recency (1 day, 7 days, 30 days)', 'label_ar': 'تقسيم حسب الحداثة (يوم، 7 أيام، 30 يوماً)', 'description': 'Bid higher for recent visitors who are still deciding'},
                    {'id': 'value_based', 'label': 'Segment by predicted customer value (high/medium/low)', 'label_ar': 'تقسيم حسب قيمة العميل المتوقعة', 'description': 'Focus budget on high-value prospects'},
                ],
                'transitions': {'funnel_based': 'creative_strategy', 'recency': 'creative_strategy', 'value_based': 'creative_strategy'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'creative_strategy', 'title': 'Dynamic Creative Strategy',
                'title_ar': 'استراتيجية الإبداع الديناميكي', 'order': 1,
                'narrative_prompt': 'Audiences are segmented. Now design the creative approach. Cart abandoners need urgency; product viewers need social proof; past customers need cross-sell offers. You have the product catalog feed and can use dynamic product ads.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'dpa', 'label': 'Dynamic Product Ads showing exact viewed/carted items', 'label_ar': 'إعلانات منتجات ديناميكية تظهر المنتجات المشاهدة', 'description': 'Highly relevant but can feel creepy if overdone'},
                    {'id': 'sequential', 'label': 'Sequential storytelling: brand → product → offer', 'label_ar': 'سرد متسلسل: علامة تجارية ← منتج ← عرض', 'description': 'Build relationship before the ask'},
                    {'id': 'incentive_ladder', 'label': 'Escalating incentives: no discount → 10% → 20% over time', 'label_ar': 'حوافز متصاعدة: بدون خصم ← 10% ← 20%', 'description': 'Maximize margin first, discount only reluctant buyers'},
                ],
                'transitions': {'dpa': 'frequency_capping', 'sequential': 'frequency_capping', 'incentive_ladder': 'frequency_capping'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'frequency_capping', 'title': 'Frequency & Privacy Controls',
                'title_ar': 'التحكم في التكرار والخصوصية', 'order': 2,
                'narrative_prompt': 'Week 2: customer complaints arrive — "I already bought this and you keep showing me ads for it." Your post-purchase suppression isn\'t working, and some users see 15+ impressions/day. Also, iOS 14.5 opt-out rates mean your retargeting pool is shrinking 30% monthly.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'strict_cap', 'label': 'Cap at 3 impressions/day, suppress buyers for 14 days', 'label_ar': 'حد أقصى 3 ظهور/يوم، منع المشترين 14 يوماً', 'description': 'Respects user experience, reduces waste'},
                    {'id': 'server_side', 'label': 'Move to server-side tracking (Conversions API)', 'label_ar': 'التحول لتتبع الخادم (Conversions API)', 'description': 'Recovers lost signals from iOS opt-outs'},
                    {'id': 'first_party', 'label': 'Build first-party email/SMS retargeting as backup', 'label_ar': 'بناء إعادة استهداف بالبريد/الرسائل كبديل', 'description': 'Owned channel, no platform dependency'},
                ],
                'transitions': {'strict_cap': 'optimization', 'server_side': 'optimization', 'first_party': 'optimization'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'optimization', 'title': 'Performance Optimization',
                'title_ar': 'تحسين الأداء', 'order': 3,
                'narrative_prompt': 'After 4 weeks, retargeting ROAS is 5.2x (up from 2.8x). Cart abandonment recovery rate is 12% (up from 4%). But the CFO asks: "How much of this revenue would we have gotten anyway without retargeting?" You need to measure incrementality.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'ghost_ads', 'label': 'Ghost ads test: show PSAs to control group', 'label_ar': 'اختبار إعلانات شبحية: عرض إعلانات عامة للمجموعة الضابطة', 'description': 'Clean incrementality measurement, standard practice'},
                    {'id': 'holdout', 'label': 'Geographic holdout: suppress retargeting in one city', 'label_ar': 'حجب جغرافي: إيقاف إعادة الاستهداف في مدينة واحدة', 'description': 'Real-world test but lose revenue in holdout market'},
                    {'id': 'time_decay', 'label': 'Analyze conversion time delay with/without ad exposure', 'label_ar': 'تحليل تأخر التحويل مع/بدون عرض الإعلان', 'description': 'Quick analysis, less rigorous than experiments'},
                ],
                'transitions': {'default': 'final_report'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'final_report', 'title': 'Retargeting Program Review',
                'title_ar': 'مراجعة برنامج إعادة الاستهداف', 'order': 4,
                'narrative_prompt': 'Incrementality testing reveals true retargeting lift is 3.1x (not the reported 5.2x — some conversions were organic). Still strongly positive. Present the honest results and your plan for the next quarter.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'scale', 'label': 'Scale: increase retargeting budget by 40%', 'label_ar': 'توسيع: زيادة ميزانية إعادة الاستهداف 40%', 'description': 'Proven ROI justifies more spend'},
                    {'id': 'diversify', 'label': 'Diversify: add connected TV and podcast retargeting', 'label_ar': 'تنويع: إضافة إعادة استهداف تلفزيون وبودكاست', 'description': 'Reach users in new contexts'},
                    {'id': 'personalize', 'label': 'Deepen personalization with AI-generated creative', 'label_ar': 'تعميق التخصيص بإبداع مولد بالذكاء الاصطناعي', 'description': 'Better relevance at scale'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15, 'is_terminal': True,
            },
        ]

    def _channel_mix(self):
        return [
            {
                'phase_id': 'current_state', 'title': 'Channel Performance Audit',
                'title_ar': 'تدقيق أداء القنوات', 'order': 0,
                'narrative_prompt': 'You are the head of growth at a B2B SaaS company. Annual marketing budget: $960K across 8 channels. The board wants 30% more SQLs without increasing budget. You need to audit channel performance and find optimization opportunities. Current channels: Google Ads, LinkedIn Ads, content marketing, webinars, events, partner marketing, email, SEO.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'roi_analysis', 'label': 'Calculate ROI per channel using SQL attribution', 'label_ar': 'حساب عائد الاستثمار لكل قناة باستخدام إسناد SQL', 'description': 'Data-driven starting point'},
                    {'id': 'cac_analysis', 'label': 'Analyze CAC and payback period per channel', 'label_ar': 'تحليل تكلفة الاكتساب وفترة الاسترداد لكل قناة', 'description': 'Focus on unit economics, not just volume'},
                    {'id': 'pipeline_velocity', 'label': 'Map pipeline velocity: time from touch to SQL per channel', 'label_ar': 'رسم سرعة خط الأنابيب: الوقت من التواصل لـSQL لكل قناة', 'description': 'Speed matters as much as cost'},
                ],
                'transitions': {'roi_analysis': 'scenario_modeling', 'cac_analysis': 'scenario_modeling', 'pipeline_velocity': 'scenario_modeling'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'scenario_modeling', 'title': 'Budget Scenario Modeling',
                'title_ar': 'نمذجة سيناريوهات الميزانية', 'order': 1,
                'narrative_prompt': 'Your audit reveals: LinkedIn Ads have the lowest CAC ($180) but hit a ceiling at $15K/month. Google Ads scale but CAC rises steeply past $40K/month. Content marketing has the best long-term ROI but takes 6 months to show results. Events cost $100K but generate the highest deal sizes. Build 3 budget scenarios for the board.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'digital_heavy', 'label': 'Shift 60% to digital (LinkedIn + Google), cut events', 'label_ar': 'تحويل 60% للرقمي (LinkedIn + Google)، خفض الفعاليات', 'description': 'Optimizes for SQL volume and measurability'},
                    {'id': 'content_invest', 'label': 'Double content + SEO investment, reduce paid ads 30%', 'label_ar': 'مضاعفة المحتوى + SEO، خفض الإعلانات المدفوعة 30%', 'description': 'Long-term play for sustainable organic growth'},
                    {'id': 'balanced_optimize', 'label': 'Keep mix, optimize spend within each channel', 'label_ar': 'الحفاظ على المزيج، تحسين الإنفاق داخل كل قناة', 'description': 'Lower risk, incremental improvement'},
                ],
                'transitions': {'digital_heavy': 'stakeholder_alignment', 'content_invest': 'stakeholder_alignment', 'balanced_optimize': 'stakeholder_alignment'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'stakeholder_alignment', 'title': 'Stakeholder Buy-in',
                'title_ar': 'موافقة أصحاب المصلحة', 'order': 2,
                'narrative_prompt': 'Your recommended scenario faces resistance. The VP of Sales insists events are "where deals happen" and refuses to cut them. The product marketing team owns content and won\'t share budget control. The CEO wants results this quarter, not in 6 months. Navigate the politics.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'data_presentation', 'label': 'Present the data: let numbers make the case', 'label_ar': 'قدم البيانات: دع الأرقام تتحدث', 'description': 'Objective approach but may not overcome emotions'},
                    {'id': 'pilot_program', 'label': 'Propose a 90-day pilot with clear success metrics', 'label_ar': 'اقترح تجربة 90 يوماً بمقاييس نجاح واضحة', 'description': 'Low-risk proof of concept, easier to approve'},
                    {'id': 'shared_goals', 'label': 'Align on shared SQL target, let teams choose tactics', 'label_ar': 'التوافق على هدف SQL مشترك، دع الفرق تختار التكتيكات', 'description': 'Autonomy + accountability, builds trust'},
                ],
                'transitions': {'data_presentation': 'execution', 'pilot_program': 'execution', 'shared_goals': 'execution'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'execution', 'title': 'Channel Mix Execution',
                'title_ar': 'تنفيذ مزيج القنوات', 'order': 3,
                'narrative_prompt': 'The board approves a modified plan. Month 2: LinkedIn CPCs rise 25% due to new competitors, content traffic grows 15% but conversions lag, and a surprise: partner marketing generates 3x more SQLs after you increased co-marketing budget. How do you adjust mid-quarter?',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'double_partner', 'label': 'Double down on partner marketing immediately', 'label_ar': 'مضاعفة التسويق بالشراكة فوراً', 'description': 'Ride the momentum of what\'s working'},
                    {'id': 'linkedin_optimize', 'label': 'Optimize LinkedIn: tighter audiences, lower bids', 'label_ar': 'تحسين LinkedIn: جمهور أضيق، مزايدات أقل', 'description': 'Fix the problem channel before abandoning it'},
                    {'id': 'content_conversion', 'label': 'Add conversion optimization to content (CTAs, gated assets)', 'label_ar': 'إضافة تحسين التحويل للمحتوى (CTAs، محتوى مقيد)', 'description': 'Traffic is there — just need to convert it'},
                ],
                'transitions': {'default': 'quarterly_review'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'quarterly_review', 'title': 'Quarterly Channel Review',
                'title_ar': 'مراجعة ربع سنوية للقنوات', 'order': 4,
                'narrative_prompt': 'End of quarter: SQLs increased 24% (target was 30%). The new mix outperformed the old mix per dollar but fell short of the aggressive target. The board asks what you learned and what changes you recommend for Q2.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'iterate', 'label': 'Iterate: refine the same strategy, expect compounding gains', 'label_ar': 'التكرار: صقل نفس الاستراتيجية، توقع مكاسب متراكمة', 'description': 'Patience — the right mix needs time to optimize'},
                    {'id': 'new_channels', 'label': 'Test 2 new channels: Reddit Ads + community sponsorships', 'label_ar': 'اختبار قناتين جديدتين: Reddit + رعاية المجتمعات', 'description': 'Find untapped audiences competitors ignore'},
                    {'id': 'budget_increase', 'label': 'Request 20% more budget: the ROI justifies expansion', 'label_ar': 'طلب 20% ميزانية إضافية: العائد يبرر التوسع', 'description': 'Scale what works rather than optimize further'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15, 'is_terminal': True,
            },
        ]

    def _content_strategy(self):
        return [
            {
                'phase_id': 'audit', 'title': 'Content Audit',
                'title_ar': 'تدقيق المحتوى', 'order': 0,
                'narrative_prompt': 'You are the new content strategist at a mid-stage SaaS company. The blog has 200 posts but organic traffic has plateaued at 25K/month. Most content was written for SEO keywords without a cohesive strategy. The marketing VP wants a content strategy that drives pipeline, not just traffic.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'traffic_audit', 'label': 'Audit by traffic: find top 20% of posts driving 80% of visits', 'label_ar': 'تدقيق بالزيارات: اعثر على أعلى 20% من المقالات', 'description': 'Understand what already works'},
                    {'id': 'conversion_audit', 'label': 'Audit by conversions: which content drives signups', 'label_ar': 'تدقيق بالتحويلات: أي محتوى يجلب التسجيلات', 'description': 'Focus on business impact, not vanity metrics'},
                    {'id': 'gap_analysis', 'label': 'Competitor gap analysis: what topics are they ranking for', 'label_ar': 'تحليل فجوة المنافسين: ما المواضيع التي يتصدرونها', 'description': 'Find opportunities in competitor blind spots'},
                ],
                'transitions': {'traffic_audit': 'pillar_design', 'conversion_audit': 'pillar_design', 'gap_analysis': 'pillar_design'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'pillar_design', 'title': 'Content Pillar Strategy',
                'title_ar': 'استراتيجية أعمدة المحتوى', 'order': 1,
                'narrative_prompt': 'Your audit reveals: 10 posts generate 70% of organic signups, all around "how to" product-adjacent topics. 150 posts have zero conversions. You need to design a content pillar strategy: 3-5 core themes that map to buyer journey stages and product use cases.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'product_led', 'label': 'Product-led pillars: tutorials, comparisons, use cases', 'label_ar': 'أعمدة مدفوعة بالمنتج: دروس، مقارنات، حالات استخدام', 'description': 'Direct pipeline impact, lower SEO volume'},
                    {'id': 'thought_leadership', 'label': 'Thought leadership: industry trends, original research', 'label_ar': 'ريادة فكرية: اتجاهات الصناعة، أبحاث أصلية', 'description': 'Builds brand authority, harder to attribute to pipeline'},
                    {'id': 'hybrid', 'label': 'Hybrid: 60% product-led, 40% thought leadership', 'label_ar': 'هجين: 60% مدفوع بالمنتج، 40% ريادة فكرية', 'description': 'Balances short-term pipeline with long-term brand'},
                ],
                'transitions': {'product_led': 'distribution', 'thought_leadership': 'distribution', 'hybrid': 'distribution'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'distribution', 'title': 'Distribution Strategy',
                'title_ar': 'استراتيجية التوزيع', 'order': 2,
                'narrative_prompt': 'Great content with no distribution dies in silence. Your current distribution: publish → share on LinkedIn company page → send in monthly newsletter. That reaches maybe 5% of potential audience. You need a content distribution engine that maximizes reach per piece.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'repurpose', 'label': 'Repurpose engine: blog → LinkedIn carousel → Twitter thread → video', 'label_ar': 'محرك إعادة استخدام: مدونة ← عرض LinkedIn ← موضوع تويتر ← فيديو', 'description': 'One piece, 5 formats, 5x the reach'},
                    {'id': 'employee_advocacy', 'label': 'Employee advocacy: enable team to share with personal brands', 'label_ar': 'مناصرة الموظفين: مكّن الفريق من المشاركة بعلاماتهم الشخصية', 'description': 'Personal accounts get 8x more engagement than company pages'},
                    {'id': 'paid_amplification', 'label': 'Paid amplification: boost top content to target ICPs', 'label_ar': 'تعزيز مدفوع: عزز أفضل المحتوى للعملاء المثاليين', 'description': 'Guaranteed reach, additional budget needed'},
                ],
                'transitions': {'repurpose': 'measurement', 'employee_advocacy': 'measurement', 'paid_amplification': 'measurement'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'measurement', 'title': 'Content ROI Measurement',
                'title_ar': 'قياس عائد المحتوى', 'order': 3,
                'narrative_prompt': 'Three months in: organic traffic is up 40%, but the VP asks "How many deals did content influence?" You need to build a content attribution framework that connects blog readership to pipeline. The sales team doesn\'t always know that a prospect read your content before the demo.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'content_scoring', 'label': 'Content engagement scoring in CRM (page views → lead score)', 'label_ar': 'تسجيل تفاعل المحتوى في CRM (مشاهدات ← نقاط العميل)', 'description': 'Integrates with existing sales workflow'},
                    {'id': 'self_reported', 'label': 'Add "How did you hear about us?" to demo form', 'label_ar': 'أضف "كيف سمعت عنا؟" لنموذج العرض التجريبي', 'description': 'Simple signal, captures dark social and word of mouth'},
                    {'id': 'multi_touch', 'label': 'Multi-touch attribution with content as a touchpoint', 'label_ar': 'إسناد متعدد اللمسات مع المحتوى كنقطة تواصل', 'description': 'Most comprehensive, hardest to implement'},
                ],
                'transitions': {'default': 'strategy_evolution'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'strategy_evolution', 'title': 'Strategy Evolution',
                'title_ar': 'تطوير الاستراتيجية', 'order': 4,
                'narrative_prompt': 'After 6 months, content-influenced pipeline grew 55%. The VP of Marketing now sees content as a growth engine and asks for a plan to scale the team. What\'s your priority for the next phase?',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'hire_writers', 'label': 'Hire 2 subject matter expert writers', 'label_ar': 'توظيف كاتبين متخصصين في المجال', 'description': 'Scale production with quality'},
                    {'id': 'ai_assisted', 'label': 'Build AI-assisted content workflow for 3x output', 'label_ar': 'بناء سير عمل محتوى بمساعدة الذكاء الاصطناعي لـ3 أضعاف الإنتاج', 'description': 'Scale with technology, maintain human editorial oversight'},
                    {'id': 'community', 'label': 'Build a content community: user-generated case studies + guest posts', 'label_ar': 'بناء مجتمع محتوى: دراسات حالة من المستخدمين + مقالات ضيف', 'description': 'Diverse perspectives and authentic voices at lower cost'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15, 'is_terminal': True,
            },
        ]

    def _seo_content(self):
        return [
            {
                'phase_id': 'keyword_research', 'title': 'Keyword Research',
                'title_ar': 'بحث الكلمات المفتاحية', 'order': 0,
                'narrative_prompt': 'You are an SEO content specialist at a personal finance app. The CEO wants to rank #1 for "best budgeting app" (45K monthly searches, KD 85). Current domain authority: 35. You have a $5K/month content budget. Start with realistic keyword research.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'long_tail', 'label': 'Target long-tail keywords first (KD < 30)', 'label_ar': 'استهدف الكلمات المفتاحية الطويلة أولاً (KD < 30)', 'description': 'Build topical authority before targeting head terms'},
                    {'id': 'head_terms', 'label': 'Go directly for head terms with pillar content', 'label_ar': 'استهدف المصطلحات الرئيسية مباشرة بمحتوى ركيزي', 'description': 'Ambitious but realistic timeline is 12+ months'},
                    {'id': 'question_based', 'label': 'Target "People Also Ask" questions around budgeting', 'label_ar': 'استهدف أسئلة "يسأل الناس أيضاً" حول الميزانية', 'description': 'Win featured snippets, build E-E-A-T signals'},
                ],
                'transitions': {'long_tail': 'content_creation', 'head_terms': 'content_creation', 'question_based': 'content_creation'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'content_creation', 'title': 'SEO Content Production',
                'title_ar': 'إنتاج محتوى SEO', 'order': 1,
                'narrative_prompt': 'Keywords identified. Now create content that ranks. The top 3 results for your target keyword have 3000+ word guides with original data, expert quotes, and interactive calculators. Your current blog posts average 800 words with stock images. You need to 10x content quality.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'skyscraper', 'label': 'Skyscraper technique: make a definitively better version', 'label_ar': 'تقنية ناطحة السحاب: اصنع نسخة أفضل بشكل حاسم', 'description': 'Outdo competitors on depth, freshness, and format'},
                    {'id': 'original_data', 'label': 'Original research: survey 500 app users for unique data', 'label_ar': 'بحث أصلي: استطلع 500 مستخدم لبيانات فريدة', 'description': 'Link magnet — journalists cite original studies'},
                    {'id': 'interactive', 'label': 'Build an interactive budgeting calculator + guide', 'label_ar': 'بناء حاسبة ميزانية تفاعلية + دليل', 'description': 'High engagement, strong backlink potential'},
                ],
                'transitions': {'skyscraper': 'technical_seo', 'original_data': 'technical_seo', 'interactive': 'technical_seo'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'technical_seo', 'title': 'Technical SEO Fixes',
                'title_ar': 'إصلاحات SEO التقنية', 'order': 2,
                'narrative_prompt': 'Content is published but a site audit reveals issues: Core Web Vitals fail on mobile (LCP: 4.2s), 30 pages have duplicate titles, 15 broken internal links, and the blog has no schema markup. Technical SEO is the foundation — great content on a slow site won\'t rank.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'cwv_first', 'label': 'Fix Core Web Vitals first (image optimization, lazy loading)', 'label_ar': 'أصلح Core Web Vitals أولاً (تحسين الصور، التحميل الكسول)', 'description': 'Ranking factor since 2021, affects all pages'},
                    {'id': 'internal_linking', 'label': 'Fix internal linking structure and add schema markup', 'label_ar': 'أصلح بنية الروابط الداخلية وأضف مخطط البيانات المنظمة', 'description': 'Helps Google understand content relationships'},
                    {'id': 'all_at_once', 'label': 'Fix everything in a 2-week technical sprint', 'label_ar': 'أصلح كل شيء في سباق تقني لمدة أسبوعين', 'description': 'Comprehensive fix but needs developer resources'},
                ],
                'transitions': {'cwv_first': 'link_building', 'internal_linking': 'link_building', 'all_at_once': 'link_building'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'link_building', 'title': 'Link Building Strategy',
                'title_ar': 'استراتيجية بناء الروابط', 'order': 3,
                'narrative_prompt': 'Content is live and technical SEO is cleaned up. But you only have 12 referring domains to the new content. Competitors have 200+. Without backlinks, the content won\'t reach page 1. Build an ethical link building strategy.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'digital_pr', 'label': 'Digital PR: pitch original data to finance journalists', 'label_ar': 'علاقات عامة رقمية: قدم البيانات الأصلية لصحفيي المالية', 'description': 'High authority links, unpredictable timing'},
                    {'id': 'guest_posting', 'label': 'Guest posting on finance blogs with contextual links', 'label_ar': 'نشر ضيف على مدونات مالية مع روابط سياقية', 'description': 'Predictable, scalable, moderate authority'},
                    {'id': 'resource_pages', 'label': 'Get listed on "best tools" resource pages', 'label_ar': 'الإدراج في صفحات "أفضل الأدوات" المرجعية', 'description': 'Relevant traffic + link equity, competitive outreach'},
                ],
                'transitions': {'default': 'ranking_review'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'ranking_review', 'title': 'Ranking Results Review',
                'title_ar': 'مراجعة نتائج الترتيب', 'order': 4,
                'narrative_prompt': 'After 6 months: your pillar content ranks #8 for the head term (from not ranking), long-tail articles drive 3x more traffic, and one piece went viral earning 50 natural backlinks. Organic signups increased 85%. What\'s the next priority?',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'content_refresh', 'label': 'Refresh and update existing top performers', 'label_ar': 'تحديث وتجديد أفضل المحتوى الحالي', 'description': 'Protect existing rankings from decay'},
                    {'id': 'new_topics', 'label': 'Expand to adjacent topic clusters', 'label_ar': 'التوسع إلى مجموعات مواضيع مجاورة', 'description': 'Build broader topical authority'},
                    {'id': 'international', 'label': 'Launch Spanish and Arabic content versions', 'label_ar': 'إطلاق محتوى باللغتين الإسبانية والعربية', 'description': 'Tap into underserved markets'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15, 'is_terminal': True,
            },
        ]

    def _viral_content(self):
        return [
            {
                'phase_id': 'trend_analysis', 'title': 'Trend Identification',
                'title_ar': 'تحديد الاتجاهات', 'order': 0,
                'narrative_prompt': 'You are the creative lead at a consumer brand. The CEO saw a competitor\'s TikTok go viral (5M views) and demands "make us go viral." You know virality can\'t be guaranteed, but you can maximize the odds by understanding what makes content shareable and tapping into cultural moments.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'culture_mining', 'label': 'Mine trending conversations on TikTok/Reddit for hooks', 'label_ar': 'تعدين المحادثات الرائجة على TikTok/Reddit للخطافات', 'description': 'Ride existing waves, requires speed'},
                    {'id': 'emotional_triggers', 'label': 'Study emotional triggers in top viral content this month', 'label_ar': 'دراسة المحفزات العاطفية في المحتوى الفيروسي هذا الشهر', 'description': 'High arousal emotions (awe, anger, humor) drive shares'},
                    {'id': 'data_storytelling', 'label': 'Create surprising data-driven content from internal data', 'label_ar': 'إنشاء محتوى مفاجئ مبني على البيانات من بيانات داخلية', 'description': '"We analyzed 1M users and found…" format consistently performs'},
                ],
                'transitions': {'culture_mining': 'content_development', 'emotional_triggers': 'content_development', 'data_storytelling': 'content_development'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'content_development', 'title': 'Viral Content Development',
                'title_ar': 'تطوير المحتوى الفيروسي', 'order': 1,
                'narrative_prompt': 'You\'ve identified a trending cultural moment that aligns with your brand. Now create the content. The production team can turn around video in 48 hours or graphics in 24 hours. Speed matters — trending topics have a 72-hour window. But rushing can lead to tone-deaf content that backfires.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'quick_video', 'label': 'Quick lo-fi video: authenticity over production value', 'label_ar': 'فيديو سريع بسيط: الأصالة فوق جودة الإنتاج', 'description': 'Fast, relatable, fits platform norms'},
                    {'id': 'polished_series', 'label': 'Polished 3-part series building anticipation', 'label_ar': 'سلسلة مصقولة من 3 أجزاء تبني الترقب', 'description': 'Higher production, stronger brand impression, slower'},
                    {'id': 'ugc_challenge', 'label': 'Launch a UGC challenge with branded hashtag', 'label_ar': 'إطلاق تحدي محتوى مستخدمين بهاشتاج مميز', 'description': 'Crowdsource virality — users create the content'},
                ],
                'transitions': {'quick_video': 'seeding', 'polished_series': 'seeding', 'ugc_challenge': 'seeding'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'seeding', 'title': 'Content Seeding Strategy',
                'title_ar': 'استراتيجية بذر المحتوى', 'order': 2,
                'narrative_prompt': 'Content is ready. Publishing alone rarely goes viral — you need a seeding strategy. The first 2 hours determine whether the algorithm picks it up. Options: creator partnerships, employee sharing, community seeding, or paid boost to get initial momentum.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'creator_collab', 'label': 'Partner with 5 mid-tier creators to co-publish', 'label_ar': 'شراكة مع 5 صناع محتوى متوسطين للنشر المشترك', 'description': 'Authentic distribution, $5K-10K cost'},
                    {'id': 'spark_ads', 'label': 'Spark Ads: boost the organic post to target audience', 'label_ar': 'Spark Ads: عزز المنشور العضوي للجمهور المستهدف', 'description': 'Guaranteed reach, may not feel organic'},
                    {'id': 'community_first', 'label': 'Seed in niche communities first (Reddit, Discord, Facebook groups)', 'label_ar': 'بذر في مجتمعات متخصصة أولاً (Reddit، Discord)', 'description': 'Authentic early engagement, risk of looking like spam'},
                ],
                'transitions': {'creator_collab': 'crisis_prep', 'spark_ads': 'crisis_prep', 'community_first': 'crisis_prep'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'crisis_prep', 'title': 'Going Viral: Crisis Preparedness',
                'title_ar': 'الانتشار الفيروسي: الاستعداد للأزمات', 'order': 3,
                'narrative_prompt': 'The content is taking off — 500K views in 6 hours. But the comments section is splitting: 60% positive, 30% making fun of the brand, 10% angry about a perceived insensitivity in the messaging. A screenshot is spreading on Twitter with a negative interpretation you didn\'t intend.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'engage_humor', 'label': 'Lean in with humor: reply to critics with self-awareness', 'label_ar': 'استجب بروح الفكاهة: رد على النقاد بوعي ذاتي', 'description': 'Can defuse tension, risk of escalation if tone is wrong'},
                    {'id': 'clarify_intent', 'label': 'Post a clarification video addressing the misinterpretation', 'label_ar': 'انشر فيديو توضيحي يعالج سوء الفهم', 'description': 'Direct address, may draw more attention to the issue'},
                    {'id': 'ride_it_out', 'label': 'Stay quiet, let the positive majority speak for you', 'label_ar': 'ابقَ صامتاً، دع الأغلبية الإيجابية تتحدث عنك', 'description': 'Internet moves fast — this may blow over in 24 hours'},
                ],
                'transitions': {'default': 'post_viral'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'post_viral', 'title': 'Post-Viral Strategy',
                'title_ar': 'استراتيجية ما بعد الانتشار', 'order': 4,
                'narrative_prompt': 'Final stats: 2.3M views, 45K new followers, 8K app downloads directly attributed. The CEO is thrilled and asks "do it again next month." You know lightning rarely strikes twice. What sustainable content strategy do you build from this success?',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'content_engine', 'label': 'Build a repeatable content engine: 20 attempts, expect 1-2 hits', 'label_ar': 'بناء محرك محتوى قابل للتكرار: 20 محاولة، توقع 1-2 نجاح', 'description': 'Volume + quality = consistent growth over time'},
                    {'id': 'creator_program', 'label': 'Launch an always-on creator partnership program', 'label_ar': 'إطلاق برنامج شراكة مستمر مع صناع المحتوى', 'description': 'Outsource virality to people who do it daily'},
                    {'id': 'audience_nurture', 'label': 'Focus on converting the 45K new followers into customers', 'label_ar': 'التركيز على تحويل 45 ألف متابع جديد إلى عملاء', 'description': 'Maximize the viral moment with downstream conversion'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15, 'is_terminal': True,
            },
        ]

    def _social_media_strategy(self):
        return [
            {
                'phase_id': 'platform_audit', 'title': 'Platform Strategy Audit',
                'title_ar': 'تدقيق استراتيجية المنصات', 'order': 0,
                'narrative_prompt': 'You are the social media manager for a B2B HR tech company. Currently posting identical content across LinkedIn, Twitter/X, Instagram, and Facebook. Engagement is declining across all platforms. The CEO asks why your competitor has 10x more LinkedIn engagement with fewer followers.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'platform_native', 'label': 'Create platform-native strategies for each channel', 'label_ar': 'إنشاء استراتيجيات أصلية لكل منصة', 'description': 'Different content types and tones per platform'},
                    {'id': 'focus_two', 'label': 'Focus on 2 platforms only, kill the rest', 'label_ar': 'ركز على منصتين فقط، أوقف الباقي', 'description': 'Better to be great on 2 than mediocre on 4'},
                    {'id': 'employee_first', 'label': 'Shift to employee advocacy: people follow people, not logos', 'label_ar': 'التحول لمناصرة الموظفين: الناس يتابعون الأشخاص لا الشعارات', 'description': 'Leverage team\'s personal brands'},
                ],
                'transitions': {'platform_native': 'content_calendar', 'focus_two': 'content_calendar', 'employee_first': 'content_calendar'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'content_calendar', 'title': 'Content Calendar Design',
                'title_ar': 'تصميم تقويم المحتوى', 'order': 1,
                'narrative_prompt': 'Strategy chosen. Now build a sustainable content calendar. The team is you + 1 graphic designer. You need to post 5x/week on LinkedIn, 3x/week on Twitter, and create 2 video pieces monthly. The CEO also wants to post "thought leadership" weekly. That\'s a lot of content for a 2-person team.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'batch_produce', 'label': 'Batch produce: dedicate 2 days/month for all content creation', 'label_ar': 'إنتاج بالجملة: خصص يومين/شهر لكل إنتاج المحتوى', 'description': 'Efficient but requires discipline and planning'},
                    {'id': 'repurpose_system', 'label': 'Build a repurposing system: 1 long-form → 10 social posts', 'label_ar': 'بناء نظام إعادة استخدام: محتوى طويل واحد ← 10 منشورات', 'description': 'Maximum output from minimum input'},
                    {'id': 'ai_assist', 'label': 'Use AI tools for first drafts, human editing for final', 'label_ar': 'استخدام أدوات الذكاء الاصطناعي للمسودات، تحرير بشري للنهائي', 'description': '3x output speed, needs quality control'},
                ],
                'transitions': {'batch_produce': 'community_building', 'repurpose_system': 'community_building', 'ai_assist': 'community_building'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'community_building', 'title': 'Community Engagement',
                'title_ar': 'بناء المجتمع', 'order': 2,
                'narrative_prompt': 'Content is flowing but engagement is still one-directional: you post, people scroll. True social media success requires community. Your competitor runs a weekly LinkedIn Live with HR leaders (200+ attendees), has a private Slack community (1500 members), and responds to every comment within 2 hours.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'linkedin_live', 'label': 'Launch a bi-weekly LinkedIn Live series with industry guests', 'label_ar': 'إطلاق سلسلة LinkedIn Live كل أسبوعين مع ضيوف', 'description': 'Builds authority and generates conversation'},
                    {'id': 'slack_community', 'label': 'Create a private Slack/Discord community for HR leaders', 'label_ar': 'إنشاء مجتمع Slack/Discord خاص لقادة الموارد البشرية', 'description': 'Owned community, high-intent audience'},
                    {'id': 'engagement_pod', 'label': 'Build an engagement team: respond to every comment + DM prospects', 'label_ar': 'بناء فريق تفاعل: الرد على كل تعليق + مراسلة العملاء المحتملين', 'description': 'Social selling through relationship building'},
                ],
                'transitions': {'linkedin_live': 'paid_social', 'slack_community': 'paid_social', 'engagement_pod': 'paid_social'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'paid_social', 'title': 'Paid Social Strategy',
                'title_ar': 'استراتيجية التواصل المدفوع', 'order': 3,
                'narrative_prompt': 'Organic is growing. The VP of Marketing offers $10K/month for paid social. In B2B, paid social has different rules: LinkedIn ads are expensive ($8-15 CPC), Twitter ads are cheaper but lower intent, and Meta is mostly B2C. How do you allocate the budget?',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'linkedin_all', 'label': 'All-in on LinkedIn: sponsored content + InMail to decision makers', 'label_ar': 'كل شيء على LinkedIn: محتوى مدعوم + InMail لصناع القرار', 'description': 'Highest B2B intent, highest CPC'},
                    {'id': 'retarget_mix', 'label': 'LinkedIn for cold, Meta/Twitter for retargeting engaged visitors', 'label_ar': 'LinkedIn للبارد، Meta/Twitter لإعادة استهداف الزوار المتفاعلين', 'description': 'LinkedIn prospecting + cheaper retargeting elsewhere'},
                    {'id': 'boost_organic', 'label': 'Boost top-performing organic posts only (proven content)', 'label_ar': 'عزز المنشورات العضوية الأفضل أداءً فقط (محتوى مثبت)', 'description': 'Only amplify what already works organically'},
                ],
                'transitions': {'default': 'social_review'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'social_review', 'title': 'Quarterly Social Review',
                'title_ar': 'مراجعة ربع سنوية للتواصل الاجتماعي', 'order': 4,
                'narrative_prompt': 'Quarter end: LinkedIn followers +35%, engagement rate tripled, 42 marketing qualified leads attributed to social (up from 3). The board is impressed. What\'s your next move to solidify social as a growth engine?',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'scale_team', 'label': 'Hire a dedicated community manager', 'label_ar': 'توظيف مدير مجتمع متخصص', 'description': 'Scale the engagement that drives results'},
                    {'id': 'video_first', 'label': 'Shift to video-first strategy (short-form + podcasts)', 'label_ar': 'التحول لاستراتيجية الفيديو أولاً (قصير + بودكاست)', 'description': 'Video is 5x more engaging, harder to produce'},
                    {'id': 'social_selling', 'label': 'Train the sales team on social selling techniques', 'label_ar': 'تدريب فريق المبيعات على تقنيات البيع الاجتماعي', 'description': 'Multiply the social impact across the organization'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15, 'is_terminal': True,
            },
        ]

    def _influencer_partnership(self):
        return [
            {
                'phase_id': 'influencer_identification', 'title': 'Influencer Identification',
                'title_ar': 'تحديد المؤثرين', 'order': 0,
                'narrative_prompt': 'You are running influencer marketing for a skincare brand launching a new product line. Budget: $25K for the launch campaign. The brand has worked with influencers before but results were inconsistent — one mega-influencer (500K followers) cost $15K but drove only 12 sales. You need a smarter approach.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'micro_army', 'label': 'Partner with 25 micro-influencers (10K-50K followers)', 'label_ar': 'شراكة مع 25 مؤثراً صغيراً (10K-50K متابع)', 'description': 'Higher engagement rates, more authentic, better CPE'},
                    {'id': 'mid_tier', 'label': 'Partner with 5 mid-tier creators (50K-200K) in skincare niche', 'label_ar': 'شراكة مع 5 صناع محتوى متوسطين (50K-200K) في العناية بالبشرة', 'description': 'Balance of reach and engagement'},
                    {'id': 'creator_search', 'label': 'Use creator platforms (CreatorIQ/Grin) for data-driven selection', 'label_ar': 'استخدام منصات المبدعين (CreatorIQ/Grin) للاختيار المبني على البيانات', 'description': 'Audience overlap analysis, engagement authenticity scoring'},
                ],
                'transitions': {'micro_army': 'partnership_structure', 'mid_tier': 'partnership_structure', 'creator_search': 'partnership_structure'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'partnership_structure', 'title': 'Partnership Structure & Briefing',
                'title_ar': 'هيكل الشراكة والإحاطة', 'order': 1,
                'narrative_prompt': 'Influencers selected. Now structure the deal. Options: flat fee, performance-based (CPA), product seeding only, or hybrid. You also need to create a brief that gives creative freedom while ensuring brand safety. Too controlling kills authenticity; too loose risks off-brand content.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'hybrid_deal', 'label': 'Hybrid: small flat fee + commission on tracked sales', 'label_ar': 'هجين: رسم ثابت صغير + عمولة على المبيعات المتتبعة', 'description': 'Aligns incentives, fair for both sides'},
                    {'id': 'flat_fee', 'label': 'Flat fee with content usage rights for 6 months', 'label_ar': 'رسم ثابت مع حقوق استخدام المحتوى لـ6 أشهر', 'description': 'Predictable cost, can repurpose content in paid ads'},
                    {'id': 'affiliate', 'label': 'Pure affiliate: only pay for conversions', 'label_ar': 'تسويق بالعمولة فقط: ادفع للتحويلات فقط', 'description': 'Zero risk but top creators won\'t accept this'},
                ],
                'transitions': {'hybrid_deal': 'campaign_execution', 'flat_fee': 'campaign_execution', 'affiliate': 'campaign_execution'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'campaign_execution', 'title': 'Campaign Execution',
                'title_ar': 'تنفيذ الحملة', 'order': 2,
                'narrative_prompt': 'Campaign launches. Week 1 results: 15 of 25 micro-influencers posted on time, content quality varies widely. 3 creators deviated from the brief (mentioned a competitor product). Engagement is strong on Instagram Reels but TikTok posts underperformed. You need to course-correct mid-campaign.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'reshoot_request', 'label': 'Ask the 3 off-brief creators to reshoot with corrections', 'label_ar': 'اطلب من المبدعين الثلاثة إعادة التصوير بتصحيحات', 'description': 'Protects brand but strains relationship'},
                    {'id': 'boost_winners', 'label': 'Boost top-performing posts as paid Spark Ads/Partnership Ads', 'label_ar': 'عزز أفضل المنشورات كإعلانات Spark مدفوعة', 'description': 'Double down on what\'s working'},
                    {'id': 'extend_timeline', 'label': 'Extend campaign 2 weeks and add bonus for late posters', 'label_ar': 'تمديد الحملة أسبوعين مع مكافأة للمتأخرين', 'description': 'Get full value from all 25 partnerships'},
                ],
                'transitions': {'reshoot_request': 'measurement', 'boost_winners': 'measurement', 'extend_timeline': 'measurement'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'measurement', 'title': 'Attribution & Measurement',
                'title_ar': 'الإسناد والقياس', 'order': 3,
                'narrative_prompt': 'Campaign ends. Tracking shows: 340 direct sales from creator links ($8.5K revenue), 12K new followers, and 2.1M impressions. But you suspect more sales came from people who saw creator content but Googled the brand later. Direct attribution captures maybe 30% of true impact.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'branded_search', 'label': 'Analyze branded search lift during campaign period', 'label_ar': 'تحليل ارتفاع البحث عن العلامة خلال فترة الحملة', 'description': 'Captures "saw ad, searched later" behavior'},
                    {'id': 'survey', 'label': 'Post-purchase survey: "Where did you hear about us?"', 'label_ar': 'استبيان ما بعد الشراء: "كيف سمعت عنا؟"', 'description': 'Self-reported attribution, captures dark social'},
                    {'id': 'mmm', 'label': 'Include influencer spend in marketing mix model', 'label_ar': 'إدراج إنفاق المؤثرين في نموذج المزيج التسويقي', 'description': 'Holistic measurement, requires historical data'},
                ],
                'transitions': {'default': 'program_scaling'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'program_scaling', 'title': 'Scaling the Influencer Program',
                'title_ar': 'توسيع برنامج المؤثرين', 'order': 4,
                'narrative_prompt': 'Full attribution analysis shows true ROAS of 4.2x (vs 1.4x from direct tracking alone). The CMO approves a $100K quarterly influencer budget. How do you scale from a one-off campaign to an always-on program?',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'ambassador', 'label': 'Create a brand ambassador program with 50 ongoing partners', 'label_ar': 'إنشاء برنامج سفراء مع 50 شريكاً مستمراً', 'description': 'Long-term relationships, consistent content flow'},
                    {'id': 'platform_tool', 'label': 'Invest in an influencer management platform for efficiency', 'label_ar': 'الاستثمار في منصة إدارة المؤثرين للكفاءة', 'description': 'Automate outreach, tracking, and payments'},
                    {'id': 'content_licensing', 'label': 'License top creator content for use in paid ads', 'label_ar': 'ترخيص أفضل محتوى المبدعين للاستخدام في الإعلانات المدفوعة', 'description': 'Creator content outperforms brand content in paid media'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15, 'is_terminal': True,
            },
        ]

    def _crisis_management(self):
        return [
            {
                'phase_id': 'crisis_alert', 'title': 'Crisis Detection',
                'title_ar': 'اكتشاف الأزمة', 'order': 0,
                'narrative_prompt': 'It\'s 8 AM Monday. A customer posted a TikTok showing your product causing an allergic reaction — 450K views and climbing. The comments are angry. Two journalists have emailed for comment. Your social mentions spike 800% overnight. The CEO\'s phone is ringing.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'assess_first', 'label': 'Gather facts before responding: verify the claim with product team', 'label_ar': 'اجمع الحقائق قبل الرد: تحقق من الادعاء مع فريق المنتج', 'description': 'Accurate response but delay risks escalation'},
                    {'id': 'acknowledge_fast', 'label': 'Post immediate acknowledgment: "We are aware and investigating"', 'label_ar': 'انشر اعترافاً فورياً: "نحن على علم ونحقق"', 'description': 'Shows responsiveness, buys time for full response'},
                    {'id': 'pause_everything', 'label': 'Pause all scheduled social posts and ads immediately', 'label_ar': 'أوقف جميع المنشورات والإعلانات المجدولة فوراً', 'description': 'Prevents tone-deaf content going live during crisis'},
                ],
                'transitions': {'assess_first': 'response_strategy', 'acknowledge_fast': 'response_strategy', 'pause_everything': 'response_strategy'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'response_strategy', 'title': 'Crisis Response Strategy',
                'title_ar': 'استراتيجية الاستجابة للأزمة', 'order': 1,
                'narrative_prompt': 'Investigation reveals: the reaction is real but caused by a known allergen that IS listed in ingredients. However, the label is hard to read (small font). The customer didn\'t check ingredients. Legal says you\'re technically not at fault, but PR says perception matters more than technicalities. Craft the response.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'empathy_first', 'label': 'Lead with empathy: "We\'re sorry this happened" + offer help', 'label_ar': 'قُد بالتعاطف: "نأسف لحدوث هذا" + عرض مساعدة', 'description': 'Human approach, doesn\'t admit fault'},
                    {'id': 'transparency', 'label': 'Full transparency: show the ingredient label, explain allergen policy', 'label_ar': 'شفافية كاملة: أظهر ملصق المكونات، اشرح سياسة مسببات الحساسية', 'description': 'Educational, may come across as defensive'},
                    {'id': 'action_oriented', 'label': 'Action: announce clearer labeling + free allergen testing', 'label_ar': 'إجراء: أعلن عن ملصقات أوضح + فحص حساسية مجاني', 'description': 'Show you\'re making changes, not just talking'},
                ],
                'transitions': {'empathy_first': 'channel_management', 'transparency': 'channel_management', 'action_oriented': 'channel_management'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'channel_management', 'title': 'Multi-Channel Crisis Management',
                'title_ar': 'إدارة الأزمة عبر القنوات', 'order': 2,
                'narrative_prompt': 'Your response is crafted. Now deploy it across channels. The original TikTok now has 1.2M views. Journalists published articles. The customer responded: "At least they responded, but I want them to change the packaging." Your team is overwhelmed with DMs, comments, and email replies.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'direct_creator', 'label': 'Reach out directly to the original creator for a conversation', 'label_ar': 'تواصل مباشرة مع صانع المحتوى الأصلي لمحادثة', 'description': 'Turn the critic into an ally if handled well'},
                    {'id': 'press_release', 'label': 'Issue a formal press release + media statement', 'label_ar': 'إصدار بيان صحفي رسمي + تصريح إعلامي', 'description': 'Control the narrative for media coverage'},
                    {'id': 'community_response', 'label': 'Mobilize brand advocates to share their positive experiences', 'label_ar': 'حشد مؤيدي العلامة لمشاركة تجاربهم الإيجابية', 'description': 'Social proof from real customers counters the negative'},
                ],
                'transitions': {'direct_creator': 'recovery', 'press_release': 'recovery', 'community_response': 'recovery'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'recovery', 'title': 'Brand Recovery Actions',
                'title_ar': 'إجراءات استعادة العلامة', 'order': 3,
                'narrative_prompt': 'Week 2: the crisis has cooled. Mentions are back to 2x normal (down from 8x). The creator accepted your outreach and is open to a follow-up video showing the improved packaging. Sales dipped 15% during the crisis week. Now focus on recovery.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'creator_collab', 'label': 'Collaborate with the creator on a "brand response" video', 'label_ar': 'تعاون مع المبدع على فيديو "استجابة العلامة"', 'description': 'Powerful narrative arc: problem → response → resolution'},
                    {'id': 'product_update', 'label': 'Launch updated packaging and announce it publicly', 'label_ar': 'إطلاق تغليف محدث والإعلان عنه علنياً', 'description': 'Tangible action that shows you listened'},
                    {'id': 'customer_campaign', 'label': 'Run a customer appreciation campaign with reviews spotlight', 'label_ar': 'تشغيل حملة تقدير العملاء مع تسليط الضوء على المراجعات', 'description': 'Rebuild positive sentiment with authentic stories'},
                ],
                'transitions': {'default': 'post_crisis'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'post_crisis', 'title': 'Post-Crisis Analysis',
                'title_ar': 'تحليل ما بعد الأزمة', 'order': 4,
                'narrative_prompt': 'One month later: sales recovered to pre-crisis levels. The creator follow-up video got 800K views and 85% positive sentiment. Brand perception actually improved — people respect how you handled it. Write the post-crisis playbook so the team is ready next time.',
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'playbook', 'label': 'Create a crisis response playbook with decision trees', 'label_ar': 'إنشاء دليل استجابة للأزمات مع أشجار قرار', 'description': 'Codify learnings so the team can act fast next time'},
                    {'id': 'monitoring', 'label': 'Set up proactive social listening and early warning system', 'label_ar': 'إعداد استماع اجتماعي استباقي ونظام إنذار مبكر', 'description': 'Catch crises at 1K views, not 500K'},
                    {'id': 'training', 'label': 'Conduct crisis simulation training with the full team', 'label_ar': 'إجراء تدريب محاكاة أزمة مع الفريق الكامل', 'description': 'Practice makes the real thing less chaotic'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15, 'is_terminal': True,
            },
        ]
