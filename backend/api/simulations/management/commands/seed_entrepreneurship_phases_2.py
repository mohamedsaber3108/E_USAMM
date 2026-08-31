"""Seed phases for Entrepreneurship batch 2: product-market-fit-signals, pitch-deck-creation, investor-pitch-meeting, term-sheet-negotiation, growth-channels-testing."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Entrepreneurship batch 2 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'product-market-fit-signals': self._pmf_signals(),
            'pitch-deck-creation': self._pitch_deck(),
            'investor-pitch-meeting': self._investor_pitch(),
            'term-sheet-negotiation': self._term_sheet(),
            'growth-channels-testing': self._growth_channels(),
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

    def _pmf_signals(self):
        return [
            {'phase_id': 'signal_identification', 'title': 'Identifying PMF Signals', 'title_ar': 'تحديد إشارات ملاءمة المنتج للسوق', 'order': 0,
             'narrative_prompt': 'Your restaurant scheduling startup has 45 customers and $3.5K MRR after 6 months. Growth is steady but not explosive. An investor asks "Do you have product-market fit?" You\'re not sure. PMF isn\'t binary — it\'s a spectrum. What signals should you measure?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'sean_ellis', 'label': 'Run the Sean Ellis survey: "How would you feel if you could no longer use this product?"', 'label_ar': 'أجرِ استبيان شون إليس: "كيف ستشعر إذا لم تعد تستطيع استخدام هذا المنتج؟"', 'description': 'If 40%+ say "very disappointed," you have PMF'},
                 {'id': 'retention_cohorts', 'label': 'Analyze retention cohorts: are monthly cohorts flattening or declining?', 'label_ar': 'حلل مجموعات الاحتفاظ: هل المجموعات الشهرية تستقر أم تنخفض؟', 'description': 'Flat retention curve = PMF. Declining = not yet.'},
                 {'id': 'organic_growth', 'label': 'Measure organic growth: what % of new customers come without you pushing?', 'label_ar': 'قِس النمو العضوي: ما نسبة العملاء الجدد بدون دفع منك؟', 'description': 'Word of mouth is the strongest PMF signal'},
             ],
             'transitions': {'sean_ellis': 'measurement', 'retention_cohorts': 'measurement', 'organic_growth': 'measurement'},
             'max_phase_score': 20},
            {'phase_id': 'measurement', 'title': 'Measuring PMF Quantitatively', 'title_ar': 'قياس ملاءمة المنتج كمياً', 'order': 1,
             'narrative_prompt': 'Sean Ellis survey results: 35% "very disappointed" (close to the 40% threshold). Retention: month-1 retention is 78%, month-3 is 55%, month-6 is 40%. Organic growth: 30% of customers come from referrals. These numbers suggest you\'re close to PMF but not there yet. Where\'s the gap?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'segment_analysis', 'label': 'Segment the data: which customer TYPE has the strongest signals?', 'label_ar': 'قسّم البيانات: أي نوع من العملاء لديه أقوى الإشارات؟', 'description': 'You may have PMF for casual dining but not fast food'},
                 {'id': 'churn_interviews', 'label': 'Interview churned customers: what specifically made them leave?', 'label_ar': 'قابل العملاء المفقودين: ما الذي جعلهم يغادرون تحديداً؟', 'description': 'The gap between almost-PMF and PMF is in churn reasons'},
                 {'id': 'power_users', 'label': 'Study power users: what do the "very disappointed" customers have in common?', 'label_ar': 'ادرس المستخدمين القويين: ما المشترك بين عملاء "محبطين جداً"؟', 'description': 'Your ideal customer profile is hiding in the data'},
             ],
             'transitions': {'segment_analysis': 'gap_closing', 'churn_interviews': 'gap_closing', 'power_users': 'gap_closing'},
             'max_phase_score': 25},
            {'phase_id': 'gap_closing', 'title': 'Closing the PMF Gap', 'title_ar': 'سد فجوة ملاءمة المنتج', 'order': 2,
             'narrative_prompt': 'Analysis reveals: casual dining restaurants (10-30 staff) with a tech-savvy manager have 90% month-3 retention and 52% say "very disappointed." Fast food chains (your original target) have 30% retention and don\'t value the product. You have PMF for a subset. Now what?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'narrow_focus', 'label': 'Narrow your ICP: go all-in on casual dining, stop targeting fast food', 'label_ar': 'ضيّق ملف عميلك: ركز كلياً على المطاعم العادية، أوقف الوجبات السريعة', 'description': 'Do one thing extraordinarily well before expanding'},
                 {'id': 'fix_fast_food', 'label': 'Invest in making the product work for fast food too', 'label_ar': 'استثمر في جعل المنتج يعمل للوجبات السريعة أيضاً', 'description': 'Bigger market, but splits your focus'},
                 {'id': 'adjacent', 'label': 'Expand to adjacent: bars, coffee shops, small retail (same profile as casual dining)', 'label_ar': 'توسع لمجاور: بارات، مقاهي، تجزئة صغيرة (نفس ملف المطاعم العادية)', 'description': 'Same buyer persona, different vertical — leverage your strength'},
             ],
             'transitions': {'narrow_focus': 'acceleration', 'fix_fast_food': 'acceleration', 'adjacent': 'acceleration'},
             'max_phase_score': 25},
            {'phase_id': 'acceleration', 'title': 'PMF Acceleration', 'title_ar': 'تسريع ملاءمة المنتج', 'order': 3,
             'narrative_prompt': 'You narrow to casual dining. Month 8: Sean Ellis hits 48% "very disappointed" for this segment. Retention flattens at 65% month-6. Referral rate doubles. You have PMF. Now the instinct is to scale immediately — but your advisor warns: "PMF is fragile. One bad product decision can break it."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'document_playbook', 'label': 'Document what works: sales playbook, onboarding process, feature priorities', 'label_ar': 'وثّق ما ينجح: دليل المبيعات، عملية التهيئة، أولويات الميزات', 'description': 'Codify before scaling — what works when YOU do it must work when others do it'},
                 {'id': 'cautious_scale', 'label': 'Scale gradually: 2x growth/month, monitor PMF metrics weekly', 'label_ar': 'وسّع تدريجياً: نمو ضعفين/شهر، راقب مقاييس PMF أسبوعياً', 'description': 'Grow fast enough to matter, slow enough to catch problems'},
                 {'id': 'hire_first', 'label': 'Make your first key hire: head of customer success to protect retention', 'label_ar': 'وظف أول شخص رئيسي: رئيس نجاح العملاء لحماية الاحتفاظ', 'description': 'Retention is your moat — protect it with dedicated resources'},
             ],
             'transitions': {'default': 'pmf_reflection'},
             'max_phase_score': 20},
            {'phase_id': 'pmf_reflection', 'title': 'PMF Reflection & Next Phase', 'title_ar': 'تأمل PMF والمرحلة التالية', 'order': 4,
             'narrative_prompt': 'Month 10: 80 customers, $8.5K MRR, growing 25%/month. PMF is real. An investor offers a $1.5M seed round. Before taking it, reflect: what did finding PMF teach you? And what are the biggest risks to maintaining it as you scale?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'take_funding', 'label': 'Take the funding: use it to scale sales and engineering', 'label_ar': 'خذ التمويل: استخدمه لتوسيع المبيعات والهندسة', 'description': 'Capital accelerates growth — but adds pressure and dilution'},
                 {'id': 'bootstrap', 'label': 'Continue bootstrapping: $8.5K MRR can fund 1 hire, grow profitably', 'label_ar': 'استمر في التمويل الذاتي: 8.5 ألف$ MRR يمول توظيفاً واحداً، نمو مربح', 'description': 'Full control, slower growth, higher ownership'},
                 {'id': 'strategic', 'label': 'Seek a strategic investor in the restaurant industry (not just financial capital)', 'label_ar': 'ابحث عن مستثمر استراتيجي في صناعة المطاعم (ليس رأس مال فقط)', 'description': 'Capital + distribution + credibility in one package'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _pitch_deck(self):
        return [
            {'phase_id': 'story_arc', 'title': 'Pitch Deck Story Arc', 'title_ar': 'قوس قصة العرض التقديمي', 'order': 0,
             'narrative_prompt': 'You need to raise a $1.5M seed round. An investor agrees to a 30-minute meeting next week. You need a pitch deck. The most common mistake: 20 slides of features and market data with no narrative thread. Great decks tell a story. What\'s yours?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'problem_hero', 'label': 'Problem → Hero → Solution → Traction → Vision arc', 'label_ar': 'مشكلة ← بطل ← حل ← جذب ← رؤية', 'description': 'Classic startup narrative: the world has a problem, you have the answer'},
                 {'id': 'traction_first', 'label': 'Lead with traction: "80 customers, $8.5K MRR, 25% m/m growth"', 'label_ar': 'قُد بالجذب: "80 عميل، 8.5 ألف$ MRR، نمو 25% شهرياً"', 'description': 'Numbers first — if traction is strong, lead with it'},
                 {'id': 'vision_back', 'label': 'Big vision → current reality → bridge (how you get there)', 'label_ar': 'رؤية كبيرة ← الواقع الحالي ← الجسر (كيف تصل)', 'description': 'Inspire first, then show you have a credible plan'},
             ],
             'transitions': {'problem_hero': 'slide_content', 'traction_first': 'slide_content', 'vision_back': 'slide_content'},
             'max_phase_score': 20},
            {'phase_id': 'slide_content', 'title': 'Core Slide Content', 'title_ar': 'محتوى الشرائح الأساسية', 'order': 1,
             'narrative_prompt': 'You have 12 slides to work with. Industry standard sections: Problem, Solution, Market Size, Business Model, Traction, Team, Competition, and Ask. Each slide should make ONE point. The most important slides (that investors dwell on): traction, team, and market size.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'data_heavy', 'label': 'Data-heavy slides: charts, metrics, cohort data on every slide', 'label_ar': 'شرائح غنية بالبيانات: رسوم ومقاييس وبيانات مجموعات في كل شريحة', 'description': 'Credible and analytical, may feel cold'},
                 {'id': 'customer_stories', 'label': 'Weave customer stories throughout: real quotes, before/after examples', 'label_ar': 'ادمج قصص العملاء: اقتباسات حقيقية، أمثلة قبل/بعد', 'description': 'Emotional resonance, shows you know your customer'},
                 {'id': 'minimal', 'label': 'Minimal slides: big text, few words, you are the presentation (not the slides)', 'label_ar': 'شرائح بسيطة: نص كبير، كلمات قليلة، أنت العرض (وليست الشرائح)', 'description': 'Relies on your verbal delivery being excellent'},
             ],
             'transitions': {'data_heavy': 'competitive_slide', 'customer_stories': 'competitive_slide', 'minimal': 'competitive_slide'},
             'max_phase_score': 25},
            {'phase_id': 'competitive_slide', 'title': 'Competitive Positioning', 'title_ar': 'التموضع التنافسي', 'order': 2,
             'narrative_prompt': 'The competition slide is tricky. You have 5 competitors, 2 well-funded ($10M+ raised). Saying "we have no competition" is a red flag. Saying "we\'re better at everything" is unbelievable. You need to honestly position yourself while showing a defensible advantage.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'quadrant', 'label': '2x2 quadrant: pick axes where you win (e.g., ease of use vs. feature depth)', 'label_ar': 'مصفوفة 2x2: اختر محاور تربح فيها (سهولة الاستخدام مقابل عمق الميزات)', 'description': 'Visual, easy to understand, but can feel cherry-picked'},
                 {'id': 'differentiation', 'label': 'Focus on differentiation: "Here\'s what we do that NO ONE else does"', 'label_ar': 'ركز على التمايز: "إليك ما نفعله ولا يفعله أي أحد آخر"', 'description': 'One unique wedge is more memorable than a feature comparison'},
                 {'id': 'category_creation', 'label': 'Create a new category: "We\'re not a scheduling tool, we\'re a labor intelligence platform"', 'label_ar': 'إنشاء فئة جديدة: "لسنا أداة جدولة، نحن منصة ذكاء عمالي"', 'description': 'Own a category instead of competing in one — ambitious play'},
             ],
             'transitions': {'quadrant': 'rehearsal', 'differentiation': 'rehearsal', 'category_creation': 'rehearsal'},
             'max_phase_score': 25},
            {'phase_id': 'rehearsal', 'title': 'Pitch Rehearsal', 'title_ar': 'تدريب العرض', 'order': 3,
             'narrative_prompt': 'Deck is done. You rehearse with your advisor. Feedback: "You spend 5 minutes on the problem slide — investors already get it. Your traction slide is buried at slide 9 — put it earlier. Your ask slide just says \'$1.5M\' — tell them what you\'ll do with the money." Iterate the deck.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'reorder', 'label': 'Restructure: move traction to slide 3, compress problem to 1 slide', 'label_ar': 'أعد الهيكلة: انقل الجذب للشريحة 3، اضغط المشكلة في شريحة واحدة', 'description': 'Front-load the strongest material'},
                 {'id': 'use_of_funds', 'label': 'Add detailed use of funds: 50% engineering, 30% sales, 20% ops with milestones', 'label_ar': 'أضف استخدام التمويل بالتفصيل: 50% هندسة، 30% مبيعات، 20% عمليات مع معالم', 'description': 'Shows you\'ve thought about capital allocation'},
                 {'id': 'practice_qa', 'label': 'Practice the Q&A: prepare for "What if a competitor copies this?" and "Why now?"', 'label_ar': 'تمرن على الأسئلة: استعد لـ"ماذا لو نسخ منافس هذا؟" و"لماذا الآن؟"', 'description': 'The pitch is 15 minutes, the Q&A is where deals are won or lost'},
             ],
             'transitions': {'default': 'pitch_reflection'},
             'max_phase_score': 20},
            {'phase_id': 'pitch_reflection', 'title': 'Post-Pitch Reflection', 'title_ar': 'تأمل ما بعد العرض', 'order': 4,
             'narrative_prompt': 'You\'ve pitched 8 investors this month. Results: 2 passed immediately, 3 want a second meeting, 2 are "interested but want to see another month of data," and 1 made a verbal offer. The fundraising process is longer than expected. What do you optimize?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'create_urgency', 'label': 'Create FOMO: tell all interested investors that you have one offer on the table', 'label_ar': 'خلق الخوف من الفوات: أخبر جميع المستثمرين المهتمين أن لديك عرضاً واحداً', 'description': 'Competitive dynamics speed up decisions'},
                 {'id': 'iterate_deck', 'label': 'Iterate the deck based on the questions you got — fill the gaps preemptively', 'label_ar': 'كرر العرض بناءً على الأسئلة التي حصلت عليها — املأ الفجوات استباقياً', 'description': 'Each pitch teaches you what investors care about'},
                 {'id': 'warm_intros', 'label': 'Ask the 3 interested investors for warm introductions to other investors', 'label_ar': 'اطلب من المستثمرين الثلاثة المهتمين تعريفات دافئة لمستثمرين آخرين', 'description': 'Expand the top of the fundraising funnel'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _investor_pitch(self):
        return [
            {'phase_id': 'opening', 'title': 'The Opening', 'title_ar': 'الافتتاحية', 'order': 0,
             'narrative_prompt': 'You walk into the investor\'s office. Three partners are in the room — more than expected. The lead partner starts: "We have 30 minutes. Tell us why we should invest." Your pitch deck is 12 slides. The room feels formal. First impressions matter. How do you open?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'personal_story', 'label': 'Personal story: "I watched my family\'s restaurant fail because of scheduling chaos"', 'label_ar': 'قصة شخصية: "شاهدت مطعم عائلتي يفشل بسبب فوضى الجدولة"', 'description': 'Emotional hook, establishes founder-market fit'},
                 {'id': 'bold_claim', 'label': 'Bold claim: "Restaurant labor is a $300B problem and nobody\'s solved it properly"', 'label_ar': 'ادعاء جريء: "عمالة المطاعم مشكلة بـ300 مليار$ ولم يحلها أحد بشكل صحيح"', 'description': 'Sets high stakes, needs to be backed up quickly'},
                 {'id': 'customer_quote', 'label': 'Customer voice: "Last week, a customer told me: \'Your tool saved my restaurant\'"', 'label_ar': 'صوت العميل: "الأسبوع الماضي، قال لي عميل: \'أداتك أنقذت مطعمي\'"', 'description': 'Third-party validation is more credible than self-praise'},
             ],
             'transitions': {'personal_story': 'tough_questions', 'bold_claim': 'tough_questions', 'customer_quote': 'tough_questions'},
             'max_phase_score': 15},
            {'phase_id': 'tough_questions', 'title': 'Handling Tough Questions', 'title_ar': 'التعامل مع الأسئلة الصعبة', 'order': 1,
             'narrative_prompt': 'You\'re 10 minutes in, on the traction slide. The senior partner interrupts: "7Shifts has $100M in funding and 30,000 restaurants. Why won\'t they crush you?" This is the killer question. Your answer determines whether the meeting continues or politely ends.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'niche_advantage', 'label': '"7Shifts serves enterprises. We own the underserved casual dining segment they ignore."', 'label_ar': '"7Shifts تخدم المؤسسات. نحن نملك شريحة المطاعم العادية المهملة."', 'description': 'Clear differentiation, admits the competitor is strong'},
                 {'id': 'product_wedge', 'label': '"Our AI-first approach generates schedules in 1 click. They require manual setup."', 'label_ar': '"نهجنا بالذكاء الاصطناعي أولاً يولد جداول بنقرة واحدة. هم يحتاجون إعداداً يدوياً."', 'description': 'Technical moat, needs demo to be credible'},
                 {'id': 'honest_framing', 'label': '"They validated the market for us. We\'re building something different for a different buyer."', 'label_ar': '"هم أثبتوا السوق لنا. نحن نبني شيئاً مختلفاً لمشترٍ مختلف."', 'description': 'Confident without being dismissive of the competitor'},
             ],
             'transitions': {'niche_advantage': 'the_ask', 'product_wedge': 'the_ask', 'honest_framing': 'the_ask'},
             'max_phase_score': 25},
            {'phase_id': 'the_ask', 'title': 'The Ask', 'title_ar': 'الطلب', 'order': 2,
             'narrative_prompt': 'You reach the ask slide: "$1.5M seed at $6M pre-money valuation." The partner says: "Walk me through your valuation logic." Seed valuations are more art than science, but you need to justify your number without sounding either desperate or unreasonable.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'comparable', 'label': 'Reference comparable seed rounds in restaurant tech: "$5-8M pre is standard"', 'label_ar': 'إشارة إلى جولات بذرية مماثلة في تقنية المطاعم: "5-8 مليون$ تقييم قياسي"', 'description': 'Market-based justification, shows you\'ve done research'},
                 {'id': 'milestone_based', 'label': '"$1.5M gets us to $50K MRR in 12 months, which supports a $15M Series A valuation"', 'label_ar': '"1.5 مليون$ توصلنا لـ50 ألف$ MRR في 12 شهراً، مما يدعم تقييم Series A بـ15 مليون$"', 'description': 'Shows the investor the path to their return'},
                 {'id': 'flexible', 'label': '"We\'re flexible on structure. The right partner matters more than the valuation."', 'label_ar': '"نحن مرنون في الهيكل. الشريك المناسب أهم من التقييم."', 'description': 'Builds rapport, but signals you may accept worse terms'},
             ],
             'transitions': {'comparable': 'closing', 'milestone_based': 'closing', 'flexible': 'closing'},
             'max_phase_score': 25},
            {'phase_id': 'closing', 'title': 'Closing the Meeting', 'title_ar': 'إغلاق الاجتماع', 'order': 3,
             'narrative_prompt': 'The meeting ran 45 minutes — 15 over schedule. Good sign. The lead partner says: "This is interesting. We\'ll discuss internally and get back to you next week." You know that "we\'ll get back to you" often means "we\'re passing politely." How do you close strong?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'next_step', 'label': '"Great — can I schedule a follow-up for Thursday? I can bring a customer reference."', 'label_ar': '"رائع — هل يمكنني جدولة متابعة ليوم الخميس؟ يمكنني إحضار مرجع عميل."', 'description': 'Specific next step prevents the fade-away'},
                 {'id': 'direct_ask', 'label': '"I\'d love honest feedback: what concerns would prevent you from investing?"', 'label_ar': '"أحب ملاحظات صريحة: ما المخاوف التي ستمنعكم من الاستثمار؟"', 'description': 'Direct, might surface fixable objections on the spot'},
                 {'id': 'fomo', 'label': '"We\'re closing the round in 3 weeks. I have one other term sheet in discussion."', 'label_ar': '"نحن نغلق الجولة في 3 أسابيع. لدي ورقة شروط أخرى قيد النقاش."', 'description': 'Creates urgency, only works if it\'s true'},
             ],
             'transitions': {'default': 'post_meeting'},
             'max_phase_score': 20},
            {'phase_id': 'post_meeting', 'title': 'Post-Meeting Follow-Up', 'title_ar': 'المتابعة بعد الاجتماع', 'order': 4,
             'narrative_prompt': 'It\'s been 48 hours since the meeting. No response yet. Your co-founder says "Just wait, don\'t seem desperate." Your advisor says "Follow up with something valuable, not just a check-in." What\'s your move?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'value_add', 'label': 'Send a brief email with a new data point: "We signed 5 more customers since our meeting"', 'label_ar': 'أرسل بريداً موجزاً بنقطة بيانات جديدة: "وقعنا 5 عملاء آخرين منذ اجتماعنا"', 'description': 'Shows momentum, gives them a reason to re-engage'},
                 {'id': 'customer_intro', 'label': 'Offer to connect them with a happy customer for reference', 'label_ar': 'اعرض توصيلهم بعميل سعيد للمرجعية', 'description': 'Third-party validation is the most compelling follow-up'},
                 {'id': 'patience', 'label': 'Wait until they respond — respect their process', 'label_ar': 'انتظر حتى يردوا — احترم عمليتهم', 'description': 'Some firms have a weekly partner meeting — timing matters'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _term_sheet(self):
        return [
            {'phase_id': 'term_sheet_review', 'title': 'Term Sheet Review', 'title_ar': 'مراجعة ورقة الشروط', 'order': 0,
             'narrative_prompt': 'The investor sends a term sheet: $1.5M on a $5M pre-money valuation (you asked for $6M), 1x non-participating liquidation preference, standard vesting, and a board seat for the lead investor. Your first reaction: excitement. But your advisor says "Read every word. The devil is in the details."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'lawyer_review', 'label': 'Have a startup lawyer review before responding (will cost $2-5K)', 'label_ar': 'اطلب مراجعة محامي شركات ناشئة قبل الرد (ستكلف 2-5 آلاف$)', 'description': 'Essential — terms have 10+ year consequences'},
                 {'id': 'compare', 'label': 'Compare each term against market standards using term sheet guides', 'label_ar': 'قارن كل شرط بمعايير السوق باستخدام أدلة أوراق الشروط', 'description': 'Educate yourself before engaging a lawyer'},
                 {'id': 'founder_friends', 'label': 'Ask 3 founders who raised recently to review and share their experience', 'label_ar': 'اطلب من 3 مؤسسين جمعوا تمويلاً مؤخراً المراجعة ومشاركة تجربتهم', 'description': 'Peer insight on what\'s standard vs. aggressive'},
             ],
             'transitions': {'lawyer_review': 'valuation_negotiation', 'compare': 'valuation_negotiation', 'founder_friends': 'valuation_negotiation'},
             'max_phase_score': 20},
            {'phase_id': 'valuation_negotiation', 'title': 'Valuation Negotiation', 'title_ar': 'مفاوضة التقييم', 'order': 1,
             'narrative_prompt': 'The $5M pre-money means you give up 23% of the company ($1.5M / $6.5M post-money). At $6M pre, it would be 20%. That 3% difference is worth ~$300K at a $10M exit but $3M at a $100M exit. Your lawyer says the terms are "reasonable but negotiate the valuation up." How?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'counter_data', 'label': 'Counter at $5.5M with supporting traction data since the first meeting', 'label_ar': 'عرض مضاد بـ5.5 مليون$ مع بيانات جذب داعمة منذ الاجتماع الأول', 'description': 'Split the difference, justify with new data'},
                 {'id': 'alternative_terms', 'label': 'Accept $5M but negotiate a smaller option pool (15% instead of 20%)', 'label_ar': 'اقبل 5 مليون$ لكن فاوض على مجموعة خيارات أصغر (15% بدلاً من 20%)', 'description': 'Option pool comes from founders\' share — smaller pool = higher effective valuation'},
                 {'id': 'accept', 'label': 'Accept the $5M — $1M difference isn\'t worth risking the deal', 'label_ar': 'اقبل الـ5 مليون$ — الفرق مليون$ لا يستحق المخاطرة بالصفقة', 'description': 'Relationship with the right investor > optimal terms'},
             ],
             'transitions': {'counter_data': 'protective_terms', 'alternative_terms': 'protective_terms', 'accept': 'protective_terms'},
             'max_phase_score': 25},
            {'phase_id': 'protective_terms', 'title': 'Protective Terms Review', 'title_ar': 'مراجعة الشروط الحمائية', 'order': 2,
             'narrative_prompt': 'Your lawyer flags some terms: pro-rata rights (investor can invest in future rounds to maintain ownership), information rights (quarterly financials), and a participation right on the liquidation preference. The participation right means the investor gets their money back PLUS their pro-rata share of remaining proceeds.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'push_back_participation', 'label': 'Push back on participating preferred: request non-participating', 'label_ar': 'ارفض المشاركة التفضيلية: اطلب عدم المشاركة', 'description': 'Participating preferred is investor-friendly — non-participating is standard at seed'},
                 {'id': 'cap_participation', 'label': 'Accept participating but with a 3x cap', 'label_ar': 'اقبل المشاركة لكن مع سقف 3 أضعاف', 'description': 'Compromise: limits downside protection to reasonable multiple'},
                 {'id': 'trade', 'label': 'Accept the terms but trade for something else: remove the board seat', 'label_ar': 'اقبل الشروط لكن تبادل لشيء آخر: أزل مقعد مجلس الإدارة', 'description': 'Board seats at seed stage can create governance overhead'},
             ],
             'transitions': {'push_back_participation': 'final_negotiation', 'cap_participation': 'final_negotiation', 'trade': 'final_negotiation'},
             'max_phase_score': 25},
            {'phase_id': 'final_negotiation', 'title': 'Final Negotiation', 'title_ar': 'المفاوضة النهائية', 'order': 3,
             'narrative_prompt': 'You\'re close to agreement. One last sticking point: the investor wants an anti-dilution clause (full ratchet) that protects them if the next round is at a lower valuation. Your lawyer is alarmed: "Full ratchet is aggressive. Standard is broad-based weighted average."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'weighted_average', 'label': 'Firmly request broad-based weighted average — this is a hill to die on', 'label_ar': 'اطلب بحزم المتوسط المرجح العريض — هذه معركة لا تتنازل عنها', 'description': 'Full ratchet can devastate founders in a down round'},
                 {'id': 'pay_to_play', 'label': 'Accept weighted average but add pay-to-play: investor must invest in next round to keep protections', 'label_ar': 'اقبل المتوسط المرجح لكن أضف ادفع للعب: المستثمر يجب أن يستثمر في الجولة التالية للحفاظ على الحماية', 'description': 'Ensures the investor supports you in tough times'},
                 {'id': 'walk_away_threat', 'label': 'Be willing to walk away if they insist on full ratchet', 'label_ar': 'كن مستعداً للانسحاب إذا أصروا على التعديل الكامل', 'description': 'Full ratchet at seed suggests an investor who will be difficult'},
             ],
             'transitions': {'default': 'closing_deal'},
             'max_phase_score': 20},
            {'phase_id': 'closing_deal', 'title': 'Closing the Deal', 'title_ar': 'إغلاق الصفقة', 'order': 4,
             'narrative_prompt': 'Terms are agreed: $1.5M at $5.5M pre-money, non-participating 1x liquidation preference, broad-based weighted average anti-dilution, 20% option pool, board observer seat (not full seat), and standard pro-rata rights. Time to close. What final steps do you prioritize?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'speed', 'label': 'Close as fast as possible: deals die in due diligence delays', 'label_ar': 'أغلق بأسرع ما يمكن: الصفقات تموت في تأخيرات العناية الواجبة', 'description': 'Momentum matters — every day is a risk of the investor getting cold feet'},
                 {'id': 'thorough_dd', 'label': 'Be thorough with legal docs: read every word of the final agreements', 'label_ar': 'كن دقيقاً مع الوثائق القانونية: اقرأ كل كلمة في الاتفاقيات النهائية', 'description': 'Rushed closings lead to regret — take the time to get it right'},
                 {'id': 'relationship', 'label': 'Set up a monthly check-in cadence with the investor before closing', 'label_ar': 'أنشئ إيقاع تحقق شهري مع المستثمر قبل الإغلاق', 'description': 'Start the relationship well — alignment now prevents conflict later'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _growth_channels(self):
        return [
            {'phase_id': 'channel_brainstorm', 'title': 'Growth Channel Brainstorm', 'title_ar': 'عصف ذهني لقنوات النمو', 'order': 0,
             'narrative_prompt': 'Post-funding: you have $1.5M and 12 months to get to $50K MRR (from $8.5K). That requires ~5x growth. Referrals got you to $8.5K but won\'t scale to $50K. You need to find 1-2 scalable acquisition channels. The "Bullseye Framework" says: brainstorm all channels, then test the top 3.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'paid', 'label': 'Test paid channels: Google Ads targeting "restaurant scheduling software"', 'label_ar': 'اختبر القنوات المدفوعة: إعلانات Google تستهدف "برنامج جدولة المطاعم"', 'description': 'Fast to test, measurable, but restaurant keywords are competitive'},
                 {'id': 'content', 'label': 'Test content marketing: SEO blog targeting restaurant management topics', 'label_ar': 'اختبر تسويق المحتوى: مدونة SEO تستهدف مواضيع إدارة المطاعم', 'description': 'Free traffic over time, slow to start (3-6 months)'},
                 {'id': 'partnerships', 'label': 'Test partnerships: integrate with POS systems that restaurants already use', 'label_ar': 'اختبر الشراكات: التكامل مع أنظمة نقاط البيع التي تستخدمها المطاعم', 'description': 'Distribution through existing channels, long sales cycle'},
             ],
             'transitions': {'paid': 'channel_testing', 'content': 'channel_testing', 'partnerships': 'channel_testing'},
             'max_phase_score': 20},
            {'phase_id': 'channel_testing', 'title': 'Channel Testing Sprint', 'title_ar': 'سباق اختبار القنوات', 'order': 1,
             'narrative_prompt': 'You allocate $5K and 2 weeks per channel test. Results: Google Ads CPA = $180 (your target is $100). Content got 500 visitors but 0 signups (wrong audience). Partnership with a POS company generated 15 qualified leads. The partnership channel is promising but hard to scale quickly.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'optimize_paid', 'label': 'Optimize Google Ads: better keywords, landing pages, retargeting to hit $100 CPA', 'label_ar': 'حسّن Google Ads: كلمات أفضل، صفحات هبوط، إعادة استهداف للوصول لـ100$ CPA', 'description': 'CPA of $180 is close — optimization could close the gap'},
                 {'id': 'double_partnerships', 'label': 'Sign 5 more POS partnerships: if 1 generated 15 leads, 5 could generate 75', 'label_ar': 'وقّع 5 شراكات POS إضافية: إذا أنتجت واحدة 15 عميلاً، 5 يمكن أن تنتج 75', 'description': 'Scale what\'s working, but partnership timelines are slow'},
                 {'id': 'new_channel', 'label': 'Test 2 new channels: Facebook groups for restaurant owners + cold email', 'label_ar': 'اختبر قناتين جديدتين: مجموعات فيسبوك لأصحاب المطاعم + بريد بارد', 'description': 'Don\'t commit yet — keep searching for the one channel that clicks'},
             ],
             'transitions': {'optimize_paid': 'unit_economics', 'double_partnerships': 'unit_economics', 'new_channel': 'unit_economics'},
             'max_phase_score': 25},
            {'phase_id': 'unit_economics', 'title': 'Unit Economics Validation', 'title_ar': 'التحقق من اقتصاديات الوحدة', 'order': 2,
             'narrative_prompt': 'Month 2 of testing: Google Ads optimized to $120 CPA (still above target). Partnerships generating 20 leads/month. A new channel emerged: a restaurant industry podcast sponsorship ($500/episode) that drove 30 qualified leads from one episode. Now validate the unit economics.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'ltv_cac', 'label': 'Calculate LTV:CAC ratio for each channel: need >3:1 to be sustainable', 'label_ar': 'احسب نسبة LTV:CAC لكل قناة: تحتاج >3:1 لتكون مستدامة', 'description': 'The fundamental growth equation — are you building or burning?'},
                 {'id': 'payback', 'label': 'Calculate payback period: how many months to recoup the acquisition cost?', 'label_ar': 'احسب فترة الاسترداد: كم شهراً لاسترداد تكلفة الاكتساب؟', 'description': 'With $1.5M in the bank, payback period determines burn rate'},
                 {'id': 'cohort_revenue', 'label': 'Analyze revenue cohorts by channel: do partnership customers retain better?', 'label_ar': 'حلل مجموعات الإيرادات حسب القناة: هل عملاء الشراكات يبقون أكثر؟', 'description': 'Not all customers are equal — channel affects quality'},
             ],
             'transitions': {'ltv_cac': 'scaling', 'payback': 'scaling', 'cohort_revenue': 'scaling'},
             'max_phase_score': 25},
            {'phase_id': 'scaling', 'title': 'Channel Scaling', 'title_ar': 'توسيع القنوات', 'order': 3,
             'narrative_prompt': 'Results: Podcast sponsorships have LTV:CAC of 5:1 (best), partnerships 3.5:1, Google Ads 2.1:1 (below threshold). The podcast channel is great but limited: only 10 relevant podcasts exist. You can\'t build a $50K MRR business on podcasts alone. How do you scale?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'podcast_plus', 'label': 'Maximize podcasts + add adjacent channels: YouTube, newsletter sponsorships', 'label_ar': 'عظّم البودكاست + أضف قنوات مجاورة: YouTube، رعاية النشرات', 'description': 'Same buyer behavior (consuming content), different formats'},
                 {'id': 'referral_program', 'label': 'Build a formal referral program: $200 credit per successful referral', 'label_ar': 'بناء برنامج إحالة رسمي: 200$ رصيد لكل إحالة ناجحة', 'description': 'Systemize what was already working organically'},
                 {'id': 'outbound_team', 'label': 'Hire a BDR to run outbound: cold email + LinkedIn + local events', 'label_ar': 'وظف مندوب تطوير أعمال للتواصل: بريد بارد + LinkedIn + أحداث محلية', 'description': 'Human-powered channel that scales with headcount'},
             ],
             'transitions': {'default': 'growth_review'},
             'max_phase_score': 20},
            {'phase_id': 'growth_review', 'title': 'Growth Channel Review', 'title_ar': 'مراجعة قنوات النمو', 'order': 4,
             'narrative_prompt': 'Month 6 review: MRR is $28K (target: $50K at month 12). Growing 18%/month. Top channels: referral program (35%), partnerships (30%), podcasts/content (20%), outbound (15%). You\'re on track but need to maintain momentum. What\'s the Q3 growth strategy?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'optimize_winners', 'label': 'Double budget on referrals and partnerships — ride what\'s working', 'label_ar': 'ضاعف الميزانية على الإحالات والشراكات — ركب ما ينجح', 'description': 'Focus beats diversification at this stage'},
                 {'id': 'product_led', 'label': 'Invest in product-led growth: free tier that spreads virally within restaurants', 'label_ar': 'استثمر في النمو بقيادة المنتج: مستوى مجاني ينتشر بين المطاعم', 'description': 'Employees using the app become the sales channel'},
                 {'id': 'geographic', 'label': 'Expand geographically: replicate the playbook in 3 new cities', 'label_ar': 'توسع جغرافياً: كرر الدليل في 3 مدن جديدة', 'description': 'Proven playbook + new market = more volume'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
