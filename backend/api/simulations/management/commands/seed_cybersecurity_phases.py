"""
Seed guided-mode phases for Cybersecurity simulation templates.

Pilot: adds 4-5 playable phases per template for 3 Cybersecurity
simulations (Incident Response, Penetration Testing, APT Response).
Uses input_mode='choices' only (the only mode reliably rendered
by the frontend guided player).
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Cybersecurity simulation templates (pilot: 3 templates)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run', action='store_true',
            help='Show what would be created without saving',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0

        templates_phases = {
            'ir-basics': self._ir_basics_phases(),
            'web-pentest': self._web_pentest_phases(),
            'apt-response': self._apt_response_phases(),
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

    # ── ir-basics: Incident Response Basics (beginner, 5 phases) ──────

    def _ir_basics_phases(self):
        return [
            {
                'phase_id': 'alert_triage',
                'title': 'Alert Triage',
                'title_ar': 'فرز التنبيهات',
                'order': 0,
                'narrative_prompt': (
                    'You are a junior SOC analyst on the night shift at a mid-size fintech company. '
                    'At 02:17 AM, three SIEM alerts fire simultaneously: '
                    '(1) Brute-force login attempts on the admin portal — 47 failed attempts from IP 185.220.101.x in 3 minutes. '
                    '(2) Unusual outbound DNS queries from the payroll server to a domain registered 2 days ago. '
                    '(3) A scheduled vulnerability scan that triggers every Tuesday night. '
                    'Your SOC dashboard shows the alerts. You need to decide which alert to investigate first.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'investigate_dns',
                        'label': 'Investigate the suspicious DNS queries first',
                        'label_ar': 'التحقيق في استعلامات DNS المشبوهة أولاً',
                        'description': 'New domain + payroll server = potential data exfiltration in progress',
                    },
                    {
                        'id': 'investigate_bruteforce',
                        'label': 'Focus on the brute-force attack',
                        'label_ar': 'التركيز على هجوم القوة الغاشمة',
                        'description': 'Active attack on admin portal — could lead to credential compromise',
                    },
                    {
                        'id': 'check_vuln_scan',
                        'label': 'Verify the vulnerability scan is legitimate',
                        'label_ar': 'التحقق من أن مسح الثغرات شرعي',
                        'description': 'Confirm it is really the scheduled scan, not an attacker hiding behind it',
                    },
                ],
                'transitions': {
                    'investigate_dns': 'containment_decision',
                    'investigate_bruteforce': 'log_analysis',
                    'check_vuln_scan': 'log_analysis',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'log_analysis',
                'title': 'Log Deep Dive',
                'title_ar': 'تحليل معمق للسجلات',
                'order': 1,
                'narrative_prompt': (
                    'You pull the detailed logs. The brute-force source IP belongs to a known Tor exit node. '
                    'Account lockout kicked in after 50 attempts — no successful login. '
                    'But while reviewing, you notice the payroll server DNS queries have escalated: '
                    'it is now making TXT record lookups to randomized subdomains of the same new domain, '
                    'at a rate of one every 8 seconds. This pattern matches DNS tunneling. '
                    'The server handles salary data for 200 employees. Present the escalation decision.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'escalate_immediately',
                        'label': 'Escalate to senior analyst and incident commander immediately',
                        'label_ar': 'التصعيد فوراً للمحلل الأقدم وقائد الحادثة',
                        'description': 'DNS tunneling on a payroll server is a high-severity finding',
                    },
                    {
                        'id': 'gather_more',
                        'label': 'Gather more evidence first — check endpoint logs and network flows',
                        'label_ar': 'جمع المزيد من الأدلة أولاً — فحص سجلات النقاط والتدفقات',
                        'description': 'Build a stronger case before waking up the team',
                    },
                    {
                        'id': 'block_domain',
                        'label': 'Block the suspicious domain at the firewall now',
                        'label_ar': 'حظر النطاق المشبوه من جدار الحماية الآن',
                        'description': 'Stop potential exfiltration immediately, investigate later',
                    },
                ],
                'transitions': {
                    'escalate_immediately': 'containment_decision',
                    'gather_more': 'containment_decision',
                    'block_domain': 'containment_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'containment_decision',
                'title': 'Containment Strategy',
                'title_ar': 'استراتيجية الاحتواء',
                'order': 2,
                'narrative_prompt': (
                    'The incident is now confirmed: the payroll server has a web shell installed '
                    'via an unpatched Apache Struts vulnerability (CVE-2024-XXXX). The attacker '
                    'has been exfiltrating data via DNS tunneling for approximately 4 hours. '
                    'Forensic triage shows: web shell at /tmp/.cache_update, cron persistence, '
                    'and 340 MB transferred outbound. The incident commander asks you to '
                    'recommend a containment approach. The server processes payroll runs — '
                    'next run is in 18 hours.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'isolate_server',
                        'label': 'Isolate server from network, preserve for forensics',
                        'label_ar': 'عزل الخادم عن الشبكة وحفظه للتحقيق الجنائي',
                        'description': 'Stops exfiltration and preserves evidence — payroll disrupted',
                    },
                    {
                        'id': 'block_c2_only',
                        'label': 'Block C2 domain at DNS and firewall, keep server running',
                        'label_ar': 'حظر نطاق القيادة والتحكم مع إبقاء الخادم يعمل',
                        'description': 'Cuts communication but attacker may have backup channels',
                    },
                    {
                        'id': 'snapshot_and_rebuild',
                        'label': 'Take memory dump, then wipe and rebuild from clean image',
                        'label_ar': 'أخذ نسخة ذاكرة ثم مسح وإعادة بناء من صورة نظيفة',
                        'description': 'Fastest recovery but may destroy forensic evidence',
                    },
                ],
                'transitions': {
                    'isolate_server': 'notification_response',
                    'block_c2_only': 'notification_response',
                    'snapshot_and_rebuild': 'notification_response',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'notification_response',
                'title': 'Stakeholder Notification',
                'title_ar': 'إخطار أصحاب المصلحة',
                'order': 3,
                'narrative_prompt': (
                    'Containment is underway. Now comes communication. '
                    'The CISO needs a situation briefing in 15 minutes. '
                    'Legal wants to know if this triggers mandatory breach notification '
                    '(salary data for 200 employees = PII under GDPR and local labor law). '
                    'HR is asking why payroll might be delayed. '
                    'IT operations wants the server back ASAP. '
                    'You need to decide who to brief first and what to communicate.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'ciso_first',
                        'label': 'Brief CISO first with full technical details and risk assessment',
                        'label_ar': 'إحاطة مدير أمن المعلومات أولاً بالتفاصيل الفنية وتقييم المخاطر',
                        'description': 'CISO can then coordinate downstream communication',
                    },
                    {
                        'id': 'legal_first',
                        'label': 'Notify legal first — breach notification clock may be ticking',
                        'label_ar': 'إخطار القانونية أولاً — ساعة إشعار الاختراق قد بدأت',
                        'description': 'GDPR 72-hour notification window starts at awareness',
                    },
                    {
                        'id': 'all_at_once',
                        'label': 'Send a single incident update to all stakeholders simultaneously',
                        'label_ar': 'إرسال تحديث واحد لجميع أصحاب المصلحة في نفس الوقت',
                        'description': 'Everyone gets the same info — no game of telephone',
                    },
                ],
                'transitions': {'default': 'lessons_learned'},
                'max_phase_score': 15,
            },
            {
                'phase_id': 'lessons_learned',
                'title': 'Post-Incident Review',
                'title_ar': 'مراجعة ما بعد الحادثة',
                'order': 4,
                'narrative_prompt': (
                    'The incident is resolved. The payroll server is rebuilt from a clean image, '
                    'data exposure is confirmed to 87 employee records (names, bank accounts, salaries). '
                    'GDPR notification was filed within 48 hours. Total downtime: 14 hours. '
                    'Generate the post-incident review meeting. '
                    'Based on the learner\'s earlier decisions: if they investigated DNS first, '
                    'show shorter exfiltration window. If they delayed escalation, show more records exposed. '
                    'Present the final lessons-learned recommendation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'patch_management',
                        'label': 'Prioritize: emergency patching program for all internet-facing servers',
                        'label_ar': 'الأولوية: برنامج ترقيع طارئ لجميع الخوادم المتصلة بالإنترنت',
                        'description': 'Address the root cause — the unpatched vulnerability',
                    },
                    {
                        'id': 'detection_improvement',
                        'label': 'Prioritize: DNS monitoring and anomaly detection rules',
                        'label_ar': 'الأولوية: مراقبة DNS وقواعد كشف الشذوذ',
                        'description': 'Improve detection so tunneling is caught in minutes, not hours',
                    },
                    {
                        'id': 'process_improvement',
                        'label': 'Prioritize: incident response runbook and escalation procedures',
                        'label_ar': 'الأولوية: دليل الاستجابة للحوادث وإجراءات التصعيد',
                        'description': 'The team hesitated — clear procedures would speed response',
                    },
                ],
                'transitions': {},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── web-pentest: Web App Penetration Testing (intermediate, 5 phases) ──

    def _web_pentest_phases(self):
        return [
            {
                'phase_id': 'scope_recon',
                'title': 'Scope & Reconnaissance',
                'title_ar': 'النطاق والاستطلاع',
                'order': 0,
                'narrative_prompt': (
                    'You are a penetration tester hired to test a healthcare startup\'s patient portal. '
                    'Scope: the web application at portal.healthco.example (staging environment). '
                    'Rules of engagement: no denial of service, no social engineering, testing window '
                    '08:00-20:00 only. The app is a React SPA with a Django REST API backend. '
                    'Tech stack from headers: nginx/1.24, Python/3.11, PostgreSQL (inferred from error page). '
                    'You have 3 days. Generate the recon dashboard. Where do you start?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'automated_scan',
                        'label': 'Run automated scanner (OWASP ZAP) for quick baseline',
                        'label_ar': 'تشغيل ماسح آلي (OWASP ZAP) لخط أساس سريع',
                        'description': 'Fast coverage of common vulns — noisy, may miss logic flaws',
                    },
                    {
                        'id': 'manual_mapping',
                        'label': 'Manual application mapping — crawl every endpoint and parameter',
                        'label_ar': 'رسم خريطة يدوية — استكشاف كل نقطة نهاية ومعامل',
                        'description': 'Thorough understanding of attack surface — time intensive',
                    },
                    {
                        'id': 'auth_focus',
                        'label': 'Focus on authentication first — it\'s a healthcare app',
                        'label_ar': 'التركيز على المصادقة أولاً — إنه تطبيق رعاية صحية',
                        'description': 'Auth flaws in healthcare = PHI exposure = critical finding',
                    },
                ],
                'transitions': {
                    'automated_scan': 'vuln_discovery',
                    'manual_mapping': 'vuln_discovery',
                    'auth_focus': 'auth_testing',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'auth_testing',
                'title': 'Authentication & Session Testing',
                'title_ar': 'اختبار المصادقة والجلسات',
                'order': 1,
                'narrative_prompt': (
                    'Testing the authentication system, you discover: '
                    '(1) Password reset sends a 6-digit numeric token via email — no rate limiting on the verify endpoint. '
                    '(2) JWT tokens have a 24-hour expiry with no refresh rotation. '
                    '(3) The /api/v1/users/me endpoint returns the user\'s role field, and you notice '
                    'the registration endpoint accepts a "role" field that the frontend doesn\'t send. '
                    'Each finding has different severity. Which do you exploit and document first?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'brute_reset',
                        'label': 'Demonstrate password reset brute-force (6-digit = 1M combos, no rate limit)',
                        'label_ar': 'إثبات هجوم القوة الغاشمة لإعادة تعيين كلمة المرور',
                        'description': 'Critical: account takeover on any user within minutes',
                    },
                    {
                        'id': 'role_escalation',
                        'label': 'Test role parameter injection on registration — try creating an admin account',
                        'label_ar': 'اختبار حقن معامل الدور عند التسجيل — محاولة إنشاء حساب مدير',
                        'description': 'If it works, it is a privilege escalation to admin',
                    },
                    {
                        'id': 'jwt_analysis',
                        'label': 'Analyze JWT implementation — check for algorithm confusion, key weakness',
                        'label_ar': 'تحليل تطبيق JWT — فحص خلط الخوارزميات وضعف المفاتيح',
                        'description': 'Long token life + potential alg issues could mean session hijacking',
                    },
                ],
                'transitions': {
                    'brute_reset': 'vuln_discovery',
                    'role_escalation': 'vuln_discovery',
                    'jwt_analysis': 'vuln_discovery',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'vuln_discovery',
                'title': 'Vulnerability Exploitation',
                'title_ar': 'استغلال الثغرات',
                'order': 2,
                'narrative_prompt': (
                    'During testing you find a confirmed SQL injection in the patient search endpoint: '
                    'GET /api/v1/patients/?search=test\' OR 1=1-- returns all patient records. '
                    'The endpoint requires doctor-role authentication. You currently have a test '
                    'doctor account. The database contains 12,000 patient records with PHI '
                    '(names, dates of birth, diagnosis codes, insurance IDs). '
                    'This is clearly critical — but you need to decide how far to go in proving impact.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'prove_minimal',
                        'label': 'Minimal proof: show row count only, document the injection vector',
                        'label_ar': 'إثبات أدنى: عرض عدد السجلات فقط وتوثيق متجه الحقن',
                        'description': 'Responsible — proves the vuln without touching real PHI',
                    },
                    {
                        'id': 'extract_sample',
                        'label': 'Extract 5 sample records to demonstrate data exposure severity',
                        'label_ar': 'استخراج 5 سجلات عينة لإثبات خطورة كشف البيانات',
                        'description': 'Stronger proof of impact but handling real PHI in your notes',
                    },
                    {
                        'id': 'escalate_to_rce',
                        'label': 'Attempt to escalate — try reading server files via SQLi (COPY/read_file)',
                        'label_ar': 'محاولة التصعيد — قراءة ملفات الخادم عبر حقن SQL',
                        'description': 'Proves maximum impact (RCE) but high risk of disruption',
                    },
                ],
                'transitions': {
                    'prove_minimal': 'report_writing',
                    'extract_sample': 'report_writing',
                    'escalate_to_rce': 'report_writing',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'report_writing',
                'title': 'Findings Report & Risk Rating',
                'title_ar': 'تقرير النتائج وتصنيف المخاطر',
                'order': 3,
                'narrative_prompt': (
                    'Testing complete. You found 3 critical, 2 high, 4 medium, and 6 low findings. '
                    'The client CTO wants the report tomorrow for a board meeting. '
                    'Critical findings: (1) SQLi in patient search — full PHI dump possible, '
                    '(2) Password reset brute-force — account takeover, '
                    '(3) Role parameter injection — privilege escalation to admin. '
                    'Generate the report outline. How do you structure the executive summary '
                    'for a non-technical board audience?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'risk_business',
                        'label': 'Lead with business risk: HIPAA violation, potential fines, patient trust',
                        'label_ar': 'البدء بمخاطر الأعمال: انتهاك HIPAA والغرامات المحتملة وثقة المرضى',
                        'description': 'Board speaks business language, not CVE numbers',
                    },
                    {
                        'id': 'technical_detail',
                        'label': 'Lead with technical severity: CVSS scores and attack complexity',
                        'label_ar': 'البدء بالخطورة الفنية: درجات CVSS وتعقيد الهجوم',
                        'description': 'Precise and standard, but may lose non-technical readers',
                    },
                    {
                        'id': 'attack_narrative',
                        'label': 'Lead with attack narrative: "Here is how an attacker would steal 12K patient records"',
                        'label_ar': 'البدء بسرد الهجوم: "هكذا يمكن للمهاجم سرقة 12 ألف سجل مريض"',
                        'description': 'Dramatic and memorable, makes the threat feel real',
                    },
                ],
                'transitions': {'default': 'remediation_guidance'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'remediation_guidance',
                'title': 'Remediation Priorities',
                'title_ar': 'أولويات المعالجة',
                'order': 4,
                'narrative_prompt': (
                    'The CTO reads your report and says: "We can\'t fix everything before launch '
                    'in 2 weeks. What MUST be fixed before we go live with real patients?" '
                    'Generate the remediation priority matrix based on the learner\'s earlier testing. '
                    'If they did thorough recon, show all findings mapped. If they rushed, show gaps '
                    'in coverage. Present the final remediation recommendation for the 2-week window.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'block_launch',
                        'label': 'Recommend: delay launch until all 3 critical findings are fixed and retested',
                        'label_ar': 'التوصية: تأخير الإطلاق حتى إصلاح جميع النتائج الحرجة الثلاث وإعادة اختبارها',
                        'description': 'Safest for patients but may damage client relationship',
                    },
                    {
                        'id': 'phased_fix',
                        'label': 'Phased approach: fix SQLi and auth issues now, accept medium risk items post-launch',
                        'label_ar': 'نهج تدريجي: إصلاح حقن SQL والمصادقة الآن وقبول المخاطر المتوسطة بعد الإطلاق',
                        'description': 'Pragmatic compromise — criticals fixed, some risk accepted',
                    },
                    {
                        'id': 'waf_compensating',
                        'label': 'Deploy WAF as compensating control while dev team patches',
                        'label_ar': 'نشر جدار حماية التطبيقات كعنصر تعويضي أثناء ترقيع الفريق',
                        'description': 'Quick protection layer but WAF bypass is always possible',
                    },
                ],
                'transitions': {},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── apt-response: Advanced Persistent Threat Response (advanced, 5 phases) ──

    def _apt_response_phases(self):
        return [
            {
                'phase_id': 'initial_detection',
                'title': 'Initial Detection',
                'title_ar': 'الكشف الأولي',
                'order': 0,
                'narrative_prompt': (
                    'You are the lead incident responder at a defense contractor. '
                    'The threat intel team just received an FBI flash alert: a nation-state group '
                    '(APT-41 equivalent) is targeting companies in your sector using spear-phishing '
                    'with weaponized PDF attachments exploiting a zero-day in Adobe Reader. '
                    'You immediately check your email gateway logs and find: 14 employees received '
                    'matching PDFs in the last 72 hours. 6 opened the attachment. Endpoint detection '
                    'flagged anomalous PowerShell on 2 of those machines — but the alerts were '
                    'auto-closed as "low confidence" 48 hours ago. Present the initial response decision.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'isolate_six',
                        'label': 'Immediately isolate all 6 machines that opened the PDF',
                        'label_ar': 'عزل فوري لجميع الأجهزة الستة التي فتحت المرفق',
                        'description': 'Aggressive containment — disrupts 6 employees but stops lateral movement',
                    },
                    {
                        'id': 'investigate_two',
                        'label': 'Focus on the 2 machines with PowerShell alerts — they are confirmed compromised',
                        'label_ar': 'التركيز على الجهازين مع تنبيهات PowerShell — مؤكد اختراقهما',
                        'description': 'Targeted response, less disruption — but 4 other machines may be compromised too',
                    },
                    {
                        'id': 'threat_hunt_wide',
                        'label': 'Launch enterprise-wide threat hunt using IOCs from the FBI alert',
                        'label_ar': 'إطلاق صيد تهديدات على مستوى المؤسسة باستخدام مؤشرات FBI',
                        'description': 'Broadest visibility — but takes time while attacker may be active',
                    },
                ],
                'transitions': {
                    'isolate_six': 'forensic_analysis',
                    'investigate_two': 'forensic_analysis',
                    'threat_hunt_wide': 'lateral_movement',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'forensic_analysis',
                'title': 'Forensic Analysis',
                'title_ar': 'التحليل الجنائي',
                'order': 1,
                'narrative_prompt': (
                    'Memory forensics on the 2 confirmed-compromised machines reveals: '
                    '(1) Cobalt Strike beacon running as a service — C2 over HTTPS to a CDN domain. '
                    '(2) Mimikatz was executed — NTLM hashes harvested for 3 domain admin accounts. '
                    '(3) WMI lateral movement to 4 additional servers including the domain controller. '
                    '(4) A scheduled task persisting as "Windows Telemetry Update" running every 6 hours. '
                    'The attacker has been inside for at minimum 48 hours and holds domain admin credentials. '
                    'Generate the forensic timeline. What is your next move?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'reset_all_creds',
                        'label': 'Emergency: reset all domain admin passwords and krbtgt (twice)',
                        'label_ar': 'طوارئ: إعادة تعيين جميع كلمات مرور مديري النطاق و krbtgt',
                        'description': 'Invalidates stolen credentials and Golden Tickets — causes brief domain disruption',
                    },
                    {
                        'id': 'monitor_c2',
                        'label': 'Monitor C2 traffic silently — map the full extent of compromise before acting',
                        'label_ar': 'مراقبة حركة القيادة والتحكم بصمت — رسم خريطة الاختراق الكاملة قبل التصرف',
                        'description': 'Intelligence-driven — learn what they are after before tipping them off',
                    },
                    {
                        'id': 'isolate_dc',
                        'label': 'Isolate the domain controller immediately and begin rebuild',
                        'label_ar': 'عزل وحدة التحكم بالنطاق فوراً والبدء بإعادة البناء',
                        'description': 'Protects the crown jewel but knocks out authentication for the entire company',
                    },
                ],
                'transitions': {
                    'reset_all_creds': 'lateral_movement',
                    'monitor_c2': 'lateral_movement',
                    'isolate_dc': 'lateral_movement',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'lateral_movement',
                'title': 'Tracking Lateral Movement',
                'title_ar': 'تتبع الحركة الجانبية',
                'order': 2,
                'narrative_prompt': (
                    'The threat hunt reveals the attacker\'s full footprint: '
                    '8 compromised endpoints, 2 servers, the domain controller, and — critically — '
                    'the build server that compiles firmware for military-grade communications equipment. '
                    'The build server shows signs of source code access and a modified build script '
                    'that injects a backdoor into the compiled firmware. This is a supply chain attack. '
                    'Your company ships firmware to 3 NATO allies. '
                    'The CISO and legal counsel are in the war room. What do you recommend?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'full_shutdown',
                        'label': 'Shut down the entire build pipeline and notify all downstream customers',
                        'label_ar': 'إيقاف خط البناء بالكامل وإخطار جميع العملاء',
                        'description': 'Maximum safety — stops tainted firmware, massive business impact',
                    },
                    {
                        'id': 'targeted_containment',
                        'label': 'Isolate build server, verify last 30 days of firmware hashes against known-good',
                        'label_ar': 'عزل خادم البناء والتحقق من تجزئات البرامج الثابتة لآخر 30 يوماً',
                        'description': 'Surgical — determine if tainted firmware was actually shipped before alarming customers',
                    },
                    {
                        'id': 'government_notify',
                        'label': 'Immediately notify CISA and FBI — this is now a national security incident',
                        'label_ar': 'إخطار فوري لـ CISA و FBI — هذه حادثة أمن قومي الآن',
                        'description': 'Required by DFARS/CMMC, brings in government resources but you lose control of timeline',
                    },
                ],
                'transitions': {
                    'full_shutdown': 'eradication_recovery',
                    'targeted_containment': 'eradication_recovery',
                    'government_notify': 'eradication_recovery',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'eradication_recovery',
                'title': 'Eradication & Recovery',
                'title_ar': 'الاستئصال والتعافي',
                'order': 3,
                'narrative_prompt': (
                    'Day 3 of the incident. You have contained the attacker. Now you must eradicate '
                    'all persistence and recover. The attacker used: Cobalt Strike (4 beacons), '
                    'Mimikatz, WMI persistence, scheduled tasks, a modified build script, and planted '
                    'SSH keys on 3 Linux servers. Your team has 12 people. The CEO wants "normal operations" '
                    'by Monday (4 days). Generate the eradication checklist and recovery plan. '
                    'What is your prioritized recovery sequence?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'rebuild_from_scratch',
                        'label': 'Full rebuild: reimage all compromised systems from known-good backups',
                        'label_ar': 'إعادة بناء كاملة: استعادة جميع الأنظمة المخترقة من نسخ نظيفة',
                        'description': 'Most thorough — guarantees no persistence survives. Slowest recovery.',
                    },
                    {
                        'id': 'targeted_cleanup',
                        'label': 'Targeted cleanup: remove known persistence, monitor for re-compromise',
                        'label_ar': 'تنظيف مستهدف: إزالة الثبات المعروف ومراقبة إعادة الاختراق',
                        'description': 'Faster, meets Monday deadline — risk of missed backdoors',
                    },
                    {
                        'id': 'hybrid_approach',
                        'label': 'Hybrid: rebuild crown jewels (DC, build server), clean endpoints, 24/7 monitoring',
                        'label_ar': 'هجين: إعادة بناء الأصول الحرجة وتنظيف النقاط مع مراقبة 24/7',
                        'description': 'Balanced — highest-value systems get full rebuild, endpoints get cleaned',
                    },
                ],
                'transitions': {'default': 'strategic_debrief'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'strategic_debrief',
                'title': 'Strategic Debrief & Improvements',
                'title_ar': 'الإحاطة الاستراتيجية والتحسينات',
                'order': 4,
                'narrative_prompt': (
                    'The incident is contained and recovery is underway. Total impact: '
                    '14 systems compromised, 48 hours of attacker dwell time before detection, '
                    'potential supply chain compromise of firmware shipped to 2 customers '
                    '(verified tainted build detected and recalled). No customer data exfiltrated — '
                    'the attacker was after IP and supply chain access, not PII. '
                    'Generate the strategic debrief based on all earlier decisions. '
                    'If they monitored C2 first, show better attacker intelligence. '
                    'If they acted fast, show shorter dwell time. Present the final recommendation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'zero_trust',
                        'label': 'Recommend zero-trust architecture: micro-segmentation, no implicit trust',
                        'label_ar': 'التوصية بمعمارية عدم الثقة: تقسيم دقيق وعدم ثقة ضمنية',
                        'description': 'Prevents lateral movement — expensive, 6-12 month project',
                    },
                    {
                        'id': 'detection_engineering',
                        'label': 'Invest in detection engineering: custom YARA rules, behavioral analytics, deception tech',
                        'label_ar': 'الاستثمار في هندسة الكشف: قواعد YARA مخصصة وتحليلات سلوكية وتقنيات خداع',
                        'description': 'Catches APTs faster next time — builds on what was learned in this incident',
                    },
                    {
                        'id': 'supply_chain_security',
                        'label': 'Prioritize supply chain security: code signing, build verification, SBOM',
                        'label_ar': 'إعطاء الأولوية لأمن سلسلة التوريد: توقيع الكود والتحقق من البناء و SBOM',
                        'description': 'Addresses the specific vector — protects downstream customers',
                    },
                ],
                'transitions': {},
                'max_phase_score': 10,
                'is_terminal': True,
            },
        ]
