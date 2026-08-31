"""Seed phases for Soft Skills templates batch 2: high-stakes-negotiation, active-listening, difficult-conversations, exec-communication, early-conflict."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Soft Skills batch 2 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'high-stakes-negotiation': self._high_stakes_negotiation(),
            'active-listening': self._active_listening(),
            'difficult-conversations': self._difficult_conversations(),
            'exec-communication': self._exec_communication(),
            'early-conflict': self._early_conflict(),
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
    # 1. High-Stakes Negotiation (Advanced)
    # ------------------------------------------------------------------
    def _high_stakes_negotiation(self):
        return [
            {
                'phase_id': 'ultimatum_received',
                'title': 'The Ultimatum',
                'title_ar': 'الإنذار النهائي',
                'order': 0,
                'narrative_prompt': (
                    'You are the Chief Commercial Officer responsible for your company\'s largest account — a $12M annual contract. '
                    'The client\'s procurement VP has just called an emergency meeting and opened with an ultimatum: match a competitor\'s '
                    'price that undercuts yours by 30%, or they walk in 30 days. Losing this client would mean laying off 15 people. '
                    'The room is tense, and every word you say now sets the tone for the entire negotiation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'stay_calm_acknowledge',
                        'label': 'Stay calm, acknowledge their position, and ask for details on the competitor\'s offer',
                        'label_ar': 'ابقَ هادئًا، اعترف بموقفهم، واطلب تفاصيل عن عرض المنافس',
                        'description': 'Gathering information without conceding sets a professional tone and avoids reactive discounting',
                    },
                    {
                        'id': 'push_back_value',
                        'label': 'Push back immediately — emphasize the unique value and ROI your company delivers',
                        'label_ar': 'ارفض فورًا — أكد على القيمة الفريدة والعائد على الاستثمار الذي تقدمه شركتك',
                        'description': 'Shows confidence but risks appearing dismissive of the client\'s concerns',
                    },
                    {
                        'id': 'request_time',
                        'label': 'Request 48 hours to prepare a revised proposal before responding to the ultimatum',
                        'label_ar': 'اطلب 48 ساعة لإعداد عرض منقح قبل الرد على الإنذار',
                        'description': 'Buys preparation time but the client may interpret delay as weakness or lack of readiness',
                    },
                ],
                'transitions': {
                    'stay_calm_acknowledge': 'investigate_leverage',
                    'push_back_value': 'investigate_leverage',
                    'request_time': 'investigate_leverage',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'investigate_leverage',
                'title': 'Investigating the True Situation',
                'title_ar': 'التحقيق في الوضع الحقيقي',
                'order': 1,
                'narrative_prompt': (
                    'Before your next meeting, you need to understand what is really happening. Your account manager mentions that the '
                    'client\'s CFO recently joined from a cost-cutting background. Your industry contacts suggest the competing offer '
                    'may be a loss-leader to win the account. You have 24 hours to research before the next round of talks.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'verify_competitor',
                        'label': 'Verify the competitor\'s offer through industry contacts and public pricing data',
                        'label_ar': 'تحقق من عرض المنافس عبر جهات الاتصال الصناعية وبيانات الأسعار العامة',
                        'description': 'Knowing if the competing offer is real or inflated changes your entire strategy',
                    },
                    {
                        'id': 'map_stakeholders',
                        'label': 'Map all client stakeholders — who wants to leave, who wants to stay, and who decides',
                        'label_ar': 'ارسم خريطة لجميع أصحاب المصلحة — من يريد المغادرة، من يريد البقاء، ومن يقرر',
                        'description': 'The procurement VP may be driving this, but the operations team may prefer your service',
                    },
                    {
                        'id': 'analyze_switching_cost',
                        'label': 'Calculate the client\'s true switching costs — migration, retraining, downtime, risk',
                        'label_ar': 'احسب تكاليف التبديل الحقيقية للعميل — الترحيل، إعادة التدريب، التوقف، المخاطر',
                        'description': 'Switching costs are often 2-3x the price difference, giving you hidden leverage',
                    },
                ],
                'transitions': {
                    'verify_competitor': 'choose_strategy',
                    'map_stakeholders': 'choose_strategy',
                    'analyze_switching_cost': 'choose_strategy',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'choose_strategy',
                'title': 'Choosing Your Negotiation Strategy',
                'title_ar': 'اختيار استراتيجية التفاوض',
                'order': 2,
                'narrative_prompt': (
                    'Your research reveals that the competitor\'s offer is real but stripped-down — no dedicated support, no custom '
                    'integrations, and a 12-month lock-in. The client\'s operations director privately told your account manager that '
                    'switching would be "a nightmare." The procurement VP, however, has a mandate from the new CFO to cut costs by 20% '
                    'across all vendors. You need to choose your approach for the formal negotiation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'value_differentiation',
                        'label': 'Present a total-cost-of-ownership analysis showing the competitor is more expensive long-term',
                        'label_ar': 'قدم تحليل التكلفة الإجمالية للملكية يوضح أن المنافس أكثر تكلفة على المدى الطويل',
                        'description': 'Reframes the conversation from price to value, backed by concrete numbers',
                    },
                    {
                        'id': 'restructure_deal',
                        'label': 'Restructure the deal — offer a 15% discount in exchange for a 3-year commitment and expanded scope',
                        'label_ar': 'أعد هيكلة الصفقة — قدم خصم 15% مقابل التزام لثلاث سنوات ونطاق موسع',
                        'description': 'Gives the CFO a win on cost reduction while protecting your revenue with a longer contract',
                    },
                    {
                        'id': 'competitive_match',
                        'label': 'Match the competitor\'s price on core services but charge premium for the extras they need',
                        'label_ar': 'طابق سعر المنافس على الخدمات الأساسية لكن اشحن سعرًا مميزًا للإضافات التي يحتاجونها',
                        'description': 'Appears competitive on the headline number while preserving margin on high-value services',
                    },
                ],
                'transitions': {
                    'value_differentiation': 'negotiation_meeting',
                    'restructure_deal': 'negotiation_meeting',
                    'competitive_match': 'negotiation_meeting',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'negotiation_meeting',
                'title': 'The High-Pressure Negotiation Meeting',
                'title_ar': 'اجتماع التفاوض عالي الضغط',
                'order': 3,
                'narrative_prompt': (
                    'You are in the conference room with the client\'s CFO, procurement VP, and operations director. The CFO opens: '
                    '"We appreciate the relationship, but business is business. We need significant savings." The operations director '
                    'looks uncomfortable. You have 45 minutes to present your proposal and reach an agreement. The CFO is watching '
                    'every number; the operations director cares about continuity.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'address_cfo_directly',
                        'label': 'Address the CFO\'s cost mandate head-on with a phased savings plan tied to measurable KPIs',
                        'label_ar': 'خاطب تكليف المدير المالي بخفض التكاليف مباشرة بخطة توفير مرحلية مرتبطة بمؤشرات قابلة للقياس',
                        'description': 'Speaks the CFO\'s language and gives them quantifiable wins to report upward',
                    },
                    {
                        'id': 'build_coalition',
                        'label': 'Invite the operations director to share the impact of switching, then propose a compromise',
                        'label_ar': 'ادعُ مدير العمليات لمشاركة تأثير التبديل، ثم اقترح حلًا وسطًا',
                        'description': 'Lets an internal ally make the case for staying — more credible than you saying it yourself',
                    },
                    {
                        'id': 'creative_structure',
                        'label': 'Propose a creative structure: lower base fee, performance bonuses tied to client outcomes',
                        'label_ar': 'اقترح هيكلًا إبداعيًا: رسوم أساسية أقل، مكافآت أداء مرتبطة بنتائج العميل',
                        'description': 'Aligns incentives and shows you have skin in the game, but introduces revenue variability',
                    },
                ],
                'transitions': {'default': 'deal_outcome'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'deal_outcome',
                'title': 'Closing and Managing Stakeholders',
                'title_ar': 'إغلاق الصفقة وإدارة أصحاب المصلحة',
                'order': 4,
                'narrative_prompt': (
                    'After intense discussion, the client agrees to a revised deal: a 12% reduction in fees in exchange for a 2-year '
                    'extension, with quarterly business reviews and performance-based incentives. The CFO gets their cost savings, the '
                    'operations team keeps continuity. Now you must sell this internally — your CEO expected no discount, and the sales '
                    'team worries about setting a precedent. How you frame this outcome matters as much as the deal itself.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'frame_as_win',
                        'label': 'Frame it as a strategic win: 2-year lock-in protects $21M in revenue vs. losing $12M entirely',
                        'label_ar': 'صِغها كفوز استراتيجي: التزام سنتين يحمي 21 مليون$ من الإيرادات مقابل خسارة 12 مليون$ بالكامل',
                        'description': 'Context matters — a 12% discount beats a 100% loss and prevents layoffs',
                    },
                    {
                        'id': 'set_precedent_policy',
                        'label': 'Propose a formal discount policy to prevent ad-hoc concessions on future accounts',
                        'label_ar': 'اقترح سياسة خصومات رسمية لمنع التنازلات العشوائية على الحسابات المستقبلية',
                        'description': 'Turns this negotiation into a process improvement for the whole organization',
                    },
                    {
                        'id': 'performance_review',
                        'label': 'Schedule a 90-day review to prove the performance incentives will recover the discount margin',
                        'label_ar': 'حدد مراجعة بعد 90 يومًا لإثبات أن حوافز الأداء ستعوض هامش الخصم',
                        'description': 'Shows accountability and gives leadership a concrete checkpoint to evaluate the decision',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 2. Active Listening (Beginner Communication)
    # ------------------------------------------------------------------
    def _active_listening(self):
        return [
            {
                'phase_id': 'employee_arrives',
                'title': 'The Employee Arrives',
                'title_ar': 'وصول الموظف',
                'order': 0,
                'narrative_prompt': (
                    'You are an HR business partner. An employee named Layla requested a confidential meeting marked "urgent." '
                    'She arrives visibly stressed — hands trembling, avoiding eye contact. Before you can offer her water, she launches '
                    'into a rapid monologue: "I can\'t take it anymore. The way my manager treats me is completely unfair. I\'ve been '
                    'here three years and I\'m being passed over for everything." She is emotional and speaking fast.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'let_her_talk',
                        'label': 'Stay silent and let her speak without interruption — nod and maintain gentle eye contact',
                        'label_ar': 'ابقَ صامتًا واتركها تتحدث دون مقاطعة — أومئ برأسك وحافظ على تواصل بصري لطيف',
                        'description': 'Giving someone space to fully express themselves is the foundation of active listening',
                    },
                    {
                        'id': 'calm_and_redirect',
                        'label': 'Gently slow her down: "Layla, I can see this is important. Let\'s take it step by step."',
                        'label_ar': 'هدّئها بلطف: "ليلى، أرى أن هذا مهم. دعينا نأخذه خطوة بخطوة."',
                        'description': 'Pacing the conversation helps both parties think clearly, but may feel dismissive if timed poorly',
                    },
                    {
                        'id': 'ask_specific',
                        'label': 'Ask a specific question immediately: "Can you give me a recent example of what happened?"',
                        'label_ar': 'اطرح سؤالًا محددًا فورًا: "هل يمكنك إعطائي مثالًا حديثًا على ما حدث؟"',
                        'description': 'Directs the conversation toward facts, but may cut short the emotional release she needs',
                    },
                ],
                'transitions': {
                    'let_her_talk': 'deep_listening',
                    'calm_and_redirect': 'deep_listening',
                    'ask_specific': 'deep_listening',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'deep_listening',
                'title': 'Practicing Deep Listening',
                'title_ar': 'ممارسة الاستماع العميق',
                'order': 1,
                'narrative_prompt': (
                    'Layla shares more details: her manager assigns high-visibility projects to a newer colleague, gives feedback '
                    'only in group settings which feels humiliating, and cancelled her scheduled one-on-one meetings three times last '
                    'month. As she talks, you notice she keeps saying "nobody listens to me." You sense there may be more beneath the '
                    'surface — the issue might not just be the manager. Your goal is to understand the full picture before reacting.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'reflect_feelings',
                        'label': 'Reflect her emotions: "It sounds like you\'re feeling overlooked and not valued for your contributions"',
                        'label_ar': 'اعكس مشاعرها: "يبدو أنك تشعرين بالتجاهل وعدم تقدير مساهماتك"',
                        'description': 'Emotional reflection shows you heard the feeling, not just the facts',
                    },
                    {
                        'id': 'paraphrase_facts',
                        'label': 'Paraphrase what you heard: "So your manager reassigned your projects, gives public feedback, and skips your 1:1s"',
                        'label_ar': 'أعد صياغة ما سمعته: "إذًا مديرك أعاد تعيين مشاريعك، يعطي ملاحظات علنية، ويتخطى اجتماعاتكم الفردية"',
                        'description': 'Paraphrasing confirms you listened accurately and lets her correct any misunderstandings',
                    },
                    {
                        'id': 'probe_deeper',
                        'label': 'Ask an open-ended question: "When you say nobody listens, can you tell me more about that?"',
                        'label_ar': 'اطرح سؤالًا مفتوحًا: "عندما تقولين لا أحد يستمع، هل يمكنك إخباري بالمزيد؟"',
                        'description': 'Opens a door to deeper issues that she may not have articulated yet',
                    },
                ],
                'transitions': {
                    'reflect_feelings': 'validate_and_clarify',
                    'paraphrase_facts': 'validate_and_clarify',
                    'probe_deeper': 'validate_and_clarify',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'validate_and_clarify',
                'title': 'Validating and Clarifying',
                'title_ar': 'التحقق والتوضيح',
                'order': 2,
                'narrative_prompt': (
                    'Layla reveals something new: she applied for a team lead role two months ago and was rejected without explanation. '
                    'The newer colleague got the role instead. She also mentions that a coworker told her the manager said she "lacks '
                    'leadership presence." She is now crying quietly. You need to decide how to validate what you have heard and what '
                    'clarifying questions to ask without turning this into an interrogation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'validate_then_ask',
                        'label': 'Validate first: "That must have been really hurtful." Then ask: "Did the manager give you any feedback directly?"',
                        'label_ar': 'تحقق أولًا: "لا بد أن ذلك كان مؤلمًا جدًا." ثم اسأل: "هل أعطاك المدير أي ملاحظات مباشرة؟"',
                        'description': 'Combines emotional validation with a gentle factual question to build the full picture',
                    },
                    {
                        'id': 'focus_on_needs',
                        'label': 'Ask what she needs: "What outcome would feel right to you? What would help?"',
                        'label_ar': 'اسأل عما تحتاجه: "ما النتيجة التي ستشعرين أنها مناسبة؟ ما الذي سيساعد؟"',
                        'description': 'Shifts from problem to solution, empowering her to define what resolution looks like',
                    },
                    {
                        'id': 'summarize_themes',
                        'label': 'Summarize the three themes: career growth, respect in feedback, and manager communication',
                        'label_ar': 'لخّص المواضيع الثلاثة: النمو المهني، الاحترام في الملاحظات، وتواصل المدير',
                        'description': 'Organizing her concerns into themes shows you tracked everything and helps prioritize next steps',
                    },
                ],
                'transitions': {
                    'validate_then_ask': 'summarize_path_forward',
                    'focus_on_needs': 'summarize_path_forward',
                    'summarize_themes': 'summarize_path_forward',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'summarize_path_forward',
                'title': 'Summarizing and Proposing a Path Forward',
                'title_ar': 'التلخيص واقتراح مسار للأمام',
                'order': 3,
                'narrative_prompt': (
                    'Layla has calmed down. She says this is the first time she felt someone actually listened to her about this. '
                    'You now need to summarize what you understood back to her — accurately reflecting both the facts and the emotions — '
                    'and propose concrete next steps. Getting the summary wrong after all this listening would undermine the trust you '
                    'just built.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'comprehensive_summary',
                        'label': 'Give a full summary: the promotion rejection, the public feedback, the cancelled 1:1s, and how it made her feel',
                        'label_ar': 'قدم ملخصًا شاملًا: رفض الترقية، الملاحظات العلنية، إلغاء الاجتماعات الفردية، وكيف أشعرها ذلك',
                        'description': 'Demonstrates you captured everything — facts and feelings — building deep trust',
                    },
                    {
                        'id': 'action_oriented',
                        'label': 'Summarize briefly and focus on actions: "Here are three things I\'d like to do to help you"',
                        'label_ar': 'لخّص بإيجاز وركز على الإجراءات: "إليك ثلاثة أشياء أود القيام بها لمساعدتك"',
                        'description': 'Moves quickly to resolution which feels productive, but may skip emotional closure',
                    },
                    {
                        'id': 'collaborative_plan',
                        'label': 'Co-create the plan: "Let\'s decide together — what should I address with your manager and what would you like to handle?"',
                        'label_ar': 'ضع الخطة معًا: "دعينا نقرر سويًا — ماذا أتناول مع مديرك وماذا تودين التعامل معه بنفسك؟"',
                        'description': 'Gives her agency in the process rather than being a passive recipient of HR intervention',
                    },
                ],
                'transitions': {'default': 'follow_up_documentation'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'follow_up_documentation',
                'title': 'Documentation and Follow-Up',
                'title_ar': 'التوثيق والمتابعة',
                'order': 4,
                'narrative_prompt': (
                    'Layla leaves the meeting looking relieved. She thanked you and said, "I didn\'t expect anyone to actually hear me." '
                    'Now you need to document the conversation accurately — capturing her concerns without editorializing — and determine '
                    'the appropriate follow-up. You must balance confidentiality, organizational responsibility, and Layla\'s trust. '
                    'What you document and who you share it with will shape what happens next.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'detailed_confidential_note',
                        'label': 'Write a detailed confidential note and schedule a follow-up with Layla before taking any action',
                        'label_ar': 'اكتب ملاحظة سرية مفصلة وحدد موعد متابعة مع ليلى قبل اتخاذ أي إجراء',
                        'description': 'Protects trust by keeping her informed before escalating, ensures accuracy of documentation',
                    },
                    {
                        'id': 'flag_manager_pattern',
                        'label': 'Document the pattern and flag it to the HR director — this may not be isolated to Layla',
                        'label_ar': 'وثّق النمط وأبلغ مدير الموارد البشرية — قد لا يكون هذا مقتصرًا على ليلى',
                        'description': 'Systemic issues require systemic responses, but moving fast without Layla\'s knowledge risks her trust',
                    },
                    {
                        'id': 'informal_manager_chat',
                        'label': 'Have an informal conversation with the manager first to hear their perspective before documenting',
                        'label_ar': 'أجرِ محادثة غير رسمية مع المدير أولًا لسماع وجهة نظره قبل التوثيق',
                        'description': 'Gets both sides early, but the manager may become defensive or retaliate against Layla',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 3. Difficult Conversations (Intermediate Communication)
    # ------------------------------------------------------------------
    def _difficult_conversations(self):
        return [
            {
                'phase_id': 'preparation',
                'title': 'Preparing for the Conversation',
                'title_ar': 'التحضير للمحادثة',
                'order': 0,
                'narrative_prompt': (
                    'You are a senior manager about to deliver a performance improvement plan (PIP) to Tariq, a 5-year veteran on your '
                    'team. His code quality has dropped sharply — three production incidents this quarter traced to his work, missed '
                    'deadlines on two deliverables, and complaints from two teammates about unresponsiveness. The hardest part: Tariq '
                    'emailed you last week asking to discuss his promotion timeline. He has no idea this conversation is coming.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'gather_evidence',
                        'label': 'Compile specific evidence: incident reports, missed deadlines with dates, peer feedback quotes',
                        'label_ar': 'اجمع أدلة محددة: تقارير الحوادث، المواعيد الفائتة مع التواريخ، اقتباسات ملاحظات الزملاء',
                        'description': 'Concrete evidence prevents the conversation from becoming a debate about perceptions',
                    },
                    {
                        'id': 'consult_hr',
                        'label': 'Consult HR on the PIP process, legal requirements, and how to deliver the message compassionately',
                        'label_ar': 'استشر الموارد البشرية حول عملية خطة التحسين، المتطلبات القانونية، وكيفية إيصال الرسالة بتعاطف',
                        'description': 'Ensures you follow proper process and protects both you and Tariq legally',
                    },
                    {
                        'id': 'rehearse_script',
                        'label': 'Write and rehearse your opening statement — the first 60 seconds set the emotional tone',
                        'label_ar': 'اكتب وتمرّن على بيانك الافتتاحي — أول 60 ثانية تحدد النبرة العاطفية',
                        'description': 'Preparation reduces the chance of saying something you regret under pressure',
                    },
                ],
                'transitions': {
                    'gather_evidence': 'investigate_context',
                    'consult_hr': 'investigate_context',
                    'rehearse_script': 'investigate_context',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'investigate_context',
                'title': 'Investigating the Context',
                'title_ar': 'التحقيق في السياق',
                'order': 1,
                'narrative_prompt': (
                    'Before the conversation, you dig deeper. A teammate mentions that Tariq has been coming in late and seems '
                    'distracted. You check his calendar and see he cancelled several meetings. His previous performance reviews were '
                    'all "exceeds expectations." A five-year track record doesn\'t collapse overnight without a reason. Is this a '
                    'performance problem, a personal crisis, a skills gap, or a management failure?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'ask_tariq_directly',
                        'label': 'Start the PIP conversation by asking Tariq: "How are you doing, really? I\'ve noticed some changes."',
                        'label_ar': 'ابدأ محادثة خطة التحسين بسؤال طارق: "كيف حالك فعلًا؟ لاحظت بعض التغييرات."',
                        'description': 'Opens with empathy and may reveal a personal issue before the PIP discussion',
                    },
                    {
                        'id': 'check_with_peers',
                        'label': 'Discreetly ask two trusted teammates if they know what might be affecting Tariq\'s performance',
                        'label_ar': 'اسأل بتكتم زميلين موثوقين إذا كانوا يعرفون ما قد يؤثر على أداء طارق',
                        'description': 'Peer insight might reveal something Tariq hasn\'t shared, but risks gossip',
                    },
                    {
                        'id': 'review_workload',
                        'label': 'Review his actual workload and project assignments — was he set up to fail with unclear expectations?',
                        'label_ar': 'راجع حجم عمله الفعلي ومهامه — هل وُضع في موقف فشل بتوقعات غير واضحة؟',
                        'description': 'Sometimes performance problems are actually management problems in disguise',
                    },
                ],
                'transitions': {
                    'ask_tariq_directly': 'plan_conversation',
                    'check_with_peers': 'plan_conversation',
                    'review_workload': 'plan_conversation',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'plan_conversation',
                'title': 'Planning the Conversation Structure',
                'title_ar': 'تخطيط هيكل المحادثة',
                'order': 2,
                'narrative_prompt': (
                    'You now know that Tariq is going through a divorce, which explains the distraction. However, three production '
                    'incidents still happened, and the team is frustrated. You must deliver the PIP — it\'s not optional — but how you '
                    'structure the conversation will determine whether Tariq hears it as "we want to help you improve" or "we\'re '
                    'building a case to fire you." The difference is often in the delivery, not the content.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'empathy_first',
                        'label': 'Lead with empathy: acknowledge the personal situation, then transition to performance expectations',
                        'label_ar': 'ابدأ بالتعاطف: اعترف بالوضع الشخصي، ثم انتقل إلى توقعات الأداء',
                        'description': 'Shows you see the whole person, but must still be clear that improvement is required',
                    },
                    {
                        'id': 'direct_then_support',
                        'label': 'Be direct upfront: state the performance gap clearly, then immediately offer support and resources',
                        'label_ar': 'كن مباشرًا من البداية: اذكر فجوة الأداء بوضوح، ثم قدم الدعم والموارد فورًا',
                        'description': 'Clarity prevents confusion — Tariq needs to understand the gravity before hearing the help offered',
                    },
                    {
                        'id': 'collaborative_framing',
                        'label': 'Frame it as a partnership: "I want to work with you to get back to the level I know you\'re capable of"',
                        'label_ar': 'صِغها كشراكة: "أريد أن أعمل معك للعودة إلى المستوى الذي أعلم أنك قادر عليه"',
                        'description': 'Positions the PIP as a tool for success rather than a punishment document',
                    },
                ],
                'transitions': {
                    'empathy_first': 'conduct_conversation',
                    'direct_then_support': 'conduct_conversation',
                    'collaborative_framing': 'conduct_conversation',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'conduct_conversation',
                'title': 'Conducting the Difficult Conversation',
                'title_ar': 'إجراء المحادثة الصعبة',
                'order': 3,
                'narrative_prompt': (
                    'You sit down with Tariq. He walks in smiling, clearly expecting to discuss his promotion. You deliver the message. '
                    'His face falls. He says: "I can\'t believe this. I gave this company five years. I had ONE bad quarter and you\'re '
                    'putting me on a PIP? This feels like a betrayal." His voice is rising. Other people can hear through the glass walls. '
                    'This is the hardest moment — staying composed while someone you respect is in pain.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'hold_space',
                        'label': 'Let him express his frustration fully, then calmly restate: "I understand this is hard. Let me explain the path forward."',
                        'label_ar': 'اتركه يعبر عن إحباطه بالكامل، ثم أعد بهدوء: "أفهم أن هذا صعب. دعني أوضح المسار القادم."',
                        'description': 'Absorbing the initial emotional wave without becoming defensive creates space for productive dialogue',
                    },
                    {
                        'id': 'acknowledge_and_redirect',
                        'label': 'Acknowledge his contribution: "Five years of great work is exactly why we want to support you, not let you go"',
                        'label_ar': 'اعترف بمساهمته: "خمس سنوات من العمل الرائع هي بالضبط لماذا نريد دعمك، وليس التخلي عنك"',
                        'description': 'Reframes the PIP as an investment in him rather than a punishment',
                    },
                    {
                        'id': 'move_private',
                        'label': 'Suggest moving to a private room: "Let\'s continue this somewhere more comfortable — this deserves a proper conversation"',
                        'label_ar': 'اقترح الانتقال لغرفة خاصة: "لنكمل في مكان أكثر راحة — هذا يستحق محادثة مناسبة"',
                        'description': 'Protects his dignity by removing the glass-wall audience while showing respect',
                    },
                ],
                'transitions': {'default': 'aftermath'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'aftermath',
                'title': 'Managing the Aftermath',
                'title_ar': 'إدارة ما بعد المحادثة',
                'order': 4,
                'narrative_prompt': (
                    'Tariq left the meeting quietly. He hasn\'t spoken to anyone on the team since. Two teammates have come to you '
                    'asking what happened — they saw him upset. One says, "If Tariq is on a PIP, should I be worried too?" The team '
                    'morale is shifting. Meanwhile, Tariq\'s wife calls you directly asking if he is about to be fired. You must manage '
                    'confidentiality, team morale, and Tariq\'s dignity simultaneously.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'team_reassurance',
                        'label': 'Address the team without specifics: "Everyone has seasons. We support our people. Focus on your own work."',
                        'label_ar': 'خاطب الفريق دون تفاصيل: "كل شخص يمر بمراحل. نحن ندعم فريقنا. ركزوا على عملكم."',
                        'description': 'Reassures without breaching confidentiality, sets a supportive cultural tone',
                    },
                    {
                        'id': 'check_on_tariq',
                        'label': 'Reach out to Tariq directly: send a message saying "I wanted to check in. I meant what I said about supporting you."',
                        'label_ar': 'تواصل مع طارق مباشرة: أرسل رسالة تقول "أردت الاطمئنان. كنت أعني ما قلته عن دعمك."',
                        'description': 'Shows genuine care and keeps the line of communication open during a vulnerable time',
                    },
                    {
                        'id': 'structured_support',
                        'label': 'Set up structured support: weekly check-ins, a mentor, and adjust his workload for the PIP period',
                        'label_ar': 'أنشئ دعمًا منظمًا: متابعات أسبوعية، مرشد، وعدّل حجم عمله لفترة خطة التحسين',
                        'description': 'Tangible support shows the PIP is genuine, not a pretext — gives Tariq the best chance to succeed',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 4. Executive Communication (Advanced Communication)
    # ------------------------------------------------------------------
    def _exec_communication(self):
        return [
            {
                'phase_id': 'time_constraint',
                'title': 'Half the Time, Full the Stakes',
                'title_ar': 'نصف الوقت، كامل المخاطر',
                'order': 0,
                'narrative_prompt': (
                    'You are a Director of Engineering who requested 40 minutes on the executive committee agenda to propose rewriting '
                    'a critical legacy system — a $2.4M investment over 18 months. The EA just informed you: the CEO cut your slot to '
                    '20 minutes. The CFO is known for killing proposals that don\'t show clear ROI within 12 months. The CTO supports '
                    'you privately but won\'t override the CFO publicly. You have two days to restructure your entire presentation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'cut_to_core',
                        'label': 'Cut your 25 slides to 8 — lead with the business problem, not the technical debt story',
                        'label_ar': 'قلّص 25 شريحة إلى 8 — ابدأ بمشكلة العمل، وليس قصة الديون التقنية',
                        'description': 'Executives care about business outcomes, not architecture diagrams. Less is more.',
                    },
                    {
                        'id': 'pre_meeting',
                        'label': 'Request a pre-meeting with the CFO to understand their specific objections before the formal pitch',
                        'label_ar': 'اطلب اجتماعًا مسبقًا مع المدير المالي لفهم اعتراضاتهم المحددة قبل العرض الرسمي',
                        'description': 'Knowing objections in advance lets you address them proactively in the presentation',
                    },
                    {
                        'id': 'backup_plan',
                        'label': 'Prepare two versions: the full proposal and a phased MVP approach that costs $800K for phase 1',
                        'label_ar': 'حضّر نسختين: الاقتراح الكامل ونهج MVP مرحلي يكلف 800 ألف$ للمرحلة الأولى',
                        'description': 'Having a fallback position shows flexibility and gives the CFO a smaller number to say yes to',
                    },
                ],
                'transitions': {
                    'cut_to_core': 'audience_analysis',
                    'pre_meeting': 'audience_analysis',
                    'backup_plan': 'audience_analysis',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'audience_analysis',
                'title': 'Analyzing Your Audience',
                'title_ar': 'تحليل جمهورك',
                'order': 1,
                'narrative_prompt': (
                    'You research each executive\'s priorities. The CEO wants a clear narrative: "What does this mean for our 3-year '
                    'strategy?" The CFO will ask for NPV, payback period, and opportunity cost. The CTO cares about technical risk '
                    'and team retention — two engineers have already threatened to quit over the legacy codebase. The COO worries about '
                    'disruption to current operations during the migration. You must speak four different languages in one presentation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'financial_model',
                        'label': 'Build a rigorous financial model: NPV, IRR, payback period, and cost-of-doing-nothing projections',
                        'label_ar': 'ابنِ نموذجًا ماليًا دقيقًا: صافي القيمة الحالية، معدل العائد الداخلي، فترة الاسترداد، وتوقعات تكلفة عدم الفعل',
                        'description': 'The CFO will dismiss anything without hard numbers — this is your most skeptical audience member',
                    },
                    {
                        'id': 'risk_matrix',
                        'label': 'Create a risk matrix: what happens if we DO rewrite vs. what happens if we DON\'T (talent loss, outages, tech debt)',
                        'label_ar': 'أنشئ مصفوفة مخاطر: ماذا يحدث إذا أعدنا الكتابة مقابل ماذا يحدث إذا لم نفعل (فقدان المواهب، انقطاعات، ديون تقنية)',
                        'description': 'Framing inaction as risky is often more persuasive than framing action as beneficial',
                    },
                    {
                        'id': 'stakeholder_alignment',
                        'label': 'Meet each executive 1:1 beforehand to tailor your message and build pre-meeting consensus',
                        'label_ar': 'قابل كل مسؤول تنفيذي بشكل فردي مسبقًا لتخصيص رسالتك وبناء إجماع قبل الاجتماع',
                        'description': 'The real decision often happens before the meeting — the meeting just ratifies it',
                    },
                ],
                'transitions': {
                    'financial_model': 'structure_pitch',
                    'risk_matrix': 'structure_pitch',
                    'stakeholder_alignment': 'structure_pitch',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'structure_pitch',
                'title': 'Structuring the Pitch',
                'title_ar': 'هيكلة العرض',
                'order': 2,
                'narrative_prompt': (
                    'You have 20 minutes: roughly 12 for presentation and 8 for questions. Your CTO ally suggests the "Situation-'
                    'Complication-Resolution" framework that McKinsey consultants use. The key insight: executives don\'t want to be '
                    'educated, they want to make a decision. Every slide must move them toward a yes or no. How do you structure the '
                    'most important 12 minutes of your career?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'scr_framework',
                        'label': 'Use SCR: Situation (legacy costs us $X/year), Complication (it\'s getting worse), Resolution (rewrite with phased approach)',
                        'label_ar': 'استخدم إطار SCR: الوضع (النظام القديم يكلفنا X$/سنة)، التعقيد (يزداد سوءًا)، الحل (إعادة كتابة بنهج مرحلي)',
                        'description': 'Clean narrative structure that executives are trained to follow — gets to the point fast',
                    },
                    {
                        'id': 'decision_centric',
                        'label': 'Open with the decision: "I\'m asking for $2.4M. Here\'s why it returns $8M over 3 years." Then support it.',
                        'label_ar': 'افتتح بالقرار: "أطلب 2.4 مليون$. إليكم لماذا يعود 8 مليون$ خلال 3 سنوات." ثم ادعمه.',
                        'description': 'Bottom-line-up-front respects their time and signals confidence in your proposal',
                    },
                    {
                        'id': 'story_driven',
                        'label': 'Tell the story of last month\'s outage: 4 hours of downtime, $200K in lost revenue, caused by legacy code',
                        'label_ar': 'احكِ قصة انقطاع الشهر الماضي: 4 ساعات توقف، 200 ألف$ خسائر إيرادات، بسبب الكود القديم',
                        'description': 'Concrete stories are more memorable than abstract arguments — makes the problem visceral',
                    },
                ],
                'transitions': {
                    'scr_framework': 'deliver_presentation',
                    'decision_centric': 'deliver_presentation',
                    'story_driven': 'deliver_presentation',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'deliver_presentation',
                'title': 'Delivering Under Pressure',
                'title_ar': 'تقديم العرض تحت الضغط',
                'order': 3,
                'narrative_prompt': (
                    'You are on slide 4 of 8 when the CFO interrupts: "Skip ahead. What\'s the payback period?" You answer: "14 months." '
                    'The CFO frowns: "That\'s outside our 12-month threshold." The CEO looks at the CFO, then at you. The CTO stays '
                    'quiet. This is the pivotal moment. Your next 60 seconds will determine whether the proposal lives or dies. Every '
                    'executive is watching how you handle pressure, not just what you say.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'reframe_payback',
                        'label': '"The 14-month payback includes full ROI. But we break even on avoided outage costs alone in 9 months."',
                        'label_ar': '"الاسترداد في 14 شهرًا يشمل العائد الكامل. لكننا نصل لنقطة التعادل من تكاليف الانقطاعات المتجنبة وحدها في 9 أشهر."',
                        'description': 'Reframes the number without changing it — shows you anticipated the objection',
                    },
                    {
                        'id': 'offer_phase_one',
                        'label': '"If 14 months is too long, approve Phase 1 at $800K — it delivers the highest-risk migration in 6 months"',
                        'label_ar': '"إذا كان 14 شهرًا طويلًا جدًا، وافقوا على المرحلة الأولى بـ800 ألف$ — تنجز الترحيل الأعلى خطورة في 6 أشهر"',
                        'description': 'Having a pre-prepared fallback shows strategic thinking and gives the CFO a smaller decision to make',
                    },
                    {
                        'id': 'cost_of_inaction',
                        'label': '"Fair concern. But the cost of NOT acting is $200K per outage, and we had 3 last quarter. That\'s $2.4M/year in risk."',
                        'label_ar': '"مخاوف مشروعة. لكن تكلفة عدم التصرف هي 200 ألف$ لكل انقطاع، وحدث 3 الربع الماضي. هذا 2.4 مليون$/سنة من المخاطر."',
                        'description': 'Flips the frame: the expensive choice is doing nothing, not investing',
                    },
                ],
                'transitions': {'default': 'post_presentation'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'post_presentation',
                'title': 'Post-Presentation Politics',
                'title_ar': 'سياسات ما بعد العرض',
                'order': 4,
                'narrative_prompt': (
                    'The meeting ends without a decision. The CEO says, "Good presentation. We\'ll discuss offline and get back to you '
                    'by Friday." The CTO catches you in the hallway: "The CFO is 60% there. The CEO liked your outage story but wants '
                    'the COO\'s sign-off on operational risk. You have 48 hours to lock this down." The formal meeting was just the '
                    'beginning — the real decision happens in hallway conversations and follow-up emails.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'coo_meeting',
                        'label': 'Schedule an immediate meeting with the COO to co-create the migration risk mitigation plan',
                        'label_ar': 'حدد اجتماعًا فوريًا مع مدير العمليات لوضع خطة تخفيف مخاطر الترحيل معًا',
                        'description': 'Addressing the COO\'s specific concern directly turns a blocker into a supporter',
                    },
                    {
                        'id': 'follow_up_brief',
                        'label': 'Send a concise one-page follow-up to all executives: summary, financials, risk mitigation, and ask',
                        'label_ar': 'أرسل ملخصًا موجزًا من صفحة واحدة لجميع المسؤولين: ملخص، ماليات، تخفيف مخاطر، وطلب',
                        'description': 'Gives each executive the ammunition they need to champion your proposal in their own conversations',
                    },
                    {
                        'id': 'leverage_cto',
                        'label': 'Ask the CTO to advocate privately with the CEO and frame it as a talent retention issue',
                        'label_ar': 'اطلب من المدير التقني الدعوة بشكل خاص مع الرئيس التنفيذي وتأطيرها كقضية احتفاظ بالمواهب',
                        'description': 'Internal champions are more persuasive than the proposer — let the CTO fight this battle',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # 5. Early Conflict Detection (Beginner Conflict Resolution)
    # ------------------------------------------------------------------
    def _early_conflict(self):
        return [
            {
                'phase_id': 'warning_signs',
                'title': 'Noticing the Warning Signs',
                'title_ar': 'ملاحظة علامات التحذير',
                'order': 0,
                'narrative_prompt': (
                    'You are a team lead running a sprint retrospective. Your two strongest engineers — Nadia and Omar — used to '
                    'finish each other\'s sentences and pair-program enthusiastically. Today, they sit on opposite sides of the table. '
                    'When you ask "What went well this sprint?", Omar gives a one-word answer. When Nadia presents her update, Omar '
                    'looks at his phone. Their joint project is three days behind schedule for the first time ever.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'note_and_observe',
                        'label': 'Take mental notes during the retro and observe more closely over the next few days before acting',
                        'label_ar': 'سجّل ملاحظات ذهنية أثناء الاسترجاع وراقب عن كثب خلال الأيام القادمة قبل التصرف',
                        'description': 'Avoids overreacting to a single meeting — it could be a bad day, not a pattern',
                    },
                    {
                        'id': 'address_in_retro',
                        'label': 'Address it gently in the retro: "I sense some tension. Anything the team wants to discuss openly?"',
                        'label_ar': 'عالجها بلطف في الاسترجاع: "أشعر ببعض التوتر. هل هناك ما يريد الفريق مناقشته علنًا؟"',
                        'description': 'Creates an opening for them to speak, but public confrontation may make them shut down further',
                    },
                    {
                        'id': 'check_project_data',
                        'label': 'Review their Git commits, PR reviews, and Slack messages from the past two weeks for patterns',
                        'label_ar': 'راجع التزاماتهم في Git، مراجعات الأكواد، ورسائل Slack خلال الأسبوعين الماضيين بحثًا عن أنماط',
                        'description': 'Data before assumptions — the code review history might reveal where the friction started',
                    },
                ],
                'transitions': {
                    'note_and_observe': 'gather_information',
                    'address_in_retro': 'gather_information',
                    'check_project_data': 'gather_information',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'gather_information',
                'title': 'Gathering Information Discreetly',
                'title_ar': 'جمع المعلومات بتكتم',
                'order': 1,
                'narrative_prompt': (
                    'You review the code review history and find the flashpoint: two weeks ago, Omar submitted a major architecture '
                    'proposal. Nadia left a detailed review rejecting the approach with 15 comments. Omar responded defensively. The '
                    'thread escalated with increasingly sharp language. Since then, their PR reviews have been passive-aggressive — '
                    'single-word approvals or nitpicking style choices. You schedule individual coffee chats with each of them.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'talk_nadia_first',
                        'label': 'Talk to Nadia first: "How\'s the project going? I noticed the architecture discussion got heated."',
                        'label_ar': 'تحدث مع نادية أولًا: "كيف يسير المشروع؟ لاحظت أن نقاش الهندسة المعمارية احتدّ."',
                        'description': 'Starting with the reviewer\'s perspective helps understand the technical disagreement',
                    },
                    {
                        'id': 'talk_omar_first',
                        'label': 'Talk to Omar first: "I wanted to check in. Your architecture proposal had a lot of thought behind it."',
                        'label_ar': 'تحدث مع عمر أولًا: "أردت أن أطمئن. اقتراحك المعماري كان يحمل الكثير من التفكير."',
                        'description': 'Starting with the proposer shows you value their work and may reveal how they interpreted the rejection',
                    },
                    {
                        'id': 'talk_to_both_same_day',
                        'label': 'Schedule back-to-back chats with both on the same day so neither feels singled out',
                        'label_ar': 'حدد محادثتين متتاليتين مع كليهما في نفس اليوم حتى لا يشعر أي منهما بالاستهداف',
                        'description': 'Symmetry in approach signals fairness and prevents the rumor that you\'re taking sides',
                    },
                ],
                'transitions': {
                    'talk_nadia_first': 'assess_intervention',
                    'talk_omar_first': 'assess_intervention',
                    'talk_to_both_same_day': 'assess_intervention',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'assess_intervention',
                'title': 'Assessing the Conflict and Choosing an Approach',
                'title_ar': 'تقييم النزاع واختيار النهج',
                'order': 2,
                'narrative_prompt': (
                    'From your conversations: Omar feels his technical ideas are constantly shut down by Nadia and that she has become '
                    'the de facto "architecture gatekeeper." Nadia feels Omar submits half-baked proposals and expects them to be rubber-'
                    'stamped because of his seniority. Both feel disrespected. The conflict is still early — personal respect hasn\'t '
                    'been destroyed yet — but it is escalating. You need to intervene before it becomes irreversible.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'facilitated_conversation',
                        'label': 'Facilitate a structured conversation between Nadia and Omar with clear ground rules',
                        'label_ar': 'يسّر محادثة منظمة بين نادية وعمر مع قواعد أساسية واضحة',
                        'description': 'Directly addresses the conflict with both parties present — most effective if the relationship can handle it',
                    },
                    {
                        'id': 'process_fix',
                        'label': 'Fix the process: implement an architecture decision record (ADR) system so proposals get fair evaluation',
                        'label_ar': 'أصلح العملية: طبّق نظام سجل قرارات هندسية (ADR) حتى تحصل المقترحات على تقييم عادل',
                        'description': 'Removes the personal element by creating a structured process for architectural decisions',
                    },
                    {
                        'id': 'separate_temporarily',
                        'label': 'Temporarily assign them to different project tracks so they have space, then reunite them with a framework',
                        'label_ar': 'عيّنهم مؤقتًا في مسارات مشروع مختلفة ليحصلوا على مساحة، ثم اجمعهم بإطار عمل',
                        'description': 'Reduces daily friction while you set up a healthier collaboration framework',
                    },
                ],
                'transitions': {
                    'facilitated_conversation': 'facilitate_resolution',
                    'process_fix': 'facilitate_resolution',
                    'separate_temporarily': 'facilitate_resolution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'facilitate_resolution',
                'title': 'Facilitating Early Resolution',
                'title_ar': 'تيسير الحل المبكر',
                'order': 3,
                'narrative_prompt': (
                    'You bring Nadia and Omar together. The tension is palpable. You open with: "You are both exceptional engineers. '
                    'I\'ve seen what you build together and it\'s remarkable. Something broke in the last two weeks and I want to help '
                    'fix it." Omar goes first: "I felt my proposal was dismissed without real consideration." Nadia responds: "I spent '
                    'two hours writing that review because I cared about getting it right." The real issue emerges: they both care '
                    'deeply about quality but have different approaches.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'find_common_ground',
                        'label': 'Highlight their shared value: "You both want excellent architecture. Let\'s agree on HOW to collaborate on it."',
                        'label_ar': 'سلّط الضوء على قيمتهم المشتركة: "كلاكما يريد هندسة ممتازة. دعونا نتفق على كيفية التعاون عليها."',
                        'description': 'Reframing from adversaries to allies with different approaches dissolves the us-vs-them dynamic',
                    },
                    {
                        'id': 'communication_norms',
                        'label': 'Co-create communication norms: "What would a respectful code review look like for both of you?"',
                        'label_ar': 'ضعوا معايير التواصل معًا: "كيف ستبدو مراجعة كود محترمة لكليكما؟"',
                        'description': 'Empowers them to define their own rules of engagement rather than imposing top-down rules',
                    },
                    {
                        'id': 'specific_agreements',
                        'label': 'Negotiate specific agreements: proposals include trade-off analysis, reviews include positive feedback first',
                        'label_ar': 'تفاوضوا على اتفاقيات محددة: المقترحات تتضمن تحليل المقايضات، المراجعات تبدأ بملاحظات إيجابية',
                        'description': 'Concrete commitments are easier to follow than abstract principles',
                    },
                ],
                'transitions': {'default': 'monitor_and_normalize'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'monitor_and_normalize',
                'title': 'Monitoring and Establishing Healthy Norms',
                'title_ar': 'المراقبة وتأسيس معايير صحية',
                'order': 4,
                'narrative_prompt': (
                    'Two weeks after the intervention, early signs are positive. Nadia and Omar had a productive architecture discussion '
                    'using the new ADR template. Their project is back on track. However, you notice the rest of the team watched this '
                    'conflict closely — some are now hesitant to give honest code review feedback, fearing it might cause a similar rift. '
                    'Resolving one conflict is not enough; you need to establish team norms that make healthy disagreement safe for everyone.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'team_retro',
                        'label': 'Run a team retro focused on "How do we disagree well?" — make healthy conflict an explicit team value',
                        'label_ar': 'أجرِ استرجاعًا للفريق بعنوان "كيف نختلف بشكل جيد؟" — اجعل الخلاف الصحي قيمة فريق صريحة',
                        'description': 'Normalizes disagreement as a skill to develop, not a problem to avoid',
                    },
                    {
                        'id': 'code_review_guide',
                        'label': 'Publish a team code review guide co-authored by Nadia and Omar — their experience becomes team wisdom',
                        'label_ar': 'انشر دليل مراجعة أكواد للفريق بمشاركة نادية وعمر — تجربتهم تصبح حكمة الفريق',
                        'description': 'Turns a conflict into a constructive artifact and positions both engineers as leaders',
                    },
                    {
                        'id': 'ongoing_checkins',
                        'label': 'Establish monthly 1:1s focused on team dynamics, not just project status, for early conflict detection',
                        'label_ar': 'أنشئ اجتماعات فردية شهرية تركز على ديناميكيات الفريق، وليس فقط حالة المشروع، للكشف المبكر عن النزاعات',
                        'description': 'Systemic prevention is better than reactive intervention — build listening into your routine',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]
