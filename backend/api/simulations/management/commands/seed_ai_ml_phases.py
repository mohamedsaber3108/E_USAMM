"""
Seed guided-mode phases for AI/ML simulation templates.
Covers all 9 templates: prompt-basics, chain-of-thought, multi-agent,
dataset-prep, fine-tuning, hyperparameter-optim, model-deployment,
ml-monitoring, ml-cicd.
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for all AI/ML simulation templates (9 templates, 45 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Show what would be created without saving')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0

        templates_phases = {
            'prompt-basics': self._prompt_basics_phases(),
            'chain-of-thought': self._chain_of_thought_phases(),
            'multi-agent': self._multi_agent_phases(),
            'dataset-prep': self._dataset_prep_phases(),
            'fine-tuning': self._fine_tuning_phases(),
            'hyperparameter-optim': self._hyperparameter_optim_phases(),
            'model-deployment': self._model_deployment_phases(),
            'ml-monitoring': self._ml_monitoring_phases(),
            'ml-cicd': self._ml_cicd_phases(),
        }

        for slug, phases_data in templates_phases.items():
            try:
                template = SimulationTemplate.objects.get(slug=slug)
            except SimulationTemplate.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'  Template "{slug}" not found — skipping'))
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
            self.stdout.write(self.style.SUCCESS(f'  Created {len(phases_data)} phases for "{template.title}"'))

        self.stdout.write(self.style.SUCCESS(f'\nDone! Total phases created: {total}'))

    # ── prompt-basics ──────────────────────────────────────────────────

    def _prompt_basics_phases(self):
        return [
            {
                'phase_id': 'first_prompt',
                'title': 'Your First Prompt',
                'title_ar': 'مطالبتك الأولى',
                'order': 0,
                'narrative_prompt': (
                    'You are a junior content writer at a tech startup. Your manager asks you to use '
                    'ChatGPT to draft a product description for a new project management tool. '
                    'You open the chat interface and need to decide how to phrase your first prompt. '
                    'A vague prompt will produce generic output; a specific one will save revision rounds.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'vague', 'label': 'Write a product description', 'label_ar': 'اكتب وصف منتج', 'description': 'Minimal instruction — see what happens'},
                    {'id': 'specific', 'label': 'Provide context, audience, and tone', 'label_ar': 'قدم السياق والجمهور والنبرة', 'description': 'Include who the audience is, desired tone, and key features'},
                    {'id': 'example_based', 'label': 'Paste an example and ask for similar', 'label_ar': 'الصق مثالاً واطلب مشابهاً', 'description': 'Show-don\'t-tell approach using a reference'},
                ],
                'transitions': {'vague': 'refining_output', 'specific': 'refining_output', 'example_based': 'refining_output'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'refining_output',
                'title': 'Refining the Output',
                'title_ar': 'تحسين المخرجات',
                'order': 1,
                'narrative_prompt': (
                    'The LLM returned a draft. If you were vague, the result is generic and off-brand. '
                    'If you were specific, it is close but the tone feels too formal. '
                    'You need to iterate. Prompt refinement is the core skill — knowing what to change '
                    'in your instruction to steer the model closer to your goal.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'add_constraints', 'label': 'Add constraints: word count, bullet format', 'label_ar': 'أضف قيوداً: عدد الكلمات، تنسيق نقاط', 'description': 'Tighten the output shape'},
                    {'id': 'role_assign', 'label': 'Assign a role: "You are a SaaS copywriter"', 'label_ar': 'حدد دوراً: "أنت كاتب إعلانات SaaS"', 'description': 'Persona prompting to shift tone'},
                    {'id': 'rewrite_scratch', 'label': 'Start a new chat with a better prompt', 'label_ar': 'ابدأ محادثة جديدة بمطالبة أفضل', 'description': 'Reset context and try again from scratch'},
                ],
                'transitions': {'add_constraints': 'system_vs_user', 'role_assign': 'system_vs_user', 'rewrite_scratch': 'system_vs_user'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'system_vs_user',
                'title': 'System vs User Prompts',
                'title_ar': 'مطالبات النظام مقابل المستخدم',
                'order': 2,
                'narrative_prompt': (
                    'Your manager wants to integrate the LLM into the company\'s internal tool via API. '
                    'You now need to understand the difference between system prompts (persistent instructions) '
                    'and user prompts (per-request input). The system prompt sets the persona and guardrails; '
                    'the user prompt carries the specific task. Getting this split wrong causes inconsistent outputs.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'system_heavy', 'label': 'Put all instructions in the system prompt', 'label_ar': 'ضع كل التعليمات في مطالبة النظام', 'description': 'Maximum control, less flexibility per request'},
                    {'id': 'balanced', 'label': 'Split: persona in system, task in user', 'label_ar': 'قسم: الشخصية في النظام، المهمة في المستخدم', 'description': 'Standard best practice'},
                    {'id': 'user_heavy', 'label': 'Keep system prompt minimal, detail in user', 'label_ar': 'أبقِ مطالبة النظام بسيطة، التفصيل في المستخدم', 'description': 'More flexible but harder to maintain consistency'},
                ],
                'transitions': {'system_heavy': 'edge_cases', 'balanced': 'edge_cases', 'user_heavy': 'edge_cases'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'edge_cases',
                'title': 'Handling Edge Cases',
                'title_ar': 'التعامل مع الحالات الحدية',
                'order': 3,
                'narrative_prompt': (
                    'The tool is live internally and colleagues are using it. Issues appear: '
                    'the model sometimes generates competitor names, occasionally hallucinates features '
                    'that don\'t exist, and one time produced content in the wrong language. '
                    'You need to add guardrails to the prompt to prevent these failure modes.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'negative_instructions', 'label': 'Add "never mention" and "do not" rules', 'label_ar': 'أضف قواعد "لا تذكر" و"لا تفعل"', 'description': 'Explicit exclusions in the system prompt'},
                    {'id': 'output_format', 'label': 'Enforce JSON output with a schema', 'label_ar': 'فرض مخرجات JSON بمخطط محدد', 'description': 'Structured output prevents free-form drift'},
                    {'id': 'validation_layer', 'label': 'Add a second LLM call to validate output', 'label_ar': 'أضف استدعاء LLM ثانٍ للتحقق', 'description': 'Double-check with a validator prompt'},
                ],
                'transitions': {'default': 'final_assessment'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'final_assessment',
                'title': 'Prompt Engineering Review',
                'title_ar': 'مراجعة هندسة المطالبات',
                'order': 4,
                'narrative_prompt': (
                    'Your manager asks you to document the prompt engineering guidelines for the team. '
                    'Review your journey: initial prompt crafting, refinement techniques, system/user split, '
                    'and guardrails. Choose the key principle you would emphasize to new team members.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'clarity', 'label': 'Clarity and specificity above all', 'label_ar': 'الوضوح والدقة فوق كل شيء', 'description': 'Clear prompts produce clear outputs'},
                    {'id': 'iteration', 'label': 'Iteration is the real skill', 'label_ar': 'التكرار هو المهارة الحقيقية', 'description': 'First prompts are drafts — refinement is where quality lives'},
                    {'id': 'testing', 'label': 'Test with diverse inputs before shipping', 'label_ar': 'اختبر بمدخلات متنوعة قبل الإطلاق', 'description': 'Edge cases break untested prompts'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── chain-of-thought ───────────────────────────────────────────────

    def _chain_of_thought_phases(self):
        return [
            {
                'phase_id': 'reasoning_challenge',
                'title': 'The Reasoning Challenge',
                'title_ar': 'تحدي الاستدلال',
                'order': 0,
                'narrative_prompt': (
                    'You are a data analyst at a fintech company. The fraud detection team asks you '
                    'to use an LLM to classify suspicious transactions. A simple prompt ("Is this fraudulent?") '
                    'gives inconsistent yes/no answers with no reasoning. You need the model to show its work '
                    'so the compliance team can audit decisions.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'cot_basic', 'label': 'Add "Think step by step" to the prompt', 'label_ar': 'أضف "فكر خطوة بخطوة" للمطالبة', 'description': 'Classic zero-shot chain-of-thought trigger'},
                    {'id': 'few_shot', 'label': 'Provide 3 worked examples with reasoning', 'label_ar': 'قدم 3 أمثلة محلولة مع الاستدلال', 'description': 'Few-shot learning with explicit reasoning chains'},
                    {'id': 'structured', 'label': 'Define a step-by-step analysis template', 'label_ar': 'حدد قالب تحليل خطوة بخطوة', 'description': 'Force the model through a structured framework'},
                ],
                'transitions': {'cot_basic': 'few_shot_design', 'few_shot': 'few_shot_design', 'structured': 'few_shot_design'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'few_shot_design',
                'title': 'Designing Few-Shot Examples',
                'title_ar': 'تصميم أمثلة التعلم القليل',
                'order': 1,
                'narrative_prompt': (
                    'The basic CoT approach improved accuracy from 62% to 78%, but the compliance team '
                    'needs 90%+. You decide to use few-shot examples. The challenge: which examples to include? '
                    'You have 50 labeled transactions. Picking the right few-shot examples is critical — '
                    'biased examples bias the model. You need coverage of different fraud types and edge cases.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'diverse_selection', 'label': 'Pick 5 diverse examples covering each fraud type', 'label_ar': 'اختر 5 أمثلة متنوعة تغطي كل نوع احتيال', 'description': 'Maximize coverage across categories'},
                    {'id': 'hardest_cases', 'label': 'Pick the 5 hardest edge cases', 'label_ar': 'اختر أصعب 5 حالات حدية', 'description': 'Teach the model where it struggles most'},
                    {'id': 'recent_cases', 'label': 'Pick 5 most recent real cases', 'label_ar': 'اختر أحدث 5 حالات حقيقية', 'description': 'Most relevant to current fraud patterns'},
                ],
                'transitions': {'diverse_selection': 'self_consistency', 'hardest_cases': 'self_consistency', 'recent_cases': 'self_consistency'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'self_consistency',
                'title': 'Self-Consistency Verification',
                'title_ar': 'التحقق من الاتساق الذاتي',
                'order': 2,
                'narrative_prompt': (
                    'Accuracy is now 85%. The remaining errors are inconsistent: the same transaction '
                    'gets different verdicts on repeated runs. You learn about self-consistency — running '
                    'the same prompt multiple times with temperature > 0, then taking a majority vote. '
                    'This trades latency and cost for reliability. How do you implement it?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'triple_vote', 'label': '3 runs with majority vote', 'label_ar': '3 تشغيلات مع تصويت الأغلبية', 'description': 'Balanced cost vs reliability'},
                    {'id': 'five_vote', 'label': '5 runs with weighted confidence scoring', 'label_ar': '5 تشغيلات مع تقييم ثقة مرجح', 'description': 'Higher accuracy, 5x cost per transaction'},
                    {'id': 'adaptive', 'label': 'Adaptive: 1 run if confident, 3 if uncertain', 'label_ar': 'تكيفي: تشغيل واحد إذا واثق، 3 إذا غير متأكد', 'description': 'Smart routing based on initial confidence'},
                ],
                'transitions': {'triple_vote': 'production_prompt', 'five_vote': 'production_prompt', 'adaptive': 'production_prompt'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'production_prompt',
                'title': 'Production Prompt Architecture',
                'title_ar': 'بنية المطالبة للإنتاج',
                'order': 3,
                'narrative_prompt': (
                    'The system is ready for production. You need to finalize the prompt architecture: '
                    'how few-shot examples are injected (hardcoded vs retrieved dynamically), '
                    'how the CoT output is parsed into structured verdicts, and how the self-consistency '
                    'layer integrates with the existing fraud pipeline. The engineering team needs a clear spec.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'static_prompt', 'label': 'Static prompt with hardcoded examples', 'label_ar': 'مطالبة ثابتة بأمثلة مضمنة', 'description': 'Simple, predictable, easy to version control'},
                    {'id': 'rag_examples', 'label': 'RAG: retrieve similar past cases as examples', 'label_ar': 'RAG: استرجاع حالات سابقة مشابهة كأمثلة', 'description': 'Dynamic examples matched to each transaction'},
                    {'id': 'hybrid', 'label': 'Hybrid: 2 static + 2 dynamically retrieved', 'label_ar': 'هجين: 2 ثابتة + 2 مسترجعة ديناميكياً', 'description': 'Balance between consistency and relevance'},
                ],
                'transitions': {'default': 'final_review'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'final_review',
                'title': 'System Performance Review',
                'title_ar': 'مراجعة أداء النظام',
                'order': 4,
                'narrative_prompt': (
                    'The fraud detection prompt system has been running for 2 weeks. Generate performance '
                    'metrics based on your decisions: accuracy rate, false positive rate, average latency, '
                    'and cost per classification. The compliance team reviews the reasoning chains and '
                    'provides feedback. What is your final optimization priority?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'reduce_fp', 'label': 'Reduce false positives — they frustrate real users', 'label_ar': 'تقليل الإيجابيات الكاذبة — تزعج المستخدمين الحقيقيين', 'description': 'Tighten thresholds at the cost of missing some fraud'},
                    {'id': 'reduce_cost', 'label': 'Optimize cost — switch to smaller model for clear cases', 'label_ar': 'تحسين التكلفة — نموذج أصغر للحالات الواضحة', 'description': 'Route easy cases to a cheaper model'},
                    {'id': 'improve_explanations', 'label': 'Improve explanation quality for auditors', 'label_ar': 'تحسين جودة التفسيرات للمدققين', 'description': 'Better reasoning chains even if accuracy stays the same'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── multi-agent ────────────────────────────────────────────────────

    def _multi_agent_phases(self):
        return [
            {
                'phase_id': 'system_design',
                'title': 'Multi-Agent System Design',
                'title_ar': 'تصميم نظام متعدد الوكلاء',
                'order': 0,
                'narrative_prompt': (
                    'You are an AI engineer tasked with building an automated code review system. '
                    'A single LLM call cannot reliably check security, performance, style, and correctness '
                    'simultaneously. Your team proposes a multi-agent architecture where specialized agents '
                    'each handle one concern. You need to design the agent topology.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'parallel', 'label': 'Parallel: all agents review independently, merge results', 'label_ar': 'متوازي: كل وكيل يراجع مستقلاً، دمج النتائج', 'description': 'Fast but agents may contradict each other'},
                    {'id': 'sequential', 'label': 'Sequential pipeline: security → correctness → style', 'label_ar': 'خط أنابيب تسلسلي: أمان ← صحة ← أسلوب', 'description': 'Each agent builds on previous findings'},
                    {'id': 'hierarchical', 'label': 'Hierarchical: orchestrator delegates to specialists', 'label_ar': 'هرمي: منسق يفوض المتخصصين', 'description': 'Smart routing but adds orchestration complexity'},
                ],
                'transitions': {'parallel': 'agent_prompts', 'sequential': 'agent_prompts', 'hierarchical': 'agent_prompts'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'agent_prompts',
                'title': 'Crafting Agent Personas',
                'title_ar': 'صياغة شخصيات الوكلاء',
                'order': 1,
                'narrative_prompt': (
                    'You need to write system prompts for 4 specialized agents: SecurityReviewer, '
                    'PerformanceAnalyzer, StyleChecker, and CorrectnessVerifier. Each agent must stay '
                    'in its lane — a security agent flagging style issues creates noise. '
                    'The prompt must define scope, output format, and severity levels.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'strict_scope', 'label': 'Strict scope: "ONLY report security issues, ignore all else"', 'label_ar': 'نطاق صارم: "أبلغ فقط عن مشاكل الأمان"', 'description': 'Clear boundaries, may miss cross-cutting concerns'},
                    {'id': 'shared_context', 'label': 'Shared context: each sees all findings from others', 'label_ar': 'سياق مشترك: كل وكيل يرى نتائج الآخرين', 'description': 'Better coordination but longer context windows'},
                    {'id': 'tagged_output', 'label': 'Tagged JSON output with confidence scores', 'label_ar': 'مخرجات JSON موسومة مع درجات ثقة', 'description': 'Structured output enables automated dedup and ranking'},
                ],
                'transitions': {'strict_scope': 'conflict_resolution', 'shared_context': 'conflict_resolution', 'tagged_output': 'conflict_resolution'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'conflict_resolution',
                'title': 'Agent Conflict Resolution',
                'title_ar': 'حل تعارضات الوكلاء',
                'order': 2,
                'narrative_prompt': (
                    'In testing, agents produce conflicting recommendations: the PerformanceAnalyzer suggests '
                    'inlining a function for speed, but the StyleChecker flags it as too long. '
                    'The SecurityReviewer wants input validation that the CorrectnessVerifier says is redundant. '
                    'You need a conflict resolution strategy.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'priority_ranking', 'label': 'Fixed priority: security > correctness > perf > style', 'label_ar': 'أولوية ثابتة: أمان > صحة > أداء > أسلوب', 'description': 'Simple, predictable, but inflexible'},
                    {'id': 'arbiter_agent', 'label': 'Add an arbiter agent to resolve conflicts', 'label_ar': 'أضف وكيل حكم لحل التعارضات', 'description': 'Smart resolution but adds latency and cost'},
                    {'id': 'human_escalation', 'label': 'Auto-resolve low-severity, escalate high-severity conflicts', 'label_ar': 'حل تلقائي للمنخفض، تصعيد للعالي', 'description': 'Pragmatic balance of automation and human oversight'},
                ],
                'transitions': {'priority_ranking': 'scaling', 'arbiter_agent': 'scaling', 'human_escalation': 'scaling'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'scaling',
                'title': 'Scaling & Cost Management',
                'title_ar': 'التوسع وإدارة التكاليف',
                'order': 3,
                'narrative_prompt': (
                    'The multi-agent system works well but costs $0.12 per code review (4 agents × $0.03 each). '
                    'With 500 PRs/day, that is $60/day. Management wants to cut costs by 50% without '
                    'sacrificing security review quality. You need to optimize the agent pipeline.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'tiered_models', 'label': 'Use cheaper models for style/perf, premium for security', 'label_ar': 'نماذج أرخص للأسلوب/الأداء، متميزة للأمان', 'description': 'Match model capability to task criticality'},
                    {'id': 'smart_routing', 'label': 'Pre-filter: only run relevant agents per file type', 'label_ar': 'ترشيح مسبق: تشغيل الوكلاء المعنيين فقط حسب نوع الملف', 'description': 'Skip security review for CSS files, skip style for configs'},
                    {'id': 'batch_caching', 'label': 'Cache results for unchanged files, batch similar PRs', 'label_ar': 'تخزين مؤقت للملفات غير المتغيرة، تجميع PRs المتشابهة', 'description': 'Reduce redundant calls across similar changes'},
                ],
                'transitions': {'default': 'final_evaluation'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'final_evaluation',
                'title': 'System Evaluation',
                'title_ar': 'تقييم النظام',
                'order': 4,
                'narrative_prompt': (
                    'After 1 month in production, review the multi-agent code review system. '
                    'Generate metrics: issues caught (categorized by agent), false positive rate, '
                    'developer satisfaction score, average review time, and cost per PR. '
                    'The engineering VP asks: what would you change for v2?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'add_learning', 'label': 'Add a learning loop: agents improve from developer feedback', 'label_ar': 'أضف حلقة تعلم: الوكلاء يتحسنون من ملاحظات المطورين', 'description': 'Fine-tune agent prompts based on accepted/rejected suggestions'},
                    {'id': 'add_agents', 'label': 'Add domain-specific agents (DB, API, frontend)', 'label_ar': 'أضف وكلاء متخصصين (قاعدة بيانات، API، واجهة)', 'description': 'Deeper expertise per technology stack'},
                    {'id': 'reduce_agents', 'label': 'Consolidate to 2 agents: security + everything else', 'label_ar': 'دمج إلى وكيلين: أمان + كل شيء آخر', 'description': 'Simplify the system, reduce coordination overhead'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── dataset-prep ───────────────────────────────────────────────────

    def _dataset_prep_phases(self):
        return [
            {
                'phase_id': 'data_discovery',
                'title': 'Data Discovery',
                'title_ar': 'اكتشاف البيانات',
                'order': 0,
                'narrative_prompt': (
                    'You are a junior ML engineer at a healthcare startup building a patient readmission '
                    'prediction model. The data team points you to 3 data sources: EHR records (500K rows, '
                    'messy free text), insurance claims (200K rows, structured), and patient surveys (10K rows, '
                    'self-reported). You need to decide which sources to use and how to combine them.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'all_sources', 'label': 'Combine all 3 sources for maximum signal', 'label_ar': 'ادمج المصادر الثلاثة لأقصى إشارة', 'description': 'Richest data but complex joins and quality issues'},
                    {'id': 'structured_only', 'label': 'Start with insurance claims only (cleanest data)', 'label_ar': 'ابدأ ببيانات التأمين فقط (الأنظف)', 'description': 'Fast to prototype, may miss clinical nuance'},
                    {'id': 'ehr_claims', 'label': 'EHR + claims, skip surveys (too small)', 'label_ar': 'السجلات الطبية + التأمين، تخطَّ الاستبيانات', 'description': 'Good balance of signal and data quality'},
                ],
                'transitions': {'all_sources': 'cleaning', 'structured_only': 'cleaning', 'ehr_claims': 'cleaning'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'cleaning',
                'title': 'Data Cleaning Strategy',
                'title_ar': 'استراتيجية تنظيف البيانات',
                'order': 1,
                'narrative_prompt': (
                    'Initial profiling reveals problems: 15% missing values in diagnosis codes, '
                    'duplicate patient records across sources (different IDs), dates in 4 different formats, '
                    'and free-text notes with PHI (Protected Health Information) that must be removed. '
                    'You have 2 weeks to deliver a clean training dataset.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'automated_pipeline', 'label': 'Build automated cleaning pipeline (pandas + regex)', 'label_ar': 'بناء خط تنظيف آلي (pandas + regex)', 'description': 'Reproducible but time-intensive to build'},
                    {'id': 'manual_rules', 'label': 'Manual rules: handle each issue type separately', 'label_ar': 'قواعد يدوية: معالجة كل نوع مشكلة على حدة', 'description': 'Faster start but hard to reproduce'},
                    {'id': 'llm_assisted', 'label': 'Use LLM to parse free text, traditional ETL for structured', 'label_ar': 'استخدم LLM لتحليل النصوص، ETL تقليدي للمنظمة', 'description': 'Best for messy text, adds cost and latency'},
                ],
                'transitions': {'automated_pipeline': 'bias_audit', 'manual_rules': 'bias_audit', 'llm_assisted': 'bias_audit'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'bias_audit',
                'title': 'Bias & Fairness Audit',
                'title_ar': 'تدقيق التحيز والعدالة',
                'order': 2,
                'narrative_prompt': (
                    'The cleaned dataset is ready. Before training, the ethics review board requires '
                    'a bias audit. You discover: 70% of records are from patients over 60, only 12% '
                    'represent minority populations, and readmission labels were assigned by different '
                    'clinicians with varying thresholds. These biases will propagate into the model.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'resample', 'label': 'Stratified resampling to balance demographics', 'label_ar': 'إعادة عينات طبقية لتوازن الديموغرافيا', 'description': 'Balances representation but reduces total training data'},
                    {'id': 'weight_classes', 'label': 'Keep all data, use class weights during training', 'label_ar': 'احتفظ بكل البيانات، استخدم أوزان الفئات', 'description': 'Preserves data volume, adjusts model attention'},
                    {'id': 'collect_more', 'label': 'Flag gap and request more data from underrepresented groups', 'label_ar': 'حدد الفجوة واطلب بيانات إضافية من المجموعات الناقصة', 'description': 'Best long-term fix but delays the project'},
                ],
                'transitions': {'resample': 'feature_engineering', 'weight_classes': 'feature_engineering', 'collect_more': 'feature_engineering'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'feature_engineering',
                'title': 'Feature Engineering',
                'title_ar': 'هندسة الميزات',
                'order': 3,
                'narrative_prompt': (
                    'The data is clean and bias-checked. Now you need to engineer features for the model. '
                    'Raw columns include: diagnosis codes (ICD-10), medication lists, length of stay, '
                    'number of prior visits, and insurance type. You need to transform these into '
                    'model-ready features while avoiding data leakage from the target variable.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'manual_features', 'label': 'Hand-crafted features: count-based, time-based, categorical encoding', 'label_ar': 'ميزات يدوية: عدّية، زمنية، ترميز فئوي', 'description': 'Interpretable features, domain knowledge required'},
                    {'id': 'embeddings', 'label': 'Use pre-trained medical embeddings for diagnosis codes', 'label_ar': 'استخدم تضمينات طبية مدربة مسبقاً لرموز التشخيص', 'description': 'Captures semantic relationships, less interpretable'},
                    {'id': 'automl', 'label': 'AutoML feature generation with leakage detection', 'label_ar': 'توليد ميزات AutoML مع كشف التسرب', 'description': 'Automated exploration, may find non-obvious features'},
                ],
                'transitions': {'default': 'dataset_delivery'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'dataset_delivery',
                'title': 'Dataset Delivery & Documentation',
                'title_ar': 'تسليم مجموعة البيانات والتوثيق',
                'order': 4,
                'narrative_prompt': (
                    'The dataset is ready for the modeling team. You need to deliver it with proper '
                    'documentation: a data card describing sources, cleaning steps, known biases, '
                    'feature definitions, and recommended train/val/test splits. The ethics board '
                    'will review the data card before approving model training.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'minimal_doc', 'label': 'Data card + README with split ratios', 'label_ar': 'بطاقة بيانات + README مع نسب التقسيم', 'description': 'Minimum viable documentation'},
                    {'id': 'full_lineage', 'label': 'Full data lineage: every transform tracked and versioned', 'label_ar': 'سلسلة بيانات كاملة: كل تحويل متتبع ومُرقَّم', 'description': 'Gold standard, takes extra time'},
                    {'id': 'interactive_notebook', 'label': 'Interactive Jupyter notebook with EDA visualizations', 'label_ar': 'دفتر Jupyter تفاعلي مع رسوم استكشافية', 'description': 'Self-documenting, stakeholders can explore the data'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── fine-tuning ────────────────────────────────────────────────────

    def _fine_tuning_phases(self):
        return [
            {
                'phase_id': 'use_case_assessment',
                'title': 'Fine-Tuning Use Case Assessment',
                'title_ar': 'تقييم حالة الاستخدام للضبط الدقيق',
                'order': 0,
                'narrative_prompt': (
                    'Your company\'s customer support team wants an AI that responds in the company\'s '
                    'specific tone and knows the product catalog. GPT-4 with few-shot prompts gets 70% '
                    'of answers right but sounds generic. The head of support asks: should we fine-tune? '
                    'You need to evaluate whether fine-tuning is the right approach vs. RAG or better prompting.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'fine_tune', 'label': 'Fine-tune: we need consistent tone and format', 'label_ar': 'ضبط دقيق: نحتاج نبرة وتنسيق متسقين', 'description': 'Best for style/format, needs quality training data'},
                    {'id': 'rag_first', 'label': 'Try RAG first: product knowledge changes frequently', 'label_ar': 'جرب RAG أولاً: معرفة المنتج تتغير كثيراً', 'description': 'Better for factual knowledge, easier to update'},
                    {'id': 'hybrid', 'label': 'Hybrid: fine-tune for tone, RAG for product facts', 'label_ar': 'هجين: ضبط دقيق للنبرة، RAG لحقائق المنتج', 'description': 'Best of both but more complex architecture'},
                ],
                'transitions': {'fine_tune': 'data_preparation', 'rag_first': 'data_preparation', 'hybrid': 'data_preparation'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'data_preparation',
                'title': 'Training Data Preparation',
                'title_ar': 'تحضير بيانات التدريب',
                'order': 1,
                'narrative_prompt': (
                    'You decide fine-tuning is needed (at least for tone). The support team has 2 years '
                    'of ticket history (50K conversations). Not all are good examples — some have mistakes, '
                    'some are off-brand, some were escalated to supervisors. You need to curate a high-quality '
                    'training set. Quality over quantity: 500 perfect examples beat 5000 mediocre ones.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'top_rated', 'label': 'Filter to top-rated agent responses only (CSAT ≥ 4.5)', 'label_ar': 'فلترة للردود الأعلى تقييماً فقط (CSAT ≥ 4.5)', 'description': 'High quality but may only represent easy tickets'},
                    {'id': 'supervisor_curated', 'label': 'Have supervisors hand-pick 500 exemplary conversations', 'label_ar': 'اطلب من المشرفين اختيار 500 محادثة نموذجية', 'description': 'Highest quality, expensive in human time'},
                    {'id': 'synthetic_augment', 'label': 'Use GPT-4 to rewrite mediocre responses in ideal format', 'label_ar': 'استخدم GPT-4 لإعادة كتابة الردود المتوسطة بتنسيق مثالي', 'description': 'Scale quickly, risk of hallucinated patterns'},
                ],
                'transitions': {'top_rated': 'training_config', 'supervisor_curated': 'training_config', 'synthetic_augment': 'training_config'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'training_config',
                'title': 'Training Configuration',
                'title_ar': 'تهيئة التدريب',
                'order': 2,
                'narrative_prompt': (
                    'Training data is ready (800 curated conversations). Now configure the fine-tuning job. '
                    'Key decisions: base model (GPT-3.5-turbo vs GPT-4-mini), number of epochs (1-5), '
                    'learning rate multiplier, and whether to use LoRA (parameter-efficient) or full fine-tuning. '
                    'Budget constraint: fine-tuning must cost under $200.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'conservative', 'label': 'GPT-3.5-turbo, 3 epochs, LoRA, low learning rate', 'label_ar': 'GPT-3.5-turbo، 3 حقب، LoRA، معدل تعلم منخفض', 'description': 'Safe starting point, lower risk of overfitting'},
                    {'id': 'aggressive', 'label': 'GPT-4-mini, 1 epoch, full fine-tune, default LR', 'label_ar': 'GPT-4-mini، حقبة واحدة، ضبط كامل، معدل افتراضي', 'description': 'Stronger base model, risk of underfitting with 1 epoch'},
                    {'id': 'sweep', 'label': 'Run 3 configs in parallel, pick best on validation set', 'label_ar': 'تشغيل 3 تهيئات متوازية، اختيار الأفضل على مجموعة التحقق', 'description': 'Data-driven choice, costs 3x but finds optimum'},
                ],
                'transitions': {'conservative': 'evaluation', 'aggressive': 'evaluation', 'sweep': 'evaluation'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'evaluation',
                'title': 'Model Evaluation',
                'title_ar': 'تقييم النموذج',
                'order': 3,
                'narrative_prompt': (
                    'Fine-tuning complete. The model needs evaluation before deployment. You have a held-out '
                    'test set of 100 conversations. Metrics to check: factual accuracy, tone consistency, '
                    'response length (should match brand guidelines: 2-4 sentences), and edge case handling '
                    '(refund requests, angry customers, questions outside product scope).'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'auto_eval', 'label': 'Automated eval: use GPT-4 as a judge on 100 test cases', 'label_ar': 'تقييم آلي: استخدم GPT-4 كحَكَم على 100 حالة اختبار', 'description': 'Fast, scalable, but LLM judges have their own biases'},
                    {'id': 'human_eval', 'label': 'Human eval: support supervisors score 50 responses', 'label_ar': 'تقييم بشري: المشرفون يقيّمون 50 رداً', 'description': 'Gold standard but slow and subjective'},
                    {'id': 'ab_test', 'label': 'A/B test: 50% of real tickets go to fine-tuned model', 'label_ar': 'اختبار A/B: 50% من التذاكر الحقيقية للنموذج المضبوط', 'description': 'Real-world signal, risk of bad experience for test group'},
                ],
                'transitions': {'default': 'deployment_decision'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'deployment_decision',
                'title': 'Deployment Decision',
                'title_ar': 'قرار النشر',
                'order': 4,
                'narrative_prompt': (
                    'Evaluation results are in. The fine-tuned model scores 85% on tone consistency '
                    '(up from 55%), factual accuracy is 82% (down from 88% with base model + RAG). '
                    'Edge case handling improved on refunds but worsened on out-of-scope questions. '
                    'The support head asks for your recommendation.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'deploy_hybrid', 'label': 'Deploy with RAG layer for facts + fine-tuned tone', 'label_ar': 'انشر مع طبقة RAG للحقائق + نبرة مضبوطة', 'description': 'Combines strengths, addresses accuracy gap'},
                    {'id': 'more_data', 'label': 'Hold: collect 500 more examples for edge cases, retrain', 'label_ar': 'انتظر: اجمع 500 مثال إضافي للحالات الحدية، أعد التدريب', 'description': 'Improve before shipping, delays launch'},
                    {'id': 'gradual_rollout', 'label': 'Deploy to 10% of tickets, monitor for 2 weeks', 'label_ar': 'انشر لـ10% من التذاكر، راقب لمدة أسبوعين', 'description': 'Low-risk rollout with real-world feedback loop'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── hyperparameter-optim ───────────────────────────────────────────

    def _hyperparameter_optim_phases(self):
        return [
            {
                'phase_id': 'baseline_model',
                'title': 'Baseline Model Setup',
                'title_ar': 'إعداد النموذج الأساسي',
                'order': 0,
                'narrative_prompt': (
                    'You are an ML engineer at an e-commerce company. The recommendation model '
                    '(a neural collaborative filter) has plateaued at 72% precision@10. '
                    'The team suspects hyperparameters are suboptimal — the model was launched '
                    'with default settings 6 months ago. You have GPU budget for 50 training runs. '
                    'Choose your optimization strategy.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'grid_search', 'label': 'Grid search over learning rate × embedding dim × batch size', 'label_ar': 'بحث شبكي عبر معدل التعلم × بُعد التضمين × حجم الدفعة', 'description': 'Exhaustive but expensive — 50 runs may not cover the space'},
                    {'id': 'random_search', 'label': 'Random search across all hyperparameters', 'label_ar': 'بحث عشوائي عبر كل المعلمات الفائقة', 'description': 'Better coverage per run, well-studied baseline'},
                    {'id': 'bayesian', 'label': 'Bayesian optimization with Gaussian Process surrogate', 'label_ar': 'تحسين بايزي مع نموذج بديل غاوسي', 'description': 'Smart exploration-exploitation, needs more setup'},
                ],
                'transitions': {'grid_search': 'search_space', 'random_search': 'search_space', 'bayesian': 'search_space'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'search_space',
                'title': 'Search Space Definition',
                'title_ar': 'تحديد مساحة البحث',
                'order': 1,
                'narrative_prompt': (
                    'Define the search space. Current defaults: learning_rate=0.001, embedding_dim=64, '
                    'batch_size=256, dropout=0.2, num_layers=2, weight_decay=1e-5. '
                    'Research papers for similar models suggest: LR in [1e-5, 1e-2], embedding in [32, 256], '
                    'dropout in [0.1, 0.5]. A wider space finds global optima but needs more runs. '
                    'A narrow space converges faster but may miss better regions.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'narrow', 'label': 'Narrow: ±2x around current values', 'label_ar': 'ضيق: ±2x حول القيم الحالية', 'description': 'Fast convergence, risk of local optimum'},
                    {'id': 'wide', 'label': 'Wide: full ranges from literature', 'label_ar': 'واسع: النطاقات الكاملة من الأدبيات', 'description': 'May find surprises, needs all 50 runs'},
                    {'id': 'staged', 'label': 'Staged: wide for 20 runs, then narrow around best 5', 'label_ar': 'مرحلي: واسع لـ20 تشغيلة، ثم ضيق حول أفضل 5', 'description': 'Two-phase approach balances exploration and exploitation'},
                ],
                'transitions': {'narrow': 'early_stopping', 'wide': 'early_stopping', 'staged': 'early_stopping'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'early_stopping',
                'title': 'Early Stopping & Resource Efficiency',
                'title_ar': 'الإيقاف المبكر وكفاءة الموارد',
                'order': 2,
                'narrative_prompt': (
                    'After 15 runs, you notice most bad configs are identifiable within the first 10 epochs '
                    '(out of 100). Running all 100 epochs for clearly bad configs wastes GPU time. '
                    'Implementing early stopping or successive halving could let you try 3x more configs '
                    'within the same budget.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'patience_es', 'label': 'Patience-based early stopping (stop if no improvement for 10 epochs)', 'label_ar': 'إيقاف مبكر بالصبر (توقف إذا لا تحسن لـ10 حقب)', 'description': 'Simple, per-run decision, may stop good slow-convergers'},
                    {'id': 'hyperband', 'label': 'Hyperband: aggressive halving of bottom performers', 'label_ar': 'Hyperband: تنصيف عدواني لأسوأ الأداء', 'description': 'Maximize configs tested, optimal resource allocation theory'},
                    {'id': 'no_es', 'label': 'No early stopping — run all 50 configs to completion', 'label_ar': 'بدون إيقاف مبكر — تشغيل كل 50 تهيئة حتى النهاية', 'description': 'Fair comparison but wastes resources on bad configs'},
                ],
                'transitions': {'patience_es': 'results_analysis', 'hyperband': 'results_analysis', 'no_es': 'results_analysis'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'results_analysis',
                'title': 'Results Analysis & Insights',
                'title_ar': 'تحليل النتائج والرؤى',
                'order': 3,
                'narrative_prompt': (
                    'All runs complete. Best config: LR=3e-4, embedding=128, batch=512, dropout=0.35, '
                    'layers=3. Precision@10 improved from 72% to 81.4%. But the second-best config '
                    '(79.8%) trains 4x faster and uses half the memory. The production team prefers '
                    'the faster model for serving latency reasons.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'best_accuracy', 'label': 'Ship the best accuracy config (81.4%)', 'label_ar': 'أطلق تهيئة أفضل دقة (81.4%)', 'description': 'Maximum model quality, higher serving cost'},
                    {'id': 'best_tradeoff', 'label': 'Ship the 2nd best — better accuracy/efficiency tradeoff', 'label_ar': 'أطلق الثانية — توازن أفضل بين الدقة والكفاءة', 'description': '79.8% with 4x speed and half memory'},
                    {'id': 'distill', 'label': 'Distill: train a smaller model to mimic the best one', 'label_ar': 'تقطير: درب نموذجاً أصغر لمحاكاة الأفضل', 'description': 'Knowledge distillation — get both accuracy and speed'},
                ],
                'transitions': {'default': 'final_report'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'final_report',
                'title': 'Optimization Report',
                'title_ar': 'تقرير التحسين',
                'order': 4,
                'narrative_prompt': (
                    'Write the final hyperparameter optimization report for the team. Include: '
                    'method used, search space, number of configs evaluated, best results, '
                    'parameter importance analysis (which hyperparameters mattered most), '
                    'and recommendations for the next optimization cycle.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'automate', 'label': 'Automate: set up scheduled re-optimization every quarter', 'label_ar': 'أتمتة: جدولة إعادة تحسين كل ربع سنة', 'description': 'Continuous improvement as data distribution shifts'},
                    {'id': 'document', 'label': 'Document insights and hand off to the team', 'label_ar': 'وثّق الرؤى وسلّم للفريق', 'description': 'Knowledge transfer, manual re-runs when needed'},
                    {'id': 'expand_scope', 'label': 'Expand: optimize architecture (transformer vs MLP) next', 'label_ar': 'توسيع: تحسين البنية (محول مقابل MLP) بعد ذلك', 'description': 'Hyperparameters optimized, architecture is the next lever'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── model-deployment ───────────────────────────────────────────────

    def _model_deployment_phases(self):
        return [
            {
                'phase_id': 'deployment_planning',
                'title': 'Deployment Strategy',
                'title_ar': 'استراتيجية النشر',
                'order': 0,
                'narrative_prompt': (
                    'You trained a sentiment analysis model (BERT-base, 110M parameters) that the product '
                    'team wants in production. Requirements: <200ms latency, 1000 requests/second, '
                    '99.9% uptime. The model currently runs inference in 450ms on CPU. '
                    'You need to choose a deployment architecture.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'gpu_server', 'label': 'Deploy on GPU instance with FastAPI', 'label_ar': 'نشر على خادم GPU مع FastAPI', 'description': 'Fast inference, higher cost, single point of failure'},
                    {'id': 'serverless', 'label': 'Serverless (AWS Lambda / Cloud Functions)', 'label_ar': 'بدون خادم (AWS Lambda / Cloud Functions)', 'description': 'Auto-scaling, cold start latency issues with large models'},
                    {'id': 'kubernetes', 'label': 'Kubernetes cluster with horizontal auto-scaling', 'label_ar': 'عنقود Kubernetes مع تحجيم أفقي تلقائي', 'description': 'Production-grade, complex setup, handles traffic spikes'},
                ],
                'transitions': {'gpu_server': 'model_optimization', 'serverless': 'model_optimization', 'kubernetes': 'model_optimization'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'model_optimization',
                'title': 'Model Optimization for Serving',
                'title_ar': 'تحسين النموذج للخدمة',
                'order': 1,
                'narrative_prompt': (
                    'The model is too slow at 450ms. You need to get it under 200ms without dropping '
                    'accuracy below 92% (currently 94.2%). Options include quantization (INT8 reduces '
                    'model size by 4x), distillation (train a smaller student model), or ONNX export '
                    'with runtime optimization.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'quantize', 'label': 'INT8 quantization with ONNX Runtime', 'label_ar': 'تكميم INT8 مع ONNX Runtime', 'description': '~3x speedup, ~0.5% accuracy drop, no retraining'},
                    {'id': 'distill', 'label': 'Distill to DistilBERT (66M params)', 'label_ar': 'تقطير إلى DistilBERT (66 مليون معلمة)', 'description': '~2x speedup, ~1% accuracy drop, needs retraining'},
                    {'id': 'both', 'label': 'Distill + quantize for maximum speed', 'label_ar': 'تقطير + تكميم لأقصى سرعة', 'description': '~5x speedup, ~1.5% accuracy drop, most effort'},
                ],
                'transitions': {'quantize': 'api_design', 'distill': 'api_design', 'both': 'api_design'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'api_design',
                'title': 'API Design & Containerization',
                'title_ar': 'تصميم API والحاويات',
                'order': 2,
                'narrative_prompt': (
                    'Model is optimized. Now design the serving API. Decisions: sync vs async endpoints, '
                    'batch inference support (accumulate requests and process together for GPU efficiency), '
                    'input validation and preprocessing, and the Docker image structure. '
                    'The frontend team needs a clear API contract.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'simple_sync', 'label': 'Simple sync REST: POST /predict, single input', 'label_ar': 'REST متزامن بسيط: POST /predict، مدخل واحد', 'description': 'Easy to integrate, no batching benefit'},
                    {'id': 'batch_async', 'label': 'Async with batch queue: POST /predict/batch', 'label_ar': 'غير متزامن مع صف دفعات: POST /predict/batch', 'description': 'Higher throughput, adds complexity for clients'},
                    {'id': 'grpc', 'label': 'gRPC with streaming for high-throughput clients', 'label_ar': 'gRPC مع تدفق للعملاء عاليي الإنتاجية', 'description': 'Best performance, harder to debug, protobuf schemas'},
                ],
                'transitions': {'simple_sync': 'load_testing', 'batch_async': 'load_testing', 'grpc': 'load_testing'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'load_testing',
                'title': 'Load Testing & Reliability',
                'title_ar': 'اختبار الحمل والموثوقية',
                'order': 3,
                'narrative_prompt': (
                    'API is built. Load testing reveals: p50 latency is 120ms (good), but p99 is 380ms '
                    '(bad — exceeds 200ms SLA). The spikes happen when multiple requests hit simultaneously '
                    'and the model blocks the event loop. Memory usage grows 2% per hour (possible leak). '
                    'You need to fix these before launch.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'worker_pool', 'label': 'Add a worker pool: separate model inference from API thread', 'label_ar': 'أضف مجمع عمال: فصل استدلال النموذج عن خيط API', 'description': 'Fixes blocking, standard pattern for ML serving'},
                    {'id': 'request_queue', 'label': 'Add request queue with timeout and circuit breaker', 'label_ar': 'أضف صف طلبات مع مهلة وقاطع دائرة', 'description': 'Graceful degradation under load, returns 503 if overloaded'},
                    {'id': 'horizontal_scale', 'label': 'Scale horizontally: add replicas behind load balancer', 'label_ar': 'توسع أفقياً: أضف نسخاً خلف موازن حمل', 'description': 'Throw hardware at the problem, higher cost'},
                ],
                'transitions': {'default': 'launch'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'launch',
                'title': 'Production Launch',
                'title_ar': 'الإطلاق في الإنتاج',
                'order': 4,
                'narrative_prompt': (
                    'The model service is ready. Final launch decision: how to roll out to production. '
                    'The product serves 50K users. A bad model deployment could affect user experience. '
                    'Choose the rollout strategy and monitoring plan.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'canary', 'label': 'Canary: 5% traffic for 24h, then gradual increase', 'label_ar': 'كناري: 5% من الحركة لـ24 ساعة، ثم زيادة تدريجية', 'description': 'Safe rollout with automatic rollback on error spike'},
                    {'id': 'shadow', 'label': 'Shadow mode: run alongside old system, compare outputs', 'label_ar': 'وضع الظل: تشغيل بجانب النظام القديم، مقارنة المخرجات', 'description': 'Zero risk to users, double the compute cost'},
                    {'id': 'full_switch', 'label': 'Full switch with kill switch: go live, rollback if issues', 'label_ar': 'تبديل كامل مع مفتاح إيقاف: أطلق، تراجع إذا مشاكل', 'description': 'Fastest to value, highest risk'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── ml-monitoring ──────────────────────────────────────────────────

    def _ml_monitoring_phases(self):
        return [
            {
                'phase_id': 'monitoring_setup',
                'title': 'Monitoring Strategy Design',
                'title_ar': 'تصميم استراتيجية المراقبة',
                'order': 0,
                'narrative_prompt': (
                    'You are an MLOps engineer. A credit scoring model has been in production for 3 months '
                    'with no monitoring beyond basic API health checks. The risk team is concerned: '
                    'how do we know if the model is still accurate? Economic conditions changed since training. '
                    'You need to design a comprehensive monitoring system.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'data_drift', 'label': 'Start with input data drift detection', 'label_ar': 'ابدأ بكشف انحراف بيانات المدخلات', 'description': 'Catch problems at the source before they affect predictions'},
                    {'id': 'prediction_drift', 'label': 'Monitor prediction distribution shifts', 'label_ar': 'راقب تحولات توزيع التنبؤات', 'description': 'Detect when the model\'s output pattern changes'},
                    {'id': 'ground_truth', 'label': 'Set up delayed ground truth comparison', 'label_ar': 'أعد مقارنة الحقيقة الأرضية المتأخرة', 'description': 'Most accurate but loan outcomes take months to materialize'},
                ],
                'transitions': {'data_drift': 'drift_detection', 'prediction_drift': 'drift_detection', 'ground_truth': 'drift_detection'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'drift_detection',
                'title': 'Drift Detection Implementation',
                'title_ar': 'تنفيذ كشف الانحراف',
                'order': 1,
                'narrative_prompt': (
                    'You choose to implement drift detection. For each input feature (income, debt ratio, '
                    'employment length, etc.), you need to compare the current distribution against the training '
                    'data baseline. Statistical tests like KS-test, PSI (Population Stability Index), '
                    'and Jensen-Shannon divergence each have trade-offs for different data types.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'psi', 'label': 'PSI with 0.2 threshold (industry standard for credit)', 'label_ar': 'PSI بعتبة 0.2 (معيار صناعة الائتمان)', 'description': 'Well-understood in financial services, interpretable'},
                    {'id': 'ks_test', 'label': 'KS-test per feature with Bonferroni correction', 'label_ar': 'اختبار KS لكل ميزة مع تصحيح بونفيروني', 'description': 'Statistically rigorous, many false alarms with high-dimensional data'},
                    {'id': 'multivariate', 'label': 'Multivariate drift: train a classifier to distinguish old vs new data', 'label_ar': 'انحراف متعدد المتغيرات: درب مصنفاً للتمييز بين البيانات القديمة والجديدة', 'description': 'Catches interaction effects, harder to explain which feature drifted'},
                ],
                'transitions': {'psi': 'alerting', 'ks_test': 'alerting', 'multivariate': 'alerting'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'alerting',
                'title': 'Alert System Design',
                'title_ar': 'تصميم نظام التنبيهات',
                'order': 2,
                'narrative_prompt': (
                    'Drift detection is live. In the first week, it fires 47 alerts — most are noise. '
                    'The team starts ignoring alerts (alert fatigue). You need to design a smarter alerting '
                    'system that distinguishes real drift from normal variation and routes alerts to the '
                    'right people at the right severity level.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'tiered_severity', 'label': 'Tiered: warning (log) → alert (Slack) → critical (page oncall)', 'label_ar': 'متدرج: تحذير (سجل) ← تنبيه (Slack) ← حرج (استدعاء مناوب)', 'description': 'Graduated response, needs well-calibrated thresholds'},
                    {'id': 'composite_score', 'label': 'Composite drift score: only alert when multiple features drift together', 'label_ar': 'درجة انحراف مركبة: تنبيه فقط عند انحراف ميزات متعددة معاً', 'description': 'Reduces noise, may delay detection of single-feature drift'},
                    {'id': 'adaptive_baseline', 'label': 'Adaptive baseline: recalculate "normal" monthly', 'label_ar': 'خط أساس تكيفي: إعادة حساب "الطبيعي" شهرياً', 'description': 'Accounts for seasonal changes, risk of normalizing actual drift'},
                ],
                'transitions': {'tiered_severity': 'incident_response', 'composite_score': 'incident_response', 'adaptive_baseline': 'incident_response'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'incident_response',
                'title': 'Model Incident Response',
                'title_ar': 'الاستجابة لحوادث النموذج',
                'order': 3,
                'narrative_prompt': (
                    'Week 6: a real alert fires. Income distribution shifted significantly — a major employer '
                    'in the region announced layoffs. Model approval rate dropped 15% in 2 days, and the '
                    'business team is worried about losing good customers. The model may be over-rejecting '
                    'applicants who are still creditworthy despite the market change.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'retrain', 'label': 'Emergency retrain with last 30 days of data', 'label_ar': 'إعادة تدريب طارئة ببيانات آخر 30 يوماً', 'description': 'Fastest fix, may not have enough default labels yet'},
                    {'id': 'fallback', 'label': 'Switch to rule-based fallback model', 'label_ar': 'التبديل لنموذج احتياطي قائم على القواعد', 'description': 'Safe but less accurate, buys time for proper fix'},
                    {'id': 'adjust_threshold', 'label': 'Keep model, lower approval threshold temporarily', 'label_ar': 'أبقِ النموذج، خفض عتبة الموافقة مؤقتاً', 'description': 'Quick business fix, increases risk exposure'},
                ],
                'transitions': {'default': 'monitoring_review'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'monitoring_review',
                'title': 'Monitoring System Review',
                'title_ar': 'مراجعة نظام المراقبة',
                'order': 4,
                'narrative_prompt': (
                    'The incident is resolved. Management asks for a post-mortem and monitoring improvement plan. '
                    'What did the monitoring system catch well? What did it miss? How can the system be '
                    'more proactive next time — detecting drift before it impacts business metrics?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'leading_indicators', 'label': 'Add external leading indicators (unemployment data, market indices)', 'label_ar': 'أضف مؤشرات خارجية استباقية (بطالة، مؤشرات سوق)', 'description': 'Predict drift before it hits the model'},
                    {'id': 'shadow_champion', 'label': 'Always-on shadow model: retrain weekly, compare to production', 'label_ar': 'نموذج ظل دائم: إعادة تدريب أسبوعية، مقارنة بالإنتاج', 'description': 'Continuous readiness, higher compute cost'},
                    {'id': 'business_metrics', 'label': 'Link model metrics to business KPIs in unified dashboard', 'label_ar': 'ربط مقاييس النموذج بمؤشرات الأعمال في لوحة موحدة', 'description': 'Business speaks dollars, not PSI scores'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ── ml-cicd ────────────────────────────────────────────────────────

    def _ml_cicd_phases(self):
        return [
            {
                'phase_id': 'pipeline_design',
                'title': 'ML Pipeline Architecture',
                'title_ar': 'بنية خط أنابيب ML',
                'order': 0,
                'narrative_prompt': (
                    'You are the first MLOps hire at a growing AI startup. Data scientists push models '
                    'to production via Jupyter notebooks emailed to the DevOps team. Last month, a model '
                    'was deployed with training data accidentally included in the Docker image (800MB). '
                    'Another time, a model was deployed without any tests. Your mandate: build a proper '
                    'ML CI/CD pipeline.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'github_actions', 'label': 'GitHub Actions + DVC for data versioning', 'label_ar': 'GitHub Actions + DVC لإصدار البيانات', 'description': 'Familiar CI tool for devs, DVC handles large files'},
                    {'id': 'mlflow', 'label': 'MLflow end-to-end: tracking → registry → serving', 'label_ar': 'MLflow شامل: تتبع ← سجل ← خدمة', 'description': 'Purpose-built for ML, steeper learning curve'},
                    {'id': 'custom', 'label': 'Custom pipeline: Airflow for orchestration + S3 for artifacts', 'label_ar': 'خط أنابيب مخصص: Airflow للتنسيق + S3 للقطع', 'description': 'Maximum flexibility, most maintenance burden'},
                ],
                'transitions': {'github_actions': 'testing_strategy', 'mlflow': 'testing_strategy', 'custom': 'testing_strategy'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'testing_strategy',
                'title': 'ML Testing Strategy',
                'title_ar': 'استراتيجية اختبار ML',
                'order': 1,
                'narrative_prompt': (
                    'The pipeline framework is chosen. Now define what tests run before a model can be deployed. '
                    'Traditional software has unit tests and integration tests. ML adds: data validation tests, '
                    'model performance tests, bias/fairness tests, and inference speed tests. '
                    'Which tests are mandatory gates vs. advisory warnings?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'strict_gates', 'label': 'All tests are gates: any failure blocks deployment', 'label_ar': 'كل الاختبارات بوابات: أي فشل يمنع النشر', 'description': 'Maximum safety, may slow down iteration'},
                    {'id': 'tiered_gates', 'label': 'Tiered: data + performance = gate; bias + speed = warning', 'label_ar': 'متدرج: بيانات + أداء = بوابة؛ تحيز + سرعة = تحذير', 'description': 'Pragmatic balance, core quality enforced'},
                    {'id': 'progressive', 'label': 'Progressive: stricter gates for higher-risk models', 'label_ar': 'تدريجي: بوابات أشد للنماذج الأعلى خطورة', 'description': 'Risk-proportionate, needs model risk classification'},
                ],
                'transitions': {'strict_gates': 'model_registry', 'tiered_gates': 'model_registry', 'progressive': 'model_registry'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'model_registry',
                'title': 'Model Registry & Versioning',
                'title_ar': 'سجل النماذج والإصدار',
                'order': 2,
                'narrative_prompt': (
                    'Tests are defined. Now set up the model registry — the single source of truth for '
                    'which model version is in production. The registry must track: model artifacts, '
                    'training data version, hyperparameters, test results, and approval status. '
                    'It must support instant rollback if a deployed model misbehaves.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'mlflow_registry', 'label': 'MLflow Model Registry with staging → production promotion', 'label_ar': 'سجل نماذج MLflow مع ترقية من التجريب للإنتاج', 'description': 'Built-in lineage tracking, standard in the industry'},
                    {'id': 'git_based', 'label': 'Git-based: model configs in repo, artifacts in S3 with hash', 'label_ar': 'قائم على Git: تهيئات النماذج في المستودع، القطع في S3 بتجزئة', 'description': 'Developer-friendly, leverages existing Git workflows'},
                    {'id': 'custom_registry', 'label': 'Custom registry API with approval workflow', 'label_ar': 'واجهة سجل مخصصة مع سير عمل الموافقة', 'description': 'Tailored to team needs, requires ongoing maintenance'},
                ],
                'transitions': {'mlflow_registry': 'deployment_automation', 'git_based': 'deployment_automation', 'custom_registry': 'deployment_automation'},
                'max_phase_score': 25,
            },
            {
                'phase_id': 'deployment_automation',
                'title': 'Deployment Automation',
                'title_ar': 'أتمتة النشر',
                'order': 3,
                'narrative_prompt': (
                    'Registry is set up. Final piece: automating the deployment from registry to production. '
                    'When a model is promoted to "production" in the registry, the system must: build a '
                    'serving container, run integration tests against a staging environment, deploy with '
                    'canary traffic, and auto-rollback if error rate spikes.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'gitops', 'label': 'GitOps: registry promotion triggers PR → merge → deploy', 'label_ar': 'GitOps: ترقية السجل تُطلق PR ← دمج ← نشر', 'description': 'Auditable, declarative, familiar to DevOps teams'},
                    {'id': 'event_driven', 'label': 'Event-driven: registry webhook → build → deploy pipeline', 'label_ar': 'مدفوع بالأحداث: webhook للسجل ← بناء ← خط نشر', 'description': 'Faster, fewer manual steps, harder to audit'},
                    {'id': 'scheduled', 'label': 'Scheduled: batch deployments every Tuesday (deploy train)', 'label_ar': 'مجدول: نشر دفعات كل ثلاثاء (قطار النشر)', 'description': 'Predictable cadence, delays urgent model fixes'},
                ],
                'transitions': {'default': 'pipeline_review'},
                'max_phase_score': 20,
            },
            {
                'phase_id': 'pipeline_review',
                'title': 'Pipeline Maturity Review',
                'title_ar': 'مراجعة نضج خط الأنابيب',
                'order': 4,
                'narrative_prompt': (
                    'The ML CI/CD pipeline has been running for 2 months. Data scientists now push models '
                    'through the pipeline instead of emailing notebooks. Deployment time dropped from 3 days '
                    'to 2 hours. But adoption is only 60% — some senior data scientists bypass the pipeline. '
                    'What is your final improvement priority?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {'id': 'developer_experience', 'label': 'Improve DX: make the pipeline faster and easier to use', 'label_ar': 'تحسين تجربة المطور: اجعل الخط أسرع وأسهل', 'description': 'Adoption follows convenience — reduce friction'},
                    {'id': 'enforce', 'label': 'Enforce: block non-pipeline deployments at infra level', 'label_ar': 'فرض: امنع النشر خارج الخط على مستوى البنية', 'description': '100% adoption, may frustrate senior team members'},
                    {'id': 'showcase_wins', 'label': 'Showcase: present pipeline wins at team all-hands', 'label_ar': 'عرض: قدم إنجازات الخط في اجتماع الفريق', 'description': 'Cultural change through demonstrated value'},
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]
