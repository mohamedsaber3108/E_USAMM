"""Seed phases for Data Analysis templates batch 2: predictive-analytics, etl-basics, data-warehouse, data-governance, ml-basics."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Data Analysis templates batch 2 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'predictive-analytics': self._predictive_analytics(),
            'etl-basics': self._etl_basics(),
            'data-warehouse': self._data_warehouse(),
            'data-governance': self._data_governance(),
            'ml-basics': self._ml_basics(),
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

    def _predictive_analytics(self):
        return [
            {'phase_id': 'business_framing', 'title': 'Business Problem Framing', 'title_ar': 'تأطير المشكلة التجارية', 'order': 0,
             'narrative_prompt': 'You are a data analyst at a subscription box company. Monthly churn is 8% and rising. The CEO wants to "predict who will churn and stop them." Before building a model, you need to define exactly what you are predicting and what action the prediction enables.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'define_target', 'label': 'Define churn precisely: no activity for 30 days? Cancel event? Non-renewal?', 'label_ar': 'حدد الخسارة بدقة: لا نشاط 30 يوماً؟ حدث إلغاء؟ عدم تجديد؟', 'description': 'The definition determines what the model learns'},
                 {'id': 'action_first', 'label': 'Start with the action: what intervention will we offer at-risk users?', 'label_ar': 'ابدأ بالإجراء: ما التدخل الذي سنقدمه للمستخدمين المعرضين؟', 'description': 'A prediction without an action is just trivia'},
                 {'id': 'baseline', 'label': 'Establish baseline: what does the retention team do today without predictions?', 'label_ar': 'حدد خط الأساس: ماذا يفعل فريق الاحتفاظ اليوم بدون تنبؤات؟', 'description': 'The model only matters if it beats current heuristics'},
             ],
             'transitions': {'define_target': 'feature_eng', 'action_first': 'feature_eng', 'baseline': 'feature_eng'},
             'max_phase_score': 20},
            {'phase_id': 'feature_eng', 'title': 'Feature Engineering', 'title_ar': 'هندسة الميزات', 'order': 1,
             'narrative_prompt': 'Target defined: predict cancellation within 30 days. Now select features. You have: login frequency, pages viewed, support tickets filed, payment failures, subscription age, plan type, and NPS survey responses. Not all features are equally useful, and some may leak future information.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'behavioral', 'label': 'Focus on behavioral trends: declining engagement over 2 weeks', 'label_ar': 'ركز على الاتجاهات السلوكية: انخفاض التفاعل خلال أسبوعين', 'description': 'Trends are more predictive than snapshots'},
                 {'id': 'all_features', 'label': 'Include all available features and let the model select', 'label_ar': 'تضمين جميع الميزات المتاحة ودع النموذج يختار', 'description': 'Let algorithms find patterns humans miss'},
                 {'id': 'domain_curated', 'label': 'Curate features based on domain knowledge from the retention team', 'label_ar': 'اختيار الميزات بناءً على المعرفة المجالية من فريق الاحتفاظ', 'description': 'Start with what experts know, then add data-driven features'},
             ],
             'transitions': {'behavioral': 'model_selection', 'all_features': 'model_selection', 'domain_curated': 'model_selection'},
             'max_phase_score': 25},
            {'phase_id': 'model_selection', 'title': 'Model Selection & Training', 'title_ar': 'اختيار النموذج والتدريب', 'order': 2,
             'narrative_prompt': 'Features are ready. Choose a modeling approach. The retention team wants to understand WHY users churn (interpretability), but the ML engineer wants to optimize for prediction accuracy. You have 18 months of data with 50K users. Class imbalance: 8% churners vs 92% active.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'logistic', 'label': 'Logistic regression: interpretable, fast, handles imbalance with weights', 'label_ar': 'انحدار لوجستي: قابل للتفسير، سريع، يتعامل مع الاختلال بالأوزان', 'description': 'Strong baseline, coefficients tell the "why"'},
                 {'id': 'xgboost', 'label': 'XGBoost with SHAP explanations for interpretability', 'label_ar': 'XGBoost مع تفسيرات SHAP للشفافية', 'description': 'Best of both worlds: accuracy + post-hoc interpretability'},
                 {'id': 'ensemble', 'label': 'Ensemble: logistic for explanations, XGBoost for scoring', 'label_ar': 'مجموعة: لوجستي للتفسير، XGBoost للتسجيل', 'description': 'Two models serving different purposes'},
             ],
             'transitions': {'logistic': 'validation', 'xgboost': 'validation', 'ensemble': 'validation'},
             'max_phase_score': 25},
            {'phase_id': 'validation', 'title': 'Model Validation & Deployment', 'title_ar': 'التحقق من النموذج والنشر', 'order': 3,
             'narrative_prompt': 'Model trained: AUC = 0.82, precision at top decile = 65%. The retention team can call 100 users/week. If you send them the top 100 predicted churners, 65 will actually be at risk. Without the model, they call randomly and hit ~8%. Big improvement. But there\'s a catch: the model performs worse for new users (< 3 months) because it lacks behavioral history.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'segment_models', 'label': 'Build separate models for new vs established users', 'label_ar': 'بناء نماذج منفصلة للمستخدمين الجدد مقابل القدامى', 'description': 'Different features work for different segments'},
                 {'id': 'cold_start', 'label': 'Use onboarding behavior as early signals for new users', 'label_ar': 'استخدام سلوك التهيئة كإشارات مبكرة للمستخدمين الجدد', 'description': 'First-week actions predict long-term retention'},
                 {'id': 'rule_hybrid', 'label': 'Rules for new users (< 3 months), ML model for established', 'label_ar': 'قواعد للجدد (< 3 أشهر)، نموذج للقدامى', 'description': 'Pragmatic hybrid — simple where data is sparse'},
             ],
             'transitions': {'default': 'impact_measurement'},
             'max_phase_score': 20},
            {'phase_id': 'impact_measurement', 'title': 'Measuring Predictive Impact', 'title_ar': 'قياس الأثر التنبؤي', 'order': 4,
             'narrative_prompt': 'Model is deployed. After 3 months, churn dropped from 8% to 6.5%. But is that because of the model, or because the product team also improved onboarding? You need to isolate the model\'s contribution.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'holdout', 'label': 'Run a holdout: 80% get model-guided outreach, 20% get random', 'label_ar': 'تشغيل مجموعة حجب: 80% بتوجيه النموذج، 20% عشوائي', 'description': 'Clean A/B test of model impact'},
                 {'id': 'attribution', 'label': 'Multi-touch attribution: model prediction → outreach → retention', 'label_ar': 'إسناد متعدد اللمسات: تنبؤ ← تواصل ← احتفاظ', 'description': 'Track the full chain from prediction to outcome'},
                 {'id': 'value_calc', 'label': 'Calculate saved revenue: predicted churners who stayed × LTV', 'label_ar': 'حساب الإيرادات المحفوظة: المتنبأ بخسارتهم الذين بقوا × القيمة', 'description': 'Business impact in dollars, even if causally imperfect'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _etl_basics(self):
        return [
            {'phase_id': 'source_assessment', 'title': 'Data Source Assessment', 'title_ar': 'تقييم مصادر البيانات', 'order': 0,
             'narrative_prompt': 'You are building an ETL pipeline for a fintech company. Data sources: a PostgreSQL transactional database (1M rows/day), a third-party API for market data (rate-limited to 1000 calls/hour), CSV files from a partner bank (uploaded weekly via SFTP), and Salesforce for customer data. Design the extraction strategy.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'cdc', 'label': 'Change Data Capture for PostgreSQL, batch for the rest', 'label_ar': 'التقاط تغيير البيانات لـPostgreSQL، دفعات للباقي', 'description': 'Real-time for high-volume source, efficient for others'},
                 {'id': 'full_load', 'label': 'Full load nightly for all sources', 'label_ar': 'تحميل كامل ليلاً لجميع المصادر', 'description': 'Simple but slow — 1M rows takes time to re-extract nightly'},
                 {'id': 'incremental', 'label': 'Incremental extraction using timestamps/watermarks', 'label_ar': 'استخراج تزايدي باستخدام الطوابع الزمنية', 'description': 'Efficient, requires reliable timestamp columns'},
             ],
             'transitions': {'cdc': 'transform_design', 'full_load': 'transform_design', 'incremental': 'transform_design'},
             'max_phase_score': 20},
            {'phase_id': 'transform_design', 'title': 'Transformation Design', 'title_ar': 'تصميم التحويل', 'order': 1,
             'narrative_prompt': 'Data is extracted into a staging area. Now transform it. Key challenges: the PostgreSQL dates are UTC, the API returns timestamps in EST, the CSV has dates as "DD/MM/YYYY" strings, and Salesforce uses its own datetime format. Also, customer IDs across sources don\'t match — PostgreSQL uses UUID, API uses email, CSV uses account number.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'elt', 'label': 'ELT approach: load raw into warehouse, transform with dbt', 'label_ar': 'نهج ELT: تحميل خام في المستودع، تحويل بـdbt', 'description': 'Modern approach — warehouse compute is cheap, SQL-based transforms'},
                 {'id': 'python_etl', 'label': 'Python ETL: transform in-flight with pandas/PySpark', 'label_ar': 'ETL بـPython: تحويل أثناء التنقل مع pandas/PySpark', 'description': 'More control, can handle complex logic'},
                 {'id': 'medallion', 'label': 'Medallion architecture: bronze (raw) → silver (cleaned) → gold (business)', 'label_ar': 'بنية ميدالية: برونز (خام) ← فضي (نظيف) ← ذهبي (تجاري)', 'description': 'Layered approach, easy to debug and reprocess'},
             ],
             'transitions': {'elt': 'quality_checks', 'python_etl': 'quality_checks', 'medallion': 'quality_checks'},
             'max_phase_score': 25},
            {'phase_id': 'quality_checks', 'title': 'Data Quality & Testing', 'title_ar': 'جودة البيانات والاختبار', 'order': 2,
             'narrative_prompt': 'Pipeline runs but produces wrong numbers. A $50M transaction appeared (should be $50K — the CSV had a comma-format issue). 200 customers got duplicated because the identity resolution matched on email but some customers have multiple emails. The finance team reported the error after it hit their dashboard.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'great_expectations', 'label': 'Implement Great Expectations with automated data quality checks', 'label_ar': 'تنفيذ Great Expectations مع فحوصات جودة آلية', 'description': 'Schema validation, statistical checks, anomaly detection'},
                 {'id': 'dbt_tests', 'label': 'Add dbt tests: unique, not_null, accepted_values, relationships', 'label_ar': 'إضافة اختبارات dbt: فريد، ليس فارغاً، قيم مقبولة', 'description': 'SQL-native testing, runs with every dbt build'},
                 {'id': 'circuit_breaker', 'label': 'Build circuit breakers: halt pipeline if row counts or sums deviate >10%', 'label_ar': 'بناء قواطع دائرة: أوقف خط الأنابيب إذا انحرفت الأعداد >10%', 'description': 'Prevent bad data from reaching downstream consumers'},
             ],
             'transitions': {'great_expectations': 'orchestration', 'dbt_tests': 'orchestration', 'circuit_breaker': 'orchestration'},
             'max_phase_score': 25},
            {'phase_id': 'orchestration', 'title': 'Pipeline Orchestration', 'title_ar': 'تنسيق خط الأنابيب', 'order': 3,
             'narrative_prompt': 'Quality checks are in place. Now orchestrate the pipeline. The API extraction must finish before transformation starts. The CSV arrives unpredictably (sometimes Tuesday, sometimes Thursday). Salesforce sync takes 45 minutes. The dashboard refresh must happen before the 8 AM exec meeting.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'airflow', 'label': 'Apache Airflow with DAGs for dependency management', 'label_ar': 'Apache Airflow مع DAGs لإدارة التبعيات', 'description': 'Industry standard, steep learning curve'},
                 {'id': 'event_driven', 'label': 'Event-driven: trigger transforms when extraction completes', 'label_ar': 'مبني على الأحداث: تشغيل التحويلات عند اكتمال الاستخراج', 'description': 'No wasted waiting, more complex to debug'},
                 {'id': 'simple_cron', 'label': 'Simple cron schedule with Slack alerts on failure', 'label_ar': 'جدول cron بسيط مع تنبيهات Slack عند الفشل', 'description': 'Simple, works until complexity grows'},
             ],
             'transitions': {'default': 'monitoring'},
             'max_phase_score': 20},
            {'phase_id': 'monitoring', 'title': 'Pipeline Monitoring & Maintenance', 'title_ar': 'مراقبة وصيانة خط الأنابيب', 'order': 4,
             'narrative_prompt': 'Pipeline is production-ready. After 2 months, you\'ve had 3 incidents: the API changed its response format (broke parsing), the CSV column order changed (loaded wrong values), and a PostgreSQL schema migration added a column that broke your extraction query. Build a monitoring and maintenance strategy.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'schema_detection', 'label': 'Automated schema change detection with alerts', 'label_ar': 'كشف تلقائي لتغييرات المخطط مع تنبيهات', 'description': 'Catch upstream changes before they break the pipeline'},
                 {'id': 'contract_testing', 'label': 'Data contracts with source teams: agree on schema guarantees', 'label_ar': 'عقود بيانات مع فرق المصدر: الاتفاق على ضمانات المخطط', 'description': 'Organizational solution — prevent changes from happening unannounced'},
                 {'id': 'observability', 'label': 'Full pipeline observability: latency, volume, freshness, quality dashboards', 'label_ar': 'مراقبة كاملة: زمن الاستجابة، الحجم، الحداثة، لوحات الجودة', 'description': 'Comprehensive monitoring — know before users complain'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _data_warehouse(self):
        return [
            {'phase_id': 'architecture', 'title': 'Warehouse Architecture', 'title_ar': 'بنية المستودع', 'order': 0,
             'narrative_prompt': 'You are designing a data warehouse for a mid-size e-commerce company. Currently, analysts query the production database directly, causing performance issues. Data lives in PostgreSQL (transactions), MongoDB (user behavior), and S3 (clickstream logs). Choose the warehouse architecture.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'cloud_warehouse', 'label': 'Cloud warehouse (Snowflake/BigQuery/Redshift)', 'label_ar': 'مستودع سحابي (Snowflake/BigQuery/Redshift)', 'description': 'Managed, scalable, pay-per-query, industry standard'},
                 {'id': 'lakehouse', 'label': 'Lakehouse architecture (Databricks/Delta Lake)', 'label_ar': 'بنية بحيرة البيانات (Databricks/Delta Lake)', 'description': 'Unified analytics + ML, good for unstructured data'},
                 {'id': 'postgres_dw', 'label': 'Dedicated PostgreSQL instance with star schema', 'label_ar': 'مثيل PostgreSQL مخصص مع مخطط نجمي', 'description': 'Familiar technology, lower cost, limited scalability'},
             ],
             'transitions': {'cloud_warehouse': 'modeling', 'lakehouse': 'modeling', 'postgres_dw': 'modeling'},
             'max_phase_score': 20},
            {'phase_id': 'modeling', 'title': 'Dimensional Modeling', 'title_ar': 'النمذجة البعدية', 'order': 1,
             'narrative_prompt': 'Warehouse chosen. Now design the data model. The key business process: orders. An order has a customer, products, a shipping address, a payment method, and timestamps. Analysts need to slice orders by date, geography, product category, and customer segment. Design the dimensional model.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'star', 'label': 'Star schema: fact_orders with dim_date, dim_customer, dim_product, dim_geography', 'label_ar': 'مخطط نجمي: حقائق_الطلبات مع أبعاد التاريخ والعميل والمنتج', 'description': 'Classic Kimball approach — simple, fast queries'},
                 {'id': 'obt', 'label': 'One Big Table: denormalize everything into a wide orders table', 'label_ar': 'جدول واحد كبير: إلغاء التطبيع في جدول طلبات عريض', 'description': 'Modern approach for columnar warehouses, no joins needed'},
                 {'id': 'vault', 'label': 'Data Vault: hub-satellite-link for flexibility and auditability', 'label_ar': 'خزنة البيانات: محور-قمر-رابط للمرونة والتدقيق', 'description': 'Most flexible for changing requirements, steeper learning curve'},
             ],
             'transitions': {'star': 'access_layer', 'obt': 'access_layer', 'vault': 'access_layer'},
             'max_phase_score': 25},
            {'phase_id': 'access_layer', 'title': 'Semantic & Access Layer', 'title_ar': 'الطبقة الدلالية وطبقة الوصول', 'order': 2,
             'narrative_prompt': 'Model built and data flowing. Now 30 analysts need access. Without governance, you\'ll get 30 different definitions of "revenue" (gross? net? including refunds?). The CEO\'s dashboard shows different numbers than the CFO\'s spreadsheet. Create a consistent access layer.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'metrics_layer', 'label': 'Metrics layer (dbt metrics/Metriql): centralized metric definitions', 'label_ar': 'طبقة مقاييس (dbt metrics): تعريفات مركزية', 'description': 'One definition of revenue used everywhere'},
                 {'id': 'bi_semantic', 'label': 'BI tool semantic layer (Looker LookML/Tableau data model)', 'label_ar': 'طبقة دلالية في أداة BI (Looker LookML/Tableau)', 'description': 'Tightly integrated with visualization, vendor lock-in risk'},
                 {'id': 'views', 'label': 'Curated SQL views with documented definitions and access controls', 'label_ar': 'عروض SQL منسقة مع تعريفات موثقة وضوابط وصول', 'description': 'Simple, works with any tool, manual to maintain'},
             ],
             'transitions': {'metrics_layer': 'performance', 'bi_semantic': 'performance', 'views': 'performance'},
             'max_phase_score': 25},
            {'phase_id': 'performance', 'title': 'Performance Optimization', 'title_ar': 'تحسين الأداء', 'order': 3,
             'narrative_prompt': 'The warehouse is live. Most queries run in seconds, but the CFO\'s end-of-month report takes 45 minutes (joins 5 fact tables across 3 years). The clickstream data table has 2B rows and is expensive to scan. The monthly bill is $8K and growing 20% per month.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'partitioning', 'label': 'Partition large tables by date, cluster by common filter columns', 'label_ar': 'تقسيم الجداول الكبيرة بالتاريخ، تجميع بأعمدة التصفية', 'description': 'Reduces scan volume for time-range queries dramatically'},
                 {'id': 'materialized', 'label': 'Create materialized views for expensive recurring queries', 'label_ar': 'إنشاء عروض مادية للاستعلامات المتكررة المكلفة', 'description': 'Pre-compute results, trade storage for speed'},
                 {'id': 'tiering', 'label': 'Move data > 1 year to cold storage, keep recent data hot', 'label_ar': 'نقل البيانات > سنة للتخزين البارد، الاحتفاظ بالحديثة', 'description': 'Reduces cost, old data still accessible when needed'},
             ],
             'transitions': {'default': 'evolution'},
             'max_phase_score': 20},
            {'phase_id': 'evolution', 'title': 'Warehouse Evolution', 'title_ar': 'تطوير المستودع', 'order': 4,
             'narrative_prompt': 'Six months in: 30 analysts actively using the warehouse, query volume up 5x, monthly cost stabilized at $6K after optimization. The ML team now wants to use warehouse data for model training. The marketing team wants real-time dashboard updates (current: 1-hour delay). Plan the next phase.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'ml_integration', 'label': 'Add ML feature store on top of the warehouse', 'label_ar': 'إضافة مخزن ميزات ML فوق المستودع', 'description': 'Shared features for analytics and ML, consistent definitions'},
                 {'id': 'streaming', 'label': 'Add streaming layer (Kafka) for real-time use cases', 'label_ar': 'إضافة طبقة بث (Kafka) لحالات الاستخدام الفورية', 'description': 'Real-time + batch — Lambda or Kappa architecture'},
                 {'id': 'self_serve', 'label': 'Build self-serve data access with governed sandboxes', 'label_ar': 'بناء وصول ذاتي للبيانات مع صناديق رملية محكومة', 'description': 'Empower teams to explore without breaking production'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _data_governance(self):
        return [
            {'phase_id': 'governance_assessment', 'title': 'Governance Gap Assessment', 'title_ar': 'تقييم فجوات الحوكمة', 'order': 0,
             'narrative_prompt': 'A data breach scare (a developer accidentally exposed a staging database with real customer emails) triggers a governance initiative. You\'re tasked with building a data governance program from scratch. Currently: no data catalog, no access controls beyond database-level, no PII tagging, and 5 teams access data independently.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'risk_first', 'label': 'Start with risk: identify and classify all PII and sensitive data', 'label_ar': 'ابدأ بالمخاطر: حدد وصنف جميع البيانات الشخصية والحساسة', 'description': 'Address the biggest liability first'},
                 {'id': 'catalog_first', 'label': 'Start with a data catalog: you can\'t govern what you can\'t see', 'label_ar': 'ابدأ بدليل البيانات: لا يمكنك حوكمة ما لا يمكنك رؤيته', 'description': 'Foundation for all other governance activities'},
                 {'id': 'policy_first', 'label': 'Start with policies: define rules before implementing tools', 'label_ar': 'ابدأ بالسياسات: حدد القواعد قبل تنفيذ الأدوات', 'description': 'Governance is people + process before technology'},
             ],
             'transitions': {'risk_first': 'classification', 'catalog_first': 'classification', 'policy_first': 'classification'},
             'max_phase_score': 20},
            {'phase_id': 'classification', 'title': 'Data Classification & Ownership', 'title_ar': 'تصنيف البيانات والملكية', 'order': 1,
             'narrative_prompt': 'You discover 47 databases across 5 teams with no clear ownership. Customer email appears in 12 different tables (some with different formats). Nobody knows which is the "source of truth" for customer data. Three teams have built their own customer tables with conflicting definitions.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'domain_owners', 'label': 'Assign domain owners: each team owns their data domains', 'label_ar': 'تعيين مالكي المجالات: كل فريق يملك مجالات بياناته', 'description': 'Federated ownership — scales with organization'},
                 {'id': 'central_team', 'label': 'Create a central data governance team to own all classifications', 'label_ar': 'إنشاء فريق حوكمة بيانات مركزي يملك جميع التصنيفات', 'description': 'Consistent standards, bottleneck risk'},
                 {'id': 'automated', 'label': 'Automated PII detection and classification scanning', 'label_ar': 'كشف وتصنيف البيانات الشخصية تلقائياً', 'description': 'Scales to 47 databases, catches what humans miss'},
             ],
             'transitions': {'domain_owners': 'access_control', 'central_team': 'access_control', 'automated': 'access_control'},
             'max_phase_score': 25},
            {'phase_id': 'access_control', 'title': 'Access Control Implementation', 'title_ar': 'تنفيذ التحكم في الوصول', 'order': 2,
             'narrative_prompt': 'Classification reveals: 8 databases contain PII, 3 contain financial data subject to SOX compliance, and marketing has been sharing raw customer data with external agencies via Google Sheets. The legal team is alarmed. Implement proper access controls without grinding productivity to a halt.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'rbac', 'label': 'Role-Based Access Control: define roles, assign to people', 'label_ar': 'التحكم في الوصول المبني على الأدوار: حدد الأدوار وعيّنها', 'description': 'Standard approach, manageable at this scale'},
                 {'id': 'dynamic_masking', 'label': 'Dynamic data masking: analysts see masked PII unless approved', 'label_ar': 'إخفاء بيانات ديناميكي: المحللون يرون PII مخفياً ما لم يُوافق', 'description': 'Same query, different results based on who\'s asking'},
                 {'id': 'zero_trust', 'label': 'Zero trust: require justification for every data access request', 'label_ar': 'صفر ثقة: اطلب تبريراً لكل طلب وصول للبيانات', 'description': 'Most secure, highest friction for productivity'},
             ],
             'transitions': {'rbac': 'compliance', 'dynamic_masking': 'compliance', 'zero_trust': 'compliance'},
             'max_phase_score': 25},
            {'phase_id': 'compliance', 'title': 'Regulatory Compliance', 'title_ar': 'الامتثال التنظيمي', 'order': 3,
             'narrative_prompt': 'Access controls are in place. Now the company is expanding to the EU — GDPR applies. A customer submits a "right to be forgotten" request. You need to delete their data from all 47 databases, 12 backup systems, and 3 third-party integrations. There\'s no automated way to do this yet.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'data_lineage', 'label': 'Build data lineage maps to trace where customer data flows', 'label_ar': 'بناء خرائط تسلسل البيانات لتتبع تدفق بيانات العميل', 'description': 'Know everywhere data lives before you can delete it'},
                 {'id': 'deletion_pipeline', 'label': 'Build an automated deletion pipeline triggered by support tickets', 'label_ar': 'بناء خط أنابيب حذف آلي يُفعّل بتذاكر الدعم', 'description': 'Scalable for ongoing GDPR requests'},
                 {'id': 'pseudonymization', 'label': 'Pseudonymize instead of delete: replace PII with tokens', 'label_ar': 'التسمية المستعارة بدلاً من الحذف: استبدال PII برموز', 'description': 'Preserves analytics value while removing identifiability'},
             ],
             'transitions': {'default': 'culture'},
             'max_phase_score': 20},
            {'phase_id': 'culture', 'title': 'Data Governance Culture', 'title_ar': 'ثقافة حوكمة البيانات', 'order': 4,
             'narrative_prompt': 'Tools and policies are in place, but adoption is spotty. The marketing team bypasses governance by downloading data to their laptops. Engineers create shadow databases. The governance program is seen as "bureaucracy that slows us down." How do you build a governance culture?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'enablement', 'label': 'Reframe governance as enablement: make the governed path the easy path', 'label_ar': 'أعد صياغة الحوكمة كتمكين: اجعل المسار المحكوم هو الأسهل', 'description': 'If governed access is easier than shadow data, people will comply'},
                 {'id': 'champions', 'label': 'Embed data governance champions in each team', 'label_ar': 'دمج أبطال حوكمة البيانات في كل فريق', 'description': 'Peer influence and local expertise'},
                 {'id': 'gamify', 'label': 'Data quality scorecard: teams see their governance compliance score', 'label_ar': 'بطاقة أداء جودة البيانات: الفرق ترى درجة امتثالها', 'description': 'Visibility and healthy competition drive improvement'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _ml_basics(self):
        return [
            {'phase_id': 'problem_selection', 'title': 'ML Problem Selection', 'title_ar': 'اختيار مشكلة تعلم الآلة', 'order': 0,
             'narrative_prompt': 'The CEO reads a blog post about AI and tells you: "We need to use machine learning." Your company is a regional logistics firm with 5 years of delivery data. Before jumping to ML, determine if it\'s the right tool. The operations team manually plans delivery routes each morning, taking 2 hours.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'feasibility', 'label': 'Assess ML feasibility: is there enough data, a clear target, and potential ROI?', 'label_ar': 'تقييم جدوى ML: هل هناك بيانات كافية وهدف واضح وعائد محتمل؟', 'description': 'Not every problem needs ML — some need better SQL'},
                 {'id': 'use_cases', 'label': 'List all potential ML use cases, rank by impact × feasibility', 'label_ar': 'سرد جميع حالات استخدام ML المحتملة، ترتيب بالأثر × الجدوى', 'description': 'Route optimization is obvious — but what else?'},
                 {'id': 'baseline', 'label': 'Build a rule-based baseline first to benchmark against', 'label_ar': 'بناء خط أساس قائم على القواعد أولاً للقياس', 'description': 'If simple rules solve 80% of the problem, ML adds complexity for 20%'},
             ],
             'transitions': {'feasibility': 'data_preparation', 'use_cases': 'data_preparation', 'baseline': 'data_preparation'},
             'max_phase_score': 20},
            {'phase_id': 'data_preparation', 'title': 'Data Preparation for ML', 'title_ar': 'إعداد البيانات لتعلم الآلة', 'order': 1,
             'narrative_prompt': 'Use case selected: predict delivery time for customer-facing ETAs. You have 500K historical deliveries with timestamps, addresses, weather data, and driver info. But 15% of delivery times are missing (driver forgot to mark "delivered"), addresses are free-text (not geocoded), and weekends have very different patterns from weekdays.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'clean_geocode', 'label': 'Geocode addresses, impute missing times, engineer time features', 'label_ar': 'ترميز جغرافي للعناوين، استبدال الأوقات المفقودة، هندسة ميزات الوقت', 'description': 'Comprehensive prep — features make or break ML models'},
                 {'id': 'drop_missing', 'label': 'Drop rows with missing delivery times (use only clean data)', 'label_ar': 'حذف الصفوف ذات الأوقات المفقودة (استخدم البيانات النظيفة فقط)', 'description': 'Simple but check if missingness is random or systematic'},
                 {'id': 'feature_store', 'label': 'Build a feature store with reusable features for future models', 'label_ar': 'بناء مخزن ميزات قابل لإعادة الاستخدام للنماذج المستقبلية', 'description': 'Investment in infrastructure, pays off with multiple models'},
             ],
             'transitions': {'clean_geocode': 'model_building', 'drop_missing': 'model_building', 'feature_store': 'model_building'},
             'max_phase_score': 25},
            {'phase_id': 'model_building', 'title': 'Model Building', 'title_ar': 'بناء النموذج', 'order': 2,
             'narrative_prompt': 'Data is prepared: 425K clean records, 20 features including distance, time of day, day of week, weather, driver experience, and area population density. Now build the model. The operations team needs predictions within 100ms for the customer-facing app. Interpretability matters — drivers want to understand why an ETA is what it is.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'gradient_boost', 'label': 'Gradient boosting (XGBoost/LightGBM) with SHAP for explanations', 'label_ar': 'تعزيز التدرج (XGBoost/LightGBM) مع SHAP للتفسيرات', 'description': 'Best accuracy for tabular data, fast inference, explainable'},
                 {'id': 'linear', 'label': 'Start with linear regression as an interpretable baseline', 'label_ar': 'ابدأ بالانحدار الخطي كخط أساس قابل للتفسير', 'description': 'Coefficients are directly interpretable, may underfit'},
                 {'id': 'neural', 'label': 'Neural network for complex non-linear patterns', 'label_ar': 'شبكة عصبية للأنماط غير الخطية المعقدة', 'description': 'Most flexible, harder to interpret and deploy'},
             ],
             'transitions': {'gradient_boost': 'evaluation', 'linear': 'evaluation', 'neural': 'evaluation'},
             'max_phase_score': 25},
            {'phase_id': 'evaluation', 'title': 'Model Evaluation', 'title_ar': 'تقييم النموذج', 'order': 3,
             'narrative_prompt': 'Model trained: MAE = 8.2 minutes on the test set. But when you dig deeper: predictions for urban areas are great (MAE = 5 min) while rural areas are terrible (MAE = 18 min) because rural deliveries are rare in training data. Also, the model consistently underestimates during rush hour.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'segment_eval', 'label': 'Evaluate per segment and build specialized models where needed', 'label_ar': 'تقييم لكل شريحة وبناء نماذج متخصصة عند الحاجة', 'description': 'Different models for different contexts'},
                 {'id': 'confidence', 'label': 'Add prediction intervals: "25-35 minutes" instead of "30 minutes"', 'label_ar': 'إضافة فترات ثقة: "25-35 دقيقة" بدلاً من "30 دقيقة"', 'description': 'Honest about uncertainty, better customer experience'},
                 {'id': 'post_process', 'label': 'Post-processing rules: add buffer during rush hour and for rural areas', 'label_ar': 'قواعد ما بعد المعالجة: إضافة هامش في ساعات الذروة والمناطق الريفية', 'description': 'Quick fix that combines ML with domain knowledge'},
             ],
             'transitions': {'default': 'deployment'},
             'max_phase_score': 20},
            {'phase_id': 'deployment', 'title': 'Model Deployment & Monitoring', 'title_ar': 'نشر النموذج ومراقبته', 'order': 4,
             'narrative_prompt': 'Model is deployed. The app now shows AI-powered ETAs. Week 1 goes well: customers love the accurate predictions. Week 3: a new highway construction project starts, adding 15 minutes to deliveries in that area. The model doesn\'t know about it. Predictions are now consistently wrong for 20% of deliveries.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'drift_detection', 'label': 'Set up data drift detection to alert when input distributions shift', 'label_ar': 'إعداد كشف انحراف البيانات للتنبيه عند تحول التوزيعات', 'description': 'Catch model decay early, before customers notice'},
                 {'id': 'retrain_pipeline', 'label': 'Build automated retraining: retrain weekly with new data', 'label_ar': 'بناء إعادة تدريب آلي: أعد التدريب أسبوعياً ببيانات جديدة', 'description': 'Model stays fresh, needs CI/CD for ML'},
                 {'id': 'human_override', 'label': 'Add a dispatcher override: human can adjust ML predictions', 'label_ar': 'إضافة تجاوز المرسل: يمكن للبشر تعديل تنبؤات ML', 'description': 'Human-in-the-loop for known exceptions'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
