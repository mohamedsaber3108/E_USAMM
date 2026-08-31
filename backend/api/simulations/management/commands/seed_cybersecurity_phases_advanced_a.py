"""
Seed guided-mode phases for Cybersecurity simulation templates.

Batch A of advanced-difficulty templates (split to avoid timeouts):
adds 5 playable phases each for 'advanced-hunting' and 'compliance-audit'.
Uses input_mode='choices' only (the only mode reliably rendered
by the frontend guided player).
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Cybersecurity simulation templates (advanced batch A: 2 templates)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run', action='store_true',
            help='Show what would be created without saving',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0

        templates_phases = {
            'advanced-hunting': self._advanced_hunting_phases(),
            'compliance-audit': self._compliance_audit_phases(),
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

    # ── advanced-hunting: Advanced Threat Hunting (advanced, 5 phases) ──────

    def _advanced_hunting_phases(self):
        return [
            {
                'phase_id': 'hypothesis_formation',
                'title': 'Hypothesis Formation',
                'title_ar': 'صياغة الفرضية',
                'order': 0,
                'narrative_prompt': (
                    'You are a senior threat hunter at a large bank. Threat intel reports a financially '
                    'motivated group known for "living off the land" — no malware, just abused admin tools — '
                    'targeting banks in your region. There is no active alert, only a vague MITRE ATT&CK '
                    'advisory (T1059, T1218, T1078). Your manager wants a hunting hypothesis by end of day. '
                    'You must pick where to focus limited hunting hours.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'hunt_admin_tools',
                        'label': 'Hypothesize abuse of PsExec/WMI/PowerShell for lateral movement',
                        'label_ar': 'فرضية إساءة استخدام أدوات الإدارة للحركة الجانبية',
                        'description': 'Matches the intel closely but is a huge, noisy haystack to search',
                    },
                    {
                        'id': 'hunt_valid_accounts',
                        'label': 'Hypothesize compromised valid accounts logging in from anomalous locations',
                        'label_ar': 'فرضية حسابات صالحة مخترقة تسجل الدخول من مواقع غير طبيعية',
                        'description': 'Narrower and higher signal, but may miss the actual technique used',
                    },
                ],
                'transitions': {
                    'hunt_admin_tools': 'data_source_selection',
                    'hunt_valid_accounts': 'data_source_selection',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'data_source_selection',
                'title': 'Data Source Triage',
                'title_ar': 'فرز مصادر البيانات',
                'order': 1,
                'narrative_prompt': (
                    'You have 3 candidate data sources with different tradeoffs: EDR process telemetry '
                    '(rich but only 30 days retained), authentication logs from the IdP (90 days, but no '
                    'process context), and network flow data (1 year retained, but high volume and no host '
                    'attribution without extra correlation work). The suspected activity may have started '
                    'weeks ago. Decide where to query first.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'query_edr',
                        'label': 'Query EDR for anomalous parent-child process chains',
                        'label_ar': 'استعلام EDR عن سلاسل عمليات أصل-فرع شاذة',
                        'description': 'Best fidelity for LOTL detection but limited lookback window',
                    },
                    {
                        'id': 'query_idp',
                        'label': 'Query IdP logs for impossible-travel and off-hours admin logins',
                        'label_ar': 'استعلام سجلات هوية المستخدم عن سفر مستحيل وتسجيل دخول خارج الدوام',
                        'description': 'Long retention, catches account misuse, but no process-level proof',
                    },
                    {
                        'id': 'query_netflow',
                        'label': 'Query network flows for beaconing patterns to rare external ASNs',
                        'label_ar': 'استعلام تدفقات الشبكة عن أنماط اتصال دوري لجهات خارجية نادرة',
                        'description': 'Longest history, but requires heavy correlation to attribute a host',
                    },
                ],
                'transitions': {
                    'query_edr': 'weak_signal_correlation',
                    'query_idp': 'weak_signal_correlation',
                    'query_netflow': 'weak_signal_correlation',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'weak_signal_correlation',
                'title': 'Correlating Weak Signals',
                'title_ar': 'ربط المؤشرات الضعيفة',
                'order': 2,
                'narrative_prompt': (
                    'Your query surfaces three weak, individually-inconclusive signals across a 3-week span: '
                    'a service account authenticating from a jump host at 3 AM local time twice, a rare use of '
                    '"rundll32" with an unusual export function on one server, and a single DNS query to a '
                    'domain registered 40 days ago that resolved once then went dormant. None alone would '
                    'trigger an alert. The SOC lead is skeptical this is worth escalating on weak evidence alone.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'build_timeline',
                        'label': 'Build a consolidated timeline linking all three signals to one asset chain',
                        'label_ar': 'بناء خط زمني موحد يربط المؤشرات الثلاثة بسلسلة أصول واحدة',
                        'description': 'Strong analytical rigor, takes time the attacker may use to move further',
                    },
                    {
                        'id': 'escalate_now',
                        'label': 'Escalate immediately as a probable active intrusion despite thin evidence',
                        'label_ar': 'التصعيد فوراً كاختراق نشط محتمل رغم قلة الأدلة',
                        'description': 'Fast, but risks credibility if it turns out to be a false positive',
                    },
                ],
                'transitions': {
                    'build_timeline': 'scope_expansion',
                    'escalate_now': 'scope_expansion',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'scope_expansion',
                'title': 'Scope Expansion Under Pressure',
                'title_ar': 'توسيع النطاق تحت الضغط',
                'order': 3,
                'narrative_prompt': (
                    'The timeline confirms compromise of the jump host and lateral movement toward the '
                    'wire-transfer approval system — a crown-jewel asset. Full forensic scoping of every '
                    'touched host would take 2 more days, but the wire-transfer system processes '
                    'same-day transfers each morning at 9 AM, six hours from now. The CISO wants a decision: '
                    'act now on partial evidence, or wait for complete scoping.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'freeze_wire_system',
                        'label': 'Freeze wire-transfer approvals now, finish scoping afterward',
                        'label_ar': 'تجميد موافقات التحويلات الآن مع إكمال تحديد النطاق لاحقاً',
                        'description': 'Protects money movement, but disrupts business and needs exec sign-off',
                    },
                    {
                        'id': 'silent_monitor',
                        'label': 'Silently monitor the wire-transfer system with extra logging, finish scoping first',
                        'label_ar': 'مراقبة صامتة لنظام التحويلات مع تسجيل إضافي وإكمال النطاق أولاً',
                        'description': 'Preserves business continuity but risks a fraudulent transfer going out',
                    },
                ],
                'transitions': {'default': 'threat_actor_attribution'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'threat_actor_attribution',
                'title': 'Attribution & Hunt Program Maturity',
                'title_ar': 'تحديد الجهة الفاعلة وتطوير برنامج الصيد',
                'order': 4,
                'narrative_prompt': (
                    'The intrusion is contained; no fraudulent transfer occurred. Tooling and infrastructure '
                    'overlap with a known financially motivated group, but not a perfect match — attribution '
                    'remains "moderate confidence." Based on the learner\'s earlier choices, the dwell time '
                    'before detection was either short (fast pivoting) or long (cautious scoping). Leadership '
                    'asks how to mature the hunting program going forward.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'invest_analytics',
                        'label': 'Invest in behavioral analytics to shorten future dwell time',
                        'label_ar': 'الاستثمار في التحليلات السلوكية لتقليص زمن البقاء مستقبلاً',
                        'description': 'Improves detection speed for weak-signal patterns like this one',
                    },
                    {
                        'id': 'invest_retention',
                        'label': 'Invest in extending EDR log retention to match network flow retention',
                        'label_ar': 'الاستثمار في تمديد فترة الاحتفاظ بسجلات EDR لتطابق سجلات الشبكة',
                        'description': 'Closes the visibility gap that slowed this hunt down',
                    },
                ],
                'transitions': {},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── compliance-audit: Compliance Security Audit (advanced, 5 phases) ──

    def _compliance_audit_phases(self):
        return [
            {
                'phase_id': 'audit_scoping',
                'title': 'Audit Scoping & Conflicting Frameworks',
                'title_ar': 'تحديد نطاق التدقيق والأطر المتعارضة',
                'order': 0,
                'narrative_prompt': (
                    'You are the lead compliance auditor for a SaaS company pursuing simultaneous GDPR, '
                    'SOC 2 Type II, and ISO 27001 conformance ahead of an enterprise deal. GDPR requires '
                    'data minimization and strict retention limits; the sales team wants maximal customer '
                    'usage-data retention for SOC 2 availability evidence; ISO 27001 wants documented risk '
                    'acceptance for any gap. You have 6 weeks and one auditor to scope this properly.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'unified_control_set',
                        'label': 'Build one unified control matrix mapping overlaps across all 3 frameworks',
                        'label_ar': 'بناء مصفوفة ضوابط موحدة تربط التداخلات بين الأطر الثلاثة',
                        'description': 'Efficient long-term but takes 2 of your 6 weeks just to build',
                    },
                    {
                        'id': 'sequential_audits',
                        'label': 'Audit each framework sequentially, starting with the one the deal requires most',
                        'label_ar': 'تدقيق كل إطار بالتتابع بدءاً بالأكثر أهمية للصفقة',
                        'description': 'Faster first result but risks contradictory findings across frameworks',
                    },
                ],
                'transitions': {
                    'unified_control_set': 'data_retention_conflict',
                    'sequential_audits': 'data_retention_conflict',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'data_retention_conflict',
                'title': 'The Data Retention Conflict',
                'title_ar': 'تعارض الاحتفاظ بالبيانات',
                'order': 1,
                'narrative_prompt': (
                    'You find customer usage logs, including some EU personal data, are retained '
                    'indefinitely — good for SOC 2 uptime evidence and product analytics, but a clear GDPR '
                    'storage-limitation violation. Engineering says the retention is baked into the analytics '
                    'pipeline and removing it would take a quarter. Legal wants a defensible position before '
                    'the SOC 2 auditor arrives next week.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'immediate_purge_policy',
                        'label': 'Mandate an immediate retention policy: purge/anonymize EU data past 90 days now',
                        'label_ar': 'فرض سياسة احتفاظ فورية: حذف أو إخفاء بيانات الاتحاد الأوروبي بعد 90 يوماً',
                        'description': 'Fixes the GDPR gap fast but may break SOC 2 availability evidence trails',
                    },
                    {
                        'id': 'documented_remediation_plan',
                        'label': 'Document a formal remediation plan with a firm deadline, disclose as a known gap',
                        'label_ar': 'توثيق خطة معالجة رسمية بموعد نهائي محدد والإفصاح عنها كثغرة معروفة',
                        'description': 'Auditor-acceptable under both frameworks but leaves real exposure open longer',
                    },
                ],
                'transitions': {
                    'immediate_purge_policy': 'vendor_risk_gap',
                    'documented_remediation_plan': 'vendor_risk_gap',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'vendor_risk_gap',
                'title': 'Third-Party Vendor Risk Gap',
                'title_ar': 'ثغرة مخاطر الطرف الثالث',
                'order': 2,
                'narrative_prompt': (
                    'Reviewing vendor risk management, you discover a critical subprocessor — the email '
                    'delivery provider handling password-reset emails — has no signed Data Processing '
                    'Agreement and no recent SOC 2 report on file, despite touching EU customer data. This is '
                    'a finding under GDPR Article 28, SOC 2 CC9.2, and ISO 27001 A.15. Procurement says '
                    'switching providers would take months; the vendor promises a DPA "soon."'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'suspend_vendor_data_flow',
                        'label': 'Suspend sending EU personal data to that vendor until a DPA is signed',
                        'label_ar': 'تعليق إرسال بيانات الاتحاد الأوروبي لهذا المزود حتى توقيع اتفاقية المعالجة',
                        'description': 'Closes the compliance gap immediately but may break password-reset emails',
                    },
                    {
                        'id': 'conditional_finding',
                        'label': 'Log a formal audit finding with a 30-day corrective action deadline, keep service running',
                        'label_ar': 'تسجيل ملاحظة تدقيق رسمية بموعد تصحيح 30 يوماً مع استمرار الخدمة',
                        'description': 'Keeps the product working but the exposure continues during the 30 days',
                    },
                ],
                'transitions': {
                    'suspend_vendor_data_flow': 'evidence_collection',
                    'conditional_finding': 'evidence_collection',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'evidence_collection',
                'title': 'Evidence Collection Under Time Pressure',
                'title_ar': 'جمع الأدلة تحت ضغط الوقت',
                'order': 3,
                'narrative_prompt': (
                    'With 3 days left before the external SOC 2 auditor\'s fieldwork, you still need evidence '
                    'for access-review controls across 40 systems. Automated evidence collection would give '
                    'broad but shallow coverage (screenshots and exports only); manual sampling of 10 '
                    'high-risk systems would give deep, defensible evidence but leave 30 systems uncovered. '
                    'The auditor has flagged access reviews as a focus area based on last year\'s findings.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'automated_broad',
                        'label': 'Run automated evidence collection across all 40 systems for full coverage',
                        'label_ar': 'تشغيل جمع أدلة آلي على جميع الأنظمة الأربعين لتحقيق تغطية كاملة',
                        'description': 'No coverage gaps but shallow evidence may draw auditor scrutiny',
                    },
                    {
                        'id': 'manual_deep_sample',
                        'label': 'Manually sample the 10 highest-risk systems with full walkthroughs',
                        'label_ar': 'أخذ عينة يدوية معمقة من الأنظمة العشرة الأعلى خطورة',
                        'description': 'Defensible depth on critical systems but 30 systems remain unsampled',
                    },
                ],
                'transitions': {'default': 'audit_report_and_remediation'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'audit_report_and_remediation',
                'title': 'Final Report & Remediation Roadmap',
                'title_ar': 'التقرير النهائي وخارطة طريق المعالجة',
                'order': 4,
                'narrative_prompt': (
                    'Fieldwork is complete. Findings include the earlier data retention and vendor DPA gaps, '
                    'plus 2 minor access-review exceptions. The SOC 2 report will likely carry a qualified '
                    'opinion unless a bridge letter with remediation commitments is issued. The board wants '
                    'the enterprise deal signed this quarter and is asking whether to disclose the qualified '
                    'opinion proactively or wait for the customer to ask.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'proactive_disclosure',
                        'label': 'Proactively disclose the qualified opinion and remediation roadmap to the customer',
                        'label_ar': 'الإفصاح المسبق عن الرأي المشروط وخارطة المعالجة للعميل',
                        'description': 'Builds trust and controls the narrative but risks stalling deal momentum',
                    },
                    {
                        'id': 'remediate_then_disclose',
                        'label': 'Fast-track remediation of the 2 minor findings first, then share a cleaner report',
                        'label_ar': 'تسريع معالجة الملاحظتين الثانويتين أولاً ثم مشاركة تقرير أنظف',
                        'description': 'Stronger final report but delays transparency with the customer',
                    },
                ],
                'transitions': {},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]
