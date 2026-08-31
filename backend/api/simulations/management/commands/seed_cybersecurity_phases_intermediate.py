"""
Seed guided-mode phases for INTERMEDIATE Cybersecurity simulation templates.

Adds 5 playable phases per template for 4 Cybersecurity simulations:
Behavioral Threat Hunting, Malware Analysis, SOC 2 Audit Preparation,
and Security Architecture Review.
Uses input_mode='choices' only (the only mode reliably rendered
by the frontend guided player).
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for INTERMEDIATE Cybersecurity simulation templates (4 templates)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run', action='store_true',
            help='Show what would be created without saving',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0

        templates_phases = {
            'behavioral-analysis': self._behavioral_analysis_phases(),
            'malware-analysis': self._malware_analysis_phases(),
            'soc2-audit': self._soc2_audit_phases(),
            'arch-review': self._arch_review_phases(),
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

    # ── behavioral-analysis: Behavioral Threat Hunting (intermediate, 5 phases) ──

    def _behavioral_analysis_phases(self):
        return [
            {
                'phase_id': 'baseline_review',
                'title': 'UEBA Baseline Review',
                'title_ar': 'مراجعة خط الأساس السلوكي',
                'order': 0,
                'narrative_prompt': (
                    'You are a threat hunter reviewing your UEBA (User and Entity Behavior Analytics) '
                    'dashboard for a logistics company with 3,000 employees. The system flags an anomaly '
                    'score of 92/100 for the account "m.hassan" (senior finance controller): a login from '
                    'Cairo at 09:14, followed by a login from Warsaw at 09:41 — physically impossible travel '
                    'time. The Warsaw session immediately queried the vendor-payments database, which this '
                    'account has not touched in 6 months. MFA was satisfied on both logins (push approval). '
                    'The dashboard offers several ways to start the hunt.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'pull_travel_history',
                        'label': 'Pull the account\'s login/geolocation history for the last 90 days',
                        'label_ar': 'سحب سجل تسجيل الدخول والموقع الجغرافي للحساب لآخر 90 يوماً',
                        'description': 'Establishes whether this is a genuine baseline deviation or a recurring pattern',
                    },
                    {
                        'id': 'check_mfa_fatigue',
                        'label': 'Check for MFA push-notification spam preceding the Warsaw login',
                        'label_ar': 'فحص وجود إرسال متكرر لإشعارات المصادقة الثنائية قبل تسجيل وارسو',
                        'description': 'Push approval does not mean the user approved knowingly — could be MFA fatigue',
                    },
                    {
                        'id': 'contact_user_directly',
                        'label': 'Call the employee directly to ask if they traveled or approved a login',
                        'label_ar': 'الاتصال بالموظف مباشرة للسؤال عن السفر أو الموافقة على الدخول',
                        'description': 'Fast ground truth, but risks tipping off an insider if the account is complicit',
                    },
                ],
                'transitions': {
                    'pull_travel_history': 'session_correlation',
                    'check_mfa_fatigue': 'session_correlation',
                    'contact_user_directly': 'session_correlation',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'session_correlation',
                'title': 'Session & Device Correlation',
                'title_ar': 'ربط الجلسات والأجهزة',
                'order': 1,
                'narrative_prompt': (
                    'Findings so far: the account has never logged in from outside Egypt in 90 days. '
                    'The Warsaw login used a new, never-seen device fingerprint and a residential VPN exit node. '
                    'You also find three MFA push notifications were sent and denied by the real user at 09:38, '
                    'followed by one approved at 09:41 — classic MFA fatigue. The Cairo session from 09:14 is '
                    'still active in parallel with the Warsaw session (concurrent sessions from two countries). '
                    'You must decide the next correlation step before recommending containment.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'correlate_endpoint_edr',
                        'label': 'Correlate with EDR telemetry on the user\'s registered laptop',
                        'label_ar': 'الربط مع بيانات نقطة النهاية على حاسوب المستخدم المسجل',
                        'description': 'Checks whether the Cairo session/device itself shows signs of compromise (e.g. token theft)',
                    },
                    {
                        'id': 'check_conditional_access_logs',
                        'label': 'Review conditional access / identity provider logs for the token issuance chain',
                        'label_ar': 'مراجعة سجلات الوصول الشرطي ومزود الهوية لسلسلة إصدار الرمز',
                        'description': 'Determines if this is session-token replay rather than a fresh credential compromise',
                    },
                    {
                        'id': 'escalate_now',
                        'label': 'Skip further correlation and escalate to IR immediately given the MFA fatigue pattern',
                        'label_ar': 'التصعيد الفوري لفريق الاستجابة للحوادث دون مزيد من الربط',
                        'description': 'Fast but may under-scope the incident — you might miss how the attacker got in',
                    },
                ],
                'transitions': {
                    'correlate_endpoint_edr': 'privilege_check',
                    'check_conditional_access_logs': 'privilege_check',
                    'escalate_now': 'privilege_check',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'privilege_check',
                'title': 'Privilege Escalation Signal',
                'title_ar': 'مؤشر تصعيد الصلاحيات',
                'order': 2,
                'narrative_prompt': (
                    'Correlation confirms adversary-in-the-middle token theft via a phishing page that relayed '
                    'the real MFA session cookie. Thirty minutes after the Warsaw login, the UEBA engine flags a '
                    'second anomaly: "m.hassan" — a finance controller with no prior admin activity — was added '
                    'to the "Payments-Approvers" security group, then attempted to add a new external bank '
                    'account to a supplier record worth $340,000. This is a strong privilege-escalation-for-fraud '
                    'signal. The approval workflow for the new bank account is still pending a second approver.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'kill_session_revoke_tokens',
                        'label': 'Kill all active sessions and revoke refresh tokens for the account right now',
                        'label_ar': 'إنهاء جميع الجلسات النشطة وإلغاء رموز التحديث للحساب فوراً',
                        'description': 'Stops the attacker mid-action but may alert them to switch tactics or accounts',
                    },
                    {
                        'id': 'block_pending_approval',
                        'label': 'Block the pending bank-account-change approval and freeze the group membership',
                        'label_ar': 'حظر اعتماد تغيير الحساب البنكي المعلق وتجميد عضوية المجموعة',
                        'description': 'Stops the fraud outcome while leaving the session alive to gather more intel',
                    },
                    {
                        'id': 'silent_monitor_group',
                        'label': 'Leave everything as-is and silently monitor to identify all attacker actions first',
                        'label_ar': 'ترك كل شيء كما هو ومراقبة صامتة لتحديد جميع تصرفات المهاجم أولاً',
                        'description': 'Maximizes intelligence but risks the fraudulent transfer completing if a second approver is compromised too',
                    },
                ],
                'transitions': {
                    'kill_session_revoke_tokens': 'scope_the_blast_radius',
                    'block_pending_approval': 'scope_the_blast_radius',
                    'silent_monitor_group': 'scope_the_blast_radius',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'scope_the_blast_radius',
                'title': 'Scoping the Blast Radius',
                'title_ar': 'تحديد نطاق التأثير',
                'order': 3,
                'narrative_prompt': (
                    'The immediate fraud attempt is neutralized. Now you must scope how far this goes. '
                    'UEBA shows the same phishing-relay infrastructure touched 4 other employee accounts in the '
                    'past week, though only "m.hassan" shows the impossible-travel + privilege-escalation pattern. '
                    'One of the other 4 is a domain admin account that logged in from an unfamiliar ASN two days '
                    'ago but with no follow-on anomalous behavior yet — it may be dormant, compromised-and-waiting, '
                    'or a false positive from a legitimate remote-work trip. Decide how to scope the hunt.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'full_ioc_sweep',
                        'label': 'Run an enterprise-wide IOC sweep for the phishing infrastructure and relay pattern',
                        'label_ar': 'إجراء مسح شامل على مستوى المؤسسة لمؤشرات الاختراق ونمط الترحيل',
                        'description': 'Broadest coverage — confirms whether the campaign is wider than 5 accounts',
                    },
                    {
                        'id': 'prioritize_admin_account',
                        'label': 'Prioritize deep investigation of the domain admin account before anything else',
                        'label_ar': 'إعطاء الأولوية للتحقيق العميق في حساب مدير النطاق قبل أي شيء آخر',
                        'description': 'Highest-value target if compromised — but delays coverage of the other 3',
                    },
                    {
                        'id': 'reset_all_five_first',
                        'label': 'Force credential reset and re-enroll MFA for all 5 touched accounts immediately',
                        'label_ar': 'إعادة تعيين بيانات الاعتماد وتسجيل المصادقة الثنائية لجميع الحسابات الخمسة فوراً',
                        'description': 'Removes attacker access broadly but may not reveal what already happened',
                    },
                ],
                'transitions': {'default': 'hunt_debrief'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'hunt_debrief',
                'title': 'Hunt Debrief & Detection Tuning',
                'title_ar': 'إحاطة ما بعد الصيد وضبط الكشف',
                'order': 4,
                'narrative_prompt': (
                    'The hunt concludes: the fraud was stopped before funds moved, the domain admin account is '
                    'confirmed clean (legitimate travel), and the phishing-relay campaign is contained to 2 of '
                    'the 5 flagged accounts. Total dwell time from initial phish to detection: 41 minutes — caught '
                    'because UEBA flagged impossible travel, not because a human noticed. Leadership asks for your '
                    'top recommendation to prevent recurrence and speed up detection-to-response time further.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'phishing_resistant_mfa',
                        'label': 'Recommend migrating high-risk roles to phishing-resistant MFA (FIDO2/passkeys)',
                        'label_ar': 'التوصية بترحيل الأدوار الحساسة إلى مصادقة مقاومة للتصيد (FIDO2)',
                        'description': 'Directly closes the token-relay vector that enabled this incident',
                    },
                    {
                        'id': 'automate_impossible_travel_response',
                        'label': 'Recommend auto-suspend playbook: impossible travel + new device triggers automatic session kill',
                        'label_ar': 'التوصية بأتمتة الاستجابة: السفر المستحيل مع جهاز جديد يوقف الجلسة تلقائياً',
                        'description': 'Cuts response time from 41 minutes to seconds for this exact pattern',
                    },
                    {
                        'id': 'tighten_group_change_approval',
                        'label': 'Recommend requiring a second human approval for any privileged group membership change',
                        'label_ar': 'التوصية بإلزامية موافقة إنسانية ثانية لأي تغيير في عضوية مجموعة صلاحيات',
                        'description': 'Adds friction specifically at the privilege-escalation step the attacker exploited',
                    },
                ],
                'transitions': {},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── malware-analysis: Malware Analysis (intermediate, 5 phases) ──

    def _malware_analysis_phases(self):
        return [
            {
                'phase_id': 'triage_and_hashing',
                'title': 'Sample Triage & Static Fingerprinting',
                'title_ar': 'الفحص الأولي وأخذ البصمة الثابتة',
                'order': 0,
                'narrative_prompt': (
                    'A user reports their workstation "acting weird" after opening an invoice attachment named '
                    '"Invoice_4471.exe" disguised with a PDF icon. You have the file isolated in your malware lab '
                    '(air-gapped VM, no internet). File details: 2.1 MB PE32 executable, compiled timestamp claims '
                    '2011 (suspicious — likely spoofed), and the import table shows CreateRemoteThread, '
                    'VirtualAllocEx, and WinHttpOpen. Entropy analysis shows one section at 7.9/8.0 — consistent '
                    'with packing or encryption. You need to decide your first static analysis step.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'hash_and_check_intel',
                        'label': 'Compute SHA-256/imphash and check against your offline threat-intel feed',
                        'label_ar': 'حساب بصمة SHA-256 ومطابقتها مع قاعدة معلومات التهديدات دون اتصال',
                        'description': 'Fast — may instantly identify a known family, but a novel/repacked sample will miss',
                    },
                    {
                        'id': 'strings_analysis',
                        'label': 'Run a strings analysis looking for URLs, mutexes, or debug paths',
                        'label_ar': 'إجراء تحليل السلاسل النصية للبحث عن روابط أو معرفات تزامن أو مسارات تصحيح',
                        'description': 'High packing entropy means most strings are likely encrypted/hidden — limited yield expected',
                    },
                    {
                        'id': 'unpack_first',
                        'label': 'Attempt to identify and unpack the packer before further static analysis',
                        'label_ar': 'محاولة تحديد وفك حزم البرنامج الضاغط قبل أي تحليل ثابت آخر',
                        'description': 'Unlocks real code/strings for analysis but takes longer and risks a packer-detection false step',
                    },
                ],
                'transitions': {
                    'hash_and_check_intel': 'behavioral_sandbox',
                    'strings_analysis': 'behavioral_sandbox',
                    'unpack_first': 'behavioral_sandbox',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'behavioral_sandbox',
                'title': 'Dynamic Detonation in Sandbox',
                'title_ar': 'التشغيل الديناميكي في بيئة معزولة',
                'order': 1,
                'narrative_prompt': (
                    'Static analysis found no useful threat-intel hit and confirmed the sample is UPX-packed with '
                    'a modified header (anti-unpacking trick). You decide to detonate it in your monitored sandbox '
                    '(simulated internet — INetSim). Behavior observed: it drops a copy of itself into '
                    '%APPDATA%\\Microsoft\\Windows\\svchost_update.exe, creates a scheduled task for persistence, '
                    'and injects into explorer.exe via CreateRemoteThread. It then attempts an HTTPS callback to '
                    '185.220.xx.xx, but your sandbox\'s fake internet just returns generic 200 OK responses. '
                    'You need real C2 traffic to understand its actual behavior.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'controlled_live_internet',
                        'label': 'Re-detonate with tightly firewalled, monitored live internet access (egress-only to the C2 IP)',
                        'label_ar': 'إعادة التشغيل مع اتصال إنترنت حقيقي مقيد ومراقب موجه فقط لعنوان القيادة والتحكم',
                        'description': 'Reveals real C2 protocol/behavior but carries risk if the sample has secondary payloads or worming behavior',
                    },
                    {
                        'id': 'decrypt_injected_memory',
                        'label': 'Dump and analyze the memory of the injected explorer.exe process instead',
                        'label_ar': 'استخراج وتحليل ذاكرة عملية explorer.exe المحقونة بدلاً من ذلك',
                        'description': 'Safer, no real network risk — may reveal the unpacked payload and C2 protocol logic statically',
                    },
                    {
                        'id': 'proceed_with_persistence_focus',
                        'label': 'Skip network analysis for now and focus on fully documenting the persistence mechanism',
                        'label_ar': 'تجاوز تحليل الشبكة حالياً والتركيز على توثيق آلية الثبات بالكامل',
                        'description': 'Produces solid IOCs for defenders quickly but leaves the C2/exfiltration capability unknown',
                    },
                ],
                'transitions': {
                    'controlled_live_internet': 'code_level_reversing',
                    'decrypt_injected_memory': 'code_level_reversing',
                    'proceed_with_persistence_focus': 'code_level_reversing',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'code_level_reversing',
                'title': 'Disassembly & Capability Analysis',
                'title_ar': 'التفكيك وتحليل القدرات',
                'order': 2,
                'narrative_prompt': (
                    'With the payload unpacked (via memory dump or live C2 capture), you load it into a '
                    'disassembler. You identify: a custom XOR-based string obfuscation routine (key rotates per '
                    'byte), a credential-harvesting routine that hooks browser process memory for saved passwords, '
                    'and a keylogging thread. The C2 protocol uses a simple JSON-over-HTTPS beacon every 60 seconds '
                    'with a hardcoded User-Agent string "Mozilla/5.0 (compatible; svchost)". This looks like a '
                    'commodity infostealer, not a targeted APT tool. You need to decide the depth of further reversing.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'reverse_c2_protocol_fully',
                        'label': 'Fully reverse the C2 command set (what commands the operator can issue)',
                        'label_ar': 'تفكيك كامل لأوامر خادم القيادة والتحكم المتاحة للمشغل',
                        'description': 'Gives defenders full visibility into attacker capability, but is the most time-consuming path',
                    },
                    {
                        'id': 'extract_config_and_move_on',
                        'label': 'Extract the embedded C2 config (domains, keys, campaign ID) and move to reporting',
                        'label_ar': 'استخراج تكوين القيادة والتحكم المضمن (النطاقات والمفاتيح ورقم الحملة) والانتقال للتقرير',
                        'description': 'Fast, actionable IOCs — but you will not know the full extent of what the malware CAN do',
                    },
                    {
                        'id': 'compare_to_known_family',
                        'label': 'Compare code structure and obfuscation style against known infostealer families (e.g. RedLine-style)',
                        'label_ar': 'مقارنة بنية الكود وأسلوب التعتيم مع عائلات سرقة البيانات المعروفة',
                        'description': 'Attribution can save time by reusing public research, but risks a wrong-family assumption',
                    },
                ],
                'transitions': {
                    'reverse_c2_protocol_fully': 'ioc_and_yara',
                    'extract_config_and_move_on': 'ioc_and_yara',
                    'compare_to_known_family': 'ioc_and_yara',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'ioc_and_yara',
                'title': 'IOC Extraction & Detection Signature',
                'title_ar': 'استخراج مؤشرات الاختراق وكتابة توقيع كشف',
                'order': 3,
                'narrative_prompt': (
                    'Analysis is nearly complete. You have: the C2 IP/domain, the mutex name '
                    '"Global\\\\svcUpdateMtx_9F2", the persistence path, the XOR key byte sequence, and the '
                    'campaign ID embedded in the config. The SOC wants a detection signature deployed enterprise-wide '
                    'within the hour to catch other infected hosts, but they also want it accurate enough not to '
                    'flood the queue with false positives. You must decide what to base the YARA/detection rule on.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'yara_on_unique_code',
                        'label': 'Write a YARA rule on the unique XOR-decode routine byte pattern (code-based)',
                        'label_ar': 'كتابة قاعدة YARA على نمط بايتات روتين فك التشفير الفريد',
                        'description': 'Resilient to C2 infrastructure changes — catches variants and repacks, more engineering effort',
                    },
                    {
                        'id': 'network_ioc_blocklist',
                        'label': 'Push network-layer blocks (IP/domain/User-Agent) as the fastest immediate containment',
                        'label_ar': 'دفع حظر على مستوى الشبكة (العنوان والنطاق ووكيل المستخدم) كإجراء احتواء فوري',
                        'description': 'Deployable in minutes but trivially bypassed if the attacker rotates infrastructure',
                    },
                    {
                        'id': 'host_artifact_hunt',
                        'label': 'Hunt across the fleet for the mutex name and persistence path as host-based IOCs',
                        'label_ar': 'البحث في جميع الأجهزة عن اسم معرف التزامن ومسار الثبات كمؤشرات على المضيف',
                        'description': 'Directly finds other infected hosts, but requires EDR query access across the fleet',
                    },
                ],
                'transitions': {'default': 'reporting_and_remediation'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'reporting_and_remediation',
                'title': 'Malware Analysis Report & Remediation',
                'title_ar': 'تقرير تحليل البرمجية الخبيثة وخطة المعالجة',
                'order': 4,
                'narrative_prompt': (
                    'Your fleet-wide hunt using the extracted IOCs finds 6 additional infected machines across '
                    '2 departments. You now must write the final analysis report and remediation plan for the '
                    'incident response team and management. The report needs a clear verdict on scope, root cause '
                    '(phishing attachment bypassing the mail filter), and what to prioritize given limited '
                    'remediation staff this week.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'reimage_all_affected',
                        'label': 'Recommend full reimage of all 7 infected machines (original + 6 found)',
                        'label_ar': 'التوصية بإعادة تهيئة كاملة لجميع الأجهزة المصابة السبعة',
                        'description': 'Guarantees clean state given credential-theft capability, highest operational cost',
                    },
                    {
                        'id': 'targeted_cleanup_with_creds_reset',
                        'label': 'Recommend targeted malware removal plus mandatory password reset for all affected users',
                        'label_ar': 'التوصية بإزالة مستهدفة للبرمجية مع إعادة تعيين إلزامية لكلمات مرور المستخدمين المتأثرين',
                        'description': 'Faster recovery, addresses the credential-theft impact directly, some residual risk if removal is incomplete',
                    },
                    {
                        'id': 'attachment_filter_and_training',
                        'label': 'Recommend prioritizing the mail-filter bypass root cause: tighten attachment sandboxing and run phishing training',
                        'label_ar': 'التوصية بإعطاء الأولوية للسبب الجذري: تشديد فحص المرفقات وتدريب مكافحة التصيد',
                        'description': 'Prevents recurrence at scale but does not immediately clean the 7 already-infected machines',
                    },
                ],
                'transitions': {},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── soc2-audit: SOC 2 Audit Preparation (intermediate, 5 phases) ──

    def _soc2_audit_phases(self):
        return [
            {
                'phase_id': 'scoping_trust_criteria',
                'title': 'Scoping the Trust Services Criteria',
                'title_ar': 'تحديد نطاق معايير خدمات الثقة',
                'order': 0,
                'narrative_prompt': (
                    'You are the security lead preparing a 200-person SaaS company for its first SOC 2 Type II '
                    'audit. The auditor\'s kickoff email asks you to confirm which Trust Services Criteria (TSC) '
                    'categories are in scope beyond the mandatory Security (Common Criteria). Your sales team has '
                    'been telling prospects the product is "always available" and handles sensitive customer PII '
                    'including health-adjacent wellness data. Leadership wants the audit scoped as narrowly as '
                    'possible to reduce cost and evidence-collection burden, but overly narrow scoping can fail to '
                    'satisfy customer contractual requirements.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'security_only',
                        'label': 'Scope to Security (Common Criteria) only, matching the legal minimum',
                        'label_ar': 'تحديد النطاق على معيار الأمان (المعايير المشتركة) فقط كحد أدنى قانوني',
                        'description': 'Cheapest and fastest, but likely fails to satisfy customers relying on the availability/confidentiality claims already being made',
                    },
                    {
                        'id': 'add_availability_confidentiality',
                        'label': 'Add Availability and Confidentiality criteria given the marketing claims and data sensitivity',
                        'label_ar': 'إضافة معياري التوفر والسرية بسبب الوعود التسويقية وحساسية البيانات',
                        'description': 'Aligns the audit scope with what the company already claims and what it actually handles — more evidence work',
                    },
                    {
                        'id': 'full_five_criteria',
                        'label': 'Scope all five TSC categories including Processing Integrity and Privacy',
                        'label_ar': 'تحديد النطاق ليشمل جميع معايير خدمات الثقة الخمسة بما فيها سلامة المعالجة والخصوصية',
                        'description': 'Maximum customer assurance and future-proofing, but significantly higher cost and evidence burden for a first audit',
                    },
                ],
                'transitions': {
                    'security_only': 'gap_assessment',
                    'add_availability_confidentiality': 'gap_assessment',
                    'full_five_criteria': 'gap_assessment',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'gap_assessment',
                'title': 'Readiness Gap Assessment',
                'title_ar': 'تقييم الفجوات في الجاهزية',
                'order': 1,
                'narrative_prompt': (
                    'You run a readiness assessment against the chosen TSC scope. Key gaps surface: '
                    '(1) no formal access-review process — access rights have never been recertified; '
                    '(2) change management exists informally via Slack approvals, with no audit trail; '
                    '(3) vendor risk assessments were done ad hoc for only 3 of 22 critical vendors. '
                    'The audit period is 6 months away. You have a small compliance team (you plus one analyst) '
                    'and must sequence remediation. Fixing controls late in the window leaves too little evidence '
                    'history for a Type II audit, which tests operating effectiveness over time.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'access_review_first',
                        'label': 'Implement quarterly access reviews first — start the evidence clock immediately',
                        'label_ar': 'تنفيذ مراجعات الوصول الفصلية أولاً — لبدء تجميع الأدلة فوراً',
                        'description': 'Access control gaps are often the highest-risk finding auditors flag; earliest start maximizes evidence period',
                    },
                    {
                        'id': 'change_management_first',
                        'label': 'Formalize change management tooling and approval trail first',
                        'label_ar': 'إضفاء الطابع الرسمي على أدوات وسجل اعتماد إدارة التغيير أولاً',
                        'description': 'Fixes a control that touches nearly every other process, but access gaps remain unaddressed longer',
                    },
                    {
                        'id': 'parallel_remediation',
                        'label': 'Run all three remediation streams in parallel with the analyst split across them',
                        'label_ar': 'تنفيذ المسارات الثلاثة للمعالجة بشكل متوازٍ مع تقسيم عمل المحلل بينها',
                        'description': 'Starts every evidence clock at once but spreads thin attention and risks shallow implementation of each control',
                    },
                ],
                'transitions': {
                    'access_review_first': 'control_implementation',
                    'change_management_first': 'control_implementation',
                    'parallel_remediation': 'control_implementation',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'control_implementation',
                'title': 'Control Implementation & Evidence Design',
                'title_ar': 'تنفيذ الضوابط وتصميم الأدلة',
                'order': 2,
                'narrative_prompt': (
                    'Three months into remediation, the auditor asks for a walkthrough of your access-review '
                    'control. Your process: quarterly export of all system access from the IAM tool, manager '
                    'sign-off via email reply, and removal of flagged access within 5 business days. The auditor '
                    'notes a concern: email replies are not systematically retained or timestamped, and there is '
                    'no way to prove non-repudiation of manager approval. You need to decide how to strengthen '
                    'the evidence trail before the observation window truly begins.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'ticketing_workflow',
                        'label': 'Move access reviews into a ticketing system (e.g. Jira) with timestamped approval fields',
                        'label_ar': 'نقل مراجعات الوصول إلى نظام تذاكر مع حقول اعتماد موثقة بالوقت',
                        'description': 'Creates clean, queryable audit evidence but requires manager retraining and workflow migration',
                    },
                    {
                        'id': 'dedicated_iga_tool',
                        'label': 'Procure a dedicated Identity Governance (IGA) tool with built-in attestation campaigns',
                        'label_ar': 'شراء أداة حوكمة الهوية المخصصة مع حملات تصديق مدمجة',
                        'description': 'Best long-term evidence quality and scalability, but budget approval and implementation time may not fit the 6-month window',
                    },
                    {
                        'id': 'retain_email_with_archive',
                        'label': 'Keep the email process but add a compliance mailbox archive with retention policy',
                        'label_ar': 'الاستمرار في عملية البريد الإلكتروني مع إضافة أرشيف امتثال بسياسة احتفاظ',
                        'description': 'Cheapest, fastest fix, but auditors may still flag weak non-repudiation compared to a system of record',
                    },
                ],
                'transitions': {
                    'ticketing_workflow': 'auditor_pushback',
                    'dedicated_iga_tool': 'auditor_pushback',
                    'retain_email_with_archive': 'auditor_pushback',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'auditor_pushback',
                'title': 'Handling Auditor Pushback',
                'title_ar': 'التعامل مع ملاحظات المدقق',
                'order': 3,
                'narrative_prompt': (
                    'During fieldwork, the auditor samples 25 change tickets and finds 2 without documented '
                    'peer review before production deployment — a control exception. Separately, they find the '
                    'vendor risk assessment for your payment processor is 14 months old, exceeding your own '
                    'documented annual-review policy by 2 months. Both are real gaps discovered during the '
                    'observation period, not before it. You must decide how to respond to these exceptions before '
                    'the report is finalized.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'accept_exception_remediate_forward',
                        'label': 'Accept the exceptions, document root cause, and show remediation implemented going forward',
                        'label_ar': 'قبول الملاحظات وتوثيق السبب الجذري وإظهار المعالجة المطبقة مستقبلاً',
                        'description': 'Honest and standard practice — a documented, remediated exception is common in first-year Type II reports and rarely blocks certification',
                    },
                    {
                        'id': 'dispute_sampling',
                        'label': 'Push back on the auditor\'s sample, arguing the 2 tickets were low-risk exceptions',
                        'label_ar': 'الاعتراض على عينة المدقق بحجة أن التذكرتين كانتا استثناءً منخفض الخطورة',
                        'description': 'Risky — disputing valid sampling can damage credibility with the auditor and does not remove the finding from the report',
                    },
                    {
                        'id': 'rush_retroactive_fix',
                        'label': 'Quietly complete the overdue vendor assessment now and ask the auditor not to note the delay',
                        'label_ar': 'إتمام تقييم المورد المتأخر بهدوء الآن وطلب عدم تدوين المدقق للتأخير',
                        'description': 'Backdating or asking an auditor to omit a real finding is an integrity violation that can jeopardize the entire engagement',
                    },
                ],
                'transitions': {'default': 'report_and_remediation_plan'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'report_and_remediation_plan',
                'title': 'Final Report Review & Remediation Roadmap',
                'title_ar': 'مراجعة التقرير النهائي وخارطة طريق المعالجة',
                'order': 4,
                'narrative_prompt': (
                    'The SOC 2 Type II report is drafted with 2 noted exceptions (both properly disclosed and '
                    'remediated). Overall opinion: unqualified with exceptions noted — a normal, bankable outcome '
                    'for a first audit. Your CEO wants to know how to present this to enterprise prospects and '
                    'what to prioritize for next year\'s clean report. You must recommend the post-audit roadmap.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'automate_evidence_collection',
                        'label': 'Prioritize automating evidence collection (continuous control monitoring tooling)',
                        'label_ar': 'إعطاء الأولوية لأتمتة جمع الأدلة (أدوات المراقبة المستمرة للضوابط)',
                        'description': 'Reduces manual sampling risk and analyst burden for every future audit cycle',
                    },
                    {
                        'id': 'expand_vendor_program',
                        'label': 'Prioritize maturing the vendor risk management program to prevent recurrence of the overdue assessment',
                        'label_ar': 'إعطاء الأولوية لتطوير برنامج إدارة مخاطر الموردين لمنع تكرار التقييم المتأخر',
                        'description': 'Directly closes the specific gap the auditor flagged, high relevance to prospects who ask about vendor risk',
                    },
                    {
                        'id': 'present_honestly_to_prospects',
                        'label': 'Brief the CEO to present the report transparently, including the disclosed exceptions, rather than hiding them',
                        'label_ar': 'إحاطة الرئيس التنفيذي لعرض التقرير بشفافية بما في ذلك الملاحظات المفصح عنها دون إخفائها',
                        'description': 'Builds long-term trust — sophisticated enterprise buyers expect and respect transparently-handled first-year exceptions',
                    },
                ],
                'transitions': {},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── arch-review: Security Architecture Review (intermediate, 5 phases) ──

    def _arch_review_phases(self):
        return [
            {
                'phase_id': 'diagram_walkthrough',
                'title': 'Architecture Diagram Walkthrough',
                'title_ar': 'استعراض مخطط البنية المعمارية',
                'order': 0,
                'narrative_prompt': (
                    'You are reviewing the architecture of a new internal analytics platform before its go-live. '
                    'The diagram shows: a public-facing API gateway, an application tier of 6 microservices all '
                    'sitting on one flat VPC subnet, a shared PostgreSQL database used by all 6 services with a '
                    'single shared database credential, and an admin dashboard reachable directly from the public '
                    'internet protected only by a username/password login. The dev team says this ships in 2 weeks '
                    'and wants your prioritized findings, not a rewrite of the architecture.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'flag_flat_network',
                        'label': 'Flag the flat network topology as the top concern — no segmentation between services',
                        'label_ar': 'رصد شبكة غير مقسمة كأعلى مخاوف — لا يوجد فصل بين الخدمات',
                        'description': 'Addresses blast-radius risk: a single compromised service can reach every other service and the database directly',
                    },
                    {
                        'id': 'flag_admin_exposure',
                        'label': 'Flag the internet-exposed admin dashboard with password-only auth as the top concern',
                        'label_ar': 'رصد لوحة الإدارة المكشوفة للإنترنت بمصادقة كلمة مرور فقط كأعلى مخاوف',
                        'description': 'Addresses the most directly exploitable external attack surface — highest likelihood of compromise',
                    },
                    {
                        'id': 'flag_shared_db_credential',
                        'label': 'Flag the shared database credential across all 6 services as the top concern',
                        'label_ar': 'رصد بيانات اعتماد قاعدة البيانات المشتركة بين الخدمات الست كأعلى مخاوف',
                        'description': 'Addresses the lack of least-privilege and audit-trail attribution at the data layer',
                    },
                ],
                'transitions': {
                    'flag_flat_network': 'threat_modeling',
                    'flag_admin_exposure': 'threat_modeling',
                    'flag_shared_db_credential': 'threat_modeling',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'threat_modeling',
                'title': 'Threat Modeling the Data Flow',
                'title_ar': 'وضع نموذج التهديدات لتدفق البيانات',
                'order': 1,
                'narrative_prompt': (
                    'You run a lightweight STRIDE pass on the data flow. The most dangerous finding: the "reporting" '
                    'microservice accepts user-supplied filter parameters and passes them into a raw SQL query '
                    'builder before hitting the shared database — with the same credential every other service uses, '
                    'which has full read/write on all tables including a "billing_accounts" table it has no '
                    'legitimate reason to touch. A successful injection in reporting could read or modify billing '
                    'data for every other service\'s customers. The team asks which mitigation to design first.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'per_service_least_priv_creds',
                        'label': 'Design per-service database credentials scoped to only the tables each service needs',
                        'label_ar': 'تصميم بيانات اعتماد منفصلة لكل خدمة مقيدة بالجداول التي تحتاجها فقط',
                        'description': 'Directly contains the blast radius of any single service compromise — the reporting service would lose access to billing_accounts entirely',
                    },
                    {
                        'id': 'input_validation_layer',
                        'label': 'Prioritize fixing the SQL injection surface itself with parameterized queries and input validation',
                        'label_ar': 'إعطاء الأولوية لإصلاح ثغرة حقن SQL نفسها باستخدام استعلامات معلمة وتحقق من المدخلات',
                        'description': 'Fixes the specific vulnerability quickly, but does not address the deeper architectural over-privilege if another bug appears later',
                    },
                    {
                        'id': 'network_segmentation_first',
                        'label': 'Prioritize network segmentation so the reporting service cannot reach the database subnet at all except via a mediating API',
                        'label_ar': 'إعطاء الأولوية لتقسيم الشبكة بحيث لا تصل خدمة التقارير لشبكة قاعدة البيانات إلا عبر واجهة برمجية وسيطة',
                        'description': 'Structural fix that helps broadly, but is a larger architectural change that may not fit the 2-week timeline',
                    },
                ],
                'transitions': {
                    'per_service_least_priv_creds': 'auth_boundary_review',
                    'input_validation_layer': 'auth_boundary_review',
                    'network_segmentation_first': 'auth_boundary_review',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'auth_boundary_review',
                'title': 'Authentication & Trust Boundary Review',
                'title_ar': 'مراجعة المصادقة وحدود الثقة',
                'order': 2,
                'narrative_prompt': (
                    'Turning to the admin dashboard: it is reachable directly from the public internet with only '
                    'username/password login, no MFA, and no IP allowlisting. Session tokens do not expire for '
                    '30 days. The dashboard can trigger bulk data exports and modify user permissions across the '
                    'whole platform. The dev lead argues that adding a VPN requirement will slow down the on-call '
                    'team during incidents. You need to recommend a trust-boundary design that balances security '
                    'and operational access.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'mfa_plus_short_session',
                        'label': 'Require MFA for all admin logins and cut session lifetime to hours, keep it internet-reachable',
                        'label_ar': 'إلزامية المصادقة الثنائية لجميع تسجيلات الدخول الإدارية وتقليص مدة الجلسة لساعات مع بقائها متاحة للإنترنت',
                        'description': 'Meaningful risk reduction with minimal operational friction, though the attack surface (public reachability) remains',
                    },
                    {
                        'id': 'vpn_or_private_link',
                        'label': 'Move the admin dashboard behind a VPN or private network link, removing public internet exposure entirely',
                        'label_ar': 'وضع لوحة الإدارة خلف شبكة خاصة افتراضية أو رابط خاص وإزالة التعرض للإنترنت العام تماماً',
                        'description': 'Strongest reduction of attack surface, but does add the on-call friction the dev lead is worried about — needs a break-glass plan',
                    },
                    {
                        'id': 'ip_allowlist_plus_mfa',
                        'label': 'Combine corporate-IP allowlisting with MFA as a middle-ground trust boundary',
                        'label_ar': 'الجمع بين قائمة السماح لعناوين IP الخاصة بالشركة والمصادقة الثنائية كحل وسط لحدود الثقة',
                        'description': 'Reduces exposure without full VPN friction, but on-call staff working remotely on dynamic IPs may still need a VPN fallback',
                    },
                ],
                'transitions': {
                    'mfa_plus_short_session': 'tradeoff_briefing',
                    'vpn_or_private_link': 'tradeoff_briefing',
                    'ip_allowlist_plus_mfa': 'tradeoff_briefing',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'tradeoff_briefing',
                'title': 'Briefing Engineering on Tradeoffs',
                'title_ar': 'إحاطة فريق التطوير بالمقايضات',
                'order': 3,
                'narrative_prompt': (
                    'You present your findings and recommendations to the engineering team. The engineering '
                    'manager pushes back: implementing all your recommendations (network segmentation, per-service '
                    'credentials, admin trust boundary changes) would slip the launch by 3 weeks. She asks you to '
                    'propose a "must-fix before launch" versus "fix within 60 days post-launch" split, since some '
                    'risk is acceptable for a business it says is an internal-only analytics tool (though the admin '
                    'dashboard and API gateway are, in fact, internet-reachable today).'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'must_fix_injection_and_admin_auth',
                        'label': 'Must-fix before launch: SQL injection surface and admin MFA; defer network segmentation and per-service credentials to 60 days',
                        'label_ar': 'إلزامي قبل الإطلاق: ثغرة الحقن ومصادقة الإدارة الثنائية؛ تأجيل تقسيم الشبكة وبيانات الاعتماد المنفصلة لـ60 يوماً',
                        'description': 'Closes the two most directly exploitable issues immediately, accepts residual architectural risk for a bounded period with a committed date',
                    },
                    {
                        'id': 'must_fix_everything_slip_launch',
                        'label': 'Recommend slipping launch by 3 weeks to fix all findings before go-live',
                        'label_ar': 'التوصية بتأجيل الإطلاق 3 أسابيع لإصلاح جميع الملاحظات قبل التشغيل',
                        'description': 'Eliminates residual risk entirely but has real business cost, and may not be proportionate for all the medium-severity findings',
                    },
                    {
                        'id': 'launch_with_compensating_controls',
                        'label': 'Allow launch on schedule with compensating controls (WAF rule, enhanced logging/alerting) while full fixes proceed post-launch',
                        'label_ar': 'السماح بالإطلاق في الموعد المحدد مع ضوابط تعويضية (قاعدة حماية تطبيقات ومراقبة معززة) مع استمرار الإصلاحات الكاملة بعد الإطلاق',
                        'description': 'Keeps the business timeline intact with monitoring as a safety net, but compensating controls are not a substitute for the underlying fix',
                    },
                ],
                'transitions': {'default': 'remediation_tracking'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'remediation_tracking',
                'title': 'Post-Launch Remediation Tracking',
                'title_ar': 'تتبع المعالجة بعد الإطلاق',
                'order': 4,
                'narrative_prompt': (
                    'The platform launches on schedule with the agreed must-fix items completed and a signed-off '
                    '60-day remediation plan for the rest. Six weeks in, you check progress: the SQL injection fix '
                    'and admin MFA are confirmed live. Network segmentation work has stalled because the team was '
                    'pulled onto an unrelated feature deadline, and per-service database credentials are only 40% '
                    'complete. The 60-day deadline is 2 weeks away. You need to recommend how to close this out.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'escalate_to_leadership',
                        'label': 'Escalate the stalled remediation to engineering leadership with the original risk acceptance and deadline',
                        'label_ar': 'تصعيد المعالجة المتوقفة لقيادة الهندسة مع تذكير بقبول المخاطر والموعد الأصلي',
                        'description': 'Uses the documented risk-acceptance agreement as leverage to restore priority — the standard governance path',
                    },
                    {
                        'id': 'extend_deadline_with_new_date',
                        'label': 'Negotiate a revised, formally-documented deadline given the legitimate resourcing conflict',
                        'label_ar': 'التفاوض على موعد جديد موثق رسمياً نظراً لتضارب الموارد المشروع',
                        'description': 'Pragmatic and preserves goodwill, but risks remediation slipping indefinitely if not tightly tracked with a hard new date',
                    },
                    {
                        'id': 'reduce_scope_to_highest_risk_table',
                        'label': 'Reduce scope: ship per-service credentials for just the billing_accounts table immediately, defer the rest',
                        'label_ar': 'تقليص النطاق: تطبيق بيانات الاعتماد المنفصلة لجدول الحسابات المالية فوراً وتأجيل الباقي',
                        'description': 'Delivers the highest-value risk reduction fast within existing capacity, though full least-privilege coverage is still incomplete',
                    },
                ],
                'transitions': {},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]
