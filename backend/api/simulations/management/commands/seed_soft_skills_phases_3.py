"""Seed phases for Soft Skills templates batch 3: mediation, crisis-conflict, priority-setting, deep-work, time-blocking."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Soft Skills batch 3 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'mediation': self._mediation(),
            'crisis-conflict': self._crisis_conflict(),
            'priority-setting': self._priority_setting(),
            'deep-work': self._deep_work(),
            'time-blocking': self._time_blocking(),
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

    def _mediation(self):
        return [
            {'phase_id': 'heated_meeting', 'title': 'The Heated Meeting', 'title_ar': 'الاجتماع المحتدم', 'order': 0,
             'narrative_prompt': 'The COO calls you into the executive conference room. The marketing director and the product manager are in a heated argument about the launch timing of a flagship feature. Marketing has already committed media spend and influencer partnerships for next week. Product insists the feature has critical bugs that could damage the brand. Both are red-faced and talking over each other.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'let_them_vent', 'label': 'Let both sides vent their frustrations fully before intervening', 'label_ar': 'دع كلا الطرفين يعبران عن إحباطهما بالكامل قبل التدخل', 'description': 'Sometimes people need to feel heard before they can listen — but risks escalation'},
                 {'id': 'pause_meeting', 'label': 'Pause the meeting and request separate one-on-one sessions with each director', 'label_ar': 'أوقف الاجتماع واطلب جلسات فردية منفصلة مع كل مدير', 'description': 'De-escalate by separating the parties — prevents further damage to the relationship'},
                 {'id': 'set_ground_rules', 'label': 'Take control: set ground rules for the discussion and redirect to facts', 'label_ar': 'تولَّ القيادة: ضع قواعد أساسية للنقاش وأعد توجيهه نحو الحقائق', 'description': 'Assert mediator authority early — structure reduces emotional reactions'},
             ],
             'transitions': {'let_them_vent': 'separate_interviews', 'pause_meeting': 'separate_interviews', 'set_ground_rules': 'separate_interviews'},
             'max_phase_score': 15},
            {'phase_id': 'separate_interviews', 'title': 'Understanding Each Side', 'title_ar': 'فهم كل طرف', 'order': 1,
             'narrative_prompt': 'You meet with each director privately. The marketing director reveals that the CEO personally promised the board a launch date, and missing it would jeopardize her credibility. The product manager confides that two engineers already warned about data loss bugs, and he fears being blamed if the launch fails. Both have legitimate concerns they were too proud to voice in front of each other.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'map_interests', 'label': 'Map each party\'s underlying interests, fears, and non-negotiable constraints', 'label_ar': 'ارسم خريطة مصالح كل طرف الأساسية ومخاوفه وقيوده غير القابلة للتفاوض', 'description': 'Understanding the "why" behind positions reveals room for compromise'},
                 {'id': 'verify_claims', 'label': 'Verify claims independently: check the bug severity with engineering and the board commitment with the CEO', 'label_ar': 'تحقق من الادعاءات بشكل مستقل: راجع خطورة الأخطاء مع الهندسة والتزام مجلس الإدارة مع الرئيس التنفيذي', 'description': 'Facts cut through emotions — ensure both sides are being truthful about constraints'},
                 {'id': 'find_common_goal', 'label': 'Ask each director what a successful outcome looks like for them personally', 'label_ar': 'اسأل كل مدير كيف تبدو النتيجة الناجحة بالنسبة له شخصياً', 'description': 'Reframe from "winning the argument" to "solving the problem together"'},
             ],
             'transitions': {'map_interests': 'design_approach', 'verify_claims': 'design_approach', 'find_common_goal': 'design_approach'},
             'max_phase_score': 25},
            {'phase_id': 'design_approach', 'title': 'Designing the Mediation Approach', 'title_ar': 'تصميم نهج الوساطة', 'order': 2,
             'narrative_prompt': 'You now understand both sides deeply. Marketing needs a public launch event to satisfy the board. Product needs more time to fix two critical bugs. Engineering estimates 5 days for the fixes. The media buy is locked for next Thursday. You need to design an approach that addresses both concerns before bringing them back together.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'phased_launch', 'label': 'Propose a phased launch: announce on Thursday but limit access to a beta group while bugs are fixed', 'label_ar': 'اقترح إطلاقاً مرحلياً: أعلن يوم الخميس لكن حدد الوصول لمجموعة تجريبية أثناء إصلاح الأخطاء', 'description': 'Both sides get what they need — marketing gets the event, product gets time to fix bugs'},
                 {'id': 'reframe_problem', 'label': 'Reframe the conflict: present it as "How do we protect the brand AND meet the board deadline?"', 'label_ar': 'أعد صياغة النزاع: قدمه على أنه "كيف نحمي العلامة التجارية ونلتزم بموعد مجلس الإدارة؟"', 'description': 'Shift from adversarial to collaborative framing — make them solve it together'},
                 {'id': 'escalate_coo', 'label': 'Present both positions to the COO with a risk assessment and let leadership decide', 'label_ar': 'قدم كلا الموقفين لمدير العمليات مع تقييم مخاطر ودع القيادة تقرر', 'description': 'Sometimes the mediator\'s job is to inform the decision-maker, not make the decision'},
             ],
             'transitions': {'phased_launch': 'joint_session', 'reframe_problem': 'joint_session', 'escalate_coo': 'joint_session'},
             'max_phase_score': 25},
            {'phase_id': 'joint_session', 'title': 'Facilitating the Joint Session', 'title_ar': 'تسهيل الجلسة المشتركة', 'order': 3,
             'narrative_prompt': 'You bring both directors back together. The marketing director opens with a concession: she is willing to adjust the campaign messaging. The product manager is visibly calmer but still defensive about the timeline. You need to guide the conversation toward a concrete agreement without letting old tensions resurface.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'acknowledge_first', 'label': 'Start by acknowledging each person\'s legitimate concerns and the concessions they are willing to make', 'label_ar': 'ابدأ بالاعتراف بمخاوف كل شخص المشروعة والتنازلات التي يرغب في تقديمها', 'description': 'Validation reduces defensiveness and creates psychological safety for compromise'},
                 {'id': 'focus_solution', 'label': 'Skip past the conflict and focus entirely on building the solution together at the whiteboard', 'label_ar': 'تجاوز النزاع وركز بالكامل على بناء الحل معاً على السبورة', 'description': 'Action-oriented approach that channels energy toward outcomes, not grievances'},
                 {'id': 'structured_negotiation', 'label': 'Use a structured format: each side states one need, the other responds, then negotiate point by point', 'label_ar': 'استخدم صيغة منظمة: كل طرف يذكر حاجة واحدة، الآخر يرد، ثم تفاوض نقطة بنقطة', 'description': 'Structured dialogue prevents emotional hijacking and ensures both sides are heard equally'},
             ],
             'transitions': {'default': 'formalize_agreement'},
             'max_phase_score': 20},
            {'phase_id': 'formalize_agreement', 'title': 'Formalizing the Agreement', 'title_ar': 'إضفاء الطابع الرسمي على الاتفاق', 'order': 4,
             'narrative_prompt': 'Both directors agree to a phased launch with a limited beta audience on Thursday and full public access the following Monday after bug fixes are verified. Tensions have cooled but the underlying communication breakdown that caused this conflict remains. The COO asks you to recommend a process that prevents similar blow-ups in the future.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'cross_functional_sync', 'label': 'Establish a weekly cross-functional sync between marketing and product with a shared launch readiness checklist', 'label_ar': 'أنشئ اجتماع تنسيق أسبوعي بين التسويق والمنتج مع قائمة مراجعة جاهزية إطلاق مشتركة', 'description': 'Structural fix — regular communication prevents surprises from accumulating into conflicts'},
                 {'id': 'escalation_framework', 'label': 'Create a formal escalation framework: disagreements go through defined steps before reaching the COO', 'label_ar': 'أنشئ إطار تصعيد رسمي: الخلافات تمر بخطوات محددة قبل الوصول لمدير العمليات', 'description': 'Gives people a process for conflict resolution before it becomes a crisis'},
                 {'id': 'joint_accountability', 'label': 'Make both directors co-owners of launch success with shared KPIs and a joint retrospective process', 'label_ar': 'اجعل كلا المديرين شريكين في نجاح الإطلاق مع مؤشرات أداء مشتركة وعملية مراجعة مشتركة', 'description': 'Aligned incentives mean they solve problems together instead of escalating them'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _crisis_conflict(self):
        return [
            {'phase_id': 'war_room', 'title': 'The War Room', 'title_ar': 'غرفة الأزمات', 'order': 0,
             'narrative_prompt': 'You walk into the war room at 2 AM. The platform has been down for 3 hours. Engineers are blaming QA for approving a release with a known database migration issue. The QA lead is shouting that engineering pushed the deploy without waiting for the full regression suite. Two monitors show a customer complaint dashboard climbing past 4,000 tickets. The CEO is texting you every 5 minutes demanding a status update.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'stop_blame', 'label': 'Immediately halt all blame discussion: "We fix the system first, we fix the process later"', 'label_ar': 'أوقف فوراً كل نقاش لوم: "نصلح النظام أولاً، نصلح العملية لاحقاً"', 'description': 'Separate the technical crisis from the human conflict — one at a time'},
                 {'id': 'assign_roles', 'label': 'Take command: assign a fix team, a communication team, and isolate the arguing leads', 'label_ar': 'تولَّ القيادة: عيّن فريق إصلاح، فريق تواصل، واعزل القادة المتخاصمين', 'description': 'Clear command structure prevents chaos — everyone knows their role'},
                 {'id': 'ceo_first', 'label': 'Brief the CEO first with a realistic timeline, then return to manage the war room', 'label_ar': 'أطلع الرئيس التنفيذي أولاً بجدول زمني واقعي، ثم عد لإدارة غرفة الأزمات', 'description': 'Managing up prevents the CEO from making the situation worse with pressure'},
             ],
             'transitions': {'stop_blame': 'triage_stabilize', 'assign_roles': 'triage_stabilize', 'ceo_first': 'triage_stabilize'},
             'max_phase_score': 20},
            {'phase_id': 'triage_stabilize', 'title': 'Triage and Stabilize', 'title_ar': 'الفرز والتثبيت', 'order': 1,
             'narrative_prompt': 'The system is partially restored after a rollback, but data inconsistencies remain. Meanwhile, the QA lead has sent an email to the entire engineering department titled "Timeline of Engineering Failures" with screenshots of ignored warnings. The engineering lead responded with "QA signed off on the release — here is the approval." The conflict is spreading beyond the two leads. Three senior engineers are threatening to quit if "QA keeps throwing us under the bus."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'contain_conflict', 'label': 'Contain the conflict: demand both leads retract their public emails and meet with you privately', 'label_ar': 'احتوِ النزاع: اطلب من كلا القائدين سحب رسائلهما العامة والاجتماع معك بشكل خاص', 'description': 'Public blame emails poison the culture — stop the bleeding before it spreads further'},
                 {'id': 'parallel_tracks', 'label': 'Run two parallel tracks: a technical team fixing data issues and you handling the human crisis', 'label_ar': 'شغّل مسارين متوازيين: فريق تقني يصلح مشاكل البيانات وأنت تتعامل مع الأزمة البشرية', 'description': 'Both crises are urgent — delegate the technical fix to focus on the interpersonal explosion'},
                 {'id': 'all_hands_calm', 'label': 'Call an emergency all-hands: acknowledge the pain, ask for 48-hour ceasefire on blame', 'label_ar': 'ادعُ لاجتماع طارئ شامل: اعترف بالألم واطلب هدنة 48 ساعة عن اللوم', 'description': 'Transparency with the whole team prevents rumors and side conversations from escalating'},
             ],
             'transitions': {'contain_conflict': 'crisis_decision', 'parallel_tracks': 'crisis_decision', 'all_hands_calm': 'crisis_decision'},
             'max_phase_score': 25},
            {'phase_id': 'crisis_decision', 'title': 'Managing Dual Crises', 'title_ar': 'إدارة أزمتين متزامنتين', 'order': 2,
             'narrative_prompt': 'The system is fully restored but the human crisis is deepening. The engineering lead refuses to attend any meeting where the QA lead is present. Two senior engineers submitted formal complaints to HR. The QA lead is now claiming a hostile work environment. The CEO wants "someone held accountable" publicly. You must decide how to handle the human conflict without letting it derail the business recovery.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'process_not_people', 'label': 'Redirect accountability to the process: "The deployment process failed, not individuals"', 'label_ar': 'أعد توجيه المساءلة نحو العملية: "عملية النشر فشلت، وليس الأفراد"', 'description': 'Blameless culture is the gold standard, but the CEO wants a head — manage up carefully'},
                 {'id': 'mediated_session', 'label': 'Bring in an external mediator for the two leads — the internal dynamics are too charged', 'label_ar': 'أحضر وسيطاً خارجياً للقائدين — الديناميكيات الداخلية مشحونة جداً', 'description': 'You are too close to the situation to be neutral — a third party resets the dynamic'},
                 {'id': 'separate_accountability', 'label': 'Hold separate accountability conversations: each lead hears their specific failures privately', 'label_ar': 'أجرِ محادثات مساءلة منفصلة: كل قائد يسمع إخفاقاته المحددة بشكل خاص', 'description': 'Both contributed to the failure — private feedback preserves dignity while ensuring learning'},
             ],
             'transitions': {'process_not_people': 'post_incident_review', 'mediated_session': 'post_incident_review', 'separate_accountability': 'post_incident_review'},
             'max_phase_score': 25},
            {'phase_id': 'post_incident_review', 'title': 'Leading the Post-Incident Review', 'title_ar': 'قيادة مراجعة ما بعد الحادث', 'order': 3,
             'narrative_prompt': 'One week after the outage, you lead the post-incident review with both teams in the room. The atmosphere is tense but controlled. The engineering lead and QA lead are sitting on opposite sides of the table. You need this review to produce actionable improvements without reigniting the blame war. The CEO is watching remotely.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'timeline_first', 'label': 'Start with a factual timeline: what happened when, removing all names and focusing on systems', 'label_ar': 'ابدأ بجدول زمني واقعي: ماذا حدث ومتى، مع إزالة جميع الأسماء والتركيز على الأنظمة', 'description': 'Depersonalized timelines remove emotion and focus on systemic failures'},
                 {'id': 'future_focus', 'label': 'Skip the retrospective and focus entirely on future prevention: "What system changes prevent this?"', 'label_ar': 'تخطَّ المراجعة وركز كلياً على المنع المستقبلي: "ما التغييرات النظامية التي تمنع هذا؟"', 'description': 'Forward-looking approach avoids reopening wounds but risks not learning from the past'},
                 {'id': 'shared_ownership', 'label': 'Ask each team to identify their own contribution to the failure before discussing the other side', 'label_ar': 'اطلب من كل فريق تحديد مساهمته في الفشل قبل مناقشة الطرف الآخر', 'description': 'Self-reflection before cross-team feedback builds humility and reduces defensiveness'},
             ],
             'transitions': {'default': 'rebuild_trust'},
             'max_phase_score': 15},
            {'phase_id': 'rebuild_trust', 'title': 'Rebuilding Trust', 'title_ar': 'إعادة بناء الثقة', 'order': 4,
             'narrative_prompt': 'The post-incident review produced 12 action items. Both teams agreed on a new deployment process with mandatory QA sign-off gates and engineering rollback automation. But the personal relationships remain damaged. The engineering lead and QA lead still avoid each other. Team morale surveys show a 30% drop in psychological safety scores. The CEO asks you to "make this permanent" — build a structure that prevents blame wars even under pressure.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'joint_on_call', 'label': 'Create joint on-call rotations: engineers and QA work side-by-side during incidents to build shared empathy', 'label_ar': 'أنشئ مناوبات مشتركة: المهندسون وضمان الجودة يعملون جنباً إلى جنب أثناء الحوادث لبناء التعاطف', 'description': 'Shared adversity builds trust faster than any team-building exercise'},
                 {'id': 'blameless_culture', 'label': 'Institute a formal blameless post-mortem culture with published guidelines and leadership commitment', 'label_ar': 'أسّس ثقافة مراجعة رسمية بدون لوم مع إرشادات منشورة والتزام قيادي', 'description': 'Culture change requires explicit rules, training, and leadership modeling the behavior'},
                 {'id': 'team_restructure', 'label': 'Restructure into cross-functional squads where engineers and QA share ownership of quality', 'label_ar': 'أعد الهيكلة إلى فرق متعددة الوظائف حيث يتشارك المهندسون وضمان الجودة ملكية الجودة', 'description': 'Structural change eliminates the us-vs-them dynamic by putting people on the same team'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _priority_setting(self):
        return [
            {'phase_id': 'monday_overwhelm', 'title': 'Monday Morning Overwhelm', 'title_ar': 'إرهاق صباح الاثنين', 'order': 0,
             'narrative_prompt': 'You open your laptop at 8:30 AM on Monday. Your inbox has 47 unread emails. Slack shows 3 messages marked urgent — one from your manager, one from a client, one from a colleague asking for help. Your calendar has 2 meeting invites for today. Your to-do list from Friday still has 14 items. Then your manager walks over: "Drop everything — the VP needs a client presentation by tomorrow 5 PM."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'brain_dump', 'label': 'Do a complete brain dump: list every single task, message, and commitment in one place', 'label_ar': 'أفرغ ذهنك بالكامل: اكتب كل مهمة ورسالة والتزام في مكان واحد', 'description': 'You cannot prioritize what you cannot see — capture everything first'},
                 {'id': 'urgent_first', 'label': 'Start with the most urgent items: respond to the 3 urgent Slack messages and your manager\'s request', 'label_ar': 'ابدأ بالأكثر إلحاحاً: رد على رسائل Slack الثلاث العاجلة وطلب مديرك', 'description': 'Put out the fires first, then organize — but risks staying in reactive mode all day'},
                 {'id': 'block_time', 'label': 'Block 30 minutes right now to organize before doing anything — resist the urge to react', 'label_ar': 'خصص 30 دقيقة الآن للتنظيم قبل فعل أي شيء — قاوم الرغبة في ردة الفعل', 'description': 'Investing time to plan saves more time than it costs — but feels counterintuitive when overwhelmed'},
             ],
             'transitions': {'brain_dump': 'assess_tasks', 'urgent_first': 'assess_tasks', 'block_time': 'assess_tasks'},
             'max_phase_score': 15},
            {'phase_id': 'assess_tasks', 'title': 'Assessing What Matters', 'title_ar': 'تقييم ما يهم', 'order': 1,
             'narrative_prompt': 'You have 17 items on your consolidated list. Your manager\'s presentation request is clearly the top priority — it is due tomorrow for the VP. But you also have: a campaign report due Wednesday that 3 people are waiting on, a colleague who needs your data for her noon meeting today, 2 client emails that have been waiting since Friday, and 11 smaller tasks of varying importance. You cannot do all of them today.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'eisenhower_matrix', 'label': 'Use the Eisenhower Matrix: sort every task into urgent-important, important-not-urgent, urgent-not-important, neither', 'label_ar': 'استخدم مصفوفة أيزنهاور: صنف كل مهمة إلى عاجل-مهم، مهم-غير عاجل، عاجل-غير مهم، لا هذا ولا ذاك', 'description': 'Classic framework that separates urgency from importance — prevents urgent tasks from crowding out important ones'},
                 {'id': 'impact_effort', 'label': 'Rank by impact and effort: what moves the needle most with the least time investment?', 'label_ar': 'رتب حسب التأثير والجهد: ما الذي يحقق أكبر تأثير بأقل استثمار وقت؟', 'description': 'Pragmatic approach focused on results per hour invested'},
                 {'id': 'stakeholder_map', 'label': 'Map each task to who is blocked: prioritize based on how many people are waiting on you', 'label_ar': 'ارسم خريطة لكل مهمة مع من ينتظر: رتب الأولويات بناءً على عدد الأشخاص الذين ينتظرونك', 'description': 'Unblocking others multiplies productivity across the team'},
             ],
             'transitions': {'eisenhower_matrix': 'organize_week', 'impact_effort': 'organize_week', 'stakeholder_map': 'organize_week'},
             'max_phase_score': 25},
            {'phase_id': 'organize_week', 'title': 'Organizing Your Week', 'title_ar': 'تنظيم أسبوعك', 'order': 2,
             'narrative_prompt': 'You have categorized your tasks. The VP presentation is your number one priority. The colleague who needs data for her noon meeting is time-sensitive but takes only 15 minutes. The campaign report can be started Wednesday morning. Five tasks can be pushed to next week. Three tasks you realize are not actually your responsibility. But you still have more to do than hours available — you need to delegate or say no to something.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'time_block_week', 'label': 'Time-block your entire week: assign specific tasks to specific hours, protect presentation time', 'label_ar': 'خصص وقتاً لأسبوعك بالكامل: عيّن مهام محددة لساعات محددة واحمِ وقت العرض التقديمي', 'description': 'Visual scheduling reveals conflicts and ensures the presentation gets enough uninterrupted time'},
                 {'id': 'delegate_negotiate', 'label': 'Delegate 3 tasks to a junior colleague and negotiate a Wednesday extension on 2 others', 'label_ar': 'فوّض 3 مهام لزميل مبتدئ وتفاوض على تمديد ليوم الأربعاء لمهمتين أخريين', 'description': 'You do not have to do everything yourself — delegation is a skill, not a weakness'},
                 {'id': 'batching', 'label': 'Batch similar tasks: group all emails into one 30-minute block, all Slack responses into another', 'label_ar': 'جمّع المهام المتشابهة: اجمع كل الرسائل في كتلة 30 دقيقة وكل ردود Slack في أخرى', 'description': 'Context switching destroys productivity — batching keeps you in flow'},
             ],
             'transitions': {'time_block_week': 'communicate_priorities', 'delegate_negotiate': 'communicate_priorities', 'batching': 'communicate_priorities'},
             'max_phase_score': 25},
            {'phase_id': 'communicate_priorities', 'title': 'Communicating Your Priorities', 'title_ar': 'إيصال أولوياتك', 'order': 3,
             'narrative_prompt': 'Your plan is solid but 3 people expect things from you today that you have deprioritized. The client who emailed Friday expects a response. Your colleague asked for help on a project and will be disappointed. Your manager casually mentioned "also keep an eye on the social media numbers today." You need to set expectations without damaging relationships or appearing uncommitted.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'proactive_updates', 'label': 'Send proactive updates to each stakeholder: acknowledge their request and give a specific timeline', 'label_ar': 'أرسل تحديثات استباقية لكل صاحب مصلحة: اعترف بطلبه وأعطه جدولاً زمنياً محدداً', 'description': 'People accept delays better when they are informed proactively rather than left waiting'},
                 {'id': 'manager_alignment', 'label': 'Show your manager the full priority list and ask them to confirm: "Is the VP presentation still the top priority?"', 'label_ar': 'أرِ مديرك قائمة الأولويات الكاملة واطلب تأكيده: "هل العرض التقديمي للنائب لا يزال الأولوية الأولى؟"', 'description': 'Manage up — if your manager sees the trade-offs, they own the decision with you'},
                 {'id': 'say_no_gracefully', 'label': 'Practice saying no: "I can\'t do X this week, but I can do Y instead — or point you to someone who can help"', 'label_ar': 'تدرّب على قول لا: "لا أستطيع فعل X هذا الأسبوع، لكن يمكنني فعل Y بدلاً منه — أو توجيهك لمن يمكنه المساعدة"', 'description': 'A clear no is more respectful than a vague yes that leads to a broken promise'},
             ],
             'transitions': {'default': 'review_system'},
             'max_phase_score': 20},
            {'phase_id': 'review_system', 'title': 'Reviewing Your System', 'title_ar': 'مراجعة نظامك', 'order': 4,
             'narrative_prompt': 'It is Friday afternoon. The VP presentation went well — your manager praised your work. The campaign report was delivered on time. You responded to the client by Wednesday. Two tasks got pushed to next week but no one was harmed. You feel more in control than you have in months. The question now is: how do you make this the norm instead of a one-time survival tactic?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'weekly_planning', 'label': 'Institute a Friday 15-minute weekly review: what worked, what slipped, and plan next week\'s top 3 priorities', 'label_ar': 'أسّس مراجعة أسبوعية يوم الجمعة لمدة 15 دقيقة: ما نجح، ما تأخر، وخطط لأهم 3 أولويات للأسبوع القادم', 'description': 'Consistent reflection turns reactive workers into proactive planners'},
                 {'id': 'daily_top_three', 'label': 'Adopt a daily "Top 3" practice: every morning, identify the 3 tasks that would make the day successful', 'label_ar': 'تبنَّ ممارسة "أهم 3" اليومية: كل صباح حدد المهام الثلاث التي ستجعل اليوم ناجحاً', 'description': 'Simple and sustainable — limits decision fatigue and prevents overwhelm'},
                 {'id': 'template_routine', 'label': 'Create a reusable weekly template with built-in time blocks for deep work, admin, and communication', 'label_ar': 'أنشئ قالباً أسبوعياً قابلاً لإعادة الاستخدام مع كتل زمنية مدمجة للعمل العميق والإدارة والتواصل', 'description': 'A template removes the need to plan from scratch each week — consistency builds habit'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _deep_work(self):
        return [
            {'phase_id': 'deadline_crisis', 'title': 'The Deadline Crisis', 'title_ar': 'أزمة الموعد النهائي', 'order': 0,
             'narrative_prompt': 'It is Wednesday morning and your critical usability study report is due Friday at 5 PM. You have barely written the introduction. Your calendar shows 4 hours of meetings today, including a "brainstorming session" that rarely produces actionable outcomes. You have 62 unread Slack messages, and a colleague just tapped your shoulder asking if you have "five minutes" to review a wireframe. Your open-plan office is buzzing with conversation.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'audit_calendar', 'label': 'Audit your calendar immediately: which meetings are essential and which can you skip or delegate?', 'label_ar': 'راجع تقويمك فوراً: أي الاجتماعات ضرورية وأيها يمكنك تخطيه أو تفويضه؟', 'description': 'You cannot create focus time without first reclaiming time from meetings'},
                 {'id': 'find_space', 'label': 'Find a quiet space right now: book a conference room, go to a coffee shop, or work from home tomorrow', 'label_ar': 'ابحث عن مكان هادئ الآن: احجز غرفة اجتماعات، اذهب لمقهى، أو اعمل من المنزل غداً', 'description': 'Environment shapes behavior — you cannot do deep work in a shallow work environment'},
                 {'id': 'declare_emergency', 'label': 'Declare a focus emergency to your team: "I am unavailable for the next 2 days except for true emergencies"', 'label_ar': 'أعلن حالة طوارئ تركيز لفريقك: "أنا غير متاح لليومين القادمين إلا لحالات الطوارئ الحقيقية"', 'description': 'Bold but clear — sets expectations upfront instead of sneaking away guiltily'},
             ],
             'transitions': {'audit_calendar': 'time_audit', 'find_space': 'time_audit', 'declare_emergency': 'time_audit'},
             'max_phase_score': 15},
            {'phase_id': 'time_audit', 'title': 'Auditing Your Time', 'title_ar': 'تدقيق وقتك', 'order': 1,
             'narrative_prompt': 'You tracked your time for the past 2 hours. The results are sobering: 45 minutes in a status meeting where you contributed nothing, 25 minutes responding to Slack messages (only 2 were actually relevant to you), 20 minutes on the wireframe review your colleague asked for, 15 minutes refilling coffee and chatting, and 15 minutes of actual report work. Your productive ratio is 12.5%. At this rate, the report will not be finished before next Wednesday.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'categorize_interruptions', 'label': 'Categorize every interruption: self-inflicted (checking Slack) vs. external (colleague taps, meetings)', 'label_ar': 'صنف كل مقاطعة: ذاتية (تفحص Slack) مقابل خارجية (طلبات الزملاء، الاجتماعات)', 'description': 'You can only fix what you understand — self-inflicted interruptions are the easiest to eliminate'},
                 {'id': 'meeting_value_audit', 'label': 'Score each recurring meeting 1-5 on value delivered to your actual work responsibilities', 'label_ar': 'قيّم كل اجتماع متكرر من 1-5 على القيمة المقدمة لمسؤوليات عملك الفعلية', 'description': 'Low-value meetings are the biggest source of stolen time — identify them with data'},
                 {'id': 'energy_mapping', 'label': 'Map your energy levels throughout the day: when are you most alert and capable of deep thinking?', 'label_ar': 'ارسم خريطة مستويات طاقتك خلال اليوم: متى تكون أكثر يقظة وقدرة على التفكير العميق؟', 'description': 'Deep work requires peak energy — scheduling it during low-energy hours wastes the effort'},
             ],
             'transitions': {'categorize_interruptions': 'design_strategy', 'meeting_value_audit': 'design_strategy', 'energy_mapping': 'design_strategy'},
             'max_phase_score': 20},
            {'phase_id': 'design_strategy', 'title': 'Designing Your Deep Work Strategy', 'title_ar': 'تصميم استراتيجية العمل العميق', 'order': 2,
             'narrative_prompt': 'Your audit reveals that your peak focus hours are 9-11 AM and 2-4 PM. Currently, both windows are consumed by recurring meetings. You have identified 3 low-value meetings totaling 2.5 hours per week that you could skip or get async updates for. Your biggest self-inflicted distraction is checking Slack every 8 minutes on average. You need a strategy that protects your focus while keeping you responsive enough that colleagues do not feel ignored.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'focus_blocks', 'label': 'Block 9-11 AM daily as non-negotiable focus time: decline all meetings, close Slack, use "Do Not Disturb"', 'label_ar': 'خصص 9-11 صباحاً يومياً كوقت تركيز غير قابل للتفاوض: ارفض كل الاجتماعات، أغلق Slack، استخدم "عدم الإزعاج"', 'description': 'Two hours of protected deep work daily produces more than 8 hours of fragmented time'},
                 {'id': 'communication_batching', 'label': 'Batch all communication into 3 windows: 8:30 AM, 12 PM, and 4:30 PM — ignore everything between', 'label_ar': 'جمّع كل التواصل في 3 فترات: 8:30 صباحاً، 12 ظهراً، و4:30 مساءً — تجاهل كل شيء بينهما', 'description': 'Responsive does not mean instant — batching trains colleagues to expect thoughtful delays'},
                 {'id': 'hybrid_approach', 'label': 'Combine environment change with digital boundaries: work from home on report days, use website blockers', 'label_ar': 'اجمع بين تغيير البيئة والحدود الرقمية: اعمل من المنزل في أيام التقرير واستخدم حاصرات المواقع', 'description': 'Multiple layers of protection against distraction work better than any single technique'},
             ],
             'transitions': {'focus_blocks': 'handle_pushback', 'communication_batching': 'handle_pushback', 'hybrid_approach': 'handle_pushback'},
             'max_phase_score': 25},
            {'phase_id': 'handle_pushback', 'title': 'Handling the Pushback', 'title_ar': 'التعامل مع المقاومة', 'order': 3,
             'narrative_prompt': 'You implement your deep work strategy on Thursday. Within 2 hours, your manager sends a Slack message: "Are you available? I see your status is Do Not Disturb." A product manager complains: "I needed your input on the prototype and you were unreachable for 3 hours." Your desk neighbor makes a passive-aggressive comment about people who "disappear" during work hours. The pressure to be constantly available is real.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'educate_team', 'label': 'Have a candid conversation with your manager: show the time audit data and explain how focus blocks improve output', 'label_ar': 'أجرِ محادثة صريحة مع مديرك: أرِه بيانات تدقيق الوقت واشرح كيف تحسن كتل التركيز الإنتاجية', 'description': 'Data is persuasive — if your manager sees the 12.5% productivity rate, they will understand'},
                 {'id': 'compromise_availability', 'label': 'Create an emergency channel: "If it is truly urgent, text my phone — otherwise I will respond at noon"', 'label_ar': 'أنشئ قناة طوارئ: "إذا كان عاجلاً حقاً، أرسل رسالة لهاتفي — وإلا سأرد عند الظهر"', 'description': 'Gives people a safety valve while protecting focus — most "urgencies" can wait 2 hours'},
                 {'id': 'prove_with_results', 'label': 'Let the results speak: finish the report on time and use it as proof that deep work blocks work', 'label_ar': 'دع النتائج تتحدث: أنهِ التقرير في الوقت المحدد واستخدمه كدليل على فعالية كتل العمل العميق', 'description': 'Nothing convinces skeptics like visible, measurable results'},
             ],
             'transitions': {'default': 'build_routine'},
             'max_phase_score': 25},
            {'phase_id': 'build_routine', 'title': 'Building a Permanent Routine', 'title_ar': 'بناء روتين دائم', 'order': 4,
             'narrative_prompt': 'The report was delivered on time and your manager praised its depth and quality. She admits: "I have not seen this level of analysis from you in months." You feel the difference — 6 hours of focused work in 2 days produced more than 2 weeks of fragmented effort. The question now is whether you can sustain this beyond a crisis deadline. Your calendar next week already has 5 hours of recurring meetings during your peak focus windows.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'calendar_reset', 'label': 'Do a full calendar reset: decline or reschedule every recurring meeting that conflicts with your focus blocks', 'label_ar': 'أعد ضبط التقويم بالكامل: ارفض أو أعد جدولة كل اجتماع متكرر يتعارض مع كتل تركيزك', 'description': 'Permanent change requires permanently protecting your time — one-time heroics fade'},
                 {'id': 'team_adoption', 'label': 'Propose team-wide focus hours: "No meetings Tuesday and Thursday mornings" for the entire UX team', 'label_ar': 'اقترح ساعات تركيز على مستوى الفريق: "لا اجتماعات صباح الثلاثاء والخميس" لفريق UX بالكامل', 'description': 'Individual deep work is powerful — team-wide deep work is transformational'},
                 {'id': 'gradual_build', 'label': 'Start small and expand: protect one 2-hour block this week, two next week, build the habit gradually', 'label_ar': 'ابدأ صغيراً وتوسع: احمِ كتلة ساعتين هذا الأسبوع، اثنتين الأسبوع القادم، وابنِ العادة تدريجياً', 'description': 'Sustainable change is gradual — radical calendar surgery risks backslash from colleagues'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _time_blocking(self):
        return [
            {'phase_id': 'board_confrontation', 'title': 'The Board Confrontation', 'title_ar': 'مواجهة مجلس الإدارة', 'order': 0,
             'narrative_prompt': 'The board chair pulls you aside after the quarterly review: "You are in every fire drill, every escalation, every Slack thread. But the Q3 roadmap is 6 weeks behind. The team is burning out and so are you. You do not have a time management problem — you have a leadership problem. What is your system?" You realize she is right. You have been confusing motion with progress.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'honest_assessment', 'label': 'Acknowledge the problem honestly: "You are right. I do not have a system. I react to whatever is loudest."', 'label_ar': 'اعترف بالمشكلة بصدق: "أنتِ محقة. ليس لدي نظام. أتفاعل مع أي شيء أعلى صوتاً."', 'description': 'Vulnerability with the board builds trust — they want to see self-awareness, not defensiveness'},
                 {'id': 'present_plan', 'label': 'Ask for 2 weeks to design and implement a time management system, then report back', 'label_ar': 'اطلب أسبوعين لتصميم وتنفيذ نظام إدارة وقت، ثم قدّم تقريراً', 'description': 'Buying time to do it right — but the board wants action, not more planning'},
                 {'id': 'immediate_action', 'label': 'Start the change today: cancel all non-essential meetings for this week and block strategic work time', 'label_ar': 'ابدأ التغيير اليوم: ألغِ جميع الاجتماعات غير الضرورية لهذا الأسبوع وخصص وقتاً للعمل الاستراتيجي', 'description': 'Demonstrate urgency — the board wants to see behavior change, not promises'},
             ],
             'transitions': {'honest_assessment': 'time_analysis', 'present_plan': 'time_analysis', 'immediate_action': 'time_analysis'},
             'max_phase_score': 15},
            {'phase_id': 'time_analysis', 'title': 'Where Does the Time Actually Go?', 'title_ar': 'أين يذهب الوقت فعلاً؟', 'order': 1,
             'narrative_prompt': 'You track every 30-minute block for one week. The results are alarming: 22 hours in meetings (only 8 were strategically relevant), 12 hours on Slack and email (mostly operational firefighting), 9 hours on context switching between tasks, 5 hours on strategic work (the work the board actually cares about), and 12 hours of overflow evening and weekend work. You are spending 8% of your work time on what matters most.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'strategic_audit', 'label': 'Categorize every hour into strategic (board priorities), operational (keeping lights on), and waste (neither)', 'label_ar': 'صنف كل ساعة إلى استراتيجي (أولويات المجلس)، تشغيلي (الحفاظ على سير العمل)، وهدر (لا هذا ولا ذاك)', 'description': 'Three categories reveal exactly where the gap between "busy" and "productive" lives'},
                 {'id': 'delegation_map', 'label': 'Identify everything you do that someone else could do: which operational tasks can be delegated to direct reports?', 'label_ar': 'حدد كل ما تفعله ويمكن لشخص آخر فعله: أي المهام التشغيلية يمكن تفويضها لمرؤوسيك المباشرين؟', 'description': 'A COO who does not delegate is an expensive individual contributor'},
                 {'id': 'meeting_roi', 'label': 'Calculate the ROI of each recurring meeting: what decision does it produce and could it be async?', 'label_ar': 'احسب العائد على الاستثمار لكل اجتماع متكرر: أي قرار ينتجه وهل يمكن أن يكون غير متزامن؟', 'description': 'Most meetings are status updates disguised as decision-making — async updates are faster'},
             ],
             'transitions': {'strategic_audit': 'design_system', 'delegation_map': 'design_system', 'meeting_roi': 'design_system'},
             'max_phase_score': 20},
            {'phase_id': 'design_system', 'title': 'Designing the Time Blocking System', 'title_ar': 'تصميم نظام تقسيم الوقت', 'order': 2,
             'narrative_prompt': 'You need a system that protects 15+ hours per week for strategic work while still managing operations across 3 time zones. Your direct reports are in San Francisco, London, and Singapore. You currently attend 14 recurring meetings weekly. Your team has grown dependent on you being in every decision. The system must work for you AND teach your team to operate without you in the room for every call.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'themed_days', 'label': 'Create themed days: Monday/Wednesday for strategic work, Tuesday/Thursday for operations, Friday for planning', 'label_ar': 'أنشئ أياماً مخصصة: الاثنين/الأربعاء للعمل الاستراتيجي، الثلاثاء/الخميس للعمليات، الجمعة للتخطيط', 'description': 'Themed days eliminate context switching between strategic and operational mindsets'},
                 {'id': 'time_zone_blocks', 'label': 'Block by time zone: mornings for Singapore overlap, midday for strategic work, evenings for London sync', 'label_ar': 'خصص بحسب المنطقة الزمنية: الصباح لتداخل سنغافورة، الظهيرة للعمل الاستراتيجي، المساء لتنسيق لندن', 'description': 'Respects the reality of global operations while carving out protected strategic windows'},
                 {'id': 'maker_manager', 'label': 'Adopt a maker-manager hybrid schedule: 4-hour strategic blocks in the morning, manager schedule after lunch', 'label_ar': 'تبنَّ جدولاً هجيناً بين المنتج والمدير: كتل استراتيجية 4 ساعات صباحاً، جدول إداري بعد الغداء', 'description': 'Paul Graham\'s insight: makers need long uninterrupted blocks, managers need short flexible ones'},
             ],
             'transitions': {'themed_days': 'implement_system', 'time_zone_blocks': 'implement_system', 'maker_manager': 'implement_system'},
             'max_phase_score': 25},
            {'phase_id': 'implement_system', 'title': 'Implementing the System', 'title_ar': 'تطبيق النظام', 'order': 3,
             'narrative_prompt': 'Week one of your new system. You blocked your calendar, declined 6 recurring meetings, and delegated 3 operational review meetings to your VP of Engineering. Resistance is immediate. The Singapore team lead messages: "You skipped our weekly sync — are we not a priority?" Your head of customer success says: "I need you in escalation calls — customers expect the COO." The CEO forwards you a Slack thread: "Why was the COO not in the ops review?"',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'communicate_why', 'label': 'Send a team-wide message explaining the new system: why it exists, what changes, and how to reach you for true emergencies', 'label_ar': 'أرسل رسالة على مستوى الفريق تشرح النظام الجديد: لماذا موجود، ما الذي يتغير، وكيف يصلون إليك لحالات الطوارئ الحقيقية', 'description': 'Transparency prevents resentment — people accept change when they understand the reason'},
                 {'id': 'empower_delegates', 'label': 'Empower your delegates: give them explicit decision-making authority and tell the team they speak for you', 'label_ar': 'مكّن مندوبيك: امنحهم صلاحية اتخاذ القرار صراحةً وأخبر الفريق أنهم يتحدثون باسمك', 'description': 'Delegation without authority is abandonment — give real power, not just tasks'},
                 {'id': 'graduated_withdrawal', 'label': 'Withdraw gradually: attend meetings as silent observer this week, skip next week, fully delegate by week 3', 'label_ar': 'انسحب تدريجياً: احضر الاجتماعات كمراقب صامت هذا الأسبوع، تخطَّها الأسبوع القادم، فوّض بالكامل بحلول الأسبوع الثالث', 'description': 'Gradual transition gives the team confidence they can operate without you'},
             ],
             'transitions': {'default': 'assess_refine'},
             'max_phase_score': 25},
            {'phase_id': 'assess_refine', 'title': 'Assessing and Refining the System', 'title_ar': 'تقييم النظام وتحسينه', 'order': 4,
             'narrative_prompt': 'Four weeks in. Strategic work time increased from 5 hours to 18 hours per week. The Q3 roadmap is back on track. But some things broke: the Singapore team felt neglected and one key customer escalated directly to the board because the COO was "unreachable." Your evening work dropped from 12 hours to 4, but you feel guilty about missing things. The board chair checks in: "How is the system working?"',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'data_driven_refine', 'label': 'Present the data: 260% increase in strategic hours, roadmap back on track — then address the gaps with specific fixes', 'label_ar': 'قدّم البيانات: زيادة 260% في الساعات الاستراتيجية، خريطة الطريق عادت للمسار — ثم عالج الثغرات بإصلاحات محددة', 'description': 'Lead with wins, acknowledge gaps, propose targeted solutions — not a system overhaul'},
                 {'id': 'adjust_blocks', 'label': 'Refine the system: add a weekly 30-minute Singapore check-in and a monthly VIP customer office hour', 'label_ar': 'حسّن النظام: أضف اجتماعاً أسبوعياً مع سنغافورة لمدة 30 دقيقة وساعة مكتبية شهرية لعملاء VIP', 'description': 'Systems need iteration — perfection on the first try is unrealistic for complex schedules'},
                 {'id': 'teach_the_system', 'label': 'Document the system and teach it to your direct reports so they build their own time blocking practices', 'label_ar': 'وثّق النظام وعلّمه لمرؤوسيك المباشرين ليبنوا ممارسات تقسيم الوقت الخاصة بهم', 'description': 'The best systems scale — if your leaders also protect strategic time, the whole company benefits'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
