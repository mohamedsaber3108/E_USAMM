"""Seed phases for Data Analysis templates batch 3: feature-engineering, deep-learning, viz-basics, narrative-building, exec-presentation."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Data Analysis templates batch 3 (5 templates, 25 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'feature-engineering': self._feature_engineering(),
            'deep-learning': self._deep_learning(),
            'viz-basics': self._viz_basics(),
            'narrative-building': self._narrative_building(),
            'exec-presentation': self._exec_presentation(),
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

    def _feature_engineering(self):
        return [
            {'phase_id': 'problem_understanding', 'title': 'Understanding the Prediction Task', 'title_ar': 'فهم مهمة التنبؤ', 'order': 0,
             'narrative_prompt': 'You are building a credit scoring model for a digital lending platform. Raw data: 200K loan applications with 50 columns (demographics, income, employment, existing debt, bank transaction history). The existing model uses raw features and has an AUC of 0.72. Your job: engineer features to push it past 0.80.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'domain_features', 'label': 'Create domain-specific ratios: debt-to-income, payment-to-income', 'label_ar': 'إنشاء نسب مجالية: الدين للدخل، المدفوعات للدخل', 'description': 'Banking industry uses these ratios — encode domain knowledge'},
                 {'id': 'behavioral', 'label': 'Engineer behavioral features from transaction history (spending patterns)', 'label_ar': 'هندسة ميزات سلوكية من تاريخ المعاملات (أنماط الإنفاق)', 'description': 'How someone spends reveals more than what they earn'},
                 {'id': 'automated', 'label': 'Use automated feature engineering (Featuretools/tsfresh)', 'label_ar': 'استخدام هندسة ميزات آلية (Featuretools/tsfresh)', 'description': 'Generate hundreds of features automatically, then select'},
             ],
             'transitions': {'domain_features': 'encoding', 'behavioral': 'encoding', 'automated': 'encoding'},
             'max_phase_score': 20},
            {'phase_id': 'encoding', 'title': 'Feature Encoding & Transformation', 'title_ar': 'ترميز الميزات والتحويل', 'order': 1,
             'narrative_prompt': 'Raw features include: employer name (2000 unique values), city (500 values), job title (free text), income (right-skewed, range $800-$500K), and loan purpose (10 categories). Each needs different encoding. High-cardinality categoricals and skewed numerics are the main challenges.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'target_encoding', 'label': 'Target encoding for high-cardinality categoricals (employer, city)', 'label_ar': 'ترميز الهدف للفئات عالية الأصناف (صاحب العمل، المدينة)', 'description': 'Captures predictive power, risk of target leakage — use k-fold'},
                 {'id': 'embedding', 'label': 'Learn embeddings for categoricals (entity embedding approach)', 'label_ar': 'تعلم التضمينات للفئات (نهج تضمين الكيانات)', 'description': 'Captures similarities between categories, needs more data'},
                 {'id': 'binning', 'label': 'Bin numerics into quantiles, one-hot encode categoricals', 'label_ar': 'تقسيم العدديات لشرائح، ترميز ثنائي للفئات', 'description': 'Simple, interpretable, loses granularity'},
             ],
             'transitions': {'target_encoding': 'selection', 'embedding': 'selection', 'binning': 'selection'},
             'max_phase_score': 25},
            {'phase_id': 'selection', 'title': 'Feature Selection', 'title_ar': 'اختيار الميزات', 'order': 2,
             'narrative_prompt': 'You now have 300 features (50 original + 250 engineered). Many are redundant or noisy. Adding all to the model causes overfitting on the validation set. You need to select the most predictive subset. Also, some features may cause fairness issues — zip code is a proxy for race.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'importance', 'label': 'Use model-based importance (XGBoost/permutation) to rank features', 'label_ar': 'استخدام أهمية مبنية على النموذج (XGBoost/التبديل) لترتيب الميزات', 'description': 'Data-driven selection, fast'},
                 {'id': 'boruta', 'label': 'Boruta algorithm: statistical test for feature relevance', 'label_ar': 'خوارزمية Boruta: اختبار إحصائي لصلة الميزة', 'description': 'More rigorous than simple importance, slower'},
                 {'id': 'fairness_aware', 'label': 'Fairness-aware selection: remove proxies for protected attributes', 'label_ar': 'اختيار مدرك للإنصاف: إزالة البدائل للسمات المحمية', 'description': 'Ethical requirement, may reduce raw accuracy slightly'},
             ],
             'transitions': {'importance': 'validation', 'boruta': 'validation', 'fairness_aware': 'validation'},
             'max_phase_score': 25},
            {'phase_id': 'validation', 'title': 'Feature Validation & Leakage Check', 'title_ar': 'التحقق من الميزات وفحص التسريب', 'order': 3,
             'narrative_prompt': 'Model with engineered features: AUC = 0.84 on validation set. Great improvement! But one feature ("days_since_last_payment") has suspiciously high importance. You realize: for defaulted loans, this feature encodes information from AFTER the loan was issued. It\'s target leakage — the model is cheating.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'temporal_split', 'label': 'Re-validate with strict temporal split: train on past, test on future', 'label_ar': 'إعادة التحقق بتقسيم زمني صارم: تدريب على الماضي، اختبار على المستقبل', 'description': 'The only way to catch temporal leakage'},
                 {'id': 'feature_audit', 'label': 'Audit each feature: is this available at prediction time?', 'label_ar': 'تدقيق كل ميزة: هل هذه متاحة وقت التنبؤ؟', 'description': 'Manual but thorough — a feature is only useful if you have it at scoring time'},
                 {'id': 'ablation', 'label': 'Ablation study: remove suspicious features and measure impact', 'label_ar': 'دراسة الاستئصال: إزالة الميزات المشبوهة وقياس الأثر', 'description': 'If removing one feature drops AUC dramatically, investigate why'},
             ],
             'transitions': {'default': 'production_features'},
             'max_phase_score': 20},
            {'phase_id': 'production_features', 'title': 'Production Feature Pipeline', 'title_ar': 'خط أنابيب الميزات الإنتاجي', 'order': 4,
             'narrative_prompt': 'After fixing leakage, final AUC = 0.81 (still a significant improvement over 0.72). Now operationalize: features engineered in a Jupyter notebook need to run in production, processing 1000 applications/hour. Feature computation must be fast, reliable, and match training exactly.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'feature_store', 'label': 'Deploy features via a feature store (Feast/Tecton)', 'label_ar': 'نشر الميزات عبر مخزن ميزات (Feast/Tecton)', 'description': 'Training/serving consistency guaranteed, reusable across models'},
                 {'id': 'pipeline_code', 'label': 'Refactor notebook into production Python pipeline with tests', 'label_ar': 'إعادة هيكلة الدفتر إلى خط أنابيب Python إنتاجي مع اختبارات', 'description': 'Custom but controlled, unit tests for each transformation'},
                 {'id': 'sql_features', 'label': 'Rewrite features as SQL views computed in the data warehouse', 'label_ar': 'إعادة كتابة الميزات كعروض SQL محسوبة في المستودع', 'description': 'Simple, fast, leverages existing infrastructure'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _deep_learning(self):
        return [
            {'phase_id': 'use_case_eval', 'title': 'Deep Learning Use Case Evaluation', 'title_ar': 'تقييم حالة استخدام التعلم العميق', 'order': 0,
             'narrative_prompt': 'You work at a manufacturing company. The quality team manually inspects products on the assembly line — 500 items/hour with a 3% miss rate for defects. The VP of Engineering wants to automate inspection using "AI vision." You need to evaluate whether deep learning is the right approach.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'data_audit', 'label': 'Audit available training data: how many labeled defect images exist?', 'label_ar': 'تدقيق بيانات التدريب المتاحة: كم صورة عيوب موسومة موجودة؟', 'description': 'Deep learning needs thousands of examples per defect type'},
                 {'id': 'baseline_comparison', 'label': 'Compare DL to traditional computer vision (edge detection, template matching)', 'label_ar': 'مقارنة التعلم العميق بالرؤية الحاسوبية التقليدية', 'description': 'Simpler methods may work for obvious defects'},
                 {'id': 'roi_analysis', 'label': 'Calculate ROI: cost of AI system vs saved labor + reduced miss rate', 'label_ar': 'حساب عائد الاستثمار: تكلفة نظام AI مقابل توفير العمالة + خفض الأخطاء', 'description': 'Ensure the business case exists before building'},
             ],
             'transitions': {'data_audit': 'architecture', 'baseline_comparison': 'architecture', 'roi_analysis': 'architecture'},
             'max_phase_score': 20},
            {'phase_id': 'architecture', 'title': 'Model Architecture Selection', 'title_ar': 'اختيار بنية النموذج', 'order': 1,
             'narrative_prompt': 'You have 10K labeled images (8K good, 2K with 5 types of defects). Defects range from visible scratches to subtle discoloration. Images are 1024x1024 from a fixed-mount camera. The model needs to run at 2 FPS on an edge device (NVIDIA Jetson). Choose the architecture.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'transfer', 'label': 'Transfer learning: fine-tune a pre-trained ResNet/EfficientNet', 'label_ar': 'نقل التعلم: ضبط دقيق لـResNet/EfficientNet مدرب مسبقاً', 'description': 'Leverages ImageNet features, works well with limited data'},
                 {'id': 'yolo', 'label': 'Object detection (YOLOv8) to localize and classify defects', 'label_ar': 'كشف الأجسام (YOLOv8) لتحديد موقع وتصنيف العيوب', 'description': 'Tells you where the defect is, not just if one exists'},
                 {'id': 'anomaly', 'label': 'Anomaly detection: train on good images only, flag deviations', 'label_ar': 'كشف الشذوذ: التدريب على الصور الجيدة فقط، تحديد الانحرافات', 'description': 'Works with few defect examples, catches novel defect types'},
             ],
             'transitions': {'transfer': 'training', 'yolo': 'training', 'anomaly': 'training'},
             'max_phase_score': 25},
            {'phase_id': 'training', 'title': 'Training & Optimization', 'title_ar': 'التدريب والتحسين', 'order': 2,
             'narrative_prompt': 'First training run: 92% accuracy overall but only 60% recall on the rarest defect type (discoloration — only 150 examples). The model is biased toward common defects. Also, training takes 8 hours on a single GPU, making iteration slow.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'augmentation', 'label': 'Heavy data augmentation for rare classes (rotation, color jitter, cutout)', 'label_ar': 'تعزيز بيانات مكثف للفئات النادرة (دوران، تغيير لون، قطع)', 'description': 'Synthetically increase rare examples, immediate improvement'},
                 {'id': 'class_weights', 'label': 'Class-weighted loss function to penalize missing rare defects more', 'label_ar': 'دالة خسارة بأوزان الفئات لمعاقبة فقدان العيوب النادرة أكثر', 'description': 'Shifts model attention to underrepresented classes'},
                 {'id': 'synthetic', 'label': 'Generate synthetic defect images using GANs or diffusion models', 'label_ar': 'توليد صور عيوب صناعية باستخدام GANs أو نماذج الانتشار', 'description': 'Most realistic augmentation, complex to implement'},
             ],
             'transitions': {'augmentation': 'edge_deployment', 'class_weights': 'edge_deployment', 'synthetic': 'edge_deployment'},
             'max_phase_score': 25},
            {'phase_id': 'edge_deployment', 'title': 'Edge Deployment', 'title_ar': 'النشر على الحافة', 'order': 3,
             'narrative_prompt': 'Model accuracy is now 95% with 85% recall on all defect types. But it runs at 0.5 FPS on the Jetson — too slow for the 2 FPS requirement. The full model is 200MB, and the Jetson has 4GB RAM shared between CPU and GPU. You need to optimize for edge deployment.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'quantization', 'label': 'Quantize to INT8 using TensorRT for 4x speedup', 'label_ar': 'تكميم إلى INT8 باستخدام TensorRT لتسريع 4 أضعاف', 'description': 'Minimal accuracy loss, significant speed gain'},
                 {'id': 'distillation', 'label': 'Knowledge distillation: train a smaller student model', 'label_ar': 'تقطير المعرفة: تدريب نموذج طالب أصغر', 'description': 'Custom architecture optimized for the Jetson'},
                 {'id': 'pruning', 'label': 'Structured pruning: remove redundant filters from the network', 'label_ar': 'تقليم منظم: إزالة المرشحات الزائدة من الشبكة', 'description': 'Reduce model size while preserving critical features'},
             ],
             'transitions': {'default': 'production_monitoring'},
             'max_phase_score': 20},
            {'phase_id': 'production_monitoring', 'title': 'Production ML Monitoring', 'title_ar': 'مراقبة ML في الإنتاج', 'order': 4,
             'narrative_prompt': 'Model deployed on the factory floor at 3 FPS with 94% accuracy. Week 1 goes great. Week 4: the factory switches to a new supplier whose material has a slightly different surface texture. The model\'s false positive rate jumps from 2% to 15% — it\'s flagging normal products as defective.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'drift_monitoring', 'label': 'Implement input distribution monitoring with automated alerts', 'label_ar': 'تنفيذ مراقبة توزيع المدخلات مع تنبيهات آلية', 'description': 'Detect data drift before performance degrades'},
                 {'id': 'continuous_training', 'label': 'Set up continuous training with human-reviewed edge cases', 'label_ar': 'إعداد تدريب مستمر مع حالات حدودية مراجعة بشرياً', 'description': 'Model adapts to new materials automatically over time'},
                 {'id': 'human_loop', 'label': 'Add human review for uncertain predictions (confidence < 90%)', 'label_ar': 'إضافة مراجعة بشرية للتنبؤات غير المؤكدة (ثقة < 90%)', 'description': 'Humans handle the hard cases, model handles the obvious ones'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _viz_basics(self):
        return [
            {'phase_id': 'audience_analysis', 'title': 'Understanding Your Audience', 'title_ar': 'فهم جمهورك', 'order': 0,
             'narrative_prompt': 'You need to visualize quarterly sales data for three different audiences: the sales team (wants actionable detail), the VP of Marketing (wants trends and comparisons), and the board of directors (wants high-level health indicators). Same data, three very different visual needs.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'tiered', 'label': 'Create 3 tiered dashboards: operational, tactical, strategic', 'label_ar': 'إنشاء 3 لوحات متدرجة: تشغيلية، تكتيكية، استراتيجية', 'description': 'Right detail level for each audience'},
                 {'id': 'single_drilldown', 'label': 'One dashboard with drill-down: board sees summary, team clicks for detail', 'label_ar': 'لوحة واحدة مع تفصيل: المجلس يرى الملخص، الفريق ينقر للتفاصيل', 'description': 'Single source of truth with progressive disclosure'},
                 {'id': 'storytelling', 'label': 'Static visual report with narrative for board, live dashboard for others', 'label_ar': 'تقرير بصري ثابت مع سرد للمجلس، لوحة حية للآخرين', 'description': 'Board gets curated story, teams get self-serve exploration'},
             ],
             'transitions': {'tiered': 'chart_selection', 'single_drilldown': 'chart_selection', 'storytelling': 'chart_selection'},
             'max_phase_score': 15},
            {'phase_id': 'chart_selection', 'title': 'Chart Type Selection', 'title_ar': 'اختيار نوع الرسم البياني', 'order': 1,
             'narrative_prompt': 'The VP asks to see: (1) revenue trend over 12 months, (2) revenue breakdown by product category, (3) top 10 sales reps by performance, and (4) regional sales comparison. They send you an email: "Can you put this all in one pie chart?" You need to choose the right chart for each question.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'match_purpose', 'label': 'Match chart to question: line for trend, bar for comparison, treemap for composition', 'label_ar': 'مطابقة الرسم للسؤال: خطي للاتجاه، شريطي للمقارنة، خريطة شجرية للتركيب', 'description': 'Each question type has a natural chart type'},
                 {'id': 'small_multiples', 'label': 'Small multiples: same chart type repeated for each category', 'label_ar': 'مضاعفات صغيرة: نفس نوع الرسم مكرر لكل فئة', 'description': 'Easy comparison across categories, uses more space'},
                 {'id': 'table_first', 'label': 'Start with a well-formatted table — add charts only where they add clarity', 'label_ar': 'ابدأ بجدول منسق — أضف رسوماً فقط عندما تضيف وضوحاً', 'description': 'Sometimes numbers are clearer than visuals'},
             ],
             'transitions': {'match_purpose': 'design_principles', 'small_multiples': 'design_principles', 'table_first': 'design_principles'},
             'max_phase_score': 25},
            {'phase_id': 'design_principles', 'title': 'Visual Design Principles', 'title_ar': 'مبادئ التصميم البصري', 'order': 2,
             'narrative_prompt': 'First draft of the dashboard is ready. But it has problems: 7 different colors (one per product), a 3D bar chart, dual y-axes on the revenue chart, and gridlines everywhere. The dashboard is technically correct but visually overwhelming. Apply design principles to make it clear and effective.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'declutter', 'label': 'Remove chartjunk: no 3D, minimal gridlines, direct labels instead of legends', 'label_ar': 'إزالة زخرفة الرسوم: لا 3D، خطوط شبكية قليلة، تسميات مباشرة', 'description': 'Every pixel should serve a purpose (Tufte principle)'},
                 {'id': 'color_strategy', 'label': 'Strategic color: gray for context, one accent color for the key insight', 'label_ar': 'لون استراتيجي: رمادي للسياق، لون واحد مميز للرؤية الرئيسية', 'description': 'Color is a preattentive attribute — use it intentionally'},
                 {'id': 'gestalt', 'label': 'Apply Gestalt principles: proximity, alignment, and enclosure for grouping', 'label_ar': 'تطبيق مبادئ الجشطالت: القرب، المحاذاة، والإحاطة للتجميع', 'description': 'Visual hierarchy guides the eye through the story'},
             ],
             'transitions': {'declutter': 'interactivity', 'color_strategy': 'interactivity', 'gestalt': 'interactivity'},
             'max_phase_score': 25},
            {'phase_id': 'interactivity', 'title': 'Interactivity & Exploration', 'title_ar': 'التفاعل والاستكشاف', 'order': 3,
             'narrative_prompt': 'The static dashboard is clean and clear. But users want to explore: "What if I filter by Q3 only?" "Can I compare last year to this year?" "Show me just the West region." You need to add interactivity without creating a confusing maze of filters.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'guided_filters', 'label': 'Guided filters: 3 key filters at the top (date range, region, category)', 'label_ar': 'مرشحات موجهة: 3 مرشحات رئيسية أعلاه (نطاق التاريخ، المنطقة، الفئة)', 'description': 'Covers 90% of exploration needs with minimal complexity'},
                 {'id': 'click_drill', 'label': 'Click-to-drill: click a bar segment to filter the entire dashboard', 'label_ar': 'انقر للتفصيل: انقر على شريحة لتصفية اللوحة بأكملها', 'description': 'Intuitive interaction, need clear "reset" affordance'},
                 {'id': 'search_box', 'label': 'Natural language query: "Show me Q3 revenue for the West region"', 'label_ar': 'استعلام بلغة طبيعية: "أرني إيرادات الربع 3 للمنطقة الغربية"', 'description': 'Most flexible, higher development cost, may feel unfamiliar'},
             ],
             'transitions': {'default': 'accessibility'},
             'max_phase_score': 20},
            {'phase_id': 'accessibility', 'title': 'Accessible Visualization', 'title_ar': 'التصور الشامل', 'order': 4,
             'narrative_prompt': 'The dashboard is done, but a team member who is colorblind can\'t distinguish the red/green indicators. Another user on a slow laptop finds the interactive charts freeze. The CEO wants to share a snapshot in a printed board packet. Make the visualization accessible to all.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'colorblind_safe', 'label': 'Switch to colorblind-safe palette + add shape/pattern encoding', 'label_ar': 'التبديل لألوان آمنة لعمى الألوان + إضافة ترميز بالشكل/النمط', 'description': '8% of men are colorblind — always design for it'},
                 {'id': 'performance', 'label': 'Optimize performance: aggregate data, lazy-load charts, add loading states', 'label_ar': 'تحسين الأداء: تجميع البيانات، تحميل كسول، إضافة حالات تحميل', 'description': 'Fast dashboards get used, slow ones get abandoned'},
                 {'id': 'export', 'label': 'Add PDF export with print-optimized layout', 'label_ar': 'إضافة تصدير PDF مع تخطيط محسن للطباعة', 'description': 'Static output for offline consumption'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _narrative_building(self):
        return [
            {'phase_id': 'insight_identification', 'title': 'Identifying the Core Insight', 'title_ar': 'تحديد الرؤية الأساسية', 'order': 0,
             'narrative_prompt': 'You have 20 slides of analysis covering user engagement, retention, revenue, and growth metrics for the past quarter. The CEO has 15 minutes. You cannot present 20 slides — you need to identify the ONE core insight that matters most and build a narrative around it.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'so_what', 'label': 'Apply the "So What?" test to each finding until you hit the business impact', 'label_ar': 'طبق اختبار "وماذا في ذلك؟" على كل نتيجة حتى تصل للأثر التجاري', 'description': 'Keep asking "so what?" until you reach a decision or action'},
                 {'id': 'pyramid', 'label': 'Use the Pyramid Principle: lead with the answer, support with evidence', 'label_ar': 'استخدم مبدأ الهرم: قُد بالإجابة، ادعم بالأدلة', 'description': 'Executives want the conclusion first, then justification'},
                 {'id': 'stakeholder_needs', 'label': 'Map each finding to a stakeholder concern: what keeps the CEO up at night?', 'label_ar': 'ربط كل نتيجة بقلق أصحاب المصلحة: ما الذي يقلق المدير التنفيذي؟', 'description': 'Frame data around what the audience already cares about'},
             ],
             'transitions': {'so_what': 'story_structure', 'pyramid': 'story_structure', 'stakeholder_needs': 'story_structure'},
             'max_phase_score': 20},
            {'phase_id': 'story_structure', 'title': 'Building the Narrative Arc', 'title_ar': 'بناء القوس السردي', 'order': 1,
             'narrative_prompt': 'Core insight identified: "We\'re growing revenue 20% YoY, but our best customers are churning 2x faster than new customers are arriving. Without intervention, revenue will plateau in Q3." Now structure this as a compelling narrative that drives action.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'situation_complication', 'label': 'Situation → Complication → Resolution framework (McKinsey SCR)', 'label_ar': 'إطار الموقف ← المضاعفة ← الحل (McKinsey SCR)', 'description': 'Classic consulting structure — builds tension, leads to your recommendation'},
                 {'id': 'hero_journey', 'label': 'Hero\'s journey: the customer as hero, data reveals the villain, you offer the weapon', 'label_ar': 'رحلة البطل: العميل كبطل، البيانات تكشف الشرير، أنت تقدم السلاح', 'description': 'Emotionally engaging, memorable storytelling'},
                 {'id': 'before_after', 'label': 'Before/After: show the world with action vs without action', 'label_ar': 'قبل/بعد: أظهر العالم مع الإجراء مقابل بدونه', 'description': 'Clear contrast creates urgency'},
             ],
             'transitions': {'situation_complication': 'evidence', 'hero_journey': 'evidence', 'before_after': 'evidence'},
             'max_phase_score': 25},
            {'phase_id': 'evidence', 'title': 'Supporting with Evidence', 'title_ar': 'الدعم بالأدلة', 'order': 2,
             'narrative_prompt': 'Narrative structured. Now select the evidence that supports your story. You have 50 charts and tables. Each one was interesting to you, but including too many dilutes the message. The golden rule: every piece of evidence should advance the narrative, not just demonstrate your analysis rigor.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'three_charts', 'label': 'Limit to 3 key charts: the trend, the segmentation, the projection', 'label_ar': 'حد بـ3 رسوم رئيسية: الاتجاه، التقسيم، الإسقاط', 'description': 'Less is more — each chart does heavy lifting'},
                 {'id': 'annotated', 'label': 'Use 5 annotated charts with callouts pointing to the insight', 'label_ar': 'استخدم 5 رسوم بتعليقات توضيحية تشير للرؤية', 'description': 'Guide the reader\'s eye to what matters'},
                 {'id': 'appendix', 'label': '3 charts in the main narrative + full analysis in appendix for Q&A', 'label_ar': '3 رسوم في السرد الرئيسي + تحليل كامل في الملحق للأسئلة', 'description': 'Clean story with backup evidence if challenged'},
             ],
             'transitions': {'three_charts': 'delivery', 'annotated': 'delivery', 'appendix': 'delivery'},
             'max_phase_score': 25},
            {'phase_id': 'delivery', 'title': 'Delivery & Persuasion', 'title_ar': 'التقديم والإقناع', 'order': 3,
             'narrative_prompt': 'Presentation is built. But this isn\'t just informational — you need the CEO to approve $500K for a retention program. The CFO will push back on cost. The VP of Product will argue they\'re already working on retention. You need to anticipate objections and weave them into your narrative.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'preempt', 'label': 'Preempt objections: address cost and existing efforts in the narrative', 'label_ar': 'استباق الاعتراضات: عالج التكلفة والجهود الموجودة في السرد', 'description': 'Acknowledge and neutralize objections before they\'re raised'},
                 {'id': 'scenarios', 'label': 'Present 3 scenarios: do nothing, moderate investment, full program', 'label_ar': 'قدم 3 سيناريوهات: لا شيء، استثمار معتدل، برنامج كامل', 'description': 'Frame the decision, make your preferred option the middle path'},
                 {'id': 'anchor', 'label': 'Anchor with the cost of inaction: "$2M in lost LTV if we do nothing"', 'label_ar': 'ثبّت بتكلفة عدم التصرف: "2 مليون$ في القيمة المفقودة إذا لم نتصرف"', 'description': 'Loss aversion is a powerful motivator'},
             ],
             'transitions': {'default': 'follow_up'},
             'max_phase_score': 20},
            {'phase_id': 'follow_up', 'title': 'Post-Presentation Follow-Up', 'title_ar': 'المتابعة بعد العرض', 'order': 4,
             'narrative_prompt': 'Presentation went well — the CEO is interested but wants to "think about it." Classic stall. The window of attention is closing. What follow-up maximizes the chance of action?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'one_pager', 'label': 'Send a 1-page executive summary with the ask clearly stated', 'label_ar': 'أرسل ملخصاً تنفيذياً من صفحة واحدة مع الطلب واضحاً', 'description': 'Easy to forward to others for approval'},
                 {'id': 'pilot', 'label': 'Propose a $50K pilot instead of the full $500K — lower barrier to yes', 'label_ar': 'اقترح تجربة بـ50 ألف$ بدلاً من 500 ألف$ — حاجز أقل للموافقة', 'description': 'Prove the concept before scaling investment'},
                 {'id': 'deadline', 'label': 'Create urgency: "Every week we delay, we lose X customers"', 'label_ar': 'خلق الإلحاح: "كل أسبوع نؤخر، نفقد X عملاء"', 'description': 'Data-backed urgency without being pushy'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]

    def _exec_presentation(self):
        return [
            {'phase_id': 'framing', 'title': 'Executive Framing', 'title_ar': 'التأطير التنفيذي', 'order': 0,
             'narrative_prompt': 'You have a 10-minute slot at the quarterly board meeting to present data insights. The board includes: the CEO (data-savvy), a financial advisor (numbers-focused), a marketing expert (story-driven), and a tech investor (wants competitive benchmarks). Your analysis covers product performance, market positioning, and growth projections.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'headline', 'label': 'Lead with a single headline: "We grew 40% but our unit economics are deteriorating"', 'label_ar': 'قُد بعنوان واحد: "نمونا 40% لكن اقتصاديات الوحدة تتدهور"', 'description': 'Grab attention, set the frame for the conversation'},
                 {'id': 'question', 'label': 'Open with a question: "How fast can we grow profitably?"', 'label_ar': 'افتح بسؤال: "ما سرعة نمونا المربح؟"', 'description': 'Engages the audience, frames your analysis as the answer'},
                 {'id': 'comparison', 'label': 'Start with competitive context: "Industry grew 15%. We grew 40%. Here\'s why."', 'label_ar': 'ابدأ بسياق تنافسي: "الصناعة نمت 15%. نمونا 40%. إليك السبب."', 'description': 'Positions the company relative to the market'},
             ],
             'transitions': {'headline': 'slide_design', 'question': 'slide_design', 'comparison': 'slide_design'},
             'max_phase_score': 20},
            {'phase_id': 'slide_design', 'title': 'Executive Slide Design', 'title_ar': 'تصميم شرائح تنفيذية', 'order': 1,
             'narrative_prompt': 'The board sees 50+ slides per meeting across all presenters. Attention span per slide: ~30 seconds. Your slides need to communicate instantly. The previous analyst used dense tables with 8-point font. The board chair specifically asked for "less text, more insight."',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'action_titles', 'label': 'Action titles: each slide title IS the insight ("Revenue grew 40%, driven by enterprise")', 'label_ar': 'عناوين إجرائية: عنوان كل شريحة هو الرؤية ("الإيرادات نمت 40% بدفع من المؤسسات")', 'description': 'Someone skimming titles gets the full story'},
                 {'id': 'big_numbers', 'label': 'Big number design: one KPI per slide with sparkline and context', 'label_ar': 'تصميم الأرقام الكبيرة: مؤشر أداء واحد لكل شريحة مع خط مصغر وسياق', 'description': 'Impossible to miss the point, limited depth'},
                 {'id': 'annotated_charts', 'label': 'Annotated charts: one chart per slide with key callout highlighted', 'label_ar': 'رسوم بتعليقات: رسم واحد لكل شريحة مع إبراز النقطة الرئيسية', 'description': 'Visual evidence with guided interpretation'},
             ],
             'transitions': {'action_titles': 'anticipate_questions', 'big_numbers': 'anticipate_questions', 'annotated_charts': 'anticipate_questions'},
             'max_phase_score': 25},
            {'phase_id': 'anticipate_questions', 'title': 'Anticipating Board Questions', 'title_ar': 'توقع أسئلة مجلس الإدارة', 'order': 2,
             'narrative_prompt': 'You know the board will ask hard questions. The financial advisor always asks about margins. The tech investor will ask about competitor comparison. The CEO will ask "What should we do about it?" Prepare backup slides and talking points for likely questions.',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'appendix_slides', 'label': 'Build 10 appendix slides covering likely deep-dives', 'label_ar': 'بناء 10 شرائح ملحق تغطي التعمقات المحتملة', 'description': 'Ready for any question without fumbling'},
                 {'id': 'faq_script', 'label': 'Script answers to the 5 most likely questions', 'label_ar': 'كتابة إجابات لأكثر 5 أسئلة احتمالاً', 'description': 'Confidence comes from preparation'},
                 {'id': 'preemptive', 'label': 'Address the toughest question IN the main presentation proactively', 'label_ar': 'عالج أصعب سؤال في العرض الرئيسي بشكل استباقي', 'description': 'Shows you\'ve thought deeply, prevents the gotcha moment'},
             ],
             'transitions': {'appendix_slides': 'delivery', 'faq_script': 'delivery', 'preemptive': 'delivery'},
             'max_phase_score': 25},
            {'phase_id': 'delivery', 'title': 'Board Room Delivery', 'title_ar': 'التقديم في غرفة المجلس', 'order': 3,
             'narrative_prompt': 'You\'re presenting. Slide 2: the financial advisor interrupts with a detailed question about gross margin methodology. You\'re prepared, but answering fully would take 5 minutes and derail your 10-minute slot. The CEO looks impatient. How do you handle the interruption?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'parking_lot', 'label': '"Great question — I have a detailed slide on that. Can I show it after the main points?"', 'label_ar': '"سؤال رائع — لدي شريحة مفصلة عن ذلك. هل يمكنني عرضها بعد النقاط الرئيسية؟"', 'description': 'Acknowledges without derailing, preserves flow'},
                 {'id': 'quick_answer', 'label': 'Give a 30-second answer and move on', 'label_ar': 'أعطِ إجابة في 30 ثانية وتابع', 'description': 'Addresses the concern without losing momentum'},
                 {'id': 'pivot', 'label': 'Pivot to the appendix slide on margins, then return to main flow', 'label_ar': 'انتقل لشريحة الملحق عن الهوامش، ثم عد للتدفق الرئيسي', 'description': 'Full answer now, risk running out of time'},
             ],
             'transitions': {'default': 'action_items'},
             'max_phase_score': 20},
            {'phase_id': 'action_items', 'title': 'Driving Board Action', 'title_ar': 'توجيه إجراءات المجلس', 'order': 4,
             'narrative_prompt': 'Presentation landed well. The CEO says "Good analysis." But no decisions were made — the board moves to the next topic. You need to ensure your data insights translate into concrete actions, not just head nods. What\'s your closing move?',
             'input_mode': 'choices',
             'available_actions': [
                 {'id': 'specific_ask', 'label': 'End with a specific ask: "I recommend we approve $X for initiative Y by date Z"', 'label_ar': 'اختم بطلب محدد: "أوصي بالموافقة على X$ لمبادرة Y بحلول تاريخ Z"', 'description': 'Clear decision point, easy to say yes or no'},
                 {'id': 'follow_up', 'label': 'Propose a follow-up: "I\'ll send a one-pager with 3 options by Friday"', 'label_ar': 'اقترح متابعة: "سأرسل ورقة واحدة بـ3 خيارات بحلول الجمعة"', 'description': 'Keeps momentum, gives the board time to digest'},
                 {'id': 'owner_assignment', 'label': 'Suggest ownership: "Should [VP name] lead this initiative?"', 'label_ar': 'اقترح ملكية: "هل يجب أن يقود [اسم VP] هذه المبادرة؟"', 'description': 'Without an owner, insights die in slide decks'},
             ],
             'transitions': {'default': 'final_outcome'},
             'max_phase_score': 15, 'is_terminal': True},
        ]
