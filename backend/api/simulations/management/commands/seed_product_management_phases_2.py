"""Seed phases for Product Management templates batch 2: strategic-trade-offs, user-stories, prd-writing, acceptance-criteria, stakeholder-comms."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Product Management batch 2 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'strategic-trade-offs': self._strategic_trade_offs(),
            'user-stories': self._user_stories(),
            'prd-writing': self._prd_writing(),
            'acceptance-criteria': self._acceptance_criteria(),
            'stakeholder-comms': self._stakeholder_comms(),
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

    def _strategic_trade_offs(self):
        return [
            {'phase_id': 'diagnosing_the_stall', 'title': 'Diagnosing the Stall', 'title_ar': 'تشخيص التوقف', 'order': 0,
             'narrative_prompt': 'You are a PM at a two-sided marketplace platform where revenue has been flat for two consecutive quarters. Seller churn is creeping up while buyer acquisition costs have doubled. Your VP of Product asks you to identify whether the growth stall is fundamentally a supply-side problem (sellers leaving) or a demand-side problem (not enough buyers). The answer will determine the next quarter\'s entire roadmap.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'analyze_seller_health', 'label': 'Analyze seller health metrics: churn rate, listing frequency, and revenue per seller', 'label_ar': 'حلل مقاييس صحة البائعين: معدل التسرب، تكرار العروض، والإيرادات لكل بائع', 'description': 'Focus on the supply side to see if seller degradation is the root cause'},
                 {'id': 'analyze_buyer_funnel', 'label': 'Map the buyer acquisition funnel: impressions to signup to first purchase', 'label_ar': 'ارسم قمع اكتساب المشترين: من الظهور إلى التسجيل إلى أول عملية شراء', 'description': 'Focus on demand to see if the bottleneck is in attracting or converting buyers'},
                 {'id': 'compare_both_sides', 'label': 'Run a marketplace health scorecard comparing both sides simultaneously', 'label_ar': 'أجرِ بطاقة أداء صحة السوق لمقارنة كلا الجانبين في وقت واحد', 'description': 'Holistic view avoids premature conclusions about which side is the bottleneck'},
             ],
             'transitions': {'analyze_seller_health': 'data_deep_dive', 'analyze_buyer_funnel': 'data_deep_dive', 'compare_both_sides': 'data_deep_dive'},
             'max_phase_score': 20},
            {'phase_id': 'data_deep_dive', 'title': 'Data Deep Dive', 'title_ar': 'تعمق في البيانات', 'order': 1,
             'narrative_prompt': 'Your data team delivers the analysis. Seller-side: top-quartile sellers are stable, but the long tail (60% of sellers) has seen a 25% drop in transactions. Buyer-side: new buyer signups are flat, but repeat purchase rate dropped from 40% to 28%. The data is ambiguous — both sides are underperforming, but for different reasons. You need to determine which side is the bottleneck before committing resources.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'cohort_analysis', 'label': 'Run cohort analysis on buyer retention segmented by seller quality', 'label_ar': 'أجرِ تحليل المجموعات على احتفاظ المشترين مقسماً حسب جودة البائع', 'description': 'Tests the hypothesis that poor seller experience is causing buyer churn'},
                 {'id': 'unit_economics_comparison', 'label': 'Compare unit economics: cost to retain a seller vs. cost to acquire a new buyer', 'label_ar': 'قارن اقتصاديات الوحدة: تكلفة الاحتفاظ ببائع مقابل تكلفة اكتساب مشترٍ جديد', 'description': 'Follow the money to see which investment has better ROI'},
                 {'id': 'seller_exit_interviews', 'label': 'Conduct exit interviews with recently churned sellers to find fixable pain points', 'label_ar': 'أجرِ مقابلات خروج مع البائعين المتسربين مؤخراً لإيجاد نقاط ألم قابلة للإصلاح', 'description': 'Qualitative data may reveal issues the numbers miss'},
             ],
             'transitions': {'cohort_analysis': 'strategic_bet', 'unit_economics_comparison': 'strategic_bet', 'seller_exit_interviews': 'strategic_bet'},
             'max_phase_score': 25},
            {'phase_id': 'strategic_bet', 'title': 'Strategic Bet', 'title_ar': 'الرهان الاستراتيجي', 'order': 2,
             'narrative_prompt': 'The cohort data reveals that buyers who interact with top-quartile sellers have 3x higher retention. The long-tail sellers are providing poor experiences that poison the buyer side. However, investing in seller tools means no new buyer features for a full quarter. Your CEO is pushing for growth metrics, and your head of marketing is begging for buyer acquisition features. The data supports investing in sellers, but the organizational pressure favors buyers.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'invest_seller_tools', 'label': 'Go all-in on seller tools: better analytics, automated pricing, and quality coaching', 'label_ar': 'استثمر بالكامل في أدوات البائعين: تحليلات أفضل، تسعير آلي، وتدريب جودة', 'description': 'Fix the root cause even though it means a quarter with no visible buyer growth'},
                 {'id': 'invest_buyer_acquisition', 'label': 'Prioritize buyer acquisition: new referral program, improved onboarding, and SEO push', 'label_ar': 'أعطِ الأولوية لاكتساب المشترين: برنامج إحالة جديد، تحسين التهيئة، ودفع SEO', 'description': 'Satisfy stakeholder demands and show growth numbers even if retention stays weak'},
                 {'id': 'balanced_approach', 'label': 'Split resources 60/40: seller quality improvements plus a lightweight buyer referral program', 'label_ar': 'قسّم الموارد 60/40: تحسينات جودة البائعين مع برنامج إحالة مشترين خفيف', 'description': 'Hedge the bet but risk doing neither side well enough to move the needle'},
             ],
             'transitions': {'invest_seller_tools': 'resource_allocation', 'invest_buyer_acquisition': 'resource_allocation', 'balanced_approach': 'resource_allocation'},
             'max_phase_score': 25},
            {'phase_id': 'resource_allocation', 'title': 'Resource Allocation', 'title_ar': 'تخصيص الموارد', 'order': 3,
             'narrative_prompt': 'You chose your strategic direction. Now you have 12 engineers, 2 designers, and 1 data scientist to allocate across three competing workstreams: the core strategic bet, essential maintenance work that can\'t be deferred, and a surprise urgent request from the partnerships team who just signed a large enterprise deal requiring custom API integrations within 6 weeks. Your engineering manager warns that splitting the team across too many workstreams will slow everything down.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'dedicated_squads', 'label': 'Create two dedicated squads: 8 engineers on strategy, 4 on maintenance plus the API work', 'label_ar': 'أنشئ فريقين مخصصين: 8 مهندسين للاستراتيجية، 4 للصيانة مع عمل الـAPI', 'description': 'Clear ownership and focus, but the smaller squad is overloaded'},
                 {'id': 'sequence_work', 'label': 'Sequence the work: 3 weeks on the API integration first, then full team on strategy', 'label_ar': 'رتّب العمل تسلسلياً: 3 أسابيع على تكامل الـAPI أولاً، ثم الفريق الكامل على الاستراتيجية', 'description': 'Unblock the partnership deal first, then go all-in on the strategic bet'},
                 {'id': 'negotiate_timeline', 'label': 'Push back on the partnership timeline: negotiate 10 weeks instead of 6 to protect strategic work', 'label_ar': 'ادفع ضد جدول الشراكة: فاوض على 10 أسابيع بدلاً من 6 لحماية العمل الاستراتيجي', 'description': 'Protect your core bet but risk losing the enterprise deal'},
             ],
             'transitions': {'default': 'board_update'},
             'max_phase_score': 20},
            {'phase_id': 'board_update', 'title': 'Board Update', 'title_ar': 'تحديث مجلس الإدارة', 'order': 4,
             'narrative_prompt': 'Quarter-end board meeting. The board expected 20% revenue growth; you delivered 5% because you invested in seller tools instead of buyer acquisition. However, seller NPS is up 18 points, long-tail seller churn dropped 40%, and early cohort data shows buyer retention improving. You need to convince the board that a "fix the foundation" quarter was the right call despite missing the growth target.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'leading_indicators', 'label': 'Present leading indicators: show how improved seller health predicts buyer growth next quarter', 'label_ar': 'قدم المؤشرات الاستباقية: أظهر كيف تتنبأ صحة البائعين المحسنة بنمو المشترين في الربع القادم', 'description': 'Reframe the narrative from "missed target" to "invested in durable growth"'},
                 {'id': 'competitive_framing', 'label': 'Frame it competitively: competitors who chased buyer growth are now losing sellers to you', 'label_ar': 'أطّره تنافسياً: المنافسون الذين طاردوا نمو المشترين يخسرون الآن بائعين لصالحك', 'description': 'External validation of the strategy through competitive dynamics'},
                 {'id': 'revised_forecast', 'label': 'Present a revised 12-month forecast showing accelerated growth in Q2-Q4 based on the foundation laid', 'label_ar': 'قدم توقعات 12 شهراً معدلة تُظهر نمواً متسارعاً في الأرباع 2-4 بناءً على الأساس المُرسى', 'description': 'Give the board a concrete path from today\'s investment to tomorrow\'s returns'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _user_stories(self):
        return [
            {'phase_id': 'story_mapping', 'title': 'Story Mapping', 'title_ar': 'رسم خريطة القصص', 'order': 0,
             'narrative_prompt': 'Your team has been tasked with building a collaborative editing feature for your project management tool. The design team delivered a 40-page spec with real-time cursors, inline comments, version history, and simultaneous editing. Engineering has never built real-time collaboration. You need to break this epic into user stories that are small enough to ship incrementally but meaningful enough to deliver value at each step.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'walking_skeleton', 'label': 'Start with a walking skeleton: one user can edit, another sees changes on refresh', 'label_ar': 'ابدأ بهيكل عظمي متحرك: مستخدم واحد يحرر، وآخر يرى التغييرات عند التحديث', 'description': 'Ship the simplest version of collaboration before adding real-time'},
                 {'id': 'feature_slicing', 'label': 'Slice by feature: real-time editing first, then comments, then version history', 'label_ar': 'قسّم حسب الميزة: التحرير الفوري أولاً، ثم التعليقات، ثم سجل النسخ', 'description': 'Vertical slices that each deliver a complete capability'},
                 {'id': 'persona_slicing', 'label': 'Slice by persona: writers get editing first, reviewers get commenting, admins get version control', 'label_ar': 'قسّم حسب الشخصية: الكتّاب يحصلون على التحرير أولاً، المراجعون على التعليقات، المدراء على التحكم بالنسخ', 'description': 'Deliver complete value to one persona at a time'},
             ],
             'transitions': {'walking_skeleton': 'persona_deep_dive', 'feature_slicing': 'persona_deep_dive', 'persona_slicing': 'persona_deep_dive'},
             'max_phase_score': 20},
            {'phase_id': 'persona_deep_dive', 'title': 'Persona Deep Dive', 'title_ar': 'تعمق في الشخصيات', 'order': 1,
             'narrative_prompt': 'User research reveals three distinct collaboration patterns. Power users (15%) need Google Docs-level real-time co-editing with cursors. Async collaborators (55%) just need to leave comments and see change history. Occasional viewers (30%) only open documents to read the latest version. Building full real-time for everyone would take 4 months; building for the async majority could ship in 6 weeks.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'async_first', 'label': 'Write stories for the async-first experience: comments, suggestions, and change notifications', 'label_ar': 'اكتب قصصاً للتجربة غير المتزامنة أولاً: تعليقات، اقتراحات، وإشعارات التغييرات', 'description': 'Serve 55% of users in 6 weeks instead of 100% in 4 months'},
                 {'id': 'real_time_core', 'label': 'Write stories for a minimal real-time core that serves power users and degrades gracefully for others', 'label_ar': 'اكتب قصصاً لنواة فورية بسيطة تخدم المستخدمين القويين وتتدهور برشاقة للآخرين', 'description': 'Start with the hardest technical problem so you learn early if it\'s feasible'},
                 {'id': 'progressive_enhancement', 'label': 'Write a progressive enhancement story set: view-only base, then async, then real-time as add-on', 'label_ar': 'اكتب مجموعة قصص تحسين تدريجي: عرض فقط كأساس، ثم غير متزامن، ثم فوري كإضافة', 'description': 'Every user gets value immediately, with richer collaboration unlocked over time'},
             ],
             'transitions': {'async_first': 'story_granularity', 'real_time_core': 'story_granularity', 'progressive_enhancement': 'story_granularity'},
             'max_phase_score': 25},
            {'phase_id': 'story_granularity', 'title': 'Story Granularity', 'title_ar': 'دقة تفاصيل القصص', 'order': 2,
             'narrative_prompt': 'You present the first draft of user stories to the team. Engineering says the stories are too vague: "As a user, I can collaborate on a document" doesn\'t tell them what to build. Design says the stories are too prescriptive when you add detail: "As a user, I see a blue cursor with the collaborator\'s name" constrains the UI before they can explore solutions. You need to find the granularity that gives engineering clarity without boxing in design.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'behavior_focused', 'label': 'Rewrite stories as behaviors: "When two users edit the same paragraph, changes merge without data loss"', 'label_ar': 'أعد كتابة القصص كسلوكيات: "عندما يحرر مستخدمان نفس الفقرة، تندمج التغييرات بدون فقدان بيانات"', 'description': 'Focus on what the system does, not how the UI looks'},
                 {'id': 'story_plus_design_brief', 'label': 'Pair each story with a design brief: story defines the "what," a linked brief explores the "how"', 'label_ar': 'أقرن كل قصة بموجز تصميم: القصة تحدد "ماذا"، وموجز مرتبط يستكشف "كيف"', 'description': 'Separate concerns so both teams get what they need'},
                 {'id': 'example_mapping', 'label': 'Use example mapping: each story gets concrete examples of expected behavior and edge cases', 'label_ar': 'استخدم رسم الأمثلة: كل قصة تحصل على أمثلة ملموسة للسلوك المتوقع وحالات الحافة', 'description': 'Examples are less ambiguous than abstract acceptance criteria'},
             ],
             'transitions': {'behavior_focused': 'acceptance_flow', 'story_plus_design_brief': 'acceptance_flow', 'example_mapping': 'acceptance_flow'},
             'max_phase_score': 25},
            {'phase_id': 'acceptance_flow', 'title': 'Acceptance Flow', 'title_ar': 'تدفق القبول', 'order': 3,
             'narrative_prompt': 'QA raises a critical concern: how do you write acceptance criteria for real-time state? Traditional testing assumes deterministic inputs and outputs, but collaborative editing involves race conditions, conflict resolution, and network latency. A story like "changes appear within 2 seconds" is testable, but "concurrent edits merge correctly" requires defining what "correctly" means across dozens of conflict scenarios.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'scenario_matrix', 'label': 'Build a conflict scenario matrix: map every combination of concurrent edit types and define expected resolution', 'label_ar': 'ابنِ مصفوفة سيناريوهات التعارض: ارسم كل توليفة من أنواع التحرير المتزامن وحدد الحل المتوقع', 'description': 'Exhaustive but time-consuming; covers edge cases that would otherwise surface in production'},
                 {'id': 'golden_paths', 'label': 'Define 5 golden-path scenarios that cover 80% of real-world collaboration patterns', 'label_ar': 'حدد 5 سيناريوهات مسار ذهبي تغطي 80% من أنماط التعاون الواقعية', 'description': 'Pragmatic approach that accepts some edge cases will be found in beta'},
                 {'id': 'automated_property_tests', 'label': 'Partner with engineering to define property-based tests: "no edit is ever lost regardless of timing"', 'label_ar': 'تشارك مع الهندسة لتحديد اختبارات قائمة على الخصائص: "لا يُفقد أي تحرير بغض النظر عن التوقيت"', 'description': 'Let the system generate thousands of random conflict scenarios automatically'},
             ],
             'transitions': {'default': 'sprint_planning_handoff'},
             'max_phase_score': 20},
            {'phase_id': 'sprint_planning_handoff', 'title': 'Sprint Planning Handoff', 'title_ar': 'تسليم تخطيط السبرنت', 'order': 4,
             'narrative_prompt': 'Sprint planning arrives. You present 18 stories estimated at a total of 85 story points. The team\'s velocity is 60 points per sprint. The stories exceed capacity by 40%. The engineering lead says some stories have hidden complexity that could balloon further. Cutting stories means delaying a coherent user experience; keeping them all means overcommitting and risking burnout.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'must_should_could', 'label': 'Apply MoSCoW: tag each story as Must/Should/Could and commit only to the Musts (50 points)', 'label_ar': 'طبّق MoSCoW: صنّف كل قصة كضروري/ينبغي/يمكن والتزم فقط بالضروريات (50 نقطة)', 'description': 'Clear prioritization with buffer for unknowns'},
                 {'id': 'split_stories_thinner', 'label': 'Re-split the largest stories into thinner slices and re-estimate to fit within 60 points', 'label_ar': 'أعد تقسيم أكبر القصص إلى شرائح أرفع وأعد التقدير ليناسب 60 نقطة', 'description': 'Smaller stories are more predictable and easier to ship incrementally'},
                 {'id': 'negotiate_two_sprints', 'label': 'Propose a two-sprint commitment: sprint 1 delivers the foundation, sprint 2 completes the experience', 'label_ar': 'اقترح التزام سبرنتين: السبرنت الأول يسلم الأساس، والثاني يكمل التجربة', 'description': 'Honest timeline that sets realistic expectations with stakeholders'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _prd_writing(self):
        return [
            {'phase_id': 'scoping_the_prd', 'title': 'Scoping the PRD', 'title_ar': 'تحديد نطاق وثيقة المتطلبات', 'order': 0,
             'narrative_prompt': 'Your company must migrate from a legacy payment processor to a new one to meet PCI DSS 4.0 requirements by a hard regulatory deadline in 5 months. The migration touches checkout, subscriptions, refunds, invoicing, partner payouts, and internal reporting — six teams in total. Your VP asks you to own the PRD. The challenge: a single monolithic PRD will be 80 pages and unreadable, but separate PRDs per team risk misalignment.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'umbrella_prd', 'label': 'Write an umbrella PRD covering shared requirements, with linked sub-PRDs per team', 'label_ar': 'اكتب وثيقة متطلبات شاملة تغطي المتطلبات المشتركة، مع وثائق فرعية مرتبطة لكل فريق', 'description': 'Hierarchical structure keeps alignment while allowing team-specific detail'},
                 {'id': 'single_prd', 'label': 'Write one comprehensive PRD with clearly marked sections per team', 'label_ar': 'اكتب وثيقة متطلبات واحدة شاملة مع أقسام محددة بوضوح لكل فريق', 'description': 'Single source of truth, but risks becoming unwieldy'},
                 {'id': 'phased_prds', 'label': 'Write three phased PRDs: Phase 1 (checkout + subscriptions), Phase 2 (refunds + invoicing), Phase 3 (payouts + reporting)', 'label_ar': 'اكتب ثلاث وثائق متطلبات مرحلية: المرحلة 1 (الدفع + الاشتراكات)، المرحلة 2 (الاستردادات + الفوترة)، المرحلة 3 (التعويضات + التقارير)', 'description': 'Natural sequencing that matches implementation order'},
             ],
             'transitions': {'umbrella_prd': 'requirements_gathering', 'single_prd': 'requirements_gathering', 'phased_prds': 'requirements_gathering'},
             'max_phase_score': 20},
            {'phase_id': 'requirements_gathering', 'title': 'Requirements Gathering', 'title_ar': 'جمع المتطلبات', 'order': 1,
             'narrative_prompt': 'You schedule requirements sessions with four stakeholder groups. Compliance says the migration must maintain full audit trails and support 3DS2 authentication. Engineering says the new processor\'s API has breaking differences that require a 6-week adapter layer. Design wants to use the migration as an opportunity to redesign the checkout UX. Operations needs zero downtime during cutover. Each group defines "done" differently, and their requirements conflict on timeline.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'requirements_matrix', 'label': 'Build a requirements matrix: map each stakeholder\'s requirements against priority, effort, and regulatory necessity', 'label_ar': 'ابنِ مصفوفة متطلبات: ارسم متطلبات كل أصحاب المصلحة مقابل الأولوية والجهد والضرورة التنظيمية', 'description': 'Structured framework for resolving conflicts objectively'},
                 {'id': 'regulatory_first', 'label': 'Separate regulatory must-haves from nice-to-haves: compliance requirements are non-negotiable', 'label_ar': 'افصل الضروريات التنظيمية عن المستحسنات: متطلبات الامتثال غير قابلة للتفاوض', 'description': 'The deadline is regulatory — everything else is secondary'},
                 {'id': 'negotiation_sessions', 'label': 'Run a joint session where all stakeholders hear each other\'s constraints and negotiate trade-offs together', 'label_ar': 'أجرِ جلسة مشتركة حيث يسمع جميع أصحاب المصلحة قيود بعضهم ويتفاوضون على المقايضات معاً', 'description': 'Transparent negotiation prevents back-channel lobbying later'},
             ],
             'transitions': {'requirements_matrix': 'prd_structure_decision', 'regulatory_first': 'prd_structure_decision', 'negotiation_sessions': 'prd_structure_decision'},
             'max_phase_score': 25},
            {'phase_id': 'prd_structure_decision', 'title': 'PRD Structure Decision', 'title_ar': 'قرار هيكل وثيقة المتطلبات', 'order': 2,
             'narrative_prompt': 'You have your requirements prioritized. Now you need to decide the PRD format and depth. The audience ranges from engineers who want API contracts and data flow diagrams to executives who want a one-page summary of timeline and risk. Your compliance officer needs explicit requirement IDs they can trace to audit documentation. One document can\'t serve all audiences equally well.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'layered_document', 'label': 'Create a layered PRD: executive summary (1 page), business requirements (5 pages), technical specs (20+ pages)', 'label_ar': 'أنشئ وثيقة متطلبات طبقية: ملخص تنفيذي (صفحة واحدة)، متطلبات أعمال (5 صفحات)، مواصفات فنية (20+ صفحة)', 'description': 'Each audience reads only their layer, but all layers reference the same requirement IDs'},
                 {'id': 'living_document', 'label': 'Write a living PRD in Notion with linked databases: requirements, decisions log, and open questions', 'label_ar': 'اكتب وثيقة متطلبات حية في Notion مع قواعد بيانات مرتبطة: متطلبات، سجل قرارات، وأسئلة مفتوحة', 'description': 'Dynamic and collaborative, but harder to get formal sign-off on a moving target'},
                 {'id': 'rfc_style', 'label': 'Use an RFC-style format: problem statement, proposed solution, alternatives considered, and explicit non-goals', 'label_ar': 'استخدم تنسيق RFC: بيان المشكلة، الحل المقترح، البدائل المدروسة، وأهداف صريحة مستبعدة', 'description': 'Forces clear thinking about what you\'re NOT doing, which is critical for scope control'},
             ],
             'transitions': {'layered_document': 'risk_documentation', 'living_document': 'risk_documentation', 'rfc_style': 'risk_documentation'},
             'max_phase_score': 20},
            {'phase_id': 'risk_documentation', 'title': 'Risk Documentation', 'title_ar': 'توثيق المخاطر', 'order': 3,
             'narrative_prompt': 'You\'re midway through writing the PRD when engineering discovers that a critical third-party API used for currency conversion is being deprecated in 3 months — right in the middle of your migration window. This creates a new dependency: you now need to either find a replacement API or build the conversion logic in-house. The PRD must be updated to reflect this risk, but adding scope threatens the regulatory deadline.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'risk_register', 'label': 'Add a formal risk register to the PRD: document the API deprecation, impact, mitigation options, and owner', 'label_ar': 'أضف سجل مخاطر رسمي للوثيقة: وثّق إيقاف الـAPI والتأثير وخيارات التخفيف والمسؤول', 'description': 'Transparent risk documentation forces stakeholders to confront trade-offs early'},
                 {'id': 'contingency_plan', 'label': 'Write two PRD paths: Plan A assumes the API stays available, Plan B includes a fallback conversion service', 'label_ar': 'اكتب مسارين للوثيقة: الخطة أ تفترض بقاء الـAPI، الخطة ب تتضمن خدمة تحويل احتياطية', 'description': 'Contingency planning built into the document itself'},
                 {'id': 'descope_and_flag', 'label': 'Descope currency conversion from the migration PRD and create a separate urgent PRD for the API replacement', 'label_ar': 'استبعد تحويل العملات من وثيقة الترحيل وأنشئ وثيقة متطلبات عاجلة منفصلة لاستبدال الـAPI', 'description': 'Keep the migration PRD focused; handle the new risk as a parallel workstream'},
             ],
             'transitions': {'default': 'prd_review_signoff'},
             'max_phase_score': 25},
            {'phase_id': 'prd_review_signoff', 'title': 'PRD Review & Sign-off', 'title_ar': 'مراجعة وثيقة المتطلبات والموافقة', 'order': 4,
             'narrative_prompt': 'The PRD is in final review. Legal flags a compliance gap: the new processor doesn\'t support a specific audit log format required in the EU market, which could delay the launch by 4 weeks. Meanwhile, engineering disputes the timeline, saying the adapter layer will take 8 weeks not 6. You need sign-off from all stakeholders to begin implementation, but two critical groups are blocking.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'conditional_signoff', 'label': 'Propose conditional sign-off: approve the PRD with documented exceptions and a 2-week compliance sprint before EU launch', 'label_ar': 'اقترح موافقة مشروطة: وافق على الوثيقة مع استثناءات موثقة وسبرنت امتثال لمدة أسبوعين قبل إطلاق الاتحاد الأوروبي', 'description': 'Unblocks implementation while keeping the compliance concern visible'},
                 {'id': 'phased_launch', 'label': 'Revise the PRD for a phased launch: non-EU markets first (meets deadline), EU market 4 weeks later', 'label_ar': 'راجع الوثيقة لإطلاق مرحلي: أسواق غير أوروبية أولاً (يلبي الموعد)، السوق الأوروبي بعد 4 أسابيع', 'description': 'Meets the regulatory deadline where it counts while buying time for the compliance fix'},
                 {'id': 'escalate_to_leadership', 'label': 'Escalate to VP-level: present the timeline conflict and let leadership decide between scope, timeline, or resources', 'label_ar': 'صعّد لمستوى نائب الرئيس: قدم تعارض الجدول الزمني ودع القيادة تقرر بين النطاق أو الوقت أو الموارد', 'description': 'When the iron triangle is broken, leadership must choose which constraint to relax'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _acceptance_criteria(self):
        return [
            {'phase_id': 'criteria_scoping', 'title': 'Criteria Scoping', 'title_ar': 'تحديد نطاق معايير القبول', 'order': 0,
             'narrative_prompt': 'You are building a new search and filtering system for an e-commerce platform. The feature must work across web and mobile, support 12 product categories with different filterable attributes, and handle a catalog of 500,000 SKUs. QA has only two engineers and they\'re already overcommitted. You need to decide how detailed your acceptance criteria should be, knowing that overly detailed criteria will take weeks to write but vague criteria will result in missed bugs at launch.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'risk_based', 'label': 'Use risk-based criteria: detailed for high-risk areas (payment filters, empty states), light for low-risk (sort order)', 'label_ar': 'استخدم معايير قائمة على المخاطر: مفصلة للمناطق عالية الخطر (فلاتر الدفع، الحالات الفارغة)، خفيفة للمنخفضة (ترتيب الفرز)', 'description': 'Focus QA time where bugs would cause the most damage'},
                 {'id': 'comprehensive', 'label': 'Write comprehensive criteria for all scenarios: invest the time upfront to prevent costly post-launch fixes', 'label_ar': 'اكتب معايير شاملة لجميع السيناريوهات: استثمر الوقت مقدماً لمنع إصلاحات مكلفة بعد الإطلاق', 'description': 'Thorough but may delay the project by 2 weeks'},
                 {'id': 'core_plus_exploratory', 'label': 'Define core criteria for happy paths and pair with exploratory testing sessions for edge cases', 'label_ar': 'حدد معايير أساسية للمسارات السعيدة واقرنها بجلسات اختبار استكشافية لحالات الحافة', 'description': 'Structured core with flexible exploration catches unexpected issues'},
             ],
             'transitions': {'risk_based': 'edge_case_discovery', 'comprehensive': 'edge_case_discovery', 'core_plus_exploratory': 'edge_case_discovery'},
             'max_phase_score': 20},
            {'phase_id': 'edge_case_discovery', 'title': 'Edge Case Discovery', 'title_ar': 'اكتشاف حالات الحافة', 'order': 1,
             'narrative_prompt': 'Early testing reveals a cascade of edge cases. Searching in Arabic and Japanese returns different result counts than English for the same catalog. Special characters like "&" and "/" in product names break the filter URL encoding. Empty state behavior is undefined when all filters return zero results. Combining more than 4 filters simultaneously causes a 12-second load time on mobile. Each edge case needs a decision: fix, accept, or defer.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'categorize_severity', 'label': 'Categorize each edge case by severity: P0 (blocks launch), P1 (fix within 2 weeks), P2 (backlog)', 'label_ar': 'صنف كل حالة حافة حسب الخطورة: P0 (يمنع الإطلاق)، P1 (إصلاح خلال أسبوعين)، P2 (قائمة الانتظار)', 'description': 'Triage prevents edge cases from derailing the launch timeline'},
                 {'id': 'i18n_audit', 'label': 'Commission a full i18n audit: the language discrepancies suggest a systemic tokenization problem', 'label_ar': 'أطلق تدقيقاً كاملاً للتدويل: التناقضات اللغوية تشير لمشكلة ترميز نظامية', 'description': 'Fix the root cause of language issues rather than patching individual cases'},
                 {'id': 'performance_budget', 'label': 'Set a performance budget: no search operation can exceed 3 seconds, and define criteria around graceful degradation', 'label_ar': 'ضع ميزانية أداء: لا يمكن لأي عملية بحث أن تتجاوز 3 ثوانٍ، وحدد معايير للتدهور الرشيق', 'description': 'Performance criteria are as important as functional criteria for search'},
             ],
             'transitions': {'categorize_severity': 'criteria_format_decision', 'i18n_audit': 'criteria_format_decision', 'performance_budget': 'criteria_format_decision'},
             'max_phase_score': 25},
            {'phase_id': 'criteria_format_decision', 'title': 'Criteria Format Decision', 'title_ar': 'قرار تنسيق المعايير', 'order': 2,
             'narrative_prompt': 'The team debates how to structure the acceptance criteria. The senior QA engineer advocates for BDD-style Given/When/Then scenarios because they\'re unambiguous and automatable. The tech lead prefers a simple checklist because BDD is "ceremony over substance" for most cases. A third voice suggests test matrices for the filter combinations since there are 12 categories with 3-8 attributes each. No single format fits every scenario.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'hybrid_format', 'label': 'Adopt a hybrid: BDD for complex multi-step flows, checklists for binary features, matrices for combinatorial filters', 'label_ar': 'تبنَّ تنسيقاً هجيناً: BDD للتدفقات المعقدة متعددة الخطوات، قوائم تحقق للميزات الثنائية، مصفوفات للفلاتر التوافقية', 'description': 'Right tool for each job, but the team needs to learn when to use which format'},
                 {'id': 'bdd_standard', 'label': 'Standardize on BDD Given/When/Then for all criteria to enable test automation from day one', 'label_ar': 'وحّد المعايير على BDD (بالنظر إلى/عندما/إذاً) لجميع المعايير لتمكين أتمتة الاختبار من اليوم الأول', 'description': 'Consistency enables automation but may feel heavy for simple checks'},
                 {'id': 'test_matrix', 'label': 'Use test matrices as the primary format with narrative annotations for non-obvious expected behaviors', 'label_ar': 'استخدم مصفوفات الاختبار كتنسيق رئيسي مع تعليقات سردية للسلوكيات غير الواضحة المتوقعة', 'description': 'Matrices scale well for combinatorial testing but don\'t capture user journeys'},
             ],
             'transitions': {'hybrid_format': 'cross_platform_alignment', 'bdd_standard': 'cross_platform_alignment', 'test_matrix': 'cross_platform_alignment'},
             'max_phase_score': 20},
            {'phase_id': 'cross_platform_alignment', 'title': 'Cross-Platform Alignment', 'title_ar': 'مواءمة عبر المنصات', 'order': 3,
             'narrative_prompt': 'You discover that web and mobile search behave differently due to platform constraints. On web, users can select multiple filters in parallel; on mobile, each filter opens a full-screen panel allowing only one category at a time. The mobile team argues their UX is intentionally different for small screens. QA asks whether the acceptance criteria should specify identical behavior or allow platform-specific variations. Identical criteria simplify testing but force awkward mobile UX.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'shared_outcomes', 'label': 'Define shared outcome criteria (same results for same query) with platform-specific interaction criteria', 'label_ar': 'حدد معايير نتائج مشتركة (نفس النتائج لنفس الاستعلام) مع معايير تفاعل خاصة بكل منصة', 'description': 'Results must match; how users get there can differ per platform'},
                 {'id': 'separate_criteria', 'label': 'Write separate acceptance criteria documents for web and mobile with a shared test for API response parity', 'label_ar': 'اكتب وثائق معايير قبول منفصلة للويب والموبايل مع اختبار مشترك لتطابق استجابة الـAPI', 'description': 'Full flexibility per platform but doubles the QA documentation work'},
                 {'id': 'parity_matrix', 'label': 'Create a parity matrix: list every feature and mark it as "identical," "adapted," or "not applicable" per platform', 'label_ar': 'أنشئ مصفوفة تكافؤ: اعرض كل ميزة وعلّمها كـ"مطابقة" أو "مُكيّفة" أو "غير قابلة للتطبيق" لكل منصة', 'description': 'Visual clarity on what should match vs. what can diverge'},
             ],
             'transitions': {'default': 'qa_handoff_validation'},
             'max_phase_score': 25},
            {'phase_id': 'qa_handoff_validation', 'title': 'QA Handoff & Validation', 'title_ar': 'تسليم ضمان الجودة والتحقق', 'order': 4,
             'narrative_prompt': 'You hand the acceptance criteria to QA for review. They push back: 30% of the criteria are untestable as written. "Filter results are relevant" has no measurable definition. "Search is fast" needs a specific latency threshold. "Empty states are handled gracefully" lacks a definition of graceful. QA needs you to rewrite the vague criteria into testable statements, but the sprint starts in 3 days and you have 45 criteria to review.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'pair_rewrite', 'label': 'Pair with the QA lead for a 4-hour rewrite session: turn every vague criterion into a measurable statement together', 'label_ar': 'تشارك مع قائد ضمان الجودة في جلسة إعادة كتابة لمدة 4 ساعات: حوّلا كل معيار غامض إلى بيان قابل للقياس معاً', 'description': 'Collaborative rewrite ensures criteria are both testable and true to product intent'},
                 {'id': 'define_thresholds', 'label': 'Add measurable thresholds to every criterion: latency < 2s, relevance = top result matches query keyword, empty state shows specific copy', 'label_ar': 'أضف حدوداً قابلة للقياس لكل معيار: زمن الاستجابة < 2 ثانية، الملاءمة = النتيجة الأولى تطابق الكلمة المفتاحية، الحالة الفارغة تعرض نصاً محدداً', 'description': 'Transform subjective criteria into objective, automatable tests'},
                 {'id': 'tiered_handoff', 'label': 'Hand off the 70% testable criteria now and schedule a follow-up for the remaining 30% before sprint day 3', 'label_ar': 'سلّم 70% من المعايير القابلة للاختبار الآن وجدول متابعة للـ30% المتبقية قبل اليوم 3 من السبرنت', 'description': 'Don\'t block the sprint start — QA can begin with what\'s ready'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _stakeholder_comms(self):
        return [
            {'phase_id': 'stakeholder_mapping', 'title': 'Stakeholder Mapping', 'title_ar': 'رسم خريطة أصحاب المصلحة', 'order': 0,
             'narrative_prompt': 'Your company is shifting from a free model to paid-only, sunsetting the free tier that 80% of your 50,000 users rely on. The CEO has approved the change, but the communication plan is yours to own. You need to map every stakeholder group and anticipate their reaction. Internal stakeholders include sales (who will gain upsell tools), CS (who will face angry users), and engineering (who must build the migration). External stakeholders include free users, paying customers, press, and three enterprise accounts in contract negotiations.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'influence_impact_grid', 'label': 'Build an influence/impact grid: map each stakeholder by how much they\'re affected and how much power they have', 'label_ar': 'ابنِ شبكة تأثير/أثر: ارسم كل أصحاب المصلحة حسب مدى تأثرهم ومقدار سلطتهم', 'description': 'Prioritize communication effort where influence and impact intersect'},
                 {'id': 'reaction_forecast', 'label': 'Forecast reactions: write a "pre-mortem" predicting each group\'s worst-case response and prepare mitigation', 'label_ar': 'توقع ردود الفعل: اكتب "تشريح مسبق" يتنبأ بأسوأ استجابة لكل مجموعة وحضّر التخفيف', 'description': 'Anticipating objections lets you address them proactively in the messaging'},
                 {'id': 'internal_first', 'label': 'Map internal stakeholders first: CS, sales, and engineering need to hear the news before any external communication', 'label_ar': 'ارسم أصحاب المصلحة الداخليين أولاً: خدمة العملاء والمبيعات والهندسة يحتاجون لسماع الخبر قبل أي تواصل خارجي', 'description': 'Internal alignment prevents leaks and ensures consistent messaging'},
             ],
             'transitions': {'influence_impact_grid': 'impact_analysis', 'reaction_forecast': 'impact_analysis', 'internal_first': 'impact_analysis'},
             'max_phase_score': 20},
            {'phase_id': 'impact_analysis', 'title': 'Impact Analysis', 'title_ar': 'تحليل الأثر', 'order': 1,
             'narrative_prompt': 'The data team completes the impact analysis. Of 50,000 free users, 60% will likely churn when the free tier is removed. However, conversion modeling shows 8% of free users will upgrade to paid, and the paid-only model will triple ARPU from $15 to $45. Net revenue is projected to increase 40% within 6 months. But the optics are devastating: "Company removes free tier, loses 30,000 users" is the headline you\'ll face. The CS team is already anxious about the support volume.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'transition_period', 'label': 'Propose a 90-day transition period with a discounted "loyalty" plan for long-tenured free users', 'label_ar': 'اقترح فترة انتقالية 90 يوماً مع خطة "ولاء" مخفضة لمستخدمي المجانية القدامى', 'description': 'Softens the blow and gives users time to decide, reducing churn shock'},
                 {'id': 'segment_migration', 'label': 'Segment users by engagement: high-engagement free users get a personal outreach, low-engagement get standard email', 'label_ar': 'قسّم المستخدمين حسب التفاعل: المستخدمون المجانيون عالو التفاعل يحصلون على تواصل شخصي، منخفضو التفاعل يحصلون على بريد عادي', 'description': 'Focus conversion effort on users most likely to upgrade'},
                 {'id': 'data_export', 'label': 'Build a data export tool so departing users can take their data — reduce hostility and demonstrate good faith', 'label_ar': 'ابنِ أداة تصدير بيانات حتى يتمكن المستخدمون المغادرون من أخذ بياناتهم — قلل العداء وأظهر حسن النية', 'description': 'Users who leave gracefully are less likely to leave angry reviews'},
             ],
             'transitions': {'transition_period': 'messaging_strategy', 'segment_migration': 'messaging_strategy', 'data_export': 'messaging_strategy'},
             'max_phase_score': 25},
            {'phase_id': 'messaging_strategy', 'title': 'Messaging Strategy', 'title_ar': 'استراتيجية الرسائل', 'order': 2,
             'narrative_prompt': 'You draft the communication plan and immediately hit a conflict. The CEO wants to frame the change as "exciting new premium features and a better product experience" — spinning the removal as an upgrade. The CS director argues this will backfire: users will see through the spin and feel insulted. She wants transparent messaging: "We\'re changing our business model. Here\'s why, here\'s what it means for you, and here\'s how we\'ll help you transition." The marketing team is caught in the middle.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'transparent_messaging', 'label': 'Side with CS: lead with transparency about the change, acknowledge the impact, and explain the business reasoning', 'label_ar': 'انحاز لخدمة العملاء: قُد بالشفافية حول التغيير، اعترف بالتأثير، واشرح المنطق التجاري', 'description': 'Honest messaging builds long-term trust even if short-term reaction is negative'},
                 {'id': 'value_framing', 'label': 'Side with CEO: lead with the new value being added and position the pricing change as enabling better features', 'label_ar': 'انحاز للرئيس التنفيذي: قُد بالقيمة الجديدة المضافة وضع تغيير التسعير كممكّن لميزات أفضل', 'description': 'Positive framing may soften the initial reaction but risks credibility'},
                 {'id': 'audience_specific', 'label': 'Craft different messages for different audiences: transparent internally and to power users, value-focused for casual users and press', 'label_ar': 'صُغ رسائل مختلفة لجماهير مختلفة: شفافية داخلياً وللمستخدمين القويين، تركيز على القيمة للمستخدمين العاديين والصحافة', 'description': 'Tailored messaging is more effective but risks inconsistency if audiences compare notes'},
             ],
             'transitions': {'transparent_messaging': 'rollout_communication', 'value_framing': 'rollout_communication', 'audience_specific': 'rollout_communication'},
             'max_phase_score': 25},
            {'phase_id': 'rollout_communication', 'title': 'Rollout Communication', 'title_ar': 'تواصل الطرح', 'order': 3,
             'narrative_prompt': 'Your carefully planned 4-week rollout communication gets thrown into chaos. A disgruntled employee leaks the pricing change on Twitter, and it goes viral with the framing "Company screws over 30,000 free users." You had planned to notify enterprise customers personally first, then internal teams, then a public blog post. Now you\'re in reactive mode and need to accelerate the entire communication plan by 3 weeks. The CS team hasn\'t been briefed, the FAQ isn\'t written, and the enterprise customers are finding out from Twitter.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'emergency_briefing', 'label': 'Emergency all-hands: brief CS and sales immediately with talking points, then push the public announcement today', 'label_ar': 'اجتماع طوارئ عام: أطلع خدمة العملاء والمبيعات فوراً بنقاط الحديث، ثم ادفع الإعلان العام اليوم', 'description': 'Speed over perfection — control the narrative before it controls you'},
                 {'id': 'enterprise_calls', 'label': 'Prioritize the 3 enterprise accounts: personal calls from the CEO within 2 hours, public response can wait until tomorrow', 'label_ar': 'أعطِ الأولوية للحسابات المؤسسية الثلاثة: مكالمات شخصية من الرئيس التنفيذي خلال ساعتين، الرد العام يمكن أن ينتظر حتى الغد', 'description': 'Protect the highest-value relationships first, handle public narrative second'},
                 {'id': 'public_response_first', 'label': 'Publish the official blog post immediately with full transparency: acknowledge the leak and provide complete details', 'label_ar': 'انشر مقال المدونة الرسمي فوراً بشفافية كاملة: اعترف بالتسريب وقدم التفاصيل الكاملة', 'description': 'Own the narrative publicly before misinformation fills the vacuum'},
             ],
             'transitions': {'default': 'damage_control'},
             'max_phase_score': 20},
            {'phase_id': 'damage_control', 'title': 'Damage Control', 'title_ar': 'السيطرة على الأضرار', 'order': 4,
             'narrative_prompt': 'Two days after the announcement, a major enterprise customer (15% of revenue) threatens to leave, citing "broken trust" — they learned about the change from Twitter, not from you. Internally, the CS team is demoralized by a 400% spike in angry support tickets. Social media backlash includes a viral thread from a popular industry influencer calling the change "greedy and disrespectful." Your team is exhausted and morale is dropping. You need to stabilize the situation on multiple fronts simultaneously.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'executive_apology', 'label': 'Have the CEO personally call the enterprise customer with a retention offer and a sincere apology for the communication failure', 'label_ar': 'اطلب من الرئيس التنفيذي الاتصال شخصياً بالعميل المؤسسي مع عرض استبقاء واعتذار صادق عن فشل التواصل', 'description': 'Save the enterprise account first — it\'s 15% of revenue and the damage is a communication failure, not a product failure'},
                 {'id': 'public_concession', 'label': 'Announce a public concession: extend the free tier for 6 months instead of 90 days and add a free-forever limited plan', 'label_ar': 'أعلن عن تنازل عام: مدد المستوى المجاني لـ6 أشهر بدلاً من 90 يوماً وأضف خطة مجانية محدودة للأبد', 'description': 'Shows you listened to feedback; may reverse some of the backlash at the cost of the original plan'},
                 {'id': 'internal_stabilization', 'label': 'Focus inward first: hold a team retrospective, acknowledge the failures, provide CS with scripts and authority to offer credits', 'label_ar': 'ركز داخلياً أولاً: عقد اجتماع مراجعة للفريق، اعترف بالإخفاقات، زوّد خدمة العملاء بنصوص وصلاحية لتقديم أرصدة', 'description': 'A demoralized team can\'t manage external crisis — stabilize your people first'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
