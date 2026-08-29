"""
Seed guided-mode phases for Marketing simulation templates.

Pilot: adds 4-5 playable phases per template for 3 Performance Marketing
simulations. Uses input_mode='choices' only (the only mode currently rendered
by the frontend guided player).
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Marketing simulation templates (pilot: 3 templates)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run', action='store_true',
            help='Show what would be created without saving',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0

        templates_phases = {
            'facebook-ads-campaign-setup': self._facebook_ads_phases(),
            'google-ads-optimization': self._google_ads_phases(),
            'landing-page-conversion-optimization': self._landing_page_phases(),
        }

        for slug, phases_data in templates_phases.items():
            try:
                template = SimulationTemplate.objects.get(slug=slug)
            except SimulationTemplate.DoesNotExist:
                self.stdout.write(self.style.WARNING(
                    f'  Template "{slug}" not found — skipping'
                ))
                continue

            existing = template.phases.count()
            if existing > 0:
                self.stdout.write(f'  "{slug}" already has {existing} phases — skipping')
                continue

            if dry_run:
                self.stdout.write(f'  [DRY RUN] Would create {len(phases_data)} phases for "{slug}"')
                total += len(phases_data)
                continue

            for phase_data in phases_data:
                phase_data['template'] = template
                SimulationPhase.objects.create(**phase_data)

            total += len(phases_data)
            self.stdout.write(self.style.SUCCESS(
                f'  Created {len(phases_data)} phases for "{template.title}"'
            ))

        self.stdout.write(self.style.SUCCESS(f'\nDone! Total phases created: {total}'))

    def _facebook_ads_phases(self):
        return [
            {
                'phase_id': 'brief_review',
                'title': 'Client Brief Review',
                'title_ar': 'مراجعة موجز العميل',
                'order': 0,
                'narrative_prompt': (
                    'You are a junior performance marketer at a digital agency. '
                    'Your manager just forwarded a new client brief: a local fitness studio '
                    'wants to run their first Facebook Ads campaign to get 50 new members in 30 days. '
                    'Budget: $1,500. Current situation: 200 Instagram followers, no prior paid ads. '
                    'Generate the scene: you open the brief, scan the goals, and must decide '
                    'your first strategic move.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'audience_research',
                        'label': 'Start with audience research',
                        'label_ar': 'البدء ببحث الجمهور',
                        'description': 'Understand who the ideal member is before anything else',
                    },
                    {
                        'id': 'competitor_analysis',
                        'label': 'Analyze competitor ads first',
                        'label_ar': 'تحليل إعلانات المنافسين أولاً',
                        'description': 'See what similar businesses are doing on Facebook',
                    },
                    {
                        'id': 'jump_to_setup',
                        'label': 'Jump straight into Ads Manager',
                        'label_ar': 'الانتقال مباشرة لمدير الإعلانات',
                        'description': 'Start building the campaign immediately',
                    },
                ],
                'transitions': {
                    'audience_research': 'audience_targeting',
                    'competitor_analysis': 'audience_targeting',
                    'jump_to_setup': 'campaign_structure',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'audience_targeting',
                'title': 'Audience Targeting Strategy',
                'title_ar': 'استراتيجية استهداف الجمهور',
                'order': 1,
                'narrative_prompt': (
                    'Based on your research, you now know the studio is in a suburban area, '
                    'members are 25-45, mostly women, interested in boutique fitness. '
                    'Facebook Audience Insights shows 3 targeting approaches: '
                    '(1) Interest-based: yoga, CrossFit, Peloton fans in a 10km radius. '
                    '(2) Lookalike: upload the 200 Instagram followers as a seed audience. '
                    '(3) Broad targeting with AI optimization. '
                    'Generate the Ads Manager interface and present the trade-offs of each approach.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'interest_targeting',
                        'label': 'Interest-based targeting (10km radius)',
                        'label_ar': 'استهداف بالاهتمامات (نطاق 10 كم)',
                        'description': 'Precise but smaller reach (~45K people)',
                    },
                    {
                        'id': 'lookalike',
                        'label': 'Lookalike audience from followers',
                        'label_ar': 'جمهور مشابه من المتابعين',
                        'description': 'Leverages existing data but seed is small',
                    },
                    {
                        'id': 'broad_ai',
                        'label': 'Broad targeting with Advantage+',
                        'label_ar': 'استهداف واسع مع Advantage+',
                        'description': 'Let Meta AI find the right people — needs more budget to learn',
                    },
                ],
                'transitions': {
                    'interest_targeting': 'campaign_structure',
                    'lookalike': 'campaign_structure',
                    'broad_ai': 'campaign_structure',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'campaign_structure',
                'title': 'Campaign Structure & Budget Split',
                'title_ar': 'هيكل الحملة وتوزيع الميزانية',
                'order': 2,
                'narrative_prompt': (
                    'Time to structure the campaign. You have $1,500 for 30 days ($50/day). '
                    'Generate the Ads Manager campaign creation screen. '
                    'Key decisions: campaign objective (Conversions vs Lead Gen vs Traffic), '
                    'number of ad sets (1 broad vs 3 split-test audiences), '
                    'and budget allocation strategy (even split vs weighted by potential). '
                    'Show realistic CPM estimates for each option.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'conversion_focused',
                        'label': 'Conversion campaign, 3 ad sets, even budget',
                        'label_ar': 'حملة تحويلات، 3 مجموعات إعلانية، ميزانية متساوية',
                        'description': 'Optimize for sign-ups directly — needs pixel setup',
                    },
                    {
                        'id': 'lead_gen',
                        'label': 'Lead Gen campaign, 2 ad sets, 70/30 split',
                        'label_ar': 'حملة جذب عملاء، مجموعتان، تقسيم 70/30',
                        'description': 'Collect leads in-app — lower friction, easier tracking',
                    },
                    {
                        'id': 'traffic_first',
                        'label': 'Traffic campaign first week, then retarget converters',
                        'label_ar': 'حملة زيارات الأسبوع الأول، ثم إعادة استهداف',
                        'description': 'Build pixel data first, then optimize — slower start',
                    },
                ],
                'transitions': {
                    'conversion_focused': 'creative_decisions',
                    'lead_gen': 'creative_decisions',
                    'traffic_first': 'creative_decisions',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'creative_decisions',
                'title': 'Ad Creative & Copy',
                'title_ar': 'تصميم الإعلان والنص',
                'order': 3,
                'narrative_prompt': (
                    'Campaign structure is set. Now create the ad creative. '
                    'The studio provided: 3 workout photos, 1 testimonial video (15s), '
                    'and their brand colors (coral + navy). '
                    'Generate a creative brief review: which format performs best '
                    'for fitness sign-ups? How many variations should you test? '
                    'What CTA and headline approach will convert best for the budget?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'video_first',
                        'label': 'Lead with video testimonial + 2 image variants',
                        'label_ar': 'البدء بفيديو الشهادة + متغيرين صور',
                        'description': 'Video has highest engagement but needs more budget to test',
                    },
                    {
                        'id': 'carousel',
                        'label': 'Carousel of all 3 photos with benefit headlines',
                        'label_ar': 'عرض دوار للصور الثلاث مع عناوين الفوائد',
                        'description': 'Shows variety, good for awareness-to-action flow',
                    },
                    {
                        'id': 'ugc_style',
                        'label': 'UGC-style: raw phone video of a class + bold text overlay',
                        'label_ar': 'أسلوب UGC: فيديو هاتف خام لحصة + نص عريض',
                        'description': 'Authentic feel, lower production but higher relatability',
                    },
                ],
                'transitions': {'default': 'results_review'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'results_review',
                'title': 'Week 1 Results & Optimization',
                'title_ar': 'نتائج الأسبوع الأول والتحسين',
                'order': 4,
                'narrative_prompt': (
                    'One week in. Generate realistic performance data based on the learner\'s '
                    'earlier decisions. If they did audience research first, show better CTR. '
                    'If they jumped to setup, show higher CPC and lower relevance scores. '
                    'Show: spend so far ($350), leads generated, cost per lead, CTR, '
                    'relevance score. One ad set is clearly underperforming. '
                    'Present the final optimization decision before the campaign continues.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'kill_underperformer',
                        'label': 'Kill underperforming ad set, reallocate budget',
                        'label_ar': 'إيقاف المجموعة الضعيفة وإعادة توزيع الميزانية',
                        'description': 'Data-driven — focus spend on what works',
                    },
                    {
                        'id': 'give_more_time',
                        'label': 'Give it 3 more days — too early to judge',
                        'label_ar': 'إعطاء 3 أيام إضافية — مبكر جداً للحكم',
                        'description': 'Patient approach — Meta needs learning phase time',
                    },
                    {
                        'id': 'refresh_creative',
                        'label': 'Keep ad set, swap in new creative',
                        'label_ar': 'إبقاء المجموعة مع تغيير التصميم',
                        'description': 'Maybe the audience is right but the ad is wrong',
                    },
                ],
                'transitions': {},
                'max_phase_score': 10,
                'is_terminal': True,
            },
        ]

    def _google_ads_phases(self):
        return [
            {
                'phase_id': 'audit_start',
                'title': 'Campaign Audit',
                'title_ar': 'تدقيق الحملة',
                'order': 0,
                'narrative_prompt': (
                    'You inherit a Google Ads account for a B2B SaaS company. '
                    'Monthly spend: $8,000. Current CPA: $145 (target: $90). '
                    'CTR: 2.1% (industry avg: 3.5%). Quality Score avg: 5/10. '
                    'The account has 3 campaigns, 12 ad groups, and 200+ keywords. '
                    'Generate the audit dashboard view. Where do you start diagnosing?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'search_terms',
                        'label': 'Check Search Terms Report for waste',
                        'label_ar': 'فحص تقرير مصطلحات البحث للهدر',
                        'description': 'Find irrelevant queries eating budget',
                    },
                    {
                        'id': 'quality_scores',
                        'label': 'Analyze Quality Scores by ad group',
                        'label_ar': 'تحليل نقاط الجودة حسب المجموعة',
                        'description': 'Low QS = high CPC — fix the fundamentals',
                    },
                    {
                        'id': 'conversion_paths',
                        'label': 'Review conversion paths and attribution',
                        'label_ar': 'مراجعة مسارات التحويل والإسناد',
                        'description': 'Understand which keywords actually convert',
                    },
                ],
                'transitions': {
                    'search_terms': 'keyword_optimization',
                    'quality_scores': 'keyword_optimization',
                    'conversion_paths': 'bid_strategy',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'keyword_optimization',
                'title': 'Keyword Surgery',
                'title_ar': 'جراحة الكلمات المفتاحية',
                'order': 1,
                'narrative_prompt': (
                    'Your audit reveals: 35% of spend goes to broad match keywords '
                    'triggering irrelevant searches. 40 keywords have Quality Score < 4. '
                    'Top 5 converting keywords drive 60% of conversions but only get '
                    '25% of budget. Generate the keyword performance table and present '
                    'optimization options.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'aggressive_negatives',
                        'label': 'Add 50+ negative keywords, pause broad match',
                        'label_ar': 'إضافة 50+ كلمة سلبية وإيقاف المطابقة الواسعة',
                        'description': 'Fast budget savings, risk losing some volume',
                    },
                    {
                        'id': 'restructure',
                        'label': 'Restructure into SKAG-style tight ad groups',
                        'label_ar': 'إعادة هيكلة إلى مجموعات إعلانية ضيقة',
                        'description': 'Best long-term QS improvement, takes more time',
                    },
                    {
                        'id': 'budget_shift',
                        'label': 'Shift 60% budget to top converters immediately',
                        'label_ar': 'نقل 60% من الميزانية للكلمات الأعلى تحويلاً فوراً',
                        'description': 'Quick wins but doesn\'t fix root cause',
                    },
                ],
                'transitions': {
                    'aggressive_negatives': 'bid_strategy',
                    'restructure': 'bid_strategy',
                    'budget_shift': 'bid_strategy',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'bid_strategy',
                'title': 'Bidding Strategy Overhaul',
                'title_ar': 'إصلاح استراتيجية المزايدة',
                'order': 2,
                'narrative_prompt': (
                    'Keywords are optimized. Now address bidding. Current strategy: '
                    'manual CPC with max bids set 6 months ago. Conversion data shows '
                    'strong patterns: desktop converts 3x better than mobile, '
                    'Tues-Thurs has 40% lower CPA than weekends. '
                    'Generate the bidding strategy comparison with projected impact.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'target_cpa',
                        'label': 'Switch to Target CPA ($90) automated bidding',
                        'label_ar': 'التحول لمزايدة آلية بتكلفة اكتساب $90',
                        'description': 'Let Google optimize — needs 30+ conversions/month',
                    },
                    {
                        'id': 'manual_adjustments',
                        'label': 'Keep manual + add device & schedule bid adjustments',
                        'label_ar': 'إبقاء يدوي + تعديلات الجهاز والجدول',
                        'description': 'More control, use the desktop/weekday data',
                    },
                    {
                        'id': 'maximize_conversions',
                        'label': 'Maximize Conversions with a budget cap',
                        'label_ar': 'تعظيم التحويلات مع سقف ميزانية',
                        'description': 'Aggressive — Google spends full budget daily',
                    },
                ],
                'transitions': {'default': 'ad_copy_refresh'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'ad_copy_refresh',
                'title': 'Ad Copy & Extensions Refresh',
                'title_ar': 'تحديث النص الإعلاني والإضافات',
                'order': 3,
                'narrative_prompt': (
                    'Bidding is set. Final lever: ad copy. Current ads were written '
                    '8 months ago, CTR declining. Responsive Search Ads have 3 headlines '
                    'pinned (limiting Google\'s optimization). Extensions are outdated. '
                    'Generate the ad preview with performance metrics. '
                    'Present the ad copy strategy decision.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'full_rewrite',
                        'label': 'Full rewrite: new RSAs with 15 headlines, unpin all',
                        'label_ar': 'إعادة كتابة كاملة: إعلانات جديدة بـ15 عنوان',
                        'description': 'Maximum testing potential, lose historical data',
                    },
                    {
                        'id': 'iterative_test',
                        'label': 'A/B test: keep winners, replace bottom 30%',
                        'label_ar': 'اختبار A/B: إبقاء الأفضل واستبدال الأضعف 30%',
                        'description': 'Preserve what works, improve incrementally',
                    },
                    {
                        'id': 'extensions_first',
                        'label': 'Focus on extensions & assets first (sitelinks, callouts)',
                        'label_ar': 'التركيز على الإضافات أولاً (روابط، نصوص)',
                        'description': 'Low-risk improvement, often overlooked lift',
                    },
                ],
                'transitions': {},
                'max_phase_score': 30,
                'is_terminal': True,
            },
        ]

    def _landing_page_phases(self):
        return [
            {
                'phase_id': 'baseline_analysis',
                'title': 'Conversion Baseline Analysis',
                'title_ar': 'تحليل خط الأساس للتحويلات',
                'order': 0,
                'narrative_prompt': (
                    'You are the CRO specialist for an e-commerce company. '
                    'The product landing page gets 15,000 visits/month but only converts '
                    'at 1.8% (industry average: 3.2%). Revenue impact of each 0.1% lift: '
                    '$4,200/month. Your job: identify what to test first. '
                    'Generate the heatmap data, scroll depth chart, and form analytics. '
                    'Key findings: 65% drop at the fold, form has 7 fields, '
                    'no social proof above fold, CTA says "Submit".'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'above_fold',
                        'label': 'Fix above-the-fold: headline + hero + CTA first',
                        'label_ar': 'إصلاح أعلى الصفحة: العنوان + البطل + CTA',
                        'description': '65% drop here — biggest leverage point',
                    },
                    {
                        'id': 'form_reduction',
                        'label': 'Reduce form from 7 to 3 fields',
                        'label_ar': 'تقليل الحقول من 7 إلى 3',
                        'description': 'Fewer fields = less friction at conversion point',
                    },
                    {
                        'id': 'social_proof',
                        'label': 'Add testimonials and trust badges above fold',
                        'label_ar': 'إضافة شهادات وشارات ثقة أعلى الصفحة',
                        'description': 'Build trust before asking for commitment',
                    },
                ],
                'transitions': {
                    'above_fold': 'hypothesis_design',
                    'form_reduction': 'hypothesis_design',
                    'social_proof': 'hypothesis_design',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'hypothesis_design',
                'title': 'Test Hypothesis Design',
                'title_ar': 'تصميم فرضية الاختبار',
                'order': 1,
                'narrative_prompt': (
                    'Based on your chosen focus area, design a proper A/B test. '
                    'Generate the test planning interface. Key considerations: '
                    'sample size needed for statistical significance (at 15K visits/month, '
                    '95% confidence needs ~2 weeks per test), what metrics to track '
                    '(primary: conversion rate, secondary: bounce rate, time on page), '
                    'and how to set up the control vs variant.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'single_change',
                        'label': 'Test ONE change only (pure A/B)',
                        'label_ar': 'اختبار تغيير واحد فقط (A/B نقي)',
                        'description': 'Clean attribution but slower iteration',
                    },
                    {
                        'id': 'multivariate',
                        'label': 'Multivariate: test headline + CTA + image together',
                        'label_ar': 'متعدد المتغيرات: عنوان + CTA + صورة معاً',
                        'description': 'Faster but needs more traffic for significance',
                    },
                    {
                        'id': 'radical_redesign',
                        'label': 'Radical redesign variant (completely new page)',
                        'label_ar': 'إعادة تصميم جذرية (صفحة جديدة تماماً)',
                        'description': 'High potential uplift but hard to learn what worked',
                    },
                ],
                'transitions': {
                    'single_change': 'running_test',
                    'multivariate': 'running_test',
                    'radical_redesign': 'running_test',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'running_test',
                'title': 'Mid-Test Decision Point',
                'title_ar': 'نقطة قرار منتصف الاختبار',
                'order': 2,
                'narrative_prompt': (
                    'Day 5 of your test. Generate the A/B testing dashboard: '
                    'Variant B shows +0.4% conversion lift but only 78% statistical '
                    'confidence. However, your boss just saw the early numbers and wants '
                    'to push the variant live "because it\'s clearly winning." '
                    'The test was planned for 14 days. What do you do?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'wait_significance',
                        'label': 'Hold firm — wait for 95% confidence',
                        'label_ar': 'الثبات — انتظار 95% ثقة إحصائية',
                        'description': 'Statistically correct but politically risky',
                    },
                    {
                        'id': 'compromise',
                        'label': 'Compromise: run 3 more days, then decide',
                        'label_ar': 'حل وسط: 3 أيام إضافية ثم القرار',
                        'description': 'May reach significance, shows flexibility',
                    },
                    {
                        'id': 'push_live',
                        'label': 'Push live — the directional signal is strong enough',
                        'label_ar': 'النشر — الإشارة الاتجاهية كافية',
                        'description': 'Fast action but risks false positive',
                    },
                ],
                'transitions': {'default': 'results_iteration'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'results_iteration',
                'title': 'Results & Next Iteration',
                'title_ar': 'النتائج والتكرار التالي',
                'order': 3,
                'narrative_prompt': (
                    'The test concluded. Generate final results based on the learner\'s '
                    'decisions: if they waited for significance, show a clean win with '
                    'clear learning. If they pushed early, show the result regressed to '
                    'mean after 2 weeks (false positive). Present the final conversion '
                    'rate, revenue impact, and what to test next.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'reflect',
                        'label': 'Review learnings and plan next test',
                        'label_ar': 'مراجعة الدروس والتخطيط للاختبار التالي',
                        'description': 'View your complete performance analysis',
                    },
                ],
                'transitions': {},
                'max_phase_score': 30,
                'is_terminal': True,
            },
        ]
