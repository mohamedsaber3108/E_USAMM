"""Seed phases for UI/UX Design batch 1: user-interview-basics, persona-development, journey-mapping-workshop, information-architecture-basics, interaction-patterns."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for UI/UX Design batch 1 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'user-interview-basics': self._user_interview_basics(),
            'persona-development': self._persona_development(),
            'journey-mapping-workshop': self._journey_mapping_workshop(),
            'information-architecture-basics': self._information_architecture_basics(),
            'interaction-patterns': self._interaction_patterns(),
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
    # user-interview-basics
    # ------------------------------------------------------------------
    def _user_interview_basics(self):
        return [
            {
                'phase_id': 'interview_situation',
                'title': 'Interview Brief',
                'title_ar': 'ملخص المقابلة',
                'order': 0,
                'narrative_prompt': (
                    'Your product team is redesigning the onboarding flow for a fintech app. '
                    'Conversion from signup to first transaction dropped 22% last quarter. '
                    'The PM wants you to interview 8 users this week to uncover why new users abandon onboarding. '
                    'You need to decide how to recruit the right participants.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'recruit_churned',
                        'label': 'Recruit users who abandoned onboarding in the last 30 days',
                        'label_ar': 'استقطاب المستخدمين الذين تركوا التهيئة خلال 30 يوما الماضية',
                        'description': 'Fresh memory of pain points, directly relevant but may carry negative bias',
                    },
                    {
                        'id': 'recruit_mixed',
                        'label': 'Mix of churned users, successful completers, and never-started signups',
                        'label_ar': 'مزيج من المستخدمين المغادرين والمكملين بنجاح ومن لم يبدأوا',
                        'description': 'Broader perspective, comparison reveals what makes completers different',
                    },
                    {
                        'id': 'recruit_proxy',
                        'label': 'Recruit proxy users from a panel who match the demographic but never used the app',
                        'label_ar': 'استقطاب مستخدمين بديلين من لوحة يطابقون الديموغرافية لكن لم يستخدموا التطبيق',
                        'description': 'Fresh eyes, no preconceptions, but feedback is hypothetical not experiential',
                    },
                ],
                'transitions': {
                    'recruit_churned': 'interview_investigation',
                    'recruit_mixed': 'interview_investigation',
                    'recruit_proxy': 'interview_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'interview_investigation',
                'title': 'Crafting the Discussion Guide',
                'title_ar': 'صياغة دليل النقاش',
                'order': 1,
                'narrative_prompt': (
                    'You have 8 participants confirmed. The PM sends a list of 15 questions they want answered, '
                    'mostly yes/no and rating-scale items. Your sessions are 45 minutes each. '
                    'You know closed questions yield thin data. How do you structure the guide?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'open_ended',
                        'label': 'Rewrite all questions as open-ended prompts grouped by themes, with follow-up probes',
                        'label_ar': 'أعد كتابة جميع الأسئلة كمحفزات مفتوحة مجمعة حسب المواضيع مع أسئلة متابعة',
                        'description': 'Rich qualitative data, harder to compare across participants',
                    },
                    {
                        'id': 'hybrid_guide',
                        'label': 'Keep 3 key rating questions for benchmarking, convert the rest to storytelling prompts',
                        'label_ar': 'احتفظ بـ3 أسئلة تقييم رئيسية للمقارنة وحول الباقي لمحفزات سردية',
                        'description': 'Balance of quantitative signals and qualitative depth',
                    },
                    {
                        'id': 'task_walkthrough',
                        'label': 'Replace most questions with a live task walkthrough where users narrate their thinking',
                        'label_ar': 'استبدل معظم الأسئلة بمرافقة مهمة حية يروي فيها المستخدمون تفكيرهم',
                        'description': 'Observational data reveals behavior-attitude gaps',
                    },
                ],
                'transitions': {
                    'open_ended': 'interview_decision',
                    'hybrid_guide': 'interview_decision',
                    'task_walkthrough': 'interview_decision',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'interview_decision',
                'title': 'Handling a Difficult Session',
                'title_ar': 'التعامل مع جلسة صعبة',
                'order': 2,
                'narrative_prompt': (
                    'During session 4, the participant is giving one-word answers and keeps checking their phone. '
                    'You have 25 minutes left. Another participant keeps suggesting solutions instead of describing problems. '
                    'You need to decide how to salvage these sessions and get actionable insights.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'redirect_gently',
                        'label': 'Use the critical-incident technique: ask them to recall a specific recent moment of frustration',
                        'label_ar': 'استخدم تقنية الحادثة الحرجة: اطلب منهم تذكر لحظة إحباط حديثة محددة',
                        'description': 'Concrete stories are easier to tell than abstract opinions',
                    },
                    {
                        'id': 'show_prototype',
                        'label': 'Switch to showing a low-fidelity prototype to make the conversation tangible',
                        'label_ar': 'انتقل لعرض نموذج أولي منخفض الدقة لجعل المحادثة ملموسة',
                        'description': 'Visual stimulus sparks reactions even from quiet participants',
                    },
                    {
                        'id': 'wrap_early',
                        'label': 'Wrap up early and recruit a replacement participant to avoid thin data',
                        'label_ar': 'أنهِ مبكرا واستقطب مشاركا بديلا لتجنب بيانات ضعيفة',
                        'description': 'Protects data quality but costs time and budget',
                    },
                ],
                'transitions': {
                    'redirect_gently': 'interview_execution',
                    'show_prototype': 'interview_execution',
                    'wrap_early': 'interview_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'interview_execution',
                'title': 'Synthesizing Interview Data',
                'title_ar': 'تجميع بيانات المقابلات',
                'order': 3,
                'narrative_prompt': (
                    'All 8 sessions are done. You have 6 hours of recordings and scattered notes. '
                    'The PM wants findings by Friday. You notice contradictory feedback: 3 users say the KYC step is too long, '
                    '2 say it builds trust. One theme emerges repeatedly but was not in the original research questions. '
                    'You need to choose a synthesis method.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'affinity_map',
                        'label': 'Affinity mapping: tag every insight on sticky notes, cluster bottom-up into themes',
                        'label_ar': 'خريطة التقارب: وسم كل رؤية على ملاحظات لاصقة وجمعها تصاعديا في مواضيع',
                        'description': 'Rigorous and inclusive of emergent themes, time-intensive',
                    },
                    {
                        'id': 'highlight_reel',
                        'label': 'Create a video highlight reel of the strongest quotes organized by research question',
                        'label_ar': 'أنشئ مقطع فيديو لأقوى الاقتباسات منظمة حسب سؤال البحث',
                        'description': 'Persuasive for stakeholders, risks cherry-picking',
                    },
                    {
                        'id': 'matrix_analysis',
                        'label': 'Build a participant-by-theme matrix to show patterns and outliers across all 8 users',
                        'label_ar': 'أنشئ مصفوفة مشارك-موضوع لعرض الأنماط والقيم الشاذة عبر 8 مستخدمين',
                        'description': 'Shows frequency and variation, easy to spot consensus vs. conflict',
                    },
                ],
                'transitions': {
                    'affinity_map': 'interview_outcome',
                    'highlight_reel': 'interview_outcome',
                    'matrix_analysis': 'interview_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'interview_outcome',
                'title': 'Presenting Findings to Stakeholders',
                'title_ar': 'عرض النتائج على أصحاب المصلحة',
                'order': 4,
                'narrative_prompt': (
                    'Your top finding is that users abandon onboarding not because of the KYC step length but because '
                    'they cannot see account value before being asked for sensitive documents. This contradicts the PM\'s '
                    'hypothesis that shortening KYC is the fix. You need to present this diplomatically and recommend next steps.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'reframe_hypothesis',
                        'label': 'Present the data neutrally and let stakeholders draw conclusions before sharing your recommendation',
                        'label_ar': 'قدم البيانات بحيادية ودع أصحاب المصلحة يستنتجون قبل مشاركة توصيتك',
                        'description': 'Builds ownership, avoids defensiveness, slower to reach alignment',
                    },
                    {
                        'id': 'direct_recommendation',
                        'label': 'Lead with the finding, show supporting evidence, propose a value-first onboarding redesign',
                        'label_ar': 'ابدأ بالنتيجة واعرض الأدلة الداعمة واقترح إعادة تصميم تهيئة تبدأ بالقيمة',
                        'description': 'Clear and actionable, may trigger pushback from the PM',
                    },
                    {
                        'id': 'ab_test_proposal',
                        'label': 'Propose testing both hypotheses: shorter KYC vs. value-first flow in an A/B experiment',
                        'label_ar': 'اقترح اختبار كلا الفرضيتين: KYC أقصر مقابل تدفق يبدأ بالقيمة في تجربة A/B',
                        'description': 'Data-driven resolution, requires engineering investment, delays decisions',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 20,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # persona-development
    # ------------------------------------------------------------------
    def _persona_development(self):
        return [
            {
                'phase_id': 'persona_situation',
                'title': 'Persona Research Kickoff',
                'title_ar': 'انطلاق بحث الشخصيات',
                'order': 0,
                'narrative_prompt': (
                    'Your company is launching a new B2B project management tool. The CEO says "our user is everyone who manages projects." '
                    'The marketing team has demographics but no behavioral segmentation. You have access to 2,000 survey responses, '
                    'analytics data, and 12 past interview transcripts. You need to build foundational personas.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'quant_first',
                        'label': 'Start with quantitative clustering: segment the 2,000 survey responses by behavior patterns',
                        'label_ar': 'ابدأ بالتجميع الكمي: قسم 2000 استجابة استبيان حسب أنماط السلوك',
                        'description': 'Data-driven segments, statistically grounded, may miss emotional nuance',
                    },
                    {
                        'id': 'qual_first',
                        'label': 'Start with qualitative analysis: code the 12 interview transcripts for goals, frustrations, and workflows',
                        'label_ar': 'ابدأ بالتحليل النوعي: حلل 12 نص مقابلة بحثا عن الأهداف والإحباطات وسير العمل',
                        'description': 'Rich behavioral insight, small sample may not represent the full user base',
                    },
                    {
                        'id': 'analytics_first',
                        'label': 'Start with product analytics: identify distinct usage patterns and feature adoption clusters',
                        'label_ar': 'ابدأ بتحليلات المنتج: حدد أنماط استخدام مميزة ومجموعات تبني الميزات',
                        'description': 'Behavior-based reality, but only captures existing users not potential ones',
                    },
                ],
                'transitions': {
                    'quant_first': 'persona_investigation',
                    'qual_first': 'persona_investigation',
                    'analytics_first': 'persona_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'persona_investigation',
                'title': 'Identifying Key Dimensions',
                'title_ar': 'تحديد الأبعاد الرئيسية',
                'order': 1,
                'narrative_prompt': (
                    'Your analysis reveals 4 potential segments: "Process Enforcers" who want rigid workflows, '
                    '"Flexible Coordinators" who need adaptable tools, "Executive Dashboarders" who only check status, '
                    'and "Reluctant Users" forced by their company to use PM tools. The CEO argues you only need two personas. '
                    'You must decide how many personas to develop and which dimensions matter most.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'keep_four',
                        'label': 'Keep all four personas: each has distinct goals, pain points, and product needs',
                        'label_ar': 'احتفظ بالشخصيات الأربع: لكل منها أهداف ونقاط ألم واحتياجات منتج مميزة',
                        'description': 'Comprehensive but harder for teams to internalize and prioritize',
                    },
                    {
                        'id': 'merge_to_three',
                        'label': 'Merge "Reluctant Users" into "Executive Dashboarders" and develop three focused personas',
                        'label_ar': 'ادمج "المستخدمين المترددين" مع "مستخدمي لوحة القيادة" وطور ثلاث شخصيات',
                        'description': 'Pragmatic reduction, risk of losing the unique needs of forced adopters',
                    },
                    {
                        'id': 'primary_secondary',
                        'label': 'Designate one primary and three secondary personas with clear design priority hierarchy',
                        'label_ar': 'حدد شخصية أساسية وثلاث ثانوية بتسلسل أولويات تصميم واضح',
                        'description': 'Focuses design effort without losing perspective on other user types',
                    },
                ],
                'transitions': {
                    'keep_four': 'persona_decision',
                    'merge_to_three': 'persona_decision',
                    'primary_secondary': 'persona_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'persona_decision',
                'title': 'Persona Fidelity and Format',
                'title_ar': 'دقة الشخصيات وتنسيقها',
                'order': 2,
                'narrative_prompt': (
                    'The development team says past personas were "wall decorations nobody reads." '
                    'The marketing team wants detailed demographics for ad targeting. The PM wants decision-making '
                    'heuristics they can use during sprint planning. You need to choose a persona format that people will actually use.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'jobs_based',
                        'label': 'Jobs-to-be-done format: focus on goals, triggers, and desired outcomes rather than demographics',
                        'label_ar': 'تنسيق الوظائف المطلوب إنجازها: ركز على الأهداف والمحفزات والنتائج بدلا من الديموغرافيا',
                        'description': 'Actionable for product decisions, less useful for marketing targeting',
                    },
                    {
                        'id': 'narrative_rich',
                        'label': 'Rich narrative personas with scenario stories, day-in-the-life, and photo to build empathy',
                        'label_ar': 'شخصيات سردية غنية بقصص سيناريو ويوم في الحياة وصور لبناء التعاطف',
                        'description': 'Memorable and engaging, risk of becoming fictional characters',
                    },
                    {
                        'id': 'modular_cards',
                        'label': 'Modular persona cards: a one-page core card plus stackable detail layers per team need',
                        'label_ar': 'بطاقات شخصيات نمطية: بطاقة أساسية من صفحة واحدة مع طبقات تفصيلية حسب حاجة الفريق',
                        'description': 'Flexible format serving multiple audiences, requires more upfront effort',
                    },
                ],
                'transitions': {
                    'jobs_based': 'persona_execution',
                    'narrative_rich': 'persona_execution',
                    'modular_cards': 'persona_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'persona_execution',
                'title': 'Validating Personas with Users',
                'title_ar': 'التحقق من الشخصيات مع المستخدمين',
                'order': 3,
                'narrative_prompt': (
                    'Draft personas are ready. Before distributing them, you want to validate they ring true. '
                    'A senior designer warns: "I\'ve seen teams build entire products around personas that were wrong." '
                    'You have time for a quick validation round. How do you verify the personas reflect reality?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'user_review',
                        'label': 'Show the persona descriptions to 5 real users and ask: "Does this sound like you or someone you know?"',
                        'label_ar': 'اعرض وصف الشخصيات على 5 مستخدمين حقيقيين واسأل: "هل يشبهك هذا أو شخصا تعرفه؟"',
                        'description': 'Direct validation from the source, simple and fast',
                    },
                    {
                        'id': 'internal_workshop',
                        'label': 'Run a workshop with customer-facing teams (sales, support) who interact with users daily',
                        'label_ar': 'أقم ورشة عمل مع الفرق المتعاملة مع العملاء (المبيعات والدعم)',
                        'description': 'Leverages accumulated institutional knowledge, may carry staff biases',
                    },
                    {
                        'id': 'behavioral_crosscheck',
                        'label': 'Cross-check persona behaviors against product analytics to confirm usage patterns match',
                        'label_ar': 'قارن سلوكيات الشخصيات مع تحليلات المنتج لتأكيد تطابق أنماط الاستخدام',
                        'description': 'Quantitative evidence, catches assumptions that data contradicts',
                    },
                ],
                'transitions': {
                    'user_review': 'persona_outcome',
                    'internal_workshop': 'persona_outcome',
                    'behavioral_crosscheck': 'persona_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'persona_outcome',
                'title': 'Embedding Personas in Team Culture',
                'title_ar': 'دمج الشخصيات في ثقافة الفريق',
                'order': 4,
                'narrative_prompt': (
                    'Personas are validated and polished. Now the hard part: making sure the team actually uses them. '
                    'History shows persona documents get filed and forgotten within weeks. '
                    'The CTO asks how you plan to keep personas alive in day-to-day product decisions.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'ritual_integration',
                        'label': 'Add a persona check to sprint ceremonies: every story must name which persona it serves',
                        'label_ar': 'أضف فحص شخصيات لطقوس السبرينت: كل قصة يجب أن تسمي الشخصية التي تخدمها',
                        'description': 'Systematic reinforcement, may feel bureaucratic if not championed well',
                    },
                    {
                        'id': 'living_doc',
                        'label': 'Create a living Notion page with persona updates, real user quotes, and monthly refreshes',
                        'label_ar': 'أنشئ صفحة Notion حية بتحديثات الشخصيات واقتباسات مستخدمين حقيقيين وتحديث شهري',
                        'description': 'Keeps personas evolving, requires ongoing maintenance commitment',
                    },
                    {
                        'id': 'design_review_gate',
                        'label': 'Make persona alignment a design review criterion: designs must show how they serve each persona',
                        'label_ar': 'اجعل توافق الشخصيات معيار مراجعة التصميم: يجب أن تبين التصاميم كيف تخدم كل شخصية',
                        'description': 'Ties personas to quality gates, strongest enforcement but adds review overhead',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 20,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # journey-mapping-workshop
    # ------------------------------------------------------------------
    def _journey_mapping_workshop(self):
        return [
            {
                'phase_id': 'jm_situation',
                'title': 'Workshop Setup',
                'title_ar': 'إعداد الورشة',
                'order': 0,
                'narrative_prompt': (
                    'A healthcare startup asks you to facilitate a journey mapping workshop for their patient portal. '
                    'Patient satisfaction scores dropped 18 points. The room will have clinicians, developers, a product manager, '
                    'and the CEO. You have 3 hours. You need to decide the scope and framing of the journey to map.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'end_to_end',
                        'label': 'Map the full end-to-end patient journey from symptom onset to post-visit follow-up',
                        'label_ar': 'ارسم رحلة المريض الكاملة من ظهور الأعراض حتى المتابعة بعد الزيارة',
                        'description': 'Reveals systemic issues, very broad for 3 hours, risk of staying shallow',
                    },
                    {
                        'id': 'pain_focused',
                        'label': 'Focus on the appointment-booking-to-check-in segment where most complaints originate',
                        'label_ar': 'ركز على مرحلة حجز الموعد حتى تسجيل الوصول حيث تنشأ معظم الشكاوى',
                        'description': 'Deep dive on the biggest pain area, actionable but may miss upstream causes',
                    },
                    {
                        'id': 'dual_lens',
                        'label': 'Map both the patient journey and the staff journey side by side to find misalignment',
                        'label_ar': 'ارسم رحلة المريض ورحلة الموظف جنبا إلى جنب لاكتشاف عدم التوافق',
                        'description': 'Surfaces internal-external friction, complex to facilitate in 3 hours',
                    },
                ],
                'transitions': {
                    'end_to_end': 'jm_investigation',
                    'pain_focused': 'jm_investigation',
                    'dual_lens': 'jm_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'jm_investigation',
                'title': 'Gathering Journey Evidence',
                'title_ar': 'جمع أدلة الرحلة',
                'order': 1,
                'narrative_prompt': (
                    'Before the workshop, you need evidence so the map reflects reality, not assumptions. '
                    'You have one week of prep time. The support team has 400 complaint tickets, the analytics team has clickstream data, '
                    'and 3 patients have volunteered for pre-workshop interviews. Resources are limited.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'ticket_analysis',
                        'label': 'Analyze 400 support tickets to categorize complaints by journey stage and frequency',
                        'label_ar': 'حلل 400 تذكرة دعم لتصنيف الشكاوى حسب مرحلة الرحلة والتكرار',
                        'description': 'Quantifies pain points, shows where volume clusters, but only captures vocal complainers',
                    },
                    {
                        'id': 'patient_interviews',
                        'label': 'Interview the 3 volunteer patients with journey-focused prompts and create diary entries',
                        'label_ar': 'قابل المرضى المتطوعين الثلاثة بمحفزات تركز على الرحلة وأنشئ مدخلات يومية',
                        'description': 'Emotional depth and narrative richness, very small sample',
                    },
                    {
                        'id': 'combined_evidence',
                        'label': 'Quick pass on tickets for top 5 pain areas, plus 1 deep interview to get narrative texture',
                        'label_ar': 'مراجعة سريعة للتذاكر لأهم 5 مناطق ألم مع مقابلة عميقة واحدة للحصول على نسيج سردي',
                        'description': 'Pragmatic mix of breadth and depth within the time constraint',
                    },
                ],
                'transitions': {
                    'ticket_analysis': 'jm_decision',
                    'patient_interviews': 'jm_decision',
                    'combined_evidence': 'jm_decision',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'jm_decision',
                'title': 'Resolving Conflicting Perspectives',
                'title_ar': 'حل وجهات النظر المتعارضة',
                'order': 2,
                'narrative_prompt': (
                    'Midway through the workshop, a conflict erupts. The clinicians insist the biggest pain point is '
                    '"patients not reading pre-visit instructions." Patients say the instructions arrive too late and are written in medical jargon. '
                    'The CEO sides with clinicians. The map shows two fundamentally different realities. '
                    'You must decide how to handle the disagreement as the facilitator.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'evidence_wall',
                        'label': 'Pause and bring in the data: show ticket analysis and patient quotes on the wall',
                        'label_ar': 'توقف وأحضر البيانات: اعرض تحليل التذاكر واقتباسات المرضى على الحائط',
                        'description': 'Lets evidence arbitrate rather than authority, may still not resolve emotional positions',
                    },
                    {
                        'id': 'empathy_exercise',
                        'label': 'Run a quick empathy exercise: have clinicians role-play as patients receiving the instructions',
                        'label_ar': 'أجرِ تمرين تعاطف سريع: اجعل الأطباء يمثلون دور المرضى الذين يتلقون التعليمات',
                        'description': 'Experiential shift in perspective, powerful but time-consuming',
                    },
                    {
                        'id': 'both_valid',
                        'label': 'Acknowledge both perspectives on the map as a "perception gap" that itself is an insight',
                        'label_ar': 'اعترف بكلا المنظورين على الخريطة كـ"فجوة إدراك" هي بحد ذاتها رؤية',
                        'description': 'Moves forward without choosing sides, the gap becomes a design opportunity',
                    },
                ],
                'transitions': {
                    'evidence_wall': 'jm_execution',
                    'empathy_exercise': 'jm_execution',
                    'both_valid': 'jm_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'jm_execution',
                'title': 'Prioritizing Opportunities',
                'title_ar': 'ترتيب أولويات الفرص',
                'order': 3,
                'narrative_prompt': (
                    'The completed journey map reveals 12 pain points across 6 stages. The team wants to fix everything. '
                    'The CEO wants a "quick win" for next quarter. Engineering capacity allows tackling 2-3 items in the next sprint cycle. '
                    'You need to help the team prioritize which opportunities to act on first.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'impact_effort',
                        'label': 'Facilitate an impact-vs-effort matrix: plot all 12 pain points and pick the high-impact low-effort quadrant',
                        'label_ar': 'يسّر مصفوفة التأثير مقابل الجهد: ضع 12 نقطة ألم واختر ربع التأثير العالي والجهد المنخفض',
                        'description': 'Practical prioritization, risk of underestimating effort or overestimating impact',
                    },
                    {
                        'id': 'user_value',
                        'label': 'Score each pain point by user severity times frequency, then rank by total user-pain index',
                        'label_ar': 'قيّم كل نقطة ألم بالشدة مضروبة بالتكرار ثم رتب حسب مؤشر ألم المستخدم الإجمالي',
                        'description': 'User-centered prioritization, data-driven, but ignores business constraints',
                    },
                    {
                        'id': 'moment_of_truth',
                        'label': 'Identify the 2 "moments of truth" that make or break the overall experience and fix those',
                        'label_ar': 'حدد "لحظتي الحقيقة" اللتين تصنعان أو تكسران التجربة الكلية وأصلحهما',
                        'description': 'Strategic focus on inflection points, may leave smaller but fixable issues untouched',
                    },
                ],
                'transitions': {
                    'impact_effort': 'jm_outcome',
                    'user_value': 'jm_outcome',
                    'moment_of_truth': 'jm_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'jm_outcome',
                'title': 'From Map to Action Plan',
                'title_ar': 'من الخريطة إلى خطة العمل',
                'order': 4,
                'narrative_prompt': (
                    'The workshop produced a validated journey map and a prioritized list of 3 opportunities. '
                    'Now you need to ensure the map does not become a poster that nobody revisits. '
                    'The product manager asks: "How do we keep this map alive and measure whether our fixes actually improved the journey?"'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'metrics_layer',
                        'label': 'Add a metrics layer to the map: define a measurable KPI for each pain point and track monthly',
                        'label_ar': 'أضف طبقة مقاييس للخريطة: حدد مؤشر أداء قابل للقياس لكل نقطة ألم وتتبعه شهريا',
                        'description': 'Turns qualitative insights into quantitative tracking, shows improvement over time',
                    },
                    {
                        'id': 'quarterly_refresh',
                        'label': 'Schedule quarterly map-refresh sessions to update the journey as changes ship',
                        'label_ar': 'جدوِل جلسات تحديث ربع سنوية للخريطة مع شحن التغييرات',
                        'description': 'Keeps the map current, but relies on people showing up consistently',
                    },
                    {
                        'id': 'design_sprint',
                        'label': 'Launch a design sprint next week targeting the top-priority opportunity from the map',
                        'label_ar': 'أطلق سبرينت تصميم الأسبوع القادم يستهدف الفرصة ذات الأولوية القصوى من الخريطة',
                        'description': 'Immediate momentum from workshop to action, demonstrates value of the exercise',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 20,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # information-architecture-basics
    # ------------------------------------------------------------------
    def _information_architecture_basics(self):
        return [
            {
                'phase_id': 'ia_situation',
                'title': 'Content Audit Challenge',
                'title_ar': 'تحدي تدقيق المحتوى',
                'order': 0,
                'narrative_prompt': (
                    'A mid-size e-learning platform has 1,200 courses across 40 categories. User research reveals that '
                    '62% of users cannot find relevant courses within 3 clicks. The navigation has 8 top-level categories, '
                    'each with 5-12 subcategories. Search accounts for 70% of course discovery. '
                    'You are asked to restructure the information architecture.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'card_sort',
                        'label': 'Run an open card sort with 30 users to see how they naturally group course topics',
                        'label_ar': 'أجرِ ترتيب بطاقات مفتوح مع 30 مستخدما لترى كيف يجمعون مواضيع الدورات طبيعيا',
                        'description': 'User mental models drive the structure, time-intensive but highly valid',
                    },
                    {
                        'id': 'analytics_audit',
                        'label': 'Audit navigation analytics: where do users click, where do they bounce, what do they search for?',
                        'label_ar': 'دقق تحليلات التنقل: أين ينقر المستخدمون وأين يغادرون وعمّ يبحثون؟',
                        'description': 'Data-driven understanding of current behavior, does not reveal ideal structure',
                    },
                    {
                        'id': 'competitor_benchmark',
                        'label': 'Benchmark IA patterns from 5 leading e-learning platforms to identify proven category structures',
                        'label_ar': 'قارن أنماط هندسة المعلومات من 5 منصات تعلم إلكتروني رائدة لتحديد هياكل فئات مثبتة',
                        'description': 'Leverages industry conventions users already know, may not fit your content mix',
                    },
                ],
                'transitions': {
                    'card_sort': 'ia_investigation',
                    'analytics_audit': 'ia_investigation',
                    'competitor_benchmark': 'ia_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'ia_investigation',
                'title': 'Taxonomy Design',
                'title_ar': 'تصميم التصنيف',
                'order': 1,
                'narrative_prompt': (
                    'Research shows users think in terms of goals ("get promoted," "switch careers") not academic categories '
                    '("Computer Science," "Business Administration"). The card sort produced 6 goal-based clusters. '
                    'But the content team has organized everything by academic discipline for 3 years and resists change. '
                    'You need to propose a taxonomy structure.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'goal_based',
                        'label': 'Restructure entirely around user goals with academic disciplines as secondary filters',
                        'label_ar': 'أعد الهيكلة بالكامل حول أهداف المستخدم مع التخصصات الأكاديمية كمرشحات ثانوية',
                        'description': 'Aligns with user mental models, major migration effort, content team pushback',
                    },
                    {
                        'id': 'hybrid_faceted',
                        'label': 'Create a faceted navigation: users can browse by goal, by topic, or by skill level simultaneously',
                        'label_ar': 'أنشئ تنقلا متعدد الأوجه: يمكن للمستخدمين التصفح بالهدف أو الموضوع أو المستوى في آن واحد',
                        'description': 'Serves multiple mental models, complex to implement and maintain',
                    },
                    {
                        'id': 'progressive_disclosure',
                        'label': 'Keep academic categories at top level but add goal-based landing pages as entry points',
                        'label_ar': 'أبقِ الفئات الأكاديمية على المستوى الأعلى لكن أضف صفحات هبوط قائمة على الأهداف كنقاط دخول',
                        'description': 'Minimal disruption to existing structure, gives users a new path without removing the old one',
                    },
                ],
                'transitions': {
                    'goal_based': 'ia_decision',
                    'hybrid_faceted': 'ia_decision',
                    'progressive_disclosure': 'ia_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'ia_decision',
                'title': 'Navigation Depth vs. Breadth',
                'title_ar': 'عمق التنقل مقابل اتساعه',
                'order': 2,
                'narrative_prompt': (
                    'You settle on a hybrid faceted approach. Now the structural question: the current IA is 4 levels deep '
                    '(Home > Category > Subcategory > Course). Users get lost after level 2. Research suggests flat hierarchies '
                    'reduce cognitive load but increase the number of items per level. With 1,200 courses, pure flat is overwhelming.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'flatten_to_two',
                        'label': 'Flatten to 2 levels maximum, use smart filters and search to handle depth',
                        'label_ar': 'سطّح إلى مستويين كحد أقصى واستخدم المرشحات الذكية والبحث للتعامل مع العمق',
                        'description': 'Minimal navigation, relies heavily on search and filtering quality',
                    },
                    {
                        'id': 'three_with_breadcrumbs',
                        'label': 'Keep 3 levels but add persistent breadcrumbs and cross-links between related categories',
                        'label_ar': 'أبقِ 3 مستويات لكن أضف مسار تنقل دائم وروابط متقاطعة بين الفئات المرتبطة',
                        'description': 'Balances structure and discoverability, breadcrumbs prevent feeling lost',
                    },
                    {
                        'id': 'adaptive_nav',
                        'label': 'Build adaptive navigation that adjusts displayed categories based on user behavior and preferences',
                        'label_ar': 'أنشئ تنقلا تكيفيا يعدل الفئات المعروضة بناء على سلوك المستخدم وتفضيلاته',
                        'description': 'Personalized experience, complex engineering, risk of disorienting repeat visitors',
                    },
                ],
                'transitions': {
                    'flatten_to_two': 'ia_execution',
                    'three_with_breadcrumbs': 'ia_execution',
                    'adaptive_nav': 'ia_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'ia_execution',
                'title': 'Testing the New IA',
                'title_ar': 'اختبار هندسة المعلومات الجديدة',
                'order': 3,
                'narrative_prompt': (
                    'You have a proposed IA structure ready. Before development begins, you need to validate it. '
                    'The CEO wants to launch the redesign in 6 weeks. A full tree test study takes 2 weeks to run and analyze. '
                    'Engineering wants to start building now. You must balance validation rigor with the timeline.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'tree_test',
                        'label': 'Run a tree test with 50 users: give them tasks and measure if they navigate to the correct location',
                        'label_ar': 'أجرِ اختبار شجرة مع 50 مستخدما: أعطهم مهاما وقس ما إذا كانوا يتنقلون للموقع الصحيح',
                        'description': 'Gold standard for IA validation, delays development by 2 weeks',
                    },
                    {
                        'id': 'guerrilla_test',
                        'label': 'Quick guerrilla test: paper prototype of the navigation with 8 users over 2 days',
                        'label_ar': 'اختبار سريع: نموذج ورقي للتنقل مع 8 مستخدمين خلال يومين',
                        'description': 'Fast and cheap, catches major issues, may miss subtle findability problems',
                    },
                    {
                        'id': 'parallel_track',
                        'label': 'Start building the core structure while running tree tests in parallel on the category labels',
                        'label_ar': 'ابدأ ببناء الهيكل الأساسي أثناء إجراء اختبارات الشجرة بالتوازي على تسميات الفئات',
                        'description': 'Saves time, risk of rework if tree test reveals fundamental issues',
                    },
                ],
                'transitions': {
                    'tree_test': 'ia_outcome',
                    'guerrilla_test': 'ia_outcome',
                    'parallel_track': 'ia_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'ia_outcome',
                'title': 'Migration and Governance',
                'title_ar': 'الترحيل والحوكمة',
                'order': 4,
                'narrative_prompt': (
                    'The new IA tests well: task success rate improved from 38% to 74% in tree tests. Now comes migration: '
                    '1,200 courses need to be re-tagged under the new taxonomy. Plus, new courses are added weekly. '
                    'Without governance, the IA will degrade as content grows. You need a long-term plan.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'automated_tagging',
                        'label': 'Build an AI-assisted tagging tool that suggests categories for new courses and flags mismatches',
                        'label_ar': 'أنشئ أداة وسم بمساعدة الذكاء الاصطناعي تقترح فئات للدورات الجديدة وتحدد عدم التطابق',
                        'description': 'Scalable long-term, requires initial training data and ongoing oversight',
                    },
                    {
                        'id': 'content_ops',
                        'label': 'Establish a content operations role responsible for IA governance, taxonomy updates, and quality audits',
                        'label_ar': 'أنشئ دور عمليات المحتوى المسؤول عن حوكمة IA وتحديثات التصنيف ومراجعات الجودة',
                        'description': 'Human oversight ensures quality, adds headcount cost',
                    },
                    {
                        'id': 'contributor_guidelines',
                        'label': 'Create self-serve taxonomy guidelines with decision trees so course creators tag correctly at upload',
                        'label_ar': 'أنشئ إرشادات تصنيف ذاتية الخدمة بأشجار قرارات ليصنف منشئو الدورات بشكل صحيح عند الرفع',
                        'description': 'Distributes responsibility, depends on contributor compliance and training',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # interaction-patterns
    # ------------------------------------------------------------------
    def _interaction_patterns(self):
        return [
            {
                'phase_id': 'ip_situation',
                'title': 'Pattern Selection Brief',
                'title_ar': 'ملخص اختيار النمط',
                'order': 0,
                'narrative_prompt': (
                    'You are the lead designer for a food delivery app. The PM wants to add a "schedule order for later" feature. '
                    'Analytics show 35% of users order the same meal weekly. The challenge: the current flow is optimized for '
                    'immediate ordering. Adding scheduling must not slow down the 65% of users who order now. '
                    'You need to decide which interaction pattern best fits this dual need.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'progressive_disclosure',
                        'label': 'Progressive disclosure: hide scheduling behind a "Schedule" toggle on the checkout screen',
                        'label_ar': 'الكشف التدريجي: أخفِ الجدولة خلف زر تبديل "جدولة" في شاشة الدفع',
                        'description': 'Zero impact on the happy path, discoverable but may be missed by new users',
                    },
                    {
                        'id': 'contextual_suggestion',
                        'label': 'Contextual suggestion: detect repeat orders and proactively offer "Order this again next Tuesday?"',
                        'label_ar': 'اقتراح سياقي: اكتشف الطلبات المتكررة واعرض بشكل استباقي "اطلب هذا مجددا الثلاثاء القادم؟"',
                        'description': 'Smart and personalized, requires ML model, risk of annoying non-repeat users',
                    },
                    {
                        'id': 'dedicated_tab',
                        'label': 'Add a dedicated "Scheduled Orders" tab in the bottom navigation for full scheduling management',
                        'label_ar': 'أضف تبويب "الطلبات المجدولة" في التنقل السفلي لإدارة الجدولة بالكامل',
                        'description': 'Maximum visibility and power, consumes prime navigation real estate',
                    },
                ],
                'transitions': {
                    'progressive_disclosure': 'ip_investigation',
                    'contextual_suggestion': 'ip_investigation',
                    'dedicated_tab': 'ip_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'ip_investigation',
                'title': 'Exploring Interaction Details',
                'title_ar': 'استكشاف تفاصيل التفاعل',
                'order': 1,
                'narrative_prompt': (
                    'You chose an approach and now need to design the scheduling interaction itself. '
                    'Users need to pick a date, time, and delivery window. Testing shows mobile date pickers '
                    'are the number one usability complaint in competitor apps. The average user schedules 3-5 days ahead. '
                    'How do you design the date-time selection interaction?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'smart_defaults',
                        'label': 'Smart defaults: pre-select "next Tuesday same time" based on order history, one tap to confirm',
                        'label_ar': 'الإعدادات الافتراضية الذكية: حدد مسبقا "الثلاثاء القادم نفس الوقت" بناء على تاريخ الطلب بنقرة واحدة',
                        'description': 'Minimal effort for repeat users, wrong default for first-time schedulers',
                    },
                    {
                        'id': 'scroll_wheel',
                        'label': 'Horizontal scroll wheel showing the next 7 days with time slots below each day',
                        'label_ar': 'عجلة تمرير أفقية تعرض الأيام السبعة التالية مع فتحات زمنية تحت كل يوم',
                        'description': 'Visual and scannable, natural mobile gesture, limited to one week view',
                    },
                    {
                        'id': 'natural_language',
                        'label': 'Natural language input: "Next Friday at 7pm" with smart parsing and confirmation',
                        'label_ar': 'إدخال بلغة طبيعية: "الجمعة القادمة الساعة 7 مساء" مع تحليل ذكي وتأكيد',
                        'description': 'Fast for power users, error-prone for ambiguous inputs, accessibility concerns',
                    },
                ],
                'transitions': {
                    'smart_defaults': 'ip_decision',
                    'scroll_wheel': 'ip_decision',
                    'natural_language': 'ip_decision',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'ip_decision',
                'title': 'Handling Edge Cases',
                'title_ar': 'التعامل مع الحالات الخاصة',
                'order': 2,
                'narrative_prompt': (
                    'QA flags several edge cases: what happens when a scheduled restaurant is closed on the chosen day? '
                    'What if the menu item is unavailable? What if the user already has a conflicting scheduled order? '
                    'Each edge case needs an interaction pattern for error handling without creating anxiety.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'prevent_errors',
                        'label': 'Prevent errors upfront: grey out unavailable times, show restaurant hours inline, check conflicts before confirming',
                        'label_ar': 'امنع الأخطاء مقدما: أظهر الأوقات غير المتاحة بلون رمادي واعرض ساعات المطعم وتحقق من التعارضات قبل التأكيد',
                        'description': 'Best UX for prevention, requires real-time data from restaurants, complex to implement',
                    },
                    {
                        'id': 'graceful_fallback',
                        'label': 'Allow scheduling and handle conflicts reactively: notify user 24h before with alternatives',
                        'label_ar': 'اسمح بالجدولة وتعامل مع التعارضات بشكل تفاعلي: أبلغ المستخدم قبل 24 ساعة مع بدائل',
                        'description': 'Simpler to build, worse UX when conflicts happen, relies on good notification design',
                    },
                    {
                        'id': 'hybrid_validation',
                        'label': 'Validate what you can in real-time, send a confirmation with caveats for uncertainties',
                        'label_ar': 'تحقق مما يمكنك في الوقت الحقيقي وأرسل تأكيدا مع تنبيهات للحالات غير المؤكدة',
                        'description': 'Pragmatic middle ground, communicates uncertainty honestly to the user',
                    },
                ],
                'transitions': {
                    'prevent_errors': 'ip_execution',
                    'graceful_fallback': 'ip_execution',
                    'hybrid_validation': 'ip_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'ip_execution',
                'title': 'Prototyping and Feedback Loops',
                'title_ar': 'النمذجة الأولية وحلقات التغذية الراجعة',
                'order': 3,
                'narrative_prompt': (
                    'You build a high-fidelity prototype. During internal review, the engineering lead says the smart-default '
                    'approach requires 3 weeks of ML pipeline work they had not scoped. The PM wants to ship in 2 weeks. '
                    'The marketing team already announced the feature. You need to decide on a shippable version that '
                    'does not compromise the core interaction quality.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'rule_based_v1',
                        'label': 'Ship a rule-based version first: suggest "same day next week" without ML, add smart defaults in v2',
                        'label_ar': 'أطلق نسخة قائمة على القواعد أولا: اقترح "نفس اليوم الأسبوع القادم" بدون ML وأضف الإعدادات الذكية في v2',
                        'description': 'Meets deadline, delivers core value, defers polish to next iteration',
                    },
                    {
                        'id': 'negotiate_timeline',
                        'label': 'Push back on the 2-week deadline: the feature is not ready without smart defaults',
                        'label_ar': 'ارفض الموعد النهائي: الميزة غير جاهزة بدون الإعدادات الافتراضية الذكية',
                        'description': 'Protects design quality, risks conflict with PM and marketing commitments',
                    },
                    {
                        'id': 'scope_split',
                        'label': 'Split the launch: scheduling for repeat users only in week 2, open to all users with ML in week 5',
                        'label_ar': 'قسّم الإطلاق: الجدولة للمستخدمين المتكررين فقط في الأسبوع 2 وافتح للجميع مع ML في الأسبوع 5',
                        'description': 'Phased rollout manages risk, but two launch communications needed',
                    },
                ],
                'transitions': {
                    'rule_based_v1': 'ip_outcome',
                    'negotiate_timeline': 'ip_outcome',
                    'scope_split': 'ip_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'ip_outcome',
                'title': 'Measuring Pattern Success',
                'title_ar': 'قياس نجاح النمط',
                'order': 4,
                'narrative_prompt': (
                    'The scheduling feature launches. After 2 weeks: 12% of users tried scheduling, 8% completed a scheduled order, '
                    'and the "order now" flow conversion did not drop. But 40% of users who start scheduling abandon at the '
                    'date-time picker. The pattern works but has a clear bottleneck. How do you measure and iterate?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'funnel_analysis',
                        'label': 'Deep funnel analysis: instrument every micro-interaction in the scheduler to find the exact drop-off point',
                        'label_ar': 'تحليل قمع عميق: أجهز كل تفاعل دقيق في الجدولة للعثور على نقطة التسرب الدقيقة',
                        'description': 'Pinpoints the problem, requires analytics engineering time to instrument',
                    },
                    {
                        'id': 'session_replay',
                        'label': 'Review session replays of users who abandoned at the date picker to see what went wrong',
                        'label_ar': 'راجع إعادة تشغيل جلسات المستخدمين الذين تركوا عند منتقي التاريخ لمعرفة ما حدث',
                        'description': 'Visual evidence of confusion, time-consuming to review, privacy considerations',
                    },
                    {
                        'id': 'rapid_ab_test',
                        'label': 'A/B test a simplified date picker against the current one to see if the component is the problem',
                        'label_ar': 'اختبر A/B منتقي تاريخ مبسط مقابل الحالي لمعرفة ما إذا كان المكون هو المشكلة',
                        'description': 'Fast answer to the specific hypothesis, does not explain why the current one fails',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 20,
                'is_terminal': True,
            },
        ]
