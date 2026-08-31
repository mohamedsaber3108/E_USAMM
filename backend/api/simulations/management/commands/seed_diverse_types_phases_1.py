"""Seed phases for Diverse Types batch 1: debug-api-authentication-flow, debug-database-performance, debug-data-pipeline, mission-quarterly-campaign."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Diverse Types batch 1 (4 templates, 20 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'debug-api-authentication-flow': self._debug_api_authentication_flow(),
            'debug-database-performance': self._debug_database_performance(),
            'debug-data-pipeline': self._debug_data_pipeline(),
            'mission-quarterly-campaign': self._mission_quarterly_campaign(),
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
    # debug-api-authentication-flow
    # ------------------------------------------------------------------
    def _debug_api_authentication_flow(self):
        return [
            {
                'phase_id': 'symptom_triage',
                'title': 'Symptom Triage',
                'title_ar': 'فرز الأعراض',
                'order': 0,
                'narrative_prompt': (
                    'Production alerts fire at 2 AM: the mobile app login endpoint is returning '
                    '401 Unauthorized for roughly 30% of requests. The remaining 70% authenticate '
                    'normally. Customer support tickets are flooding in. You need to determine the '
                    'scope and likely subsystem before waking anyone else up.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'check_logs',
                        'label': 'Pull structured logs filtered by 401 responses and correlate with user attributes',
                        'label_ar': 'استخرج السجلات المنظمة المفلترة بردود 401 وارتبطها بخصائص المستخدمين',
                        'description': 'Identify patterns — are failures tied to specific regions, OAuth providers, or token types?',
                    },
                    {
                        'id': 'replay_request',
                        'label': 'Replay a failing request with verbose debug headers against staging',
                        'label_ar': 'أعد تشغيل طلب فاشل مع ترويسات تصحيح مفصلة على بيئة الاختبار',
                        'description': 'See the full auth pipeline response — JWT validation, session lookup, RBAC check.',
                    },
                    {
                        'id': 'compare_deploys',
                        'label': 'Compare the last two deployments for auth-related code changes',
                        'label_ar': 'قارن آخر نشرتين بحثاً عن تغييرات مرتبطة بالمصادقة',
                        'description': 'If this started after a deploy, the diff narrows the search fast.',
                    },
                ],
                'transitions': {
                    'check_logs': 'root_cause_investigation',
                    'replay_request': 'root_cause_investigation',
                    'compare_deploys': 'root_cause_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'root_cause_investigation',
                'title': 'Root Cause Investigation',
                'title_ar': 'التحقيق في السبب الجذري',
                'order': 1,
                'narrative_prompt': (
                    'Log analysis reveals: all failing requests carry JWT tokens signed with RS256, '
                    'while successful requests use tokens signed with the newer ES256 key. Last night\'s '
                    'deploy rotated the signing key but the token verification middleware still accepts '
                    'both algorithms. The issue is that the JWKS endpoint cache on 2 of 5 API pods is stale '
                    'and missing the old RS256 public key. You need to confirm the hypothesis.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'curl_jwks',
                        'label': 'cURL the JWKS endpoint from each pod directly and compare key sets',
                        'label_ar': 'نفذ cURL على نقطة JWKS من كل حاوية مباشرة وقارن مجموعات المفاتيح',
                        'description': 'Direct proof — if two pods are missing the RS256 key, that explains the 30/70 split.',
                    },
                    {
                        'id': 'cache_ttl',
                        'label': 'Check the JWKS cache TTL configuration and last refresh timestamps',
                        'label_ar': 'تحقق من إعدادات مدة بقاء ذاكرة JWKS التخزينية وآخر طوابع تحديث',
                        'description': 'If the cache TTL is 24 hours and the pods restarted at different times, the timing fits.',
                    },
                    {
                        'id': 'traffic_split',
                        'label': 'Correlate 401s with the load balancer pod routing to prove the pod-specific pattern',
                        'label_ar': 'اربط أخطاء 401 بتوجيه موزع الحمل للتأكد من النمط الخاص بالحاوية',
                        'description': 'If 401s only come from pods 3 and 4, this confirms the cache staleness theory.',
                    },
                ],
                'transitions': {
                    'curl_jwks': 'fix_decision',
                    'cache_ttl': 'fix_decision',
                    'traffic_split': 'fix_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'fix_decision',
                'title': 'Fix Decision',
                'title_ar': 'قرار الإصلاح',
                'order': 2,
                'narrative_prompt': (
                    'Confirmed: pods 3 and 4 are missing the RS256 public key in their JWKS cache. '
                    'The cache has a 24-hour TTL and those pods were not restarted during the key rotation. '
                    'You have three options — each has different blast radius and recovery time trade-offs. '
                    'The VP of Engineering is on Slack asking for an ETA.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'force_refresh',
                        'label': 'Hit the cache-invalidation admin endpoint on the two affected pods',
                        'label_ar': 'اضغط على نقطة إبطال الذاكرة المؤقتة الإدارية على الحاويتين المتأثرتين',
                        'description': 'Fastest fix — under 30 seconds. Risk: if the admin endpoint itself has a bug, you could break all auth.',
                    },
                    {
                        'id': 'rolling_restart',
                        'label': 'Trigger a rolling restart of all API pods to clear caches',
                        'label_ar': 'أطلق إعادة تشغيل تدريجية لجميع حاويات الواجهة لمسح الذاكرة المؤقتة',
                        'description': 'Safe and proven. Takes 5 minutes. Brief latency spike during restart.',
                    },
                    {
                        'id': 'hotfix_deploy',
                        'label': 'Deploy a hotfix that reduces JWKS cache TTL to 5 minutes',
                        'label_ar': 'انشر إصلاحاً سريعاً يقلل مدة ذاكرة JWKS التخزينية إلى 5 دقائق',
                        'description': 'Fixes root cause permanently. Takes 15+ minutes through the CI pipeline.',
                    },
                ],
                'transitions': {
                    'force_refresh': 'rollout_and_verify',
                    'rolling_restart': 'rollout_and_verify',
                    'hotfix_deploy': 'rollout_and_verify',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'rollout_and_verify',
                'title': 'Rollout & Verification',
                'title_ar': 'التطبيق والتحقق',
                'order': 3,
                'narrative_prompt': (
                    'You applied the fix. The 401 rate dropped from 30% to under 0.1% within two minutes. '
                    'But before declaring victory, you need to verify there is no lingering impact — '
                    'some users may have cached invalid sessions client-side, and the mobile app retry logic '
                    'may have created duplicate requests that need cleanup.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'synthetic_tests',
                        'label': 'Run the auth smoke-test suite against all pods and check for green',
                        'label_ar': 'شغّل مجموعة اختبارات المصادقة الأساسية على جميع الحاويات وتحقق من النجاح',
                        'description': 'Automated verification — covers JWT, OAuth, session, and API-key flows.',
                    },
                    {
                        'id': 'user_impact',
                        'label': 'Query affected user sessions and proactively force token refresh via push notification',
                        'label_ar': 'استعلم عن جلسات المستخدمين المتأثرين وأجبرهم على تحديث الرمز عبر إشعار',
                        'description': 'Proactive user recovery — prevents lingering 401s on older app versions.',
                    },
                    {
                        'id': 'monitor_metrics',
                        'label': 'Watch the real-time auth dashboard for 15 minutes to confirm steady state',
                        'label_ar': 'راقب لوحة المصادقة الفورية لمدة 15 دقيقة لتأكيد الاستقرار',
                        'description': 'Patient observation — catches delayed or cascading failures.',
                    },
                ],
                'transitions': {
                    'synthetic_tests': 'postmortem',
                    'user_impact': 'postmortem',
                    'monitor_metrics': 'postmortem',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'postmortem',
                'title': 'Postmortem & Prevention',
                'title_ar': 'تحليل ما بعد الحادثة والوقاية',
                'order': 4,
                'narrative_prompt': (
                    'The incident is resolved. Total downtime for affected users: 47 minutes. '
                    'The VP of Engineering wants a blameless postmortem by end of day. You need to '
                    'propose systemic changes that prevent this category of failure, not just patch '
                    'the specific JWKS cache issue.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'automated_rotation',
                        'label': 'Implement automated key rotation with pre-warming of all pod caches',
                        'label_ar': 'نفذ دوران مفاتيح آلي مع تسخين مسبق لذاكرات جميع الحاويات',
                        'description': 'Eliminates the manual step that caused the gap. Adds complexity to the deploy pipeline.',
                    },
                    {
                        'id': 'canary_auth',
                        'label': 'Add a canary auth check to the deploy pipeline that blocks rollout on auth failures',
                        'label_ar': 'أضف فحص مصادقة تجريبي لأنبوب النشر يمنع الطرح عند فشل المصادقة',
                        'description': 'Catches auth regressions before they reach production. Adds 2 minutes to deploys.',
                    },
                    {
                        'id': 'observability',
                        'label': 'Build an auth-health SLO dashboard with auto-rollback when error budget is exhausted',
                        'label_ar': 'أنشئ لوحة SLO لصحة المصادقة مع تراجع تلقائي عند استنفاد ميزانية الأخطاء',
                        'description': 'Systemic approach — any auth degradation triggers automated response.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 20,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # debug-database-performance
    # ------------------------------------------------------------------
    def _debug_database_performance(self):
        return [
            {
                'phase_id': 'alert_assessment',
                'title': 'Alert Assessment',
                'title_ar': 'تقييم التنبيه',
                'order': 0,
                'narrative_prompt': (
                    'Your monitoring system fires a critical alert: average API response time jumped '
                    'from 120ms to 2.4 seconds over the last 30 minutes. The application error rate '
                    'is still low, but timeout errors are starting to appear. The database CPU is at '
                    '94%. You need to quickly determine whether this is a query problem, a resource '
                    'problem, or a traffic problem.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'slow_query_log',
                        'label': 'Check the slow query log for new offenders in the last hour',
                        'label_ar': 'تحقق من سجل الاستعلامات البطيئة بحثاً عن مخالفين جدد في الساعة الأخيرة',
                        'description': 'If a new slow query appeared, it likely correlates with the spike.',
                    },
                    {
                        'id': 'connection_pool',
                        'label': 'Check active connections, waiting queries, and lock contention',
                        'label_ar': 'تحقق من الاتصالات النشطة والاستعلامات المنتظرة وتنازع الأقفال',
                        'description': 'High connection count or lock waits suggest contention, not query performance.',
                    },
                    {
                        'id': 'traffic_analysis',
                        'label': 'Compare current request volume against yesterday at the same time',
                        'label_ar': 'قارن حجم الطلبات الحالي بنفس الوقت أمس',
                        'description': 'If traffic doubled, the DB might simply be overwhelmed — scaling issue, not a bug.',
                    },
                ],
                'transitions': {
                    'slow_query_log': 'deep_diagnosis',
                    'connection_pool': 'deep_diagnosis',
                    'traffic_analysis': 'deep_diagnosis',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'deep_diagnosis',
                'title': 'Deep Diagnosis',
                'title_ar': 'التشخيص العميق',
                'order': 1,
                'narrative_prompt': (
                    'The slow query log reveals the culprit: a report query that joined 4 tables and '
                    'scanned 12 million rows now runs every 5 seconds instead of once per hour. A new '
                    'cron job was deployed yesterday that calls this endpoint in a tight loop. The query '
                    'itself uses a sequential scan on the orders table because the WHERE clause on '
                    'created_at does not match any index. You need to understand the full picture.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'explain_analyze',
                        'label': 'Run EXPLAIN ANALYZE on the offending query to see the execution plan',
                        'label_ar': 'شغّل EXPLAIN ANALYZE على الاستعلام المخالف لرؤية خطة التنفيذ',
                        'description': 'See exactly where time is spent — sequential scans, hash joins, sort spills to disk.',
                    },
                    {
                        'id': 'index_stats',
                        'label': 'Check pg_stat_user_indexes for unused indexes and missing index patterns',
                        'label_ar': 'تحقق من pg_stat_user_indexes بحثاً عن فهارس غير مستخدمة وأنماط فهرسة مفقودة',
                        'description': 'The created_at column might lack an index entirely, or the index might be bloated.',
                    },
                    {
                        'id': 'cron_audit',
                        'label': 'Audit the new cron job to understand why it calls the endpoint every 5 seconds',
                        'label_ar': 'دقق في مهمة الكرون الجديدة لفهم لماذا تستدعي النقطة كل 5 ثوانٍ',
                        'description': 'The cron interval might be a configuration error — fixing the caller is simpler.',
                    },
                ],
                'transitions': {
                    'explain_analyze': 'optimization_decision',
                    'index_stats': 'optimization_decision',
                    'cron_audit': 'optimization_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'optimization_decision',
                'title': 'Optimization Decision',
                'title_ar': 'قرار التحسين',
                'order': 2,
                'narrative_prompt': (
                    'EXPLAIN ANALYZE confirms: the query does a sequential scan on 12M rows, then a '
                    'nested loop join that amplifies to 48M row comparisons. Adding a composite index '
                    'on (created_at, status) would reduce the scan to 50K rows. But the cron job is '
                    'also misconfigured — it should run hourly, not every 5 seconds. You have two '
                    'problems to fix and the database is groaning under load right now.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'kill_cron_first',
                        'label': 'Immediately disable the cron job to relieve pressure, then optimize the query',
                        'label_ar': 'أوقف مهمة الكرون فوراً لتخفيف الضغط ثم حسّن الاستعلام',
                        'description': 'Stop the bleeding first. Risk: the report data goes stale until cron is re-enabled.',
                    },
                    {
                        'id': 'create_index',
                        'label': 'CREATE INDEX CONCURRENTLY on the orders table to fix the query without downtime',
                        'label_ar': 'أنشئ فهرساً بالتزامن على جدول الطلبات لإصلاح الاستعلام دون توقف',
                        'description': 'Fixes root cause. CONCURRENTLY avoids locking but takes time on 12M rows.',
                    },
                    {
                        'id': 'materialized_view',
                        'label': 'Create a materialized view for the report and refresh it hourly',
                        'label_ar': 'أنشئ عرضاً مادياً للتقرير وحدّثه كل ساعة',
                        'description': 'Decouples report reads from the live table. More architectural change.',
                    },
                ],
                'transitions': {
                    'kill_cron_first': 'implementation_execution',
                    'create_index': 'implementation_execution',
                    'materialized_view': 'implementation_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'implementation_execution',
                'title': 'Implementation & Execution',
                'title_ar': 'التنفيذ والتطبيق',
                'order': 3,
                'narrative_prompt': (
                    'You disabled the cron job and the database CPU dropped to 35% within minutes. '
                    'Now you need to implement the permanent fix. The index creation on 12M rows will '
                    'take about 8 minutes with CONCURRENTLY. The cron job needs its interval corrected '
                    'from 5 seconds to 1 hour. A developer admits they typed "5" thinking it was minutes, '
                    'not seconds. You also want to prevent this class of error from recurring.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'index_and_fix_cron',
                        'label': 'Create the index, fix the cron interval, and deploy both in one PR',
                        'label_ar': 'أنشئ الفهرس وأصلح فترة الكرون وانشر كليهما في طلب سحب واحد',
                        'description': 'Clean single-change solution. PR review adds 30 minutes.',
                    },
                    {
                        'id': 'guardrails',
                        'label': 'Fix the issue and add a CI check that validates cron intervals are >= 60 seconds',
                        'label_ar': 'أصلح المشكلة وأضف فحص CI يتحقق أن فترات الكرون >= 60 ثانية',
                        'description': 'Prevents the 5-second typo from ever happening again.',
                    },
                    {
                        'id': 'rate_limit_endpoint',
                        'label': 'Add server-side rate limiting on the report endpoint to cap at 1 request per minute',
                        'label_ar': 'أضف تحديد معدل من جانب الخادم على نقطة التقرير بحد أقصى طلب واحد في الدقيقة',
                        'description': 'Defense in depth — even if cron misconfigures again, the endpoint protects itself.',
                    },
                ],
                'transitions': {
                    'index_and_fix_cron': 'outcome_review',
                    'guardrails': 'outcome_review',
                    'rate_limit_endpoint': 'outcome_review',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'outcome_review',
                'title': 'Outcome Review',
                'title_ar': 'مراجعة النتائج',
                'order': 4,
                'narrative_prompt': (
                    'All fixes are deployed. The query now runs in 45ms (down from 8 seconds), '
                    'the cron job runs hourly, and the database CPU sits at 22%. The CTO asks for a '
                    'summary: what happened, what was the business impact, and what systemic improvements '
                    'will prevent similar incidents?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'runbook',
                        'label': 'Write a database performance runbook for on-call engineers',
                        'label_ar': 'اكتب دليل أداء قاعدة البيانات لمهندسي المناوبة',
                        'description': 'Institutional knowledge — the next on-call person can diagnose faster.',
                    },
                    {
                        'id': 'query_review_gate',
                        'label': 'Propose mandatory EXPLAIN ANALYZE review for queries touching tables over 1M rows',
                        'label_ar': 'اقترح مراجعة EXPLAIN ANALYZE إلزامية للاستعلامات على جداول تتجاوز مليون صف',
                        'description': 'Catches slow queries before they hit production. Adds friction to development.',
                    },
                    {
                        'id': 'auto_scaling',
                        'label': 'Recommend read replicas with automatic query routing for report workloads',
                        'label_ar': 'أوصِ بنسخ قراءة مع توجيه استعلامات تلقائي لأحمال التقارير',
                        'description': 'Architectural improvement — isolates analytical queries from transactional ones.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # debug-data-pipeline
    # ------------------------------------------------------------------
    def _debug_data_pipeline(self):
        return [
            {
                'phase_id': 'pipeline_failure_alert',
                'title': 'Pipeline Failure Alert',
                'title_ar': 'تنبيه فشل خط البيانات',
                'order': 0,
                'narrative_prompt': (
                    'The daily ETL pipeline that feeds the analytics dashboard failed at 4 AM. '
                    'The business team discovers it at 9 AM when the dashboard shows yesterday\'s data. '
                    'The pipeline has 6 stages: extract from 3 APIs, transform/clean, deduplicate, '
                    'validate schema, load to warehouse, and refresh materialized views. The Airflow '
                    'DAG shows the "transform" task failed with an OOM error.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'check_data_volume',
                        'label': 'Check if the source data volume spiked unusually overnight',
                        'label_ar': 'تحقق مما إذا كان حجم البيانات المصدرية قد ارتفع بشكل غير عادي ليلاً',
                        'description': 'An unexpected data surge could explain the OOM — maybe a bulk import upstream.',
                    },
                    {
                        'id': 'check_code_changes',
                        'label': 'Review recent commits to the transform logic for memory-intensive changes',
                        'label_ar': 'راجع الالتزامات الأخيرة على منطق التحويل بحثاً عن تغييرات كثيفة الذاكرة',
                        'description': 'A new transformation step might load too much into memory at once.',
                    },
                    {
                        'id': 'check_infrastructure',
                        'label': 'Verify the Airflow worker node resources and check for competing jobs',
                        'label_ar': 'تحقق من موارد عقدة عامل Airflow وابحث عن مهام متنافسة',
                        'description': 'Another heavy job might have consumed memory on the shared worker node.',
                    },
                ],
                'transitions': {
                    'check_data_volume': 'root_cause_analysis',
                    'check_code_changes': 'root_cause_analysis',
                    'check_infrastructure': 'root_cause_analysis',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'root_cause_analysis',
                'title': 'Root Cause Analysis',
                'title_ar': 'تحليل السبب الجذري',
                'order': 1,
                'narrative_prompt': (
                    'Investigation reveals two concurrent issues: (1) a partner API sent 5x the normal '
                    'data volume because they ran a backfill without notifying you, and (2) last week\'s '
                    'code change added a pandas groupby operation that loads the entire dataset into memory '
                    'before aggregating. On a normal day the data fits; with 5x volume it OOM-kills the worker. '
                    'You need to fix both the immediate failure and the fragile architecture.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'chunk_processing',
                        'label': 'Refactor the transform to process data in chunks instead of loading everything at once',
                        'label_ar': 'أعد هيكلة التحويل لمعالجة البيانات على دفعات بدلاً من تحميل كل شيء مرة واحدة',
                        'description': 'Solves the memory issue permanently regardless of data volume growth.',
                    },
                    {
                        'id': 'increase_resources',
                        'label': 'Increase the worker memory allocation and add auto-scaling',
                        'label_ar': 'زد تخصيص ذاكرة العامل وأضف التوسع التلقائي',
                        'description': 'Quick fix — buys time but does not address the fundamental memory pattern.',
                    },
                    {
                        'id': 'switch_to_spark',
                        'label': 'Migrate the transform from pandas to PySpark for distributed processing',
                        'label_ar': 'انقل التحويل من pandas إلى PySpark للمعالجة الموزعة',
                        'description': 'Scales horizontally but adds operational complexity and a Spark cluster cost.',
                    },
                ],
                'transitions': {
                    'chunk_processing': 'recovery_decision',
                    'increase_resources': 'recovery_decision',
                    'switch_to_spark': 'recovery_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'recovery_decision',
                'title': 'Recovery Decision',
                'title_ar': 'قرار الاستعادة',
                'order': 2,
                'narrative_prompt': (
                    'The business team needs the dashboard updated urgently — the CEO has a board meeting '
                    'at 2 PM and will present the analytics. The permanent fix (chunked processing) will '
                    'take 3 hours to implement and test. The dashboard is showing data that is now 30 hours '
                    'stale. You need a recovery strategy that gets fresh data loaded before the meeting.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'manual_backfill',
                        'label': 'Run a manual backfill with increased memory on a dedicated instance',
                        'label_ar': 'شغّل تعبئة يدوية بذاكرة أكبر على نسخة مخصصة',
                        'description': 'Brute force — should work for today. Not sustainable for repeated failures.',
                    },
                    {
                        'id': 'partial_load',
                        'label': 'Load only the critical metrics subset needed for the board meeting',
                        'label_ar': 'حمّل فقط المقاييس الحرجة المطلوبة لاجتماع مجلس الإدارة',
                        'description': 'Faster — skip non-essential transformations. Dashboard shows partial data.',
                    },
                    {
                        'id': 'parallel_track',
                        'label': 'Have one engineer do the manual backfill while you implement the chunked fix',
                        'label_ar': 'كلّف مهندساً بالتعبئة اليدوية بينما تنفذ أنت إصلاح المعالجة على دفعات',
                        'description': 'Parallel effort — covers both the immediate need and the long-term fix.',
                    },
                ],
                'transitions': {
                    'manual_backfill': 'hardening',
                    'partial_load': 'hardening',
                    'parallel_track': 'hardening',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'hardening',
                'title': 'Pipeline Hardening',
                'title_ar': 'تقوية خط البيانات',
                'order': 3,
                'narrative_prompt': (
                    'The board meeting went well — data was loaded in time. Now you need to harden the '
                    'pipeline so this class of failure does not recur. The pipeline currently has no data '
                    'volume checks, no memory monitoring, no alerting on data freshness, and no SLA with '
                    'the partner APIs about volume expectations.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'circuit_breaker',
                        'label': 'Add a circuit breaker that halts ingestion if source volume exceeds 3x the rolling average',
                        'label_ar': 'أضف قاطع دائرة يوقف الاستيعاب إذا تجاوز حجم المصدر 3 أضعاف المتوسط المتحرك',
                        'description': 'Prevents surprise data surges from crashing the pipeline.',
                    },
                    {
                        'id': 'data_contracts',
                        'label': 'Establish data contracts with partner APIs that include volume SLAs and change notifications',
                        'label_ar': 'أنشئ عقود بيانات مع واجهات الشركاء تتضمن اتفاقيات حجم وإشعارات تغيير',
                        'description': 'Organizational fix — partners must notify before backfills or schema changes.',
                    },
                    {
                        'id': 'observability_suite',
                        'label': 'Build a pipeline health dashboard with freshness SLOs and auto-paging on breach',
                        'label_ar': 'أنشئ لوحة صحة خط البيانات مع أهداف حداثة وتنبيه تلقائي عند الخرق',
                        'description': 'You should have been alerted at 4 AM, not discovered the failure at 9 AM.',
                    },
                ],
                'transitions': {
                    'circuit_breaker': 'outcome_assessment',
                    'data_contracts': 'outcome_assessment',
                    'observability_suite': 'outcome_assessment',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'outcome_assessment',
                'title': 'Outcome Assessment',
                'title_ar': 'تقييم النتائج',
                'order': 4,
                'narrative_prompt': (
                    'Two weeks after hardening: the pipeline has handled 3 data volume spikes gracefully, '
                    'the chunked processing uses 60% less memory, and the freshness SLO dashboard caught '
                    'a minor extraction delay before it impacted users. The data engineering manager asks '
                    'you to present lessons learned to the broader engineering organization.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'design_patterns',
                        'label': 'Present a "defensive data pipeline" design pattern library for all teams',
                        'label_ar': 'قدّم مكتبة أنماط تصميم "خط بيانات دفاعي" لجميع الفرق',
                        'description': 'Share reusable patterns: chunking, circuit breakers, idempotency, data contracts.',
                    },
                    {
                        'id': 'chaos_engineering',
                        'label': 'Propose chaos engineering for data pipelines — inject volume spikes in staging',
                        'label_ar': 'اقترح هندسة الفوضى لخطوط البيانات — حقن ارتفاعات حجم في بيئة الاختبار',
                        'description': 'Test resilience proactively instead of waiting for production failures.',
                    },
                    {
                        'id': 'cost_analysis',
                        'label': 'Show the cost of pipeline failures: stale dashboards, delayed decisions, engineer hours',
                        'label_ar': 'أظهر تكلفة فشل خطوط البيانات: لوحات قديمة وقرارات متأخرة وساعات مهندسين',
                        'description': 'Build the business case for investing in pipeline reliability.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 20,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # mission-quarterly-campaign
    # ------------------------------------------------------------------
    def _mission_quarterly_campaign(self):
        return [
            {
                'phase_id': 'campaign_briefing',
                'title': 'Campaign Briefing',
                'title_ar': 'ملخص الحملة',
                'order': 0,
                'narrative_prompt': (
                    'You are the marketing lead for a B2B SaaS company. The Q4 push starts in 3 weeks '
                    'and the CEO wants an "aggressive" campaign to hit the annual revenue target. '
                    'You have $120K budget, a team of 4, and the product team just shipped a major feature '
                    'upgrade. Current pipeline covers only 65% of the Q4 target. You need a campaign '
                    'strategy that closes the 35% gap.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'demand_gen_blitz',
                        'label': 'Launch a multi-channel demand generation blitz targeting high-intent accounts',
                        'label_ar': 'أطلق حملة توليد طلب متعددة القنوات تستهدف الحسابات عالية النية',
                        'description': 'Paid search, LinkedIn ads, webinars, and content syndication — wide net.',
                    },
                    {
                        'id': 'abm_focus',
                        'label': 'Focus on Account-Based Marketing for the top 50 enterprise prospects',
                        'label_ar': 'ركز على التسويق القائم على الحسابات لأفضل 50 عميلاً محتملاً مؤسسياً',
                        'description': 'Fewer targets, higher deal size. Risk: longer sales cycles may not close in Q4.',
                    },
                    {
                        'id': 'existing_expansion',
                        'label': 'Prioritize expansion campaigns to upsell existing customers on the new feature',
                        'label_ar': 'أعطِ الأولوية لحملات التوسع لترقية العملاء الحاليين على الميزة الجديدة',
                        'description': 'Fastest path to revenue — no new sales cycle. Limited by current customer base.',
                    },
                ],
                'transitions': {
                    'demand_gen_blitz': 'resource_allocation',
                    'abm_focus': 'resource_allocation',
                    'existing_expansion': 'resource_allocation',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'resource_allocation',
                'title': 'Resource Allocation',
                'title_ar': 'تخصيص الموارد',
                'order': 1,
                'narrative_prompt': (
                    'Strategy approved. Now you need to allocate the $120K budget and 4 team members '
                    'across channels. Historical data shows: paid search converts at 3.2% with $85 CPA, '
                    'LinkedIn converts at 1.8% with $140 CPA, webinars convert at 5.1% with $45 CPA '
                    'but take 3 weeks to produce. The new product feature lacks case studies and social proof. '
                    'How do you split the budget?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'data_driven_split',
                        'label': 'Allocate proportionally by historical ROAS: 50% paid search, 15% LinkedIn, 35% webinars',
                        'label_ar': 'وزع بالتناسب حسب العائد التاريخي: 50% بحث مدفوع، 15% لينكدإن، 35% ندوات',
                        'description': 'Optimizes for proven channels. Risk: past performance may not predict Q4 dynamics.',
                    },
                    {
                        'id': 'bet_on_webinars',
                        'label': 'Go heavy on webinars (60%) since they convert best and showcase the new feature',
                        'label_ar': 'ركز بشدة على الندوات (60%) لأنها الأفضل تحويلاً وتعرض الميزة الجديدة',
                        'description': 'Best conversion rate but high execution risk — 3 webinars in 3 weeks is grueling.',
                    },
                    {
                        'id': 'test_and_scale',
                        'label': 'Start with small tests on all channels for week 1, then scale the winner',
                        'label_ar': 'ابدأ باختبارات صغيرة على جميع القنوات للأسبوع الأول ثم وسّع الفائز',
                        'description': 'Data-driven but burns a week of the 3-week window on testing.',
                    },
                ],
                'transitions': {
                    'data_driven_split': 'mid_campaign_pivot',
                    'bet_on_webinars': 'mid_campaign_pivot',
                    'test_and_scale': 'mid_campaign_pivot',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'mid_campaign_pivot',
                'title': 'Mid-Campaign Pivot',
                'title_ar': 'تعديل منتصف الحملة',
                'order': 2,
                'narrative_prompt': (
                    'Week 2 results: paid search is performing well (3.5% conversion, $78 CPA) but '
                    'LinkedIn is underperforming badly (0.9% conversion, $210 CPA). Meanwhile, the first '
                    'webinar had 400 registrants but only 90 attendees (22.5% show rate) because it '
                    'conflicted with a major industry conference. The sales team reports that leads from '
                    'the feature-launch email to existing customers are converting 4x faster than new leads. '
                    'You have $60K of the budget remaining.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'cut_linkedin',
                        'label': 'Kill LinkedIn spend, redirect to paid search and double down on customer expansion',
                        'label_ar': 'أوقف إنفاق لينكدإن وأعد توجيهه للبحث المدفوع وضاعف التوسع مع العملاء',
                        'description': 'Follow the data — move money to what works. Sacrifices brand awareness.',
                    },
                    {
                        'id': 'fix_linkedin',
                        'label': 'Rework LinkedIn targeting and creative before cutting — the audience is right, the message may be wrong',
                        'label_ar': 'أعد صياغة استهداف وإبداع لينكدإن قبل الإلغاء — الجمهور صحيح والرسالة قد تكون خاطئة',
                        'description': 'Give it one more week with new creative. Risk: sunk cost if it still fails.',
                    },
                    {
                        'id': 'hybrid_approach',
                        'label': 'Shift to retargeting-only on LinkedIn, scale paid search, and launch a customer referral program',
                        'label_ar': 'حوّل لينكدإن لإعادة الاستهداف فقط ووسّع البحث المدفوع وأطلق برنامج إحالة عملاء',
                        'description': 'Balances cutting losses with maintaining some LinkedIn presence. Adds referral channel.',
                    },
                ],
                'transitions': {
                    'cut_linkedin': 'execution_sprint',
                    'fix_linkedin': 'execution_sprint',
                    'hybrid_approach': 'execution_sprint',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'execution_sprint',
                'title': 'Final Execution Sprint',
                'title_ar': 'سباق التنفيذ النهائي',
                'order': 3,
                'narrative_prompt': (
                    'Week 3, the final push. Pipeline coverage is now at 82% of the Q4 target — up from '
                    '65% at the start. The sales team has 45 qualified opportunities from the campaign. '
                    'But the CFO just froze $20K of your remaining budget due to a company-wide cost review. '
                    'You have $15K left and need to maximize the last week of the quarter.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'sales_enablement',
                        'label': 'Shift to pure sales enablement: build battle cards, ROI calculators, and close kits',
                        'label_ar': 'حوّل لتمكين المبيعات البحت: بطاقات منافسة وحاسبات عائد وحقائب إغلاق',
                        'description': 'Help sales close the 45 existing opportunities rather than generating new ones.',
                    },
                    {
                        'id': 'urgency_campaign',
                        'label': 'Launch a limited-time offer: 20% discount for contracts signed before quarter end',
                        'label_ar': 'أطلق عرضاً محدود الوقت: خصم 20% للعقود الموقعة قبل نهاية الربع',
                        'description': 'Creates urgency. Risk: sets a discounting precedent and reduces deal value.',
                    },
                    {
                        'id': 'executive_outreach',
                        'label': 'Coordinate CEO-to-CEO outreach for the top 10 highest-value opportunities',
                        'label_ar': 'نسّق تواصل مدير تنفيذي لمدير تنفيذي لأعلى 10 فرص قيمة',
                        'description': 'Executive sponsorship accelerates enterprise deals. High-touch, not scalable.',
                    },
                ],
                'transitions': {
                    'sales_enablement': 'campaign_outcome',
                    'urgency_campaign': 'campaign_outcome',
                    'executive_outreach': 'campaign_outcome',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'campaign_outcome',
                'title': 'Campaign Outcome',
                'title_ar': 'نتائج الحملة',
                'order': 4,
                'narrative_prompt': (
                    'Quarter end results: the campaign generated $890K in pipeline against a $750K target, '
                    'with $520K closed-won (69% of target). The customer expansion track contributed 40% '
                    'of closed revenue — a channel the team had underestimated. The CEO asks for a '
                    'retrospective and Q1 planning recommendations.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'channel_analysis',
                        'label': 'Present a full channel attribution analysis showing CAC, LTV, and payback period by source',
                        'label_ar': 'قدّم تحليل إسناد قنوات كاملاً يظهر تكلفة الاستحواذ والقيمة الدائمة وفترة الاسترداد حسب المصدر',
                        'description': 'Data-driven retrospective that shapes Q1 budget allocation.',
                    },
                    {
                        'id': 'process_improvements',
                        'label': 'Focus the retrospective on process failures: the budget freeze, slow creative production, show-rate issue',
                        'label_ar': 'ركز التحليل الاسترجاعي على إخفاقات العملية: تجميد الميزانية وبطء إنتاج الإبداع ومشكلة الحضور',
                        'description': 'Fix the system, not just the numbers. Operational efficiency for Q1.',
                    },
                    {
                        'id': 'expansion_first',
                        'label': 'Propose making customer expansion the primary Q1 strategy based on its outperformance',
                        'label_ar': 'اقترح جعل توسع العملاء الاستراتيجية الأولية للربع الأول بناءً على أدائها المتفوق',
                        'description': 'Double down on what worked. Risk: ceiling on expansion limits long-term growth.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]
