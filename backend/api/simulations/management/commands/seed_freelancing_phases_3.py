"""Seed phases for Freelancing batch 3: managing-scope-creep, difficult-client-resolution, requesting-testimonials, generating-client-referrals, retainer-conversion-strategy."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Freelancing batch 3 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'managing-scope-creep': self._scope_creep(),
            'difficult-client-resolution': self._difficult_client(),
            'requesting-testimonials': self._requesting_testimonials(),
            'generating-client-referrals': self._client_referrals(),
            'retainer-conversion-strategy': self._retainer_conversion(),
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
    # managing-scope-creep
    # ------------------------------------------------------------------
    def _scope_creep(self):
        return [
            {'phase_id': 'creep_detected', 'title': 'Scope Creep Detected', 'title_ar': 'اكتشاف زحف النطاق', 'order': 0,
             'narrative_prompt': 'You are 4 weeks into an 8-week mobile app project for a restaurant chain. The original scope: an ordering app with menu display, cart, and payment. The client emails: "Quick thought — can we add a loyalty points system? Also, the CEO wants a table reservation feature. Nothing big, right?" Each "small" addition is actually 15-20 hours of work. The project is on budget at $18,000 but these extras would push it to $24,000+. How do you respond?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'immediate_boundary', 'label': 'Set the boundary immediately: "Great ideas! These are outside our current scope. Let me send a change order with cost and timeline impact"', 'label_ar': 'ضع الحدود فوراً: "أفكار رائعة! هذه خارج نطاقنا الحالي. دعني أرسل أمر تغيير بالتكلفة والأثر"', 'description': 'Clear, professional, and positions additional work as additional investment'},
                 {'id': 'impact_analysis', 'label': 'Run an impact analysis first: calculate the exact hours, cost, and delay — then present options', 'label_ar': 'أجرِ تحليل أثر أولاً: احسب الساعات والتكلفة والتأخير بدقة — ثم قدم خيارات', 'description': 'Data removes emotion from the conversation — let the numbers speak'},
                 {'id': 'defer_diplomatically', 'label': '"These are perfect Phase 2 features. Let us nail the core app first and add loyalty and reservations in the next release"', 'label_ar': '"هذه ميزات مثالية للمرحلة 2. لنتقن التطبيق الأساسي أولاً ونضيفها في الإصدار التالي"', 'description': 'Validates the ideas while protecting the current timeline and budget'},
             ],
             'transitions': {'immediate_boundary': 'creep_investigation', 'impact_analysis': 'creep_investigation', 'defer_diplomatically': 'creep_investigation'},
             'max_phase_score': 15},
            {'phase_id': 'creep_investigation', 'title': 'Investigating the Root Cause', 'title_ar': 'التحقيق في السبب الجذري', 'order': 1,
             'narrative_prompt': 'You push back professionally and the client agrees to a Phase 2 approach. But 3 days later, another "small request" arrives: "Can you make the menu photos zoomable? And add a dark mode option?" These are genuinely small features (2-3 hours each), but the pattern is concerning. A new "small" request arrives every few days. You need to understand why this keeps happening — is it poor initial scoping, an indecisive client, or pressure from their stakeholders?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'pattern_conversation', 'label': 'Have an honest conversation: "I have noticed several new requests this week. Help me understand — is the original scope missing something critical?"', 'label_ar': 'أجرِ محادثة صريحة: "لاحظت عدة طلبات جديدة هذا الأسبوع. ساعدني لأفهم — هل النطاق الأصلي يفتقد شيئاً مهماً؟"', 'description': 'Understanding the cause helps you solve the problem, not just the symptom'},
                 {'id': 'change_log', 'label': 'Start a visible change log: track every request with estimated hours — make the accumulation visible', 'label_ar': 'ابدأ سجل تغييرات مرئي: تتبع كل طلب مع الساعات المقدرة — اجعل التراكم مرئياً', 'description': 'Clients often do not realize how "small" requests add up — visibility fixes this'},
                 {'id': 'buffer_review', 'label': 'Review your buffer: did you build contingency time into the estimate? Small additions might fit within your buffer', 'label_ar': 'راجع احتياطيك: هل ضمّنت وقت طوارئ في التقدير؟ الإضافات الصغيرة قد تناسب احتياطيك', 'description': 'Not all scope expansion is creep — some flexibility is good client service'},
             ],
             'transitions': {'pattern_conversation': 'scope_decision', 'change_log': 'scope_decision', 'buffer_review': 'scope_decision'},
             'max_phase_score': 25},
            {'phase_id': 'scope_decision', 'title': 'Making the Scope Decision', 'title_ar': 'اتخاذ قرار النطاق', 'order': 2,
             'narrative_prompt': 'Through conversation you learn: the CEO is demoing the app to investors next month and keeps adding features to impress them. The marketing director wants her own features. Your direct contact (the CTO) is caught in the middle and passes everything to you. The total "small requests" now add up to 45 extra hours — $5,400 of unscoped work. If you absorb it, you work for free. If you refuse everything, the CTO loses face internally. You need a strategic approach.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'change_order_bundle', 'label': 'Bundle all requests into one change order: "Here are all 8 requests, totaling $5,400 and 2 extra weeks. Which are must-haves for the investor demo?"', 'label_ar': 'اجمع كل الطلبات في أمر تغيير واحد: "إليكم الطلبات الثمانية، بإجمالي 5,400$ وأسبوعين إضافيين. أيها ضروري لعرض المستثمرين؟"', 'description': 'Forces prioritization and makes the true cost visible at the decision-maker level'},
                 {'id': 'swap_features', 'label': 'Propose a swap: "I can add the investor-demo features, but we need to drop lower-priority items from the original scope to stay on budget"', 'label_ar': 'اقترح مقايضة: "يمكنني إضافة ميزات عرض المستثمرين، لكن نحتاج لإسقاط عناصر أقل أولوية من النطاق الأصلي"', 'description': 'Scope swaps maintain budget while giving the client what they actually need now'},
                 {'id': 'value_partner', 'label': '"Let me help you prioritize for the investor demo. I will build the 3 most impressive features for free as a goodwill investment in our partnership"', 'label_ar': '"دعني أساعدكم في تحديد الأولويات لعرض المستثمرين. سأبني أكثر 3 ميزات إبهاراً مجاناً كاستثمار في شراكتنا"', 'description': 'Strategic generosity with a cap — build goodwill without becoming a doormat'},
             ],
             'transitions': {'change_order_bundle': 'execute_boundary', 'swap_features': 'execute_boundary', 'value_partner': 'execute_boundary'},
             'max_phase_score': 25},
            {'phase_id': 'execute_boundary', 'title': 'Executing the Boundary', 'title_ar': 'تنفيذ الحدود', 'order': 3,
             'narrative_prompt': 'You present the change order. The CEO pushes back: "We are already paying $18,000 — you should have anticipated these needs." The CTO privately messages you: "I am sorry, the CEO is like this. Can you just absorb some of it? I will make it up on the next project." You are being asked to choose between standing firm (and possibly angering the CEO) or absorbing the cost (and rewarding bad behavior). This is the hardest moment in freelancing.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'firm_professional', 'label': '"I understand your perspective. The contract scope was agreed upon together. These additions add real value and deserve their own budget. Let us find a solution that works for everyone."', 'label_ar': '"أفهم وجهة نظركم. نطاق العقد اتُّفق عليه معاً. هذه الإضافات تضيف قيمة حقيقية وتستحق ميزانيتها."', 'description': 'Firm but empathetic — refer to the agreement, not emotions'},
                 {'id': 'partial_compromise', 'label': 'Compromise strategically: "I will include the two small items (5 hours) at no charge. The loyalty system and reservations are $4,200 additional"', 'label_ar': 'ساوم بذكاء: "سأضمّن العنصرين الصغيرين (5 ساعات) مجاناً. نظام الولاء والحجوزات بـ4,200$ إضافية"', 'description': 'Absorb small items as goodwill, hold firm on big additions — a balanced approach'},
                 {'id': 'future_leverage', 'label': 'Accept the CTO\'s promise: absorb $2,000 in extras now, but get written commitment for the Phase 2 retainer at your full rate', 'label_ar': 'اقبل وعد المدير التقني: استوعب 2,000$ في الإضافات الآن، لكن احصل على التزام مكتوب لعقد المرحلة 2 بسعرك الكامل', 'description': 'Trade short-term loss for long-term gain — but get it in writing'},
             ],
             'transitions': {'default': 'scope_reflection'},
             'max_phase_score': 20},
            {'phase_id': 'scope_reflection', 'title': 'Scope Management Reflection', 'title_ar': 'تأمل في إدارة النطاق', 'order': 4,
             'narrative_prompt': 'The project ships on time with the compromise: you absorbed 5 hours of small additions and the client paid $3,200 extra for the investor-demo features. Total project: $21,200. The CEO is happy with the investor demo. The CTO thanks you for your professionalism. They want to discuss Phase 2. Looking back, this project taught you expensive lessons about scope management. What systemic change do you make?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'contract_clause', 'label': 'Add a scope change clause to every future contract: change request process, minimum billable increment, approval requirements', 'label_ar': 'أضف بند تغيير النطاق لكل عقد مستقبلي: عملية طلب التغيير، الحد الأدنى للفوترة، متطلبات الموافقة', 'description': 'Contracts should anticipate scope creep — make the process clear before it happens'},
                 {'id': 'buffer_pricing', 'label': 'Build a 15-20% buffer into every future estimate to absorb inevitable small changes without conflict', 'label_ar': 'ضمّن احتياطي 15-20% في كل تقدير مستقبلي لاستيعاب التغييرات الصغيرة الحتمية', 'description': 'Accepting that some creep is inevitable and pricing for it is a mature strategy'},
                 {'id': 'weekly_scope_check', 'label': 'Implement weekly scope check-ins: "Here is what we agreed, here is where we are, here is what changed this week"', 'label_ar': 'طبّق مراجعات نطاق أسبوعية: "إليكم ما اتفقنا عليه، أين نحن، وما تغير هذا الأسبوع"', 'description': 'Proactive visibility prevents scope creep from hiding until it is too big to address'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # difficult-client-resolution
    # ------------------------------------------------------------------
    def _difficult_client(self):
        return [
            {'phase_id': 'conflict_emerges', 'title': 'The Conflict Emerges', 'title_ar': 'ظهور الصراع', 'order': 0,
             'narrative_prompt': 'You are a freelance brand designer working on a logo and brand identity for a law firm. After presenting 3 polished concepts (each taking 8 hours to develop), the managing partner responds: "None of these are what I had in mind. I know what I want but I cannot describe it. Just try again." There was no specific feedback — just blanket rejection. You have already used half your budgeted hours. The $6,000 project is at risk of becoming a $2,000 loss.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'structured_feedback', 'label': 'Request structured feedback: "I want to nail this. Can we schedule a call where I show you 20 examples and you tell me which direction feels right?"', 'label_ar': 'اطلب ملاحظات منظمة: "أريد إتقان هذا. هل يمكننا جدولة مكالمة أعرض فيها 20 مثالاً وتخبرني أي اتجاه يناسب؟"', 'description': 'When clients cannot articulate what they want, help them react to what they see'},
                 {'id': 'revision_limits', 'label': 'Reference the contract: "Our agreement includes 2 rounds of revisions. Let us make the next round count with more specific direction"', 'label_ar': 'ارجع للعقد: "اتفاقيتنا تتضمن جولتي تعديل. لنجعل الجولة القادمة مثمرة بتوجيهات أكثر تحديداً"', 'description': 'Politely enforce boundaries while keeping the relationship collaborative'},
                 {'id': 'empathize_dig', 'label': 'Empathize and dig deeper: "I understand this is your firm\'s identity — it has to be perfect. Help me understand: what did you dislike about each concept?"', 'label_ar': 'تعاطف واستكشف أعمق: "أفهم أن هذه هوية شركتكم — يجب أن تكون مثالية. ساعدني لأفهم: ما الذي لم يعجبك في كل مفهوم؟"', 'description': 'Acknowledging their standards while guiding toward actionable feedback'},
             ],
             'transitions': {'structured_feedback': 'investigate_dynamics', 'revision_limits': 'investigate_dynamics', 'empathize_dig': 'investigate_dynamics'},
             'max_phase_score': 15},
            {'phase_id': 'investigate_dynamics', 'title': 'Investigating the Dynamics', 'title_ar': 'التحقيق في الديناميكيات', 'order': 1,
             'narrative_prompt': 'The call reveals the real issue: the managing partner does not dislike your work — her business partner does. He was not included in the brief or the first presentation, but he has veto power. Every time she shows him concepts, he shoots them down. You are designing for a ghost stakeholder you have never spoken to. The partner also "has a nephew who does design" and thinks the project should cost $500.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'include_stakeholder', 'label': 'Request a meeting with both partners: "For me to deliver what you both love, I need to hear directly from both decision-makers"', 'label_ar': 'اطلب اجتماعاً مع كلا الشريكين: "لتقديم ما تحبانه معاً، أحتاج لسماع كلا صانعي القرار مباشرة"', 'description': 'Designing for a hidden stakeholder is impossible — bring them into the light'},
                 {'id': 'mood_board', 'label': 'Send a mood board exercise to both partners separately: "Pick your top 5 from these 30 examples" — find the overlap', 'label_ar': 'أرسل تمرين لوحة مزاج لكلا الشريكين: "اختاروا 5 من هذه 30 مثالاً" — اعثر على التقاطع', 'description': 'Asynchronous input avoids the power dynamic of a live meeting'},
                 {'id': 'reset_brief', 'label': 'Propose a paid brief reset: "The original brief was incomplete. I recommend a $500 discovery session with all stakeholders before continuing"', 'label_ar': 'اقترح إعادة تعيين مدفوعة: "الموجز الأصلي كان ناقصاً. أوصي بجلسة استكشاف بـ500$ مع جميع أصحاب المصلحة"', 'description': 'Framing the reset as a professional process, not a failure'},
             ],
             'transitions': {'include_stakeholder': 'resolution_decision', 'mood_board': 'resolution_decision', 'reset_brief': 'resolution_decision'},
             'max_phase_score': 25},
            {'phase_id': 'resolution_decision', 'title': 'Choosing a Resolution Path', 'title_ar': 'اختيار مسار الحل', 'order': 2,
             'narrative_prompt': 'You meet both partners. The business partner is dismissive: "I do not see why we need to pay $6,000 for a logo. My nephew could do this." The managing partner looks embarrassed. You present the mood board results: they actually agree on 3 out of 5 examples. Progress is possible, but the business partner\'s disrespect is draining your motivation. You are at a fork: push through professionally, renegotiate the engagement, or walk away.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'educate_value', 'label': 'Professionally educate: "A brand identity is not a logo — it is how your clients perceive your firm. Let me show you the business impact on firms like yours"', 'label_ar': 'ثقّف باحترافية: "هوية العلامة ليست شعاراً — إنها كيف يراكم عملاؤكم. دعني أعرض الأثر التجاري"', 'description': 'Some clients need education, not just execution — teach them why design matters'},
                 {'id': 'boundary_reset', 'label': '"I hear your concerns. Here is what I can deliver within our agreement. If the scope or expectations have changed, we should discuss adjusting the terms"', 'label_ar': '"أسمع مخاوفكم. إليكم ما يمكنني تقديمه ضمن اتفاقيتنا. إذا تغيرت التوقعات، يجب مناقشة تعديل الشروط"', 'description': 'Redirect to the contract — professional, not emotional'},
                 {'id': 'graceful_exit', 'label': 'Offer to part ways: "I want you to be thrilled with your brand. If my approach is not the right fit, I am happy to deliver what we have and part professionally"', 'label_ar': 'اعرض الانفصال: "أريدكم أن تكونوا سعداء بعلامتكم. إذا لم يكن أسلوبي مناسباً، يسعدني تسليم ما لدينا والانفصال باحترافية"', 'description': 'Sometimes the best resolution is ending the engagement — protect your sanity and reputation'},
             ],
             'transitions': {'educate_value': 'execute_resolution', 'boundary_reset': 'execute_resolution', 'graceful_exit': 'execute_resolution'},
             'max_phase_score': 25},
            {'phase_id': 'execute_resolution', 'title': 'Executing the Resolution', 'title_ar': 'تنفيذ الحل', 'order': 3,
             'narrative_prompt': 'You decide to push through professionally. Using the mood board alignment, you create a new concept that both partners love. But then the business partner asks for "just one more tweak... and another... and another." Revision round 4 arrives. Your contract says 2 rounds included, with additional rounds at $150/hour. You have already donated 3 extra hours. The managing partner notices your hesitation and privately messages: "Please just finish it — I will make sure you get a bonus."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'enforce_contract', 'label': '"I am glad we are close! Revisions beyond what is included are billed at $150/hour. Shall I proceed with these changes and add them to the invoice?"', 'label_ar': '"سعيد أننا قريبون! التعديلات بعد المشمول تُفوتر بـ150$/ساعة. هل أمضي بالتغييرات وأضيفها للفاتورة؟"', 'description': 'Enforcing the contract is not rude — it is professional and expected'},
                 {'id': 'final_round', 'label': '"I will include one final comprehensive revision round. After this, the design is locked. Additional changes will be a separate agreement"', 'label_ar': '"سأضمّن جولة تعديل شاملة أخيرة. بعدها، التصميم مقفل. أي تغييرات إضافية ستكون اتفاقية منفصلة"', 'description': 'A clear "last chance" creates urgency and draws a line'},
                 {'id': 'trust_promise', 'label': 'Complete the revisions and trust the bonus promise — preserving the relationship for future work', 'label_ar': 'أكمل التعديلات وثق بوعد المكافأة — حفاظاً على العلاقة لعمل مستقبلي', 'description': 'Sometimes relationship investment pays off, but verbal promises are risky'},
             ],
             'transitions': {'default': 'conflict_retrospective'},
             'max_phase_score': 20},
            {'phase_id': 'conflict_retrospective', 'title': 'Difficult Client Retrospective', 'title_ar': 'مراجعة تجربة العميل الصعب', 'order': 4,
             'narrative_prompt': 'The project wraps up. The final brand identity is approved by both partners. The managing partner pays the full $6,000 plus a $500 bonus (she kept her word). Total hours invested: 55 (you budgeted 40). Your effective rate dropped from $150/hour to $118/hour. The partners are now arguing about the website redesign — and want you to handle it. Is this client worth keeping?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'accept_higher_rate', 'label': 'Accept the website project but at a 25% higher rate: "Given the complexity of working with multiple stakeholders, my rate for this engagement is $185/hour"', 'label_ar': 'اقبل مشروع الموقع لكن بسعر أعلى 25%: "نظراً لتعقيد العمل مع أصحاب مصلحة متعددين، سعري لهذا التعامل 185$/ساعة"', 'description': 'Difficult clients pay a premium — your rate should reflect the extra effort'},
                 {'id': 'structured_terms', 'label': 'Accept with stricter terms: all stakeholders in the brief meeting, 2 revision rounds firm, weekly sign-offs required', 'label_ar': 'اقبل بشروط أصرم: جميع أصحاب المصلحة في اجتماع الموجز، جولتا تعديل ثابتتان، موافقات أسبوعية مطلوبة', 'description': 'The first project taught you what this client needs — build guardrails proactively'},
                 {'id': 'decline_gracefully', 'label': 'Decline gracefully: "I am fully booked for the next quarter. I can recommend a colleague who specializes in website design"', 'label_ar': 'ارفض بلطف: "أنا محجوز بالكامل للربع القادم. يمكنني ترشيح زميل متخصص في تصميم المواقع"', 'description': 'Not every client is worth the stress — protecting your energy is a business decision'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # requesting-testimonials
    # ------------------------------------------------------------------
    def _requesting_testimonials(self):
        return [
            {'phase_id': 'testimonial_situation', 'title': 'The Testimonial Gap', 'title_ar': 'فجوة الشهادات', 'order': 0,
             'narrative_prompt': 'You have completed 25 freelance projects over 2 years with great results, but you only have 3 testimonials on your profile. New prospects frequently ask: "Do you have references?" You scramble every time. A marketing expert tells you: "Testimonials are the single most underused asset freelancers have. One specific testimonial with results beats 10 portfolio pieces." You decide to systematically collect testimonials from past and current clients. Where do you start?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'recent_first', 'label': 'Start with your 5 most recent clients — the relationship is fresh and they remember the results', 'label_ar': 'ابدأ مع أحدث 5 عملاء — العلاقة حديثة ويتذكرون النتائج', 'description': 'Recency means higher response rates and more detailed feedback'},
                 {'id': 'best_results', 'label': 'Target the 5 clients where you achieved the most measurable results — those stories sell', 'label_ar': 'استهدف 5 عملاء حيث حققت أكبر نتائج قابلة للقياس — تلك القصص تبيع', 'description': 'Testimonials with specific numbers are 10x more persuasive'},
                 {'id': 'strategic_names', 'label': 'Prioritize recognizable brand names: a testimonial from a known company carries outsized credibility', 'label_ar': 'أعطِ الأولوية لأسماء العلامات المعروفة: شهادة من شركة معروفة تحمل مصداقية كبيرة', 'description': 'Name recognition is a shortcut to trust for new prospects'},
             ],
             'transitions': {'recent_first': 'investigate_approach', 'best_results': 'investigate_approach', 'strategic_names': 'investigate_approach'},
             'max_phase_score': 15},
            {'phase_id': 'investigate_approach', 'title': 'Researching the Best Approach', 'title_ar': 'البحث عن أفضل نهج', 'order': 1,
             'narrative_prompt': 'You draft a testimonial request email but it feels awkward: "Hi, would you mind writing a testimonial for me?" A copywriter friend reads it and says: "This puts all the work on the client. Busy people will say yes but never do it. Make it effortless for them." You need an approach that is easy for clients, yields high-quality testimonials, and does not feel transactional.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'guided_questions', 'label': 'Send 3 specific questions: "What problem did you hire me to solve? What was the result? Would you recommend me, and why?"', 'label_ar': 'أرسل 3 أسئلة محددة: "ما المشكلة التي وظفتني لحلها؟ ما كانت النتيجة؟ هل توصي بي، ولماذا؟"', 'description': 'Guided questions produce structured testimonials that tell a story'},
                 {'id': 'draft_for_them', 'label': 'Draft the testimonial yourself based on project results and ask: "Would you be comfortable putting your name on something like this?"', 'label_ar': 'اكتب الشهادة بنفسك بناءً على نتائج المشروع واسأل: "هل ستكون مرتاحاً لوضع اسمك على شيء كهذا؟"', 'description': 'Zero effort for the client — they just approve or edit. Highest completion rate.'},
                 {'id': 'video_request', 'label': 'Ask for a 60-second video testimonial: "Just answer one question on camera: What changed for your business after our project?"', 'label_ar': 'اطلب شهادة فيديو 60 ثانية: "فقط أجب عن سؤال واحد أمام الكاميرا: ما الذي تغير لعملك بعد مشروعنا؟"', 'description': 'Video testimonials are rare and extremely persuasive — but harder to get'},
             ],
             'transitions': {'guided_questions': 'timing_decision', 'draft_for_them': 'timing_decision', 'video_request': 'timing_decision'},
             'max_phase_score': 25},
            {'phase_id': 'timing_decision', 'title': 'Choosing the Right Moment', 'title_ar': 'اختيار اللحظة المناسبة', 'order': 2,
             'narrative_prompt': 'You have a great approach ready. But timing matters enormously. You have one client who just launched with your app and is ecstatic — their sales are up 40% in the first week. Another client finished 3 months ago and you have not been in touch since. A third client is mid-project and things are going very well. When is the best moment to ask for each?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'peak_moment', 'label': 'Ask the ecstatic client RIGHT NOW — this is their peak emotional moment. Strike while the iron is hot', 'label_ar': 'اطلب من العميل المتحمس الآن فوراً — هذه لحظة ذروتهم العاطفية. اغتنم الفرصة', 'description': 'Testimonials captured at peak satisfaction are the most enthusiastic and specific'},
                 {'id': 'reconnect_first', 'label': 'Reconnect with the 3-month-ago client first: send a genuine check-in, then ask after re-establishing rapport', 'label_ar': 'أعد التواصل مع عميل 3 أشهر أولاً: أرسل استفسار صادق، ثم اطلب بعد إعادة بناء العلاقة', 'description': 'Asking cold feels transactional — warm up the relationship first'},
                 {'id': 'build_into_process', 'label': 'For the mid-project client, build the testimonial request into your project close process — make it standard', 'label_ar': 'لعميل المشروع الجاري، ضمّن طلب الشهادة في عملية إغلاق المشروع — اجعله معياراً', 'description': 'Systematizing testimonial collection means you never have to remember to ask'},
             ],
             'transitions': {'peak_moment': 'execute_collection', 'reconnect_first': 'execute_collection', 'build_into_process': 'execute_collection'},
             'max_phase_score': 25},
            {'phase_id': 'execute_collection', 'title': 'Collecting the Testimonials', 'title_ar': 'جمع الشهادات', 'order': 3,
             'narrative_prompt': 'You send testimonial requests to 8 past clients. Results after 2 weeks: 4 responded immediately with glowing quotes, 2 said "sure, I will get to it" (and have not), 1 did not respond, and 1 responded with a lukewarm testimonial: "Good work, delivered on time." The lukewarm one is from a recognizable brand. The 4 great ones are from small companies. You need to follow up strategically and maximize the value of what you have.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'gentle_followup', 'label': 'Follow up with the 2 procrastinators by offering to draft it: "I know you are busy — want me to write a draft based on our results for you to edit?"', 'label_ar': 'تابع مع المماطلين بعرض كتابتها: "أعلم أنك مشغول — هل تريد مني كتابة مسودة بناءً على نتائجنا لتحريرها؟"', 'description': 'Reducing effort to near zero converts "I will get to it" into "approved"'},
                 {'id': 'upgrade_lukewarm', 'label': 'Ask the lukewarm client for specifics: "Thanks! Could you add a detail about the impact on your business? Something like the metric improvement we achieved?"', 'label_ar': 'اطلب تفاصيل من العميل الفاتر: "شكراً! هل يمكنك إضافة تفصيل عن الأثر على عملكم؟"', 'description': 'Coaching a weak testimonial into a strong one is often easier than getting a new one'},
                 {'id': 'leverage_existing', 'label': 'Work with what you have: feature the 4 strong testimonials prominently and create a case study with the brand-name client', 'label_ar': 'اعمل بما لديك: أبرز الشهادات الأربع القوية وأنشئ دراسة حالة مع عميل العلامة المعروفة', 'description': 'Perfect is the enemy of good — deploy what you have while pursuing more'},
             ],
             'transitions': {'default': 'testimonial_strategy'},
             'max_phase_score': 20},
            {'phase_id': 'testimonial_strategy', 'title': 'Building a Testimonial System', 'title_ar': 'بناء نظام شهادات', 'order': 4,
             'narrative_prompt': 'After the campaign: you have 6 strong testimonials (up from 3), including one video. Your proposal win rate increased from 15% to 28% — prospects explicitly mention the testimonials as a deciding factor. But you realize this should not be a one-time campaign. It should be an ongoing system that generates social proof automatically. How do you systematize this?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'project_close_ritual', 'label': 'Make it a standard project close step: every project ends with a feedback call and testimonial request within 48 hours of delivery', 'label_ar': 'اجعلها خطوة إغلاق مشروع قياسية: كل مشروع ينتهي بمكالمة ملاحظات وطلب شهادة خلال 48 ساعة من التسليم', 'description': 'Systematize it so you never forget — build it into your workflow'},
                 {'id': 'reciprocal_system', 'label': 'Create a reciprocal system: offer to write testimonials for your clients\' businesses in exchange for theirs', 'label_ar': 'أنشئ نظاماً تبادلياً: اعرض كتابة شهادات لأعمال عملائك مقابل شهاداتهم', 'description': 'Giving first triggers reciprocity — and you genuinely appreciate your clients'},
                 {'id': 'case_study_pipeline', 'label': 'Upgrade from testimonials to case studies: document the problem, process, and results for every project', 'label_ar': 'ارتقِ من الشهادات لدراسات الحالة: وثّق المشكلة والعملية والنتائج لكل مشروع', 'description': 'Case studies are more persuasive than quotes and serve as content marketing too'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # generating-client-referrals
    # ------------------------------------------------------------------
    def _client_referrals(self):
        return [
            {'phase_id': 'referral_situation', 'title': 'The Referral Opportunity', 'title_ar': 'فرصة الإحالة', 'order': 0,
             'narrative_prompt': 'You are a freelance data analyst with 12 steady clients. 60% of your new business comes from your own outreach — cold emails, platform proposals, and networking. Only 2 clients have ever referred you organically. Yet industry data says referrals have a 70% close rate versus 10% for cold outreach. You are leaving your best acquisition channel completely untapped. A business coach challenges you: "If your clients love your work, why are they not sending you new business? The answer is usually that you never asked."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'identify_advocates', 'label': 'Identify your top advocates: which 3-4 clients are most enthusiastic and best-connected in their industry?', 'label_ar': 'حدد أبرز مناصريك: أي 3-4 عملاء هم الأكثر حماساً والأفضل اتصالاً في صناعتهم؟', 'description': 'Not all clients can refer — focus on those with enthusiasm AND a relevant network'},
                 {'id': 'referral_audit', 'label': 'Audit why referrals are not happening: is it lack of awareness, lack of motivation, or lack of a clear ask?', 'label_ar': 'دقق لماذا لا تحدث الإحالات: هل هو نقص وعي، نقص تحفيز، أم نقص طلب واضح؟', 'description': 'Diagnosing the bottleneck tells you what to fix — the solution differs for each cause'},
                 {'id': 'referral_system', 'label': 'Design a formal referral program: incentives, tracking, and a clear process for clients to introduce you', 'label_ar': 'صمم برنامج إحالة رسمي: حوافز، تتبع، وعملية واضحة للعملاء لتعريفك', 'description': 'Treating referrals as a system rather than luck is what separates amateurs from professionals'},
             ],
             'transitions': {'identify_advocates': 'investigate_method', 'referral_audit': 'investigate_method', 'referral_system': 'investigate_method'},
             'max_phase_score': 15},
            {'phase_id': 'investigate_method', 'title': 'Investigating Referral Methods', 'title_ar': 'التحقيق في طرق الإحالة', 'order': 1,
             'narrative_prompt': 'You identify 4 strong advocates. When you casually ask one: "Know anyone who might need data analysis help?", she says: "Hmm, I would have to think about it." Vague asks get vague responses. A referral expert explains: "Make the ask specific, easy, and risk-free. Instead of \'know anyone?\' try: \'Who is the head of marketing at your partner companies? I help marketing teams like yours turn messy data into actionable dashboards.\'"',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'specific_ask', 'label': 'Craft specific asks for each advocate based on their network: "Do you know any e-commerce founders struggling with analytics?"', 'label_ar': 'صغ طلبات محددة لكل مناصر بناءً على شبكتهم: "هل تعرف مؤسسي تجارة إلكترونية يعانون مع التحليلات؟"', 'description': 'Specificity helps clients search their mental Rolodex for the right person'},
                 {'id': 'warm_introduction', 'label': 'Make it effortless: "Would you be willing to CC me on a quick email to [specific person]? Here is a draft intro you can customize"', 'label_ar': 'اجعلها سهلة: "هل تكون مستعداً لنسخي في بريد سريع لـ[شخص محدد]؟ إليك مسودة مقدمة يمكنك تخصيصها"', 'description': 'Providing a draft email reduces the effort to nearly zero — highest conversion rate'},
                 {'id': 'incentive_offer', 'label': 'Offer a referral incentive: "For every client you refer, I will give you a $500 credit toward future data work"', 'label_ar': 'قدم حافز إحالة: "لكل عميل تحيله، سأمنحك رصيداً بـ500$ لعمل بيانات مستقبلي"', 'description': 'Financial incentives work for some clients but can feel transactional for others'},
             ],
             'transitions': {'specific_ask': 'referral_decision', 'warm_introduction': 'referral_decision', 'incentive_offer': 'referral_decision'},
             'max_phase_score': 25},
            {'phase_id': 'referral_decision', 'title': 'Deciding the Referral Strategy', 'title_ar': 'اختيار استراتيجية الإحالة', 'order': 2,
             'narrative_prompt': 'Your first round of specific asks yields results: 2 of 4 advocates make introductions within a week. One introduction is to a startup CEO who needs exactly your services. The other is to a marketing director who is "just exploring." But you also face a dilemma: one advocate referred you to a company that would be a terrible fit — wrong industry, tiny budget, unrealistic expectations. Taking the project would strain the relationship with both the advocate and the bad-fit client.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'qualify_gracefully', 'label': 'Qualify openly: take a discovery call, then honestly say "I do not think I am the best fit — here is why and who might help you better"', 'label_ar': 'تأهيل بأدب: خذ مكالمة استكشاف، ثم قل بصدق "لا أعتقد أنني الأنسب — إليك السبب ومن قد يساعدكم أفضل"', 'description': 'Turning down a referral gracefully protects the advocate relationship and your reputation'},
                 {'id': 'education_loop', 'label': 'Educate your advocate: "Thanks for the intro! To help me find the perfect matches, here is my ideal client profile: [specific criteria]"', 'label_ar': 'ثقّف مناصرك: "شكراً على التعريف! لمساعدتي بإيجاد التطابقات المثالية، إليك ملف عميلي المثالي"', 'description': 'Teaching advocates what a good referral looks like improves future referral quality'},
                 {'id': 'small_engagement', 'label': 'Offer the bad-fit client a small paid consultation ($300) instead of a full engagement — serve them without overcommitting', 'label_ar': 'قدم للعميل غير المناسب استشارة صغيرة مدفوعة (300$) بدلاً من تعامل كامل', 'description': 'A small win for everyone — the client gets value, the advocate feels respected, you stay profitable'},
             ],
             'transitions': {'qualify_gracefully': 'execute_referral_plan', 'education_loop': 'execute_referral_plan', 'small_engagement': 'execute_referral_plan'},
             'max_phase_score': 25},
            {'phase_id': 'execute_referral_plan', 'title': 'Executing the Referral Plan', 'title_ar': 'تنفيذ خطة الإحالة', 'order': 3,
             'narrative_prompt': 'The qualified referral converts: the startup CEO signs a $8,000 project. You send a thank-you gift ($50 coffee subscription) to the advocate who made the introduction. She is delighted and immediately says: "I know two more people who need your help." The referral flywheel is starting to spin. But you realize you need to nurture ALL your advocates, not just the ones who already referred — and do it consistently, not just when you need new clients.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'quarterly_touchpoints', 'label': 'Schedule quarterly touchpoints with all advocates: share an insight, check in on their business, and gently remind them you accept referrals', 'label_ar': 'جدول نقاط اتصال ربع سنوية مع جميع المناصرين: شارك رؤية، اطمئن على عملهم، وذكّرهم بأنك تقبل إحالات', 'description': 'Consistent relationship nurturing keeps you top-of-mind when they meet someone who needs help'},
                 {'id': 'give_first', 'label': 'Give before you ask: send referrals TO your clients, share relevant articles, make introductions that help THEIR business', 'label_ar': 'أعطِ قبل أن تطلب: أرسل إحالات لعملائك، شارك مقالات ذات صلة، قدم تعريفات تساعد عملهم', 'description': 'Generosity creates a reciprocity loop — the more you give, the more you receive'},
                 {'id': 'public_recognition', 'label': 'Publicly recognize referrers: feature them in your newsletter, social media shoutouts, or handwritten thank-you notes', 'label_ar': 'اعترف بالمحيلين علنياً: أبرزهم في نشرتك البريدية، منشورات وسائل التواصل، أو رسائل شكر مكتوبة بخط اليد', 'description': 'Public recognition makes advocates feel valued and signals to others that you appreciate referrals'},
             ],
             'transitions': {'default': 'referral_results'},
             'max_phase_score': 20},
            {'phase_id': 'referral_results', 'title': 'Referral System Results', 'title_ar': 'نتائج نظام الإحالات', 'order': 4,
             'narrative_prompt': 'After 6 months of systematic referral cultivation: you received 11 referral introductions, converted 5 into paying clients ($42,000 in total revenue), and your cold outreach dropped from 60% to 25% of new business. Referral clients also had higher average project values ($8,400 vs $5,200) and lower negotiation friction. The return on your relationship investment was extraordinary. What do you optimize next?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'expand_network', 'label': 'Expand your advocate network: every new client is a potential future referrer — build the relationship from day one', 'label_ar': 'وسّع شبكة مناصريك: كل عميل جديد هو محيل محتمل مستقبلي — ابنِ العلاقة من اليوم الأول', 'description': 'The referral network compounds — more advocates mean more introductions'},
                 {'id': 'partner_referrals', 'label': 'Build strategic partnerships: connect with complementary freelancers (designers, developers) for mutual referrals', 'label_ar': 'ابنِ شراكات استراتيجية: تواصل مع مستقلين مكملين (مصممين، مطورين) لإحالات متبادلة', 'description': 'Complementary freelancers serve the same clients but do not compete with you'},
                 {'id': 'referral_content', 'label': 'Create referral-worthy content: publish case studies and insights that advocates naturally share with their network', 'label_ar': 'أنشئ محتوى يستحق الإحالة: انشر دراسات حالة ورؤى يشاركها المناصرون طبيعياً مع شبكتهم', 'description': 'Content scales your referral reach beyond one-to-one conversations'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    # ------------------------------------------------------------------
    # retainer-conversion-strategy
    # ------------------------------------------------------------------
    def _retainer_conversion(self):
        return [
            {'phase_id': 'retainer_opportunity', 'title': 'Identifying the Retainer Opportunity', 'title_ar': 'تحديد فرصة عقد التجنيب', 'order': 0,
             'narrative_prompt': 'You are a freelance marketing consultant. Your best client — a B2B SaaS startup — has hired you for 4 separate projects over 10 months totaling $28,000. Each time, there is a gap between projects: you finish, wait 3-6 weeks, then they come back with a new request. During those gaps, you scramble for other work. Meanwhile, the client struggles with marketing continuity. You realize a retainer would be better for both of you: predictable income for you, consistent marketing support for them. But how do you propose it?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'analyze_pattern', 'label': 'Analyze their hiring pattern: "Over 10 months, you have spent $28K on 4 projects. That is $2,800/month average. A retainer would give you dedicated support at a better rate"', 'label_ar': 'حلل نمط توظيفهم: "خلال 10 أشهر، أنفقتم 28 ألف$ على 4 مشاريع. هذا متوسط 2,800$/شهر. عقد تجنيب يمنحكم دعماً مخصصاً بسعر أفضل"', 'description': 'Showing the pattern makes the retainer feel like a logical upgrade, not a new commitment'},
                 {'id': 'identify_gaps', 'label': 'Identify what falls through the cracks: "Between projects, your blog went 6 weeks without posting and your paid ads had no one optimizing them"', 'label_ar': 'حدد ما يسقط بين الشقوق: "بين المشاريع، مرّت 6 أسابيع بدون نشر مدونة وإعلاناتكم المدفوعة بدون تحسين"', 'description': 'Showing the cost of NOT having a retainer makes the value obvious'},
                 {'id': 'competitor_insight', 'label': 'Share a competitive insight: "Your competitor [name] publishes 3x more content. The gaps in your marketing are costing you market share"', 'label_ar': 'شارك رؤية تنافسية: "منافسكم [الاسم] ينشر محتوى 3 أضعافكم. الفجوات في تسويقكم تكلفكم حصة سوقية"', 'description': 'Competitive pressure creates urgency for consistent marketing investment'},
             ],
             'transitions': {'analyze_pattern': 'investigate_structure', 'identify_gaps': 'investigate_structure', 'competitor_insight': 'investigate_structure'},
             'max_phase_score': 15},
            {'phase_id': 'investigate_structure', 'title': 'Investigating Retainer Structures', 'title_ar': 'التحقيق في هياكل عقود التجنيب', 'order': 1,
             'narrative_prompt': 'The client is interested: "We have been thinking about this too. What would a retainer look like?" You need to design a structure that works for both sides. Common retainer models: (A) fixed hours per month (e.g., 20 hours at $130/hour = $2,600/month), (B) fixed deliverables per month (e.g., 4 blog posts + 2 email campaigns = $3,000/month), (C) a strategic partnership with a monthly fee for advisory and execution ($4,000/month). Each has different risk profiles.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'deliverable_based', 'label': 'Propose a deliverable-based retainer: clear expectations, predictable output, easy for both sides to evaluate', 'label_ar': 'اقترح عقداً مبنياً على المخرجات: توقعات واضحة، إنتاج متوقع، سهل التقييم لكلا الطرفين', 'description': 'Clients love knowing exactly what they get — reduces the "am I getting my money\'s worth?" anxiety'},
                 {'id': 'hybrid_model', 'label': 'Propose a hybrid: guaranteed deliverables plus a pool of flexible hours for ad-hoc requests', 'label_ar': 'اقترح نموذجاً هجيناً: مخرجات مضمونة بالإضافة لساعات مرنة للطلبات العاجلة', 'description': 'Covers both planned work and unexpected needs — most realistic for dynamic startups'},
                 {'id': 'strategic_tier', 'label': 'Propose a strategic retainer: monthly strategy session + execution hours + priority access to your calendar', 'label_ar': 'اقترح عقد تجنيب استراتيجي: جلسة استراتيجية شهرية + ساعات تنفيذ + أولوية الوصول لجدولك', 'description': 'Positions you as a strategic partner, not just a task executor — commands premium pricing'},
             ],
             'transitions': {'deliverable_based': 'pricing_decision', 'hybrid_model': 'pricing_decision', 'strategic_tier': 'pricing_decision'},
             'max_phase_score': 25},
            {'phase_id': 'pricing_decision', 'title': 'Pricing the Retainer', 'title_ar': 'تسعير عقد التجنيب', 'order': 2,
             'narrative_prompt': 'You need to price the retainer. The client has been paying an average of $2,800/month on ad-hoc projects. Your options: price below their current average ($2,500/month) to make it an easy yes, match it ($3,000/month), or price above ($3,500/month) to reflect the added value of consistency and priority access. A pricing advisor says: "Retainers should cost slightly more than project work because the client gets predictability, priority, and your best thinking — those have value."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'premium_price', 'label': 'Price at $3,500/month with a 6-month commitment: "The retainer includes strategic advisory and priority access — services not available in project work"', 'label_ar': 'سعّر بـ3,500$/شهر مع التزام 6 أشهر: "العقد يتضمن استشارات استراتيجية وأولوية وصول"', 'description': 'Premium pricing signals premium service — and the commitment guarantees revenue'},
                 {'id': 'tiered_options', 'label': 'Offer 3 tiers: Essential ($2,000/month, limited scope), Growth ($3,200/month, full support), Scale ($4,500/month, strategic partner)', 'label_ar': 'قدم 3 مستويات: أساسي (2,000$/شهر)، نمو (3,200$/شهر)، توسع (4,500$/شهر)', 'description': 'Tiers let the client choose their investment level and make the middle option look balanced'},
                 {'id': 'trial_period', 'label': 'Start with a 3-month trial at $2,800/month: "Let us try it at your current spend level. After 3 months, we evaluate and adjust"', 'label_ar': 'ابدأ بفترة تجريبية 3 أشهر بـ2,800$/شهر: "لنجربه بمستوى إنفاقكم الحالي. بعد 3 أشهر، نقيّم ونعدّل"', 'description': 'Low-risk entry for the client — proves value before asking for a premium'},
             ],
             'transitions': {'premium_price': 'handle_concerns', 'tiered_options': 'handle_concerns', 'trial_period': 'handle_concerns'},
             'max_phase_score': 25},
            {'phase_id': 'handle_concerns', 'title': 'Handling Retainer Concerns', 'title_ar': 'التعامل مع مخاوف عقد التجنيب', 'order': 3,
             'narrative_prompt': 'You present the retainer proposal. The CEO likes it but raises concerns: "What if we do not use all the hours one month? Do they roll over? And what is our exit clause? We had a bad experience with an agency that locked us into a 12-month contract and delivered nothing." These are fair concerns. How you address them determines whether this retainer launches or stalls.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'flexible_terms', 'label': '"Hours roll over for 1 month. Either party can cancel with 30-day notice. I want you to stay because the results speak, not because of a contract"', 'label_ar': '"الساعات تُرحّل لشهر واحد. يمكن لأي طرف الإلغاء بإشعار 30 يوماً. أريدكم أن تبقوا بسبب النتائج، ليس العقد"', 'description': 'Flexibility builds trust and shows confidence in your ability to retain through results'},
                 {'id': 'performance_review', 'label': '"Let us build in a quarterly review: we assess results, adjust scope, and either party can adjust terms or exit. Full transparency"', 'label_ar': '"لنضمّن مراجعة ربع سنوية: نقيّم النتائج، نعدّل النطاق، ويمكن لأي طرف تعديل الشروط أو الخروج"', 'description': 'Quarterly reviews keep both sides accountable and prevent silent dissatisfaction'},
                 {'id': 'guarantee', 'label': '"If after the first month you feel the retainer is not delivering value, I will refund 100% of that month. Zero risk to try"', 'label_ar': '"إذا شعرتم بعد الشهر الأول أن العقد لا يقدم قيمة، أعيد 100% من ذلك الشهر. صفر مخاطرة للتجربة"', 'description': 'A first-month guarantee eliminates the fear of commitment — most clients never use it'},
             ],
             'transitions': {'default': 'retainer_outcome'},
             'max_phase_score': 20},
            {'phase_id': 'retainer_outcome', 'title': 'Retainer Conversion Results', 'title_ar': 'نتائج تحويل عقد التجنيب', 'order': 4,
             'narrative_prompt': 'The client signs a $3,200/month retainer with a 30-day exit clause and quarterly reviews. Month 1: you deliver 4 blog posts, 2 email campaigns, and a content strategy update. The CEO says: "This is the first time our marketing has felt consistent." After 3 months, they upgrade to the $4,500 tier and add social media management. Your predictable monthly income went from $0 in retainers to $4,500 — and you still have capacity for project work. How do you scale this model?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'replicate_model', 'label': 'Replicate with other clients: identify 3 more project clients who could benefit from a retainer and propose the same model', 'label_ar': 'كرر النموذج مع عملاء آخرين: حدد 3 عملاء مشاريع يمكنهم الاستفادة من عقد تجنيب واقترح نفس النموذج', 'description': '3 retainer clients at $3-4K = $10-12K/month in predictable income — transformative'},
                 {'id': 'systematize_delivery', 'label': 'Systematize retainer delivery: create templates, processes, and checklists so you can serve more retainer clients efficiently', 'label_ar': 'نظّم تسليم التجنيب: أنشئ قوالب وعمليات وقوائم تحقق لخدمة عملاء تجنيب أكثر بكفاءة', 'description': 'Systems let you scale retainers without scaling hours proportionally'},
                 {'id': 'subcontract_scale', 'label': 'Hire a subcontractor to handle execution while you focus on strategy — scale beyond your own hours', 'label_ar': 'وظّف مقاولاً فرعياً للتنفيذ بينما تركز على الاستراتيجية — توسّع بعيداً عن ساعاتك', 'description': 'Moving from freelancer to agency model: you sell strategy, someone else executes'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
