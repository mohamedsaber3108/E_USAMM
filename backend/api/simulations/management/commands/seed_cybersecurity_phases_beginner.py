"""
Seed guided-mode phases for BEGINNER Cybersecurity simulation templates.

Batch 2: adds 5 playable phases per template for 4 beginner Cybersecurity
simulations (GDPR Compliance Basics, Security Code Review Basics,
Threat Indicator Analysis, Vulnerability Scanning).
Uses input_mode='choices' only (the only mode reliably rendered
by the frontend guided player).
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for beginner Cybersecurity simulation templates (batch 2: 4 templates)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run', action='store_true',
            help='Show what would be created without saving',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0

        templates_phases = {
            'gdpr-basics': self._gdpr_basics_phases(),
            'code-review-basics': self._code_review_basics_phases(),
            'indicator-analysis': self._indicator_analysis_phases(),
            'vuln-scanning': self._vuln_scanning_phases(),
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

    # ── gdpr-basics: GDPR Compliance Basics (beginner, 5 phases) ──────

    def _gdpr_basics_phases(self):
        return [
            {
                'phase_id': 'consent_review',
                'title': 'Reviewing the Consent Banner',
                'title_ar': 'مراجعة شريط الموافقة',
                'order': 0,
                'narrative_prompt': (
                    'You are a junior data protection officer (DPO) assistant at an e-commerce '
                    'startup that just expanded into the EU market. Marketing shipped a new cookie '
                    'consent banner last week with a big "Accept All" button and a tiny grey '
                    '"Manage preferences" link in the corner. Analytics, advertising, and functional '
                    'cookies are all pre-ticked as enabled before the user clicks anything. '
                    'Legal has asked you to review whether this banner is GDPR-compliant before '
                    'the next board report. Present your assessment.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'flag_pretick',
                        'label': 'Flag the pre-ticked non-essential cookies as invalid consent',
                        'label_ar': 'الإشارة إلى أن تفعيل ملفات تعريف الارتباط غير الأساسية مسبقاً موافقة غير صحيحة',
                        'description': 'GDPR requires opt-in, not opt-out — pre-ticked boxes are not freely given consent',
                    },
                    {
                        'id': 'approve_banner',
                        'label': 'Approve the banner since it does show a consent option',
                        'label_ar': 'الموافقة على الشريط لأنه يعرض خيار الموافقة',
                        'description': 'Having any banner at all is not the same as having a compliant one',
                    },
                    {
                        'id': 'ask_marketing',
                        'label': 'Ask marketing why "Reject All" is not equally prominent as "Accept All"',
                        'label_ar': 'سؤال قسم التسويق عن سبب عدم وضوح "رفض الكل" بنفس درجة "قبول الكل"',
                        'description': 'Investigate the asymmetry before writing the formal finding',
                    },
                ],
                'transitions': {
                    'flag_pretick': 'lawful_basis_mapping',
                    'approve_banner': 'lawful_basis_mapping',
                    'ask_marketing': 'lawful_basis_mapping',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'lawful_basis_mapping',
                'title': 'Mapping the Lawful Basis',
                'title_ar': 'تحديد الأساس القانوني للمعالجة',
                'order': 1,
                'narrative_prompt': (
                    'The banner issue is logged. Now you must map the lawful basis for each '
                    'processing activity in the record of processing activities (RoPA). '
                    'Three activities need a basis: '
                    '(1) Sending the order confirmation email — clearly needed to fulfil the purchase. '
                    '(2) Sending a monthly marketing newsletter to all past customers, including '
                    'ones who never opted in. '
                    '(3) Running credit-risk scoring on new business customers using an automated '
                    'algorithm with no human review. '
                    'Assign the correct lawful basis reasoning for the newsletter activity, since it '
                    'is the one currently missing a valid basis.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'require_consent',
                        'label': 'Require explicit opt-in consent before sending marketing emails',
                        'label_ar': 'اشتراط الحصول على موافقة صريحة قبل إرسال رسائل التسويق',
                        'description': 'Correct: marketing to those who did not opt in has no valid basis without consent',
                    },
                    {
                        'id': 'claim_legitimate_interest',
                        'label': 'Rely on "legitimate interest" since they are past customers',
                        'label_ar': 'الاعتماد على "المصلحة المشروعة" لأنهم عملاء سابقون',
                        'description': 'Soft opt-out for similar products can sometimes apply, but needs a balancing test and opt-out clarity',
                    },
                    {
                        'id': 'claim_contract',
                        'label': 'Rely on "performance of contract" since they already bought something once',
                        'label_ar': 'الاعتماد على "تنفيذ العقد" لأنهم اشتروا من قبل',
                        'description': 'Marketing emails are not necessary to perform the original sales contract',
                    },
                ],
                'transitions': {
                    'require_consent': 'data_subject_request',
                    'claim_legitimate_interest': 'data_subject_request',
                    'claim_contract': 'data_subject_request',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'data_subject_request',
                'title': 'A Data Subject Access Request Arrives',
                'title_ar': 'وصول طلب صاحب البيانات للوصول إلى بياناته',
                'order': 2,
                'narrative_prompt': (
                    'A customer named Lena emails support: "Please send me all personal data you '
                    'hold on me, and delete my account." This is a combined Data Subject Access '
                    'Request (Article 15) and an erasure request (Article 17, "right to be '
                    'forgotten"). Your records show Lena has one completed order, an open invoice '
                    'with an outstanding balance, and marketing emails she never opted into (the '
                    'issue from the previous phase). The support agent forwards it to you asking '
                    'what to do and by when.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'full_erasure_now',
                        'label': 'Erase all her data immediately since she asked',
                        'label_ar': 'حذف جميع بياناتها فوراً لأنها طلبت ذلك',
                        'description': 'Too fast: the outstanding invoice creates a legal obligation to retain billing records',
                    },
                    {
                        'id': 'partial_erasure_explain',
                        'label': 'Erase marketing data now, explain that billing records must be retained for legal/tax reasons, and set a 30-day response deadline',
                        'label_ar': 'حذف بيانات التسويق فوراً وتوضيح أن سجلات الفواتير يجب الاحتفاظ بها لأسباب قانونية وضريبية مع تحديد موعد الرد خلال 30 يوماً',
                        'description': 'Correct: balances erasure rights against a legitimate retention obligation, respects the one-month response window',
                    },
                    {
                        'id': 'ignore_until_paid',
                        'label': 'Tell Lena the request will be processed only after her invoice is paid',
                        'label_ar': 'إخبار لينا بأن الطلب سيُعالج فقط بعد سداد الفاتورة',
                        'description': 'Conditioning a data-subject right on payment is not compliant',
                    },
                ],
                'transitions': {
                    'full_erasure_now': 'breach_notification',
                    'partial_erasure_explain': 'breach_notification',
                    'ignore_until_paid': 'breach_notification',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'breach_notification',
                'title': 'A Possible Personal Data Breach',
                'title_ar': 'اختراق محتمل للبيانات الشخصية',
                'order': 3,
                'narrative_prompt': (
                    'Two days later, engineering reports that a misconfigured storage bucket '
                    'exposed a CSV export containing 3,000 customers\' names, emails, and order '
                    'history to the public internet for approximately 6 hours before it was found '
                    'and secured. No payment card data was included. Under Article 33, you must '
                    'decide the notification path. The 72-hour clock started when engineering '
                    'confirmed the exposure to you, one hour ago.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'notify_authority_72h',
                        'label': 'Notify the supervisory authority within 72 hours and start impact assessment now',
                        'label_ar': 'إخطار الجهة الرقابية خلال 72 ساعة والبدء بتقييم الأثر فوراً',
                        'description': 'Correct baseline obligation under Article 33 once a risk to individuals exists',
                    },
                    {
                        'id': 'wait_for_certainty',
                        'label': 'Wait until you are 100% certain of the exact number of affected users before notifying',
                        'label_ar': 'الانتظار حتى التأكد الكامل من العدد الدقيق للمتأثرين قبل الإخطار',
                        'description': 'The clock starts at awareness of the breach, not at full certainty — this risks missing the deadline',
                    },
                    {
                        'id': 'notify_users_only',
                        'label': 'Only email the affected customers directly, skip the supervisory authority since no card data leaked',
                        'label_ar': 'إخطار العملاء المتأثرين مباشرة فقط دون الجهة الرقابية لعدم تسرب بيانات البطاقات',
                        'description': 'Names + emails + order history is still personal data creating risk — authority notification is still required',
                    },
                ],
                'transitions': {'default': 'compliance_report'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'compliance_report',
                'title': 'Board Compliance Report',
                'title_ar': 'تقرير الامتثال لمجلس الإدارة',
                'order': 4,
                'narrative_prompt': (
                    'It is time to summarize the quarter for the board: the consent banner was '
                    'fixed to require opt-in, the newsletter basis was corrected, Lena\'s request '
                    'was resolved with partial erasure, and the storage bucket breach was reported '
                    'to the supervisory authority within the deadline with no fine issued. '
                    'The board asks you to recommend the single highest-priority investment for '
                    'next quarter to reduce GDPR risk going forward.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'invest_dpia',
                        'label': 'Invest in a formal Data Protection Impact Assessment (DPIA) process for new features',
                        'label_ar': 'الاستثمار في عملية رسمية لتقييم أثر حماية البيانات (DPIA) للميزات الجديدة',
                        'description': 'Catches consent and lawful-basis problems before launch, not after',
                    },
                    {
                        'id': 'invest_access_controls',
                        'label': 'Invest in cloud storage access-control auditing to prevent misconfigurations',
                        'label_ar': 'الاستثمار في تدقيق ضوابط الوصول للتخزين السحابي لمنع الأخطاء في الإعدادات',
                        'description': 'Directly addresses the root cause of the breach this quarter',
                    },
                    {
                        'id': 'invest_training',
                        'label': 'Invest in company-wide GDPR awareness training for support and engineering staff',
                        'label_ar': 'الاستثمار في تدريب توعوي على اللائحة العامة لحماية البيانات لموظفي الدعم والهندسة',
                        'description': 'Builds broad organizational awareness so issues are caught earlier by everyone',
                    },
                ],
                'transitions': {},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── code-review-basics: Security Code Review Basics (beginner, 5 phases) ──

    def _code_review_basics_phases(self):
        return [
            {
                'phase_id': 'sqli_review',
                'title': 'Reviewing the Login Query',
                'title_ar': 'مراجعة استعلام تسجيل الدخول',
                'order': 0,
                'narrative_prompt': (
                    'You are a junior developer doing your first security-focused code review. '
                    'A teammate submitted this Python snippet for the login endpoint:\n\n'
                    'query = "SELECT * FROM users WHERE username = \'" + username + "\' AND password = \'" + password + "\'"\n'
                    'cursor.execute(query)\n\n'
                    'The pull request description says "Works great, tested locally with my own account." '
                    'What do you flag in your review comment?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'flag_sqli',
                        'label': 'Flag SQL injection — string-concatenated input directly into the query',
                        'label_ar': 'الإشارة إلى ثغرة حقن SQL — دمج المدخلات مباشرة داخل الاستعلام',
                        'description': 'Correct: an attacker could input \' OR \'1\'=\'1 to bypass authentication entirely',
                    },
                    {
                        'id': 'approve_it_works',
                        'label': 'Approve it since it passed local testing',
                        'label_ar': 'الموافقة عليه لأنه نجح في الاختبار المحلي',
                        'description': 'Working for a legitimate user does not mean it is safe from malicious input',
                    },
                    {
                        'id': 'ask_for_length_limit',
                        'label': 'Ask the developer to just add a maximum length check on the username field',
                        'label_ar': 'الطلب من المطور إضافة حد أقصى لطول اسم المستخدم فقط',
                        'description': 'A length limit does not stop injection payloads that fit within it',
                    },
                ],
                'transitions': {
                    'flag_sqli': 'fix_parameterization',
                    'approve_it_works': 'fix_parameterization',
                    'ask_for_length_limit': 'fix_parameterization',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'fix_parameterization',
                'title': 'Proposing the Fix',
                'title_ar': 'اقتراح الحل',
                'order': 1,
                'narrative_prompt': (
                    'The developer replies: "Okay, so how do I fix it? I could just strip out any '
                    'quote characters from the input before building the query string." '
                    'You need to steer them toward the correct, durable fix rather than a fragile '
                    'patch. What do you recommend?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'recommend_params',
                        'label': 'Recommend parameterized queries / prepared statements instead of string building',
                        'label_ar': 'التوصية باستخدام الاستعلامات المُعامَلة (Parameterized Queries) بدلاً من بناء النص',
                        'description': 'Correct: cursor.execute(query, (username, password)) lets the driver handle escaping safely',
                    },
                    {
                        'id': 'recommend_quote_stripping',
                        'label': 'Agree that stripping quote characters is a sufficient fix',
                        'label_ar': 'الموافقة على أن إزالة علامات التنصيص حل كافٍ',
                        'description': 'Blocklisting characters is fragile — other injection techniques (comments, encoding) can bypass it',
                    },
                    {
                        'id': 'recommend_hashing_only',
                        'label': 'Suggest hashing the password before comparison, leave the query as string-built',
                        'label_ar': 'اقتراح تجزئة كلمة المرور قبل المقارنة مع ترك بناء الاستعلام كما هو',
                        'description': 'Password hashing is good practice but does not fix the underlying injection in the username field',
                    },
                ],
                'transitions': {
                    'recommend_params': 'xss_review',
                    'recommend_quote_stripping': 'xss_review',
                    'recommend_hashing_only': 'xss_review',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'xss_review',
                'title': 'Reviewing the Comment Display',
                'title_ar': 'مراجعة عرض التعليقات',
                'order': 2,
                'narrative_prompt': (
                    'Next in the review queue: a comment-display feature. The frontend code renders '
                    'user-submitted comments like this:\n\n'
                    'element.innerHTML = "<div class=\'comment\'>" + userComment + "</div>";\n\n'
                    'The comment text comes straight from a form field with no processing. '
                    'A tester in the PR thread already tried typing a comment containing '
                    '<script>alert(1)</script> and it executed. What is your review verdict?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'flag_stored_xss',
                        'label': 'Flag this as stored XSS — untrusted input rendered as raw HTML',
                        'label_ar': 'الإشارة إلى ثغرة XSS مخزّنة — عرض مدخلات غير موثوقة كـ HTML خام',
                        'description': 'Correct: every future viewer of that comment executes the attacker\'s script',
                    },
                    {
                        'id': 'block_script_tag_only',
                        'label': 'Just block the literal string "<script>" before saving the comment',
                        'label_ar': 'حظر السلسلة النصية "<script>" فقط قبل حفظ التعليق',
                        'description': 'Trivially bypassed with event handlers like <img onerror=...> or different casing',
                    },
                    {
                        'id': 'dismiss_low_risk',
                        'label': 'Dismiss it as low risk since only logged-in users can post comments',
                        'label_ar': 'رفضه على أنه منخفض الخطورة لأن التعليق يتطلب تسجيل دخول',
                        'description': 'Any authenticated attacker (or a compromised account) can still target every other viewer',
                    },
                ],
                'transitions': {
                    'flag_stored_xss': 'fix_output_encoding',
                    'block_script_tag_only': 'fix_output_encoding',
                    'dismiss_low_risk': 'fix_output_encoding',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'fix_output_encoding',
                'title': 'Recommending the XSS Fix',
                'title_ar': 'التوصية بحل ثغرة XSS',
                'order': 3,
                'narrative_prompt': (
                    'The frontend developer asks what the right fix looks like, since "blocking bad '
                    'words" clearly did not work well in similar past cases. You need to give a '
                    'recommendation that generalizes, not one specific to this one attack string.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'recommend_text_content',
                        'label': 'Recommend using textContent (or an equivalent escaping API) instead of innerHTML for user data',
                        'label_ar': 'التوصية باستخدام textContent (أو ما يعادلها) بدلاً من innerHTML للبيانات المُدخلة من المستخدم',
                        'description': 'Correct: renders the text as plain text instead of parsing it as HTML/JS',
                    },
                    {
                        'id': 'recommend_bigger_blocklist',
                        'label': 'Recommend expanding the blocklist to cover more known attack patterns',
                        'label_ar': 'التوصية بتوسيع قائمة الحظر لتشمل أنماط هجوم معروفة أخرى',
                        'description': 'Blocklists are inherently incomplete against a creative attacker',
                    },
                    {
                        'id': 'recommend_csp_only',
                        'label': 'Recommend relying solely on a Content-Security-Policy header, no code change',
                        'label_ar': 'التوصية بالاعتماد فقط على رأس سياسة أمان المحتوى (CSP) دون تعديل الكود',
                        'description': 'CSP is a valuable defense-in-depth layer but should not replace fixing the actual rendering bug',
                    },
                ],
                'transitions': {'default': 'deserialization_review'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'deserialization_review',
                'title': 'The File Upload Feature',
                'title_ar': 'ميزة رفع الملفات',
                'order': 4,
                'narrative_prompt': (
                    'Final item in today\'s queue: a new "import settings" feature that lets users '
                    'upload a file, then does:\n\n'
                    'settings = pickle.loads(uploaded_file_bytes)\n\n'
                    'to restore their preferences object. You recall that Python\'s pickle format '
                    'can execute arbitrary code during deserialization if the data is crafted by an '
                    'attacker. Summarize your final recommendation for today\'s review session, '
                    'covering this insecure-deserialization issue.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'recommend_safe_format',
                        'label': 'Recommend switching to a safe data format like JSON with schema validation, never pickle on untrusted input',
                        'label_ar': 'التوصية بالتحول إلى صيغة بيانات آمنة مثل JSON مع التحقق من المخطط، وعدم استخدام pickle مع مدخلات غير موثوقة',
                        'description': 'Correct: JSON cannot execute code during parsing, and schema validation rejects unexpected structures',
                    },
                    {
                        'id': 'trust_file_extension',
                        'label': 'Accept the risk since the upload dialog only allows files ending in .settings',
                        'label_ar': 'قبول الخطر لأن نافذة الرفع تسمح فقط بالملفات التي تنتهي بامتداد .settings',
                        'description': 'A file extension is just a name — an attacker can trivially rename a malicious payload',
                    },
                    {
                        'id': 'sandbox_pickle',
                        'label': 'Keep pickle.loads but run it inside a try/except block to "contain" errors',
                        'label_ar': 'الاستمرار في استخدام pickle.loads مع وضعه داخل try/except لـ"احتواء" الأخطاء',
                        'description': 'Exception handling does not stop malicious code from executing during deserialization itself',
                    },
                ],
                'transitions': {},
                'max_phase_score': 10,
                'is_terminal': True,
            },
        ]

    # ── indicator-analysis: Threat Indicator Analysis (beginner, 5 phases) ──

    def _indicator_analysis_phases(self):
        return [
            {
                'phase_id': 'siem_alert_intake',
                'title': 'A SIEM Alert Lands in Your Queue',
                'title_ar': 'وصول تنبيه من نظام SIEM إلى قائمتك',
                'order': 0,
                'narrative_prompt': (
                    'You are a Tier-1 SOC analyst. A SIEM alert fires: "Outbound connection from '
                    'workstation FIN-WKS-14 to external IP 45.155.204.55 on port 443, repeated every '
                    '60 seconds." The alert has no severity tag yet — that is your job to assess. '
                    'You have access to a threat intel lookup, internal asset inventory, and network '
                    'flow logs. What is your first step?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'check_ip_reputation',
                        'label': 'Look up the IP address 45.155.204.55 in threat intelligence feeds',
                        'label_ar': 'البحث عن عنوان IP 45.155.204.55 في مصادر معلومات التهديدات',
                        'description': 'Reputation data can quickly tell you if this IP is a known malicious host',
                    },
                    {
                        'id': 'check_asset_owner',
                        'label': 'Check who owns FIN-WKS-14 and what it normally does',
                        'label_ar': 'التحقق من مالك الجهاز FIN-WKS-14 ووظيفته الطبيعية',
                        'description': 'Context on the source asset helps you judge whether this traffic is expected',
                    },
                    {
                        'id': 'close_as_noise',
                        'label': 'Close the alert — regular 60-second HTTPS connections are probably just an app heartbeat',
                        'label_ar': 'إغلاق التنبيه لأن الاتصالات المتكررة كل 60 ثانية عبر HTTPS ربما نبضات تطبيق عادية',
                        'description': 'Assuming benign without checking anything skips the investigation entirely — risky as a first move',
                    },
                ],
                'transitions': {
                    'check_ip_reputation': 'hash_correlation',
                    'check_asset_owner': 'hash_correlation',
                    'close_as_noise': 'hash_correlation',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'hash_correlation',
                'title': 'Correlating a File Hash',
                'title_ar': 'ربط تجزئة الملف بالمعلومات',
                'order': 1,
                'narrative_prompt': (
                    'The IP lookup shows 45.155.204.55 is flagged by two threat feeds as associated '
                    'with a commodity information-stealer\'s C2 infrastructure, first reported 9 days '
                    'ago. FIN-WKS-14 belongs to an accounts-payable clerk. EDR logs show a file '
                    'named invoice_scan_0847.pdf.exe was executed 15 minutes before the first '
                    'outbound connection, with SHA-256 hash 9f86d0818... You look it up. What matters '
                    'most in deciding your next step?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'hash_matches_known_malware',
                        'label': 'The hash matches a known malware sample in VirusTotal with 40+ vendor detections — treat as confirmed compromise',
                        'label_ar': 'التجزئة مطابقة لعينة برمجية خبيثة معروفة في VirusTotal برصد أكثر من 40 محرك حماية — التعامل معها كاختراق مؤكد',
                        'description': 'Correct: a double extension (.pdf.exe) plus a matching known-bad hash plus C2-flagged destination is strong, converging evidence',
                    },
                    {
                        'id': 'hash_unknown_wait',
                        'label': 'The hash is not in any feed yet, so wait for more feeds to update before acting',
                        'label_ar': 'التجزئة غير موجودة في أي مصدر بعد، فالانتظار حتى تحديث المزيد من المصادر قبل التصرف',
                        'description': 'A hash with no hits could mean either benign or brand-new malware — the other indicators here already justify acting now',
                    },
                    {
                        'id': 'filename_alone_enough',
                        'label': 'The filename "invoice_scan" alone is proof enough of phishing, no need to check the hash',
                        'label_ar': 'اسم الملف "invoice_scan" وحده دليل كافٍ على التصيد، لا حاجة لفحص التجزئة',
                        'description': 'The filename is suggestive but the hash and C2 correlation are what make this conclusive',
                    },
                ],
                'transitions': {
                    'hash_matches_known_malware': 'domain_pivot',
                    'hash_unknown_wait': 'domain_pivot',
                    'filename_alone_enough': 'domain_pivot',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'domain_pivot',
                'title': 'Pivoting on Related Domains',
                'title_ar': 'التوسع في البحث عبر النطاقات المرتبطة',
                'order': 2,
                'narrative_prompt': (
                    'You now treat FIN-WKS-14 as compromised. To scope the incident, you pivot: '
                    'passive DNS shows 45.155.204.55 has hosted three domains in the last month — '
                    'invoice-verify-secure[.]net, hr-portal-update[.]com, and a legitimate CDN domain '
                    'that briefly shared the same IP during a hosting migration (per the CDN\'s own '
                    'status page). You must decide which domains to add to your blocklist and hunt '
                    'for across the environment.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'block_the_two_malicious',
                        'label': 'Add invoice-verify-secure[.]net and hr-portal-update[.]com to the blocklist and hunt for any host contacting them; exclude the CDN domain',
                        'label_ar': 'إضافة النطاقين المشبوهين للحظر والبحث عن أي جهاز اتصل بهما، مع استثناء نطاق شبكة توزيع المحتوى',
                        'description': 'Correct: the shared-IP CDN domain is explained by a documented, unrelated hosting event — blocking it risks breaking legitimate traffic for no security benefit',
                    },
                    {
                        'id': 'block_all_three',
                        'label': 'Block all three domains including the CDN one, since they all touched the same IP',
                        'label_ar': 'حظر النطاقات الثلاثة جميعها بما فيها نطاق شبكة توزيع المحتوى لأنها شاركت نفس العنوان',
                        'description': 'Shared IP hosting is common and does not by itself make a domain malicious — this could disrupt unrelated legitimate services',
                    },
                    {
                        'id': 'block_none_uncertain',
                        'label': 'Do not block anything yet — passive DNS data could be stale or wrong',
                        'label_ar': 'عدم حظر أي شيء بعد لأن بيانات DNS السلبية قد تكون قديمة أو غير دقيقة',
                        'description': 'The two non-CDN domains fit the same C2 pattern already confirmed — waiting leaves the environment exposed unnecessarily',
                    },
                ],
                'transitions': {
                    'block_the_two_malicious': 'scope_assessment',
                    'block_all_three': 'scope_assessment',
                    'block_none_uncertain': 'scope_assessment',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'scope_assessment',
                'title': 'Scoping the Incident',
                'title_ar': 'تحديد نطاق الحادثة',
                'order': 3,
                'narrative_prompt': (
                    'Hunting across the environment for the confirmed-malicious indicators (the hash, '
                    'the two C2 domains, and the IP) turns up matches on two additional machines '
                    'besides FIN-WKS-14: a second accounts-payable workstation, and — concerningly — '
                    'one match on a shared file server. You must write the scope summary for the '
                    'incident ticket. What do you report as in-scope?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'report_all_iocs',
                        'label': 'Report all 3 machines as in-scope based on the matched IOCs, and recommend isolating them pending forensics',
                        'label_ar': 'إدراج جميع الأجهزة الثلاثة كضمن نطاق الحادثة بناءً على مؤشرات الاختراق المتطابقة، والتوصية بعزلها لحين التحقيق الجنائي',
                        'description': 'Correct: every machine that matched a confirmed indicator belongs in scope, and the file server match especially warrants urgent isolation given broader access',
                    },
                    {
                        'id': 'report_only_original',
                        'label': 'Report only FIN-WKS-14 as in-scope since that is where the alert originated',
                        'label_ar': 'إدراج FIN-WKS-14 فقط كضمن النطاق لأنه مصدر التنبيه الأصلي',
                        'description': 'Ignoring the other IOC matches would understate the incident and leave active compromises unaddressed',
                    },
                    {
                        'id': 'exclude_file_server',
                        'label': 'Exclude the file server from scope since servers are usually more hardened than workstations',
                        'label_ar': 'استثناء خادم الملفات من النطاق لأن الخوادم عادة أكثر تحصيناً من محطات العمل',
                        'description': 'An IOC match is an IOC match regardless of assumed hardening — this reasoning is not evidence-based',
                    },
                ],
                'transitions': {'default': 'briefing_writeup'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'briefing_writeup',
                'title': 'Writing the Escalation Briefing',
                'title_ar': 'كتابة إحاطة التصعيد',
                'order': 4,
                'narrative_prompt': (
                    'You now escalate to the incident response team lead. Your briefing must be '
                    'clear and prioritized. Summarize what matters most: 3 machines compromised by a '
                    'commodity info-stealer via a disguised executable, C2 confirmed on 45.155.204.55 '
                    'and two related domains, one affected machine is a shared file server. '
                    'What single recommendation do you lead with?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'lead_with_isolation',
                        'label': 'Lead with: isolate all 3 machines now, especially the file server, before further data exposure',
                        'label_ar': 'البدء بالتوصية: عزل الأجهزة الثلاثة فوراً وخاصة خادم الملفات لمنع مزيد من كشف البيانات',
                        'description': 'Correct: containment of the highest-risk asset (shared file server) is the most time-sensitive action',
                    },
                    {
                        'id': 'lead_with_root_cause',
                        'label': 'Lead with: investigate how the disguised executable bypassed email filtering, isolation can wait for the full report',
                        'label_ar': 'البدء بالتوصية: التحقيق في كيفية تجاوز الملف التنفيذي المُقنّع لفلترة البريد، مع تأجيل العزل حتى التقرير الكامل',
                        'description': 'Root-cause analysis matters but delaying containment on a live compromise touching a file server increases risk',
                    },
                    {
                        'id': 'lead_with_user_blame',
                        'label': 'Lead with: recommend disciplinary action against the accounts-payable clerk who opened the file',
                        'label_ar': 'البدء بالتوصية: اتخاذ إجراء تأديبي بحق موظف الحسابات الذي فتح الملف',
                        'description': 'A blame-first framing does not address the active technical risk and is not the priority for this briefing',
                    },
                ],
                'transitions': {},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── vuln-scanning: Vulnerability Scanning (beginner, 5 phases) ──

    def _vuln_scanning_phases(self):
        return [
            {
                'phase_id': 'scan_results_intake',
                'title': 'The Scanner Report Lands',
                'title_ar': 'استلام تقرير الماسح الأمني',
                'order': 0,
                'narrative_prompt': (
                    'You are a junior security analyst reviewing this week\'s automated vulnerability '
                    'scan of the company\'s public-facing web servers. The scanner reports 3 findings: '
                    '(1) CVE-2023-XXXX, CVSS 9.8 Critical, remote code execution in an outdated web '
                    'server module, internet-facing. '
                    '(2) CVE-2022-YYYY, CVSS 5.3 Medium, information disclosure via verbose error '
                    'pages, internet-facing. '
                    '(3) CVE-2021-ZZZZ, CVSS 7.5 High, denial-of-service flaw in a library used only '
                    'on an internal reporting server with no external access. '
                    'You have limited time before your first triage meeting. Where do you focus?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'focus_critical_rce',
                        'label': 'Focus first on the CVSS 9.8 RCE finding — critical severity and internet-facing',
                        'label_ar': 'التركيز أولاً على ثغرة تنفيذ الكود عن بُعد بدرجة 9.8 — حرجة ومكشوفة على الإنترنت',
                        'description': 'Correct: highest severity combined with the largest attack surface (internet-facing) is the clear priority',
                    },
                    {
                        'id': 'focus_high_score_only',
                        'label': 'Focus on the CVSS 7.5 High finding since 7.5 is close to 9.8 and it sounds important',
                        'label_ar': 'التركيز على الثغرة بدرجة 7.5 لأنها قريبة من 9.8 وتبدو مهمة',
                        'description': 'Raw score alone is misleading here — this flaw sits on an internal-only server, reducing real-world exploitability',
                    },
                    {
                        'id': 'fix_all_equally',
                        'label': 'Treat all three findings as equal priority and start with whichever is fastest to patch',
                        'label_ar': 'التعامل مع الثغرات الثلاث بأولوية متساوية والبدء بالأسرع في الترقيع',
                        'description': 'Treating a critical internet-facing RCE the same as a medium info-disclosure issue misallocates urgent attention',
                    },
                ],
                'transitions': {
                    'focus_critical_rce': 'exploitability_context',
                    'focus_high_score_only': 'exploitability_context',
                    'fix_all_equally': 'exploitability_context',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'exploitability_context',
                'title': 'Adding Exploitability Context',
                'title_ar': 'إضافة سياق قابلية الاستغلال',
                'order': 1,
                'narrative_prompt': (
                    'Before the meeting, you check further context on the critical RCE finding: '
                    'a public proof-of-concept exploit has been available for 2 weeks, and the '
                    'vendor\'s advisory confirms it is being actively exploited in the wild against '
                    'unpatched instances ("KEV" — known exploited vulnerability). The affected '
                    'server hosts the customer-facing order portal. How does this change your '
                    'framing for the triage meeting?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'escalate_to_emergency',
                        'label': 'Escalate this to an emergency out-of-cycle patch, not the normal weekly patch window',
                        'label_ar': 'تصعيد الأمر إلى ترقيع طارئ خارج الجدول الأسبوعي المعتاد',
                        'description': 'Correct: active in-the-wild exploitation of a critical, internet-facing RCE on a customer-facing system warrants immediate action, not routine scheduling',
                    },
                    {
                        'id': 'schedule_normal_cycle',
                        'label': 'Add it to the regular monthly patch cycle since it was already flagged as critical',
                        'label_ar': 'إضافته إلى دورة الترقيع الشهرية المعتادة لأنه مصنف بالفعل كحرج',
                        'description': 'Active exploitation in the wild means waiting for the normal cycle leaves a real, current attack window open',
                    },
                    {
                        'id': 'downplay_poc_only',
                        'label': 'Note that a PoC existing does not mean it is truly dangerous, so keep normal priority',
                        'label_ar': 'الإشارة إلى أن وجود إثبات مفهوم للاستغلال لا يعني خطورة حقيقية، والاحتفاظ بالأولوية العادية',
                        'description': 'This finding is confirmed as actively exploited (KEV status), not just theoretically exploitable — that is a stronger signal than a PoC alone',
                    },
                ],
                'transitions': {
                    'escalate_to_emergency': 'compensating_controls',
                    'schedule_normal_cycle': 'compensating_controls',
                    'downplay_poc_only': 'compensating_controls',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'compensating_controls',
                'title': 'The Patch Needs Testing First',
                'title_ar': 'الترقيع يحتاج إلى اختبار أولاً',
                'order': 2,
                'narrative_prompt': (
                    'The emergency patch is approved, but the platform team says it needs 48 hours '
                    'to test the patch in staging first — the order portal cannot risk an untested '
                    'change breaking checkout during business hours. Meanwhile the vulnerability '
                    'remains exploitable. You are asked to recommend an interim compensating control '
                    'for those 48 hours.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'waf_rule',
                        'label': 'Deploy a targeted WAF rule to block the known exploit pattern for the affected module',
                        'label_ar': 'نشر قاعدة على جدار حماية التطبيقات لحظر نمط الاستغلال المعروف للوحدة المتأثرة',
                        'description': 'Correct: a targeted virtual patch reduces exposure immediately without touching the untested application code',
                    },
                    {
                        'id': 'take_portal_offline',
                        'label': 'Take the entire order portal offline until the patch is ready',
                        'label_ar': 'إيقاف بوابة الطلبات بالكامل حتى جاهزية الترقيع',
                        'description': 'Disproportionate — a targeted control can mitigate the specific exploit path without sacrificing all revenue and customer access',
                    },
                    {
                        'id': 'do_nothing_wait',
                        'label': 'Accept the risk and simply wait the 48 hours since the patch is already scheduled',
                        'label_ar': 'قبول الخطر والانتظار 48 ساعة فقط لأن الترقيع مجدول بالفعل',
                        'description': 'Leaving a known, actively-exploited RCE fully exposed for 48 hours when a mitigation is available is avoidable risk',
                    },
                ],
                'transitions': {
                    'waf_rule': 'remediation_verification',
                    'take_portal_offline': 'remediation_verification',
                    'do_nothing_wait': 'remediation_verification',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'remediation_verification',
                'title': 'Verifying the Fix',
                'title_ar': 'التحقق من فعالية الإصلاح',
                'order': 3,
                'narrative_prompt': (
                    'The patch is deployed to production after successful staging tests. The '
                    'platform team marks the ticket "Resolved" and moves on. Before you close the '
                    'finding in the vulnerability management system, what should you do?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'rescan_to_confirm',
                        'label': 'Re-run the vulnerability scanner against the patched server to confirm the finding no longer triggers',
                        'label_ar': 'إعادة تشغيل الماسح الأمني على الخادم المُرقّع للتأكد من عدم ظهور الثغرة مجدداً',
                        'description': 'Correct: verification closes the loop — "patched" per the ticket is not the same as "confirmed fixed" per evidence',
                    },
                    {
                        'id': 'trust_ticket_status',
                        'label': 'Trust the platform team\'s "Resolved" status and close the finding immediately',
                        'label_ar': 'الوثوق بحالة "تم الحل" من فريق المنصة وإغلاق الثغرة فوراً',
                        'description': 'Patches can fail to apply correctly, target the wrong instance, or miss a load-balanced node — verification catches this',
                    },
                    {
                        'id': 'remove_waf_only',
                        'label': 'Just remove the temporary WAF rule and consider the job done without rescanning',
                        'label_ar': 'إزالة قاعدة جدار الحماية المؤقتة فقط واعتبار المهمة منتهية دون إعادة الفحص',
                        'description': 'Removing the compensating control without confirming the real fix works first could reopen the exposure window',
                    },
                ],
                'transitions': {'default': 'remediation_report'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'remediation_report',
                'title': 'Writing the Remediation Report',
                'title_ar': 'كتابة تقرير المعالجة',
                'order': 4,
                'narrative_prompt': (
                    'The rescan confirms the critical RCE finding is resolved. The medium '
                    'info-disclosure and internal-only high-severity DoS findings are still open, '
                    'scheduled for the normal patch cycle. You write the weekly vulnerability '
                    'management report for your manager. What is the key lesson you highlight for '
                    'improving the process going forward?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'recommend_kev_process',
                        'label': 'Recommend formally cross-checking new findings against the known-exploited-vulnerabilities (KEV) list to drive prioritization, not CVSS score alone',
                        'label_ar': 'التوصية بمراجعة النتائج الجديدة بشكل رسمي مقابل قائمة الثغرات المستغلة فعلياً (KEV) لتحديد الأولوية، وعدم الاعتماد على درجة CVSS فقط',
                        'description': 'Directly captures the core lesson: exploitability and exposure context, not raw score, drove the correct prioritization this week',
                    },
                    {
                        'id': 'recommend_faster_scanning',
                        'label': 'Recommend simply running the vulnerability scanner more frequently',
                        'label_ar': 'التوصية بزيادة وتيرة تشغيل الماسح الأمني فقط',
                        'description': 'More frequent scanning would not have changed how these three specific findings were triaged',
                    },
                    {
                        'id': 'recommend_patch_everything_immediately',
                        'label': 'Recommend that all future findings, regardless of score, be patched within 24 hours',
                        'label_ar': 'التوصية بترقيع جميع النتائج المستقبلية خلال 24 ساعة بغض النظر عن درجتها',
                        'description': 'A blanket rule ignores context and would burn out the team on low-risk findings like the internal-only DoS flaw',
                    },
                ],
                'transitions': {},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]
