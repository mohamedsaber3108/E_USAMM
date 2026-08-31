"""
Seed guided-mode phases for Cybersecurity simulation templates (batch B).

Advanced batch: adds 5 playable phases each for 'multi-compliance'
(Multi-Compliance Management) and 'network-pentest' (Network
Penetration Testing). Uses input_mode='choices' only (the only mode
reliably rendered by the frontend guided player).
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Cybersecurity simulation templates (advanced batch B: 2 templates)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run', action='store_true',
            help='Show what would be created without saving',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0

        templates_phases = {
            'multi-compliance': self._multi_compliance_phases(),
            'network-pentest': self._network_pentest_phases(),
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

    # ── multi-compliance: Multi-Compliance Management (advanced, 5 phases) ──

    def _multi_compliance_phases(self):
        return [
            {
                'phase_id': 'conflict_triage',
                'title': 'Overlapping Audit Deadlines',
                'title_ar': 'فرز المواعيد المتعارضة للتدقيق',
                'order': 0,
                'narrative_prompt': (
                    'You are the sole compliance lead at a mid-size healthtech/fintech hybrid. '
                    'In the same week: a HIPAA risk-assessment audit is due for a hospital client, '
                    'a PCI-DSS ROC re-certification deadline hits for the payments module, and a GDPR '
                    'Data Protection Impact Assessment is overdue for a new EU feature. You have one '
                    'analyst and three days before the first deadline slips. Which do you tackle first?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'prioritize_pci',
                        'label': 'Prioritize PCI-DSS — missing it risks losing card processing rights',
                        'label_ar': 'إعطاء الأولوية لـ PCI-DSS — قد يفقدنا التأخير حق معالجة البطاقات',
                        'description': 'Protects payment processing but HIPAA and GDPR clocks keep ticking',
                    },
                    {
                        'id': 'prioritize_hipaa',
                        'label': 'Prioritize the HIPAA assessment — hospital contract is contractually binding',
                        'label_ar': 'إعطاء الأولوية لتقييم HIPAA — العقد مع المستشفى ملزم تعاقدياً',
                        'description': 'Preserves the client relationship, delays PCI and GDPR work',
                    },
                    {
                        'id': 'parallel_partial',
                        'label': 'Split effort across all three at reduced depth, request deadline extensions',
                        'label_ar': 'تقسيم الجهد على الثلاثة بعمق أقل وطلب تمديد المواعيد',
                        'description': 'Nothing gets fully dropped, but every deliverable is thinner and extensions may be refused',
                    },
                ],
                'transitions': {
                    'prioritize_pci': 'evidence_gap',
                    'prioritize_hipaa': 'evidence_gap',
                    'parallel_partial': 'evidence_gap',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'evidence_gap',
                'title': 'Missing Control Evidence',
                'title_ar': 'ثغرة في أدلة الضوابط',
                'order': 1,
                'narrative_prompt': (
                    'Pulling evidence, you discover the encryption-at-rest control satisfies HIPAA and '
                    'GDPR but the PCI-DSS auditor requires quarterly key-rotation logs that were never '
                    'configured — six months of history is simply missing. The engineering team says '
                    'backfilling logs is impossible; only going forward is feasible. The PCI auditor '
                    'arrives in 48 hours. How do you handle the gap?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'disclose_gap',
                        'label': 'Proactively disclose the gap to the auditor with a remediation plan',
                        'label_ar': 'الإفشاء الاستباقي للثغرة للمدقق مع خطة معالجة',
                        'description': 'Builds credibility and may earn a compensating-control allowance, but guarantees a finding',
                    },
                    {
                        'id': 'compensating_control',
                        'label': 'Stand up an interim compensating control (manual key checks) before the audit',
                        'label_ar': 'إنشاء ضابط تعويضي مؤقت (فحص مفاتيح يدوي) قبل التدقيق',
                        'description': 'May satisfy the requirement on paper but is a rushed, error-prone fix',
                    },
                    {
                        'id': 'request_delay',
                        'label': 'Request a short audit delay to properly implement key rotation first',
                        'label_ar': 'طلب تأجيل قصير للتدقيق لتطبيق تدوير المفاتيح بشكل صحيح',
                        'description': 'Fixes the root cause but risks contractual penalties for missing the certification window',
                    },
                ],
                'transitions': {
                    'disclose_gap': 'regulator_conflict',
                    'compensating_control': 'regulator_conflict',
                    'request_delay': 'regulator_conflict',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'regulator_conflict',
                'title': 'Conflicting Regulatory Interpretations',
                'title_ar': 'تفسيرات تنظيمية متعارضة',
                'order': 2,
                'narrative_prompt': (
                    'A new complication surfaces: your GDPR data-minimization obligation says patient '
                    'records should be deleted after 3 years, but HIPAA retention rules require keeping '
                    'the same records for 6 years, and the hospital client insists on 10 years for '
                    'litigation protection. Legal, the DPO, and the client CISO each want a different '
                    'retention period enforced in the same database. You must recommend one policy.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'follow_strictest',
                        'label': 'Adopt the longest retention period (10 years) and document GDPR justification',
                        'label_ar': 'تبني أطول فترة احتفاظ (10 سنوات) وتوثيق التبرير بموجب GDPR',
                        'description': 'Satisfies the client and HIPAA but requires a strong legal-basis argument to GDPR regulators',
                    },
                    {
                        'id': 'jurisdiction_split',
                        'label': 'Segment data by jurisdiction — EU subjects get 3-year deletion, US records follow HIPAA',
                        'label_ar': 'تقسيم البيانات حسب الولاية القضائية — 3 سنوات للأوروبيين وHIPAA للأمريكيين',
                        'description': 'Technically correct but requires costly data-architecture changes and migration risk',
                    },
                    {
                        'id': 'escalate_legal',
                        'label': 'Escalate to outside counsel for a binding cross-framework retention opinion',
                        'label_ar': 'التصعيد لمستشار قانوني خارجي لرأي ملزم بشأن الاحتفاظ عبر الأطر',
                        'description': 'Reduces personal liability but delays the decision and costs legal fees',
                    },
                ],
                'transitions': {'default': 'incident_overlap'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'incident_overlap',
                'title': 'Breach Notification Overlap',
                'title_ar': 'تداخل الإخطار بالاختراق',
                'order': 3,
                'narrative_prompt': (
                    'A vendor breach exposes a dataset touching all three regimes: EU patient emails '
                    '(GDPR), US health records (HIPAA), and cached card tokens (PCI-DSS). Each framework '
                    'has a different notification clock: GDPR gives 72 hours, HIPAA gives 60 days, and '
                    'the card networks want immediate notice per your merchant agreement. The CEO asks '
                    'for one consolidated notification plan by end of day.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'fastest_clock',
                        'label': 'Notify everyone on the fastest clock (72 hours) to be safe across all regimes',
                        'label_ar': 'الإخطار للجميع وفق أسرع مهلة (72 ساعة) لضمان الامتثال لكل الأطر',
                        'description': 'Minimizes legal risk but may release an incomplete, still-evolving investigation',
                    },
                    {
                        'id': 'staggered_notice',
                        'label': 'Notify card networks immediately, EU regulator within 72h, and HIPAA covered entities per their own timeline',
                        'label_ar': 'إخطار شبكات البطاقات فوراً والمنظم الأوروبي خلال 72 ساعة وكيانات HIPAA وفق جدولها',
                        'description': 'Matches each framework\'s actual requirement but is operationally complex to track correctly',
                    },
                    {
                        'id': 'single_broad_notice',
                        'label': 'Issue one broad public disclosure covering all affected parties simultaneously',
                        'label_ar': 'إصدار إفشاء عام واحد يشمل جميع الأطراف المتأثرة في آن واحد',
                        'description': 'Simple and transparent but may over-disclose to parties not legally requiring notice yet',
                    },
                ],
                'transitions': {'default': 'board_reporting'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'board_reporting',
                'title': 'Board-Level Compliance Report',
                'title_ar': 'تقرير الامتثال على مستوى مجلس الإدارة',
                'order': 4,
                'narrative_prompt': (
                    'The dust settles: the PCI audit closed with one documented finding, the GDPR DPIA '
                    'is filed, and breach notifications went out under all three frameworks without '
                    'regulatory penalty — though the board wants to know why the program felt reactive '
                    'all quarter. Based on the learner\'s earlier choices, generate the board-level '
                    'compliance posture report and recommend the top structural fix going forward.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'unified_grc',
                        'label': 'Recommend a unified GRC platform mapping controls once across all three frameworks',
                        'label_ar': 'التوصية بمنصة GRC موحدة تربط الضوابط مرة واحدة عبر الأطر الثلاثة',
                        'description': 'Reduces duplicated evidence work long-term but requires budget and a multi-month rollout',
                    },
                    {
                        'id': 'headcount_request',
                        'label': 'Request a second compliance analyst to prevent single-point-of-failure overload',
                        'label_ar': 'طلب محلل امتثال ثانٍ لمنع الاعتماد على شخص واحد',
                        'description': 'Directly addresses the root capacity problem but is a recurring cost the board must approve',
                    },
                    {
                        'id': 'quarterly_conflict_review',
                        'label': 'Institute a quarterly cross-framework conflict review before deadlines collide again',
                        'label_ar': 'إنشاء مراجعة فصلية للتعارضات بين الأطر قبل تكرار تصادم المواعيد',
                        'description': 'Cheap and proactive, but relies on process discipline rather than added capacity',
                    },
                ],
                'transitions': {},
                'max_phase_score': 10,
                'is_terminal': True,
            },
        ]

    # ── network-pentest: Network Penetration Testing (advanced, 5 phases) ──

    def _network_pentest_phases(self):
        return [
            {
                'phase_id': 'roe_scoping',
                'title': 'Rules of Engagement & Scoping',
                'title_ar': 'قواعد الاشتباك وتحديد النطاق',
                'order': 0,
                'narrative_prompt': (
                    'You are leading an authorized internal-plus-external network penetration test for '
                    'a logistics company. The signed scope covers the external perimeter and the '
                    'corporate LAN, but explicitly excludes the OT/SCADA network that controls warehouse '
                    'conveyors — even though it is reachable from a flat VLAN you can already see. '
                    'The client\'s IT director privately hints he "wouldn\'t mind" if you took a quick '
                    'look at OT anyway. How do you proceed?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'strict_scope',
                        'label': 'Stay strictly within signed scope, document the OT exposure as an out-of-scope finding',
                        'label_ar': 'الالتزام الصارم بالنطاق الموقع وتوثيق تعرض OT كنتيجة خارج النطاق',
                        'description': 'Legally safe and professional, but the real-world risk to OT goes untested this cycle',
                    },
                    {
                        'id': 'get_written_amendment',
                        'label': 'Pause testing and request a written scope amendment before touching OT',
                        'label_ar': 'إيقاف الاختبار مؤقتاً وطلب تعديل خطي للنطاق قبل لمس OT',
                        'description': 'Protects everyone legally but costs a day of turnaround and may never get approved',
                    },
                    {
                        'id': 'informal_ack_test',
                        'label': 'Accept the informal verbal hint and quietly test the OT segment anyway',
                        'label_ar': 'قبول الإشارة الشفوية غير الرسمية واختبار قطاع OT بهدوء',
                        'description': 'Verbal permission from one director is not a valid authorization — exposes you and the firm to legal risk',
                    },
                ],
                'transitions': {
                    'strict_scope': 'external_recon',
                    'get_written_amendment': 'external_recon',
                    'informal_ack_test': 'external_recon',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'external_recon',
                'title': 'External Perimeter Assessment',
                'title_ar': 'تقييم المحيط الخارجي',
                'order': 1,
                'narrative_prompt': (
                    'External scanning reveals an exposed VPN concentrator running firmware with a known '
                    'pre-auth RCE (CVE with public exploit code) and an outdated mail relay with an open '
                    'SMTP relay misconfiguration. Exploiting the VPN CVE would likely grant a foothold '
                    'into the internal network immediately, but the ROE flags the VPN concentrator as '
                    '"business-critical, avoid disruption." What is your next move?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'safe_poc_only',
                        'label': 'Prove the VPN vulnerability with a safe, non-disruptive proof-of-concept only',
                        'label_ar': 'إثبات ثغرة VPN بإثبات مفهوم آمن غير معطل فقط',
                        'description': 'Respects the business-critical flag but yields weaker evidence of real exploitability',
                    },
                    {
                        'id': 'full_exploit_foothold',
                        'label': 'Fully exploit the VPN CVE to establish an internal foothold as planned',
                        'label_ar': 'استغلال ثغرة VPN بالكامل لتأسيس موطئ قدم داخلي كما هو مخطط',
                        'description': 'Demonstrates maximum real-world impact but risks an outage on a flagged critical system',
                    },
                    {
                        'id': 'pivot_to_smtp',
                        'label': 'Leave the VPN alone for now and pursue the lower-risk open SMTP relay first',
                        'label_ar': 'تجنب VPN حالياً ومتابعة ثغرة تحويل SMTP المفتوح الأقل خطورة أولاً',
                        'description': 'Safer path but the SMTP finding is far less severe and delays proving the critical exposure',
                    },
                ],
                'transitions': {
                    'safe_poc_only': 'internal_lateral',
                    'full_exploit_foothold': 'internal_lateral',
                    'pivot_to_smtp': 'internal_lateral',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'internal_lateral',
                'title': 'Internal Lateral Movement',
                'title_ar': 'الحركة الجانبية الداخلية',
                'order': 2,
                'narrative_prompt': (
                    'From your internal foothold, you find a service account with weak Kerberoastable '
                    'credentials and local admin on a file server holding unencrypted employee SSNs and '
                    'a domain admin whose session is cached on a shared workstation. Cracking the service '
                    'account is quiet and low-risk; going for the cached domain admin session is faster '
                    'but far noisier and could trip EDR alerting the SOC mid-test. Choose your path.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'kerberoast_quiet',
                        'label': 'Kerberoast the service account and escalate slowly, minimizing detection risk',
                        'label_ar': 'تنفيذ Kerberoasting على حساب الخدمة والتصعيد ببطء لتقليل خطر الكشف',
                        'description': 'Realistic stealthy-attacker simulation but takes longer to reach domain admin',
                    },
                    {
                        'id': 'grab_cached_session',
                        'label': 'Extract the cached domain admin credentials from the shared workstation immediately',
                        'label_ar': 'استخراج بيانات اعتماد مدير النطاق المخبأة من محطة العمل المشتركة فوراً',
                        'description': 'Fast path to full domain compromise but likely triggers SOC alerts, testing their detection too',
                    },
                    {
                        'id': 'notify_client_first',
                        'label': 'Pause and notify the client contact before touching the domain admin session, given the SSN exposure',
                        'label_ar': 'التوقف وإخطار جهة الاتصال بالعميل قبل لمس جلسة مدير النطاق نظراً لتعرض أرقام الضمان الاجتماعي',
                        'description': 'Transparent and cautious with sensitive PII in play, but slows the engagement and may spook the client',
                    },
                ],
                'transitions': {'default': 'privilege_escalation'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'privilege_escalation',
                'title': 'Domain Compromise & Impact Validation',
                'title_ar': 'اختراق النطاق والتحقق من الأثر',
                'order': 3,
                'narrative_prompt': (
                    'You now effectively control the domain. To prove business impact for the report, '
                    'you could demonstrate access to the finance server\'s wire-transfer approval queue, '
                    'to the HR system\'s SSN database, or simply document domain admin access itself '
                    'without touching either sensitive system. The client wants compelling evidence for '
                    'the board, but the ROE requires minimizing handling of regulated data.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'document_access_only',
                        'label': 'Document domain admin access and list reachable systems without opening sensitive data',
                        'label_ar': 'توثيق وصول مدير النطاق وسرد الأنظمة القابلة للوصول دون فتح البيانات الحساسة',
                        'description': 'Fully compliant with data-minimization intent but may read as less convincing to the board',
                    },
                    {
                        'id': 'redacted_screenshot',
                        'label': 'Capture redacted screenshots proving access to the wire-transfer queue without executing any transfer',
                        'label_ar': 'التقاط لقطات شاشة معتمة تثبت الوصول لقائمة التحويلات دون تنفيذ أي تحويل',
                        'description': 'Strong, board-ready evidence of impact while avoiding actual fraud or data exposure',
                    },
                    {
                        'id': 'export_sample_ssn',
                        'label': 'Export a small sample of SSN records to prove the HR database is fully exposed',
                        'label_ar': 'تصدير عينة صغيرة من سجلات الضمان الاجتماعي لإثبات تعرض قاعدة بيانات الموارد البشرية بالكامل',
                        'description': 'Maximizes evidentiary weight but directly handles regulated PII against the ROE\'s intent',
                    },
                ],
                'transitions': {'default': 'reporting_debrief'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'reporting_debrief',
                'title': 'Reporting & Purple-Team Debrief',
                'title_ar': 'إعداد التقرير وجلسة الفريق البنفسجي',
                'order': 4,
                'narrative_prompt': (
                    'Testing concludes with full domain compromise achieved from an unauthenticated '
                    'external starting point. Based on the learner\'s earlier choices, the SOC either '
                    'caught the intrusion mid-test or never noticed at all. The client wants a debrief '
                    'that is honest about severity without causing panic, and a realistic remediation '
                    'roadmap given their small security team.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'attack_path_narrative',
                        'label': 'Lead the report with the full attack-path narrative from VPN CVE to domain admin',
                        'label_ar': 'البدء بسرد كامل لمسار الهجوم من ثغرة VPN إلى مدير النطاق',
                        'description': 'Makes the risk visceral and memorable for stakeholders, driving urgency for fixes',
                    },
                    {
                        'id': 'prioritized_remediation',
                        'label': 'Lead with a prioritized, resource-aware remediation roadmap the small team can realistically execute',
                        'label_ar': 'البدء بخارطة معالجة مرتبة الأولويات يمكن للفريق الصغير تنفيذها فعلياً',
                        'description': 'Pragmatic and actionable, though it may undersell the true severity of the finding',
                    },
                    {
                        'id': 'detection_gap_focus',
                        'label': 'Lead with the detection-gap analysis — what the SOC missed and why',
                        'label_ar': 'البدء بتحليل ثغرات الكشف — ما فاته مركز العمليات الأمنية ولماذا',
                        'description': 'Directly improves defensive capability for next time but is a harder conversation for the SOC team',
                    },
                ],
                'transitions': {},
                'max_phase_score': 10,
                'is_terminal': True,
            },
        ]
