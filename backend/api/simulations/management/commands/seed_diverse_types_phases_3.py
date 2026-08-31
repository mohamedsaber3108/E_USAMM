"""Seed phases for Diverse Types batch 3: case-study-system-architecture, project-fullstack-app, project-api-design, project-brand-identity."""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, SimulationPhase


class Command(BaseCommand):
    help = 'Seed phases for Diverse Types batch 3 (4 templates, 20 phases)'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        total = 0
        templates_phases = {
            'case-study-system-architecture': self._case_study_system_architecture(),
            'project-fullstack-app': self._project_fullstack_app(),
            'project-api-design': self._project_api_design(),
            'project-brand-identity': self._project_brand_identity(),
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
    # case-study-system-architecture
    # ------------------------------------------------------------------
    def _case_study_system_architecture(self):
        return [
            {
                'phase_id': 'architecture_situation',
                'title': 'Architecture Situation',
                'title_ar': 'وضع البنية المعمارية',
                'order': 0,
                'narrative_prompt': (
                    'A ride-sharing startup is scaling from 10K to 500K daily rides. Their current '
                    'architecture is a Django monolith on a single PostgreSQL database. Response times '
                    'are degrading during peak hours (5 PM-7 PM), the deployment pipeline takes 45 minutes, '
                    'and a single bad deploy last month caused a 2-hour total outage. The CTO wants to '
                    'move to microservices. You are the architect who must evaluate whether that is the '
                    'right call — or if there are simpler solutions first.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'measure_first',
                        'label': 'Profile the monolith first: identify the actual bottlenecks before redesigning',
                        'label_ar': 'حلّل الهيكل الأحادي أولاً: حدد الاختناقات الفعلية قبل إعادة التصميم',
                        'description': 'Maybe 80% of the load comes from one endpoint. Targeted optimization before architecture change.',
                    },
                    {
                        'id': 'modular_monolith',
                        'label': 'Propose a modular monolith: separate bounded contexts within the same deployable unit',
                        'label_ar': 'اقترح هيكلاً أحادياً وحدوياً: افصل السياقات المحددة ضمن نفس وحدة النشر',
                        'description': 'Gets most benefits of microservices without the operational complexity.',
                    },
                    {
                        'id': 'full_microservices',
                        'label': 'Design a full microservices architecture: ride matching, pricing, payments, notifications as separate services',
                        'label_ar': 'صمم بنية خدمات مصغرة كاملة: مطابقة الرحلات والتسعير والمدفوعات والإشعارات كخدمات منفصلة',
                        'description': 'Maximum scalability and team autonomy. High operational complexity and cost.',
                    },
                ],
                'transitions': {
                    'measure_first': 'bottleneck_investigation',
                    'modular_monolith': 'bottleneck_investigation',
                    'full_microservices': 'bottleneck_investigation',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'bottleneck_investigation',
                'title': 'Bottleneck Investigation',
                'title_ar': 'التحقيق في الاختناقات',
                'order': 1,
                'narrative_prompt': (
                    'Profiling reveals: 70% of peak-hour latency comes from the ride-matching algorithm '
                    'that queries every available driver within a radius. The PostgreSQL spatial query '
                    'scans 200K driver records per ride request. The second bottleneck is the pricing engine '
                    'that recalculates surge pricing every 30 seconds across all zones. The third is the '
                    'notification service that sends 50K push notifications per minute through a single '
                    'synchronous queue. Three clear hotspots, three different scaling patterns needed.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'redis_geo',
                        'label': 'Move driver locations to Redis with geospatial indexing for O(log N) matching',
                        'label_ar': 'انقل مواقع السائقين إلى Redis مع فهرسة جغرافية لمطابقة O(log N)',
                        'description': 'Solves the biggest bottleneck with minimal architecture change. In-memory speed.',
                    },
                    {
                        'id': 'event_driven',
                        'label': 'Extract the pricing and notification services into event-driven microservices',
                        'label_ar': 'استخرج خدمتي التسعير والإشعارات كخدمات مصغرة مدفوعة بالأحداث',
                        'description': 'Decouples the most demanding components. Requires message queue infrastructure.',
                    },
                    {
                        'id': 'cqrs_pattern',
                        'label': 'Implement CQRS: separate read and write paths for driver state with eventual consistency',
                        'label_ar': 'نفذ CQRS: افصل مسارات القراءة والكتابة لحالة السائقين مع اتساق تدريجي',
                        'description': 'Reads scale independently from writes. Adds complexity in consistency handling.',
                    },
                ],
                'transitions': {
                    'redis_geo': 'architecture_decision',
                    'event_driven': 'architecture_decision',
                    'cqrs_pattern': 'architecture_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'architecture_decision',
                'title': 'Architecture Decision',
                'title_ar': 'قرار البنية المعمارية',
                'order': 2,
                'narrative_prompt': (
                    'The team agrees on a hybrid approach: Redis for driver matching, a message queue for '
                    'notifications, and the pricing engine stays in the monolith (it is CPU-bound, not I/O-bound). '
                    'But now a new constraint: the team has 12 backend engineers and no DevOps engineer. '
                    'Running Kubernetes, Redis clusters, and RabbitMQ in production requires operational '
                    'expertise nobody has. Do you invest in infrastructure or use managed services?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'fully_managed',
                        'label': 'Use fully managed services: ElastiCache, Amazon MQ, and ECS Fargate — no servers to manage',
                        'label_ar': 'استخدم خدمات مُدارة بالكامل: ElastiCache و Amazon MQ و ECS Fargate — لا خوادم لإدارتها',
                        'description': 'Lowest operational burden. Higher cloud bill but engineers focus on product.',
                    },
                    {
                        'id': 'hire_devops',
                        'label': 'Hire 2 DevOps engineers and run self-managed Kubernetes with Helm charts',
                        'label_ar': 'وظّف مهندسي DevOps واشغّل Kubernetes ذاتي الإدارة مع Helm charts',
                        'description': 'Maximum control and long-term cost optimization. 3-month ramp-up for the team.',
                    },
                    {
                        'id': 'platform_engineering',
                        'label': 'Build an internal platform layer that abstracts infrastructure from product engineers',
                        'label_ar': 'ابنِ طبقة منصة داخلية تجرّد البنية التحتية عن مهندسي المنتج',
                        'description': 'Invest upfront in developer experience. Pays off at scale but expensive to build.',
                    },
                ],
                'transitions': {
                    'fully_managed': 'scaling_execution',
                    'hire_devops': 'scaling_execution',
                    'platform_engineering': 'scaling_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'scaling_execution',
                'title': 'Scaling Execution',
                'title_ar': 'تنفيذ التوسع',
                'order': 3,
                'narrative_prompt': (
                    'Three months later: the new architecture handles 300K daily rides with p99 latency '
                    'under 200ms. But success brings new challenges. The database has grown to 2TB and '
                    'backups take 4 hours. The event queue occasionally backs up during flash events '
                    '(concert endings, sports games). And the team is struggling with debugging distributed '
                    'systems — a bug that would take 30 minutes to trace in the monolith takes 3 hours '
                    'across services.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'observability_stack',
                        'label': 'Invest in distributed tracing (Jaeger), centralized logging (ELK), and service mesh (Istio)',
                        'label_ar': 'استثمر في التتبع الموزع (Jaeger) والسجلات المركزية (ELK) وشبكة الخدمات (Istio)',
                        'description': 'Essential for operating distributed systems. High learning curve for the team.',
                    },
                    {
                        'id': 'database_sharding',
                        'label': 'Shard the database by city: each city is an independent database with its own data',
                        'label_ar': 'قسّم قاعدة البيانات حسب المدينة: كل مدينة قاعدة بيانات مستقلة ببياناتها',
                        'description': 'Solves the 2TB problem and improves locality. Cross-city queries become complex.',
                    },
                    {
                        'id': 'auto_scaling',
                        'label': 'Implement predictive auto-scaling using historical traffic patterns for known events',
                        'label_ar': 'نفذ توسعاً تلقائياً تنبؤياً باستخدام أنماط حركة تاريخية للأحداث المعروفة',
                        'description': 'Pre-scales before events instead of reacting. Requires traffic prediction model.',
                    },
                ],
                'transitions': {
                    'observability_stack': 'architecture_outcome',
                    'database_sharding': 'architecture_outcome',
                    'auto_scaling': 'architecture_outcome',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'architecture_outcome',
                'title': 'Architecture Outcome',
                'title_ar': 'نتائج البنية المعمارية',
                'order': 4,
                'narrative_prompt': (
                    'One year in: the platform handles 500K daily rides across 3 cities. The architecture '
                    'evolved from a monolith to a "macro-services" model (5 large services, not 50 '
                    'microservices). Deployment time dropped from 45 minutes to 8 minutes per service. '
                    'The p99 latency is 180ms even during peak. The CTO asks you to document the '
                    'architecture decisions and their trade-offs for the engineering team.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'adr_practice',
                        'label': 'Establish an Architecture Decision Records (ADR) practice with a searchable repository',
                        'label_ar': 'أنشئ ممارسة سجلات قرارات البنية المعمارية (ADR) بمستودع قابل للبحث',
                        'description': 'Every future architecture decision is documented with context and trade-offs.',
                    },
                    {
                        'id': 'tech_radar',
                        'label': 'Create a Technology Radar: classify technologies as adopt, trial, assess, or hold',
                        'label_ar': 'أنشئ رادار تقنية: صنّف التقنيات كتبنٍ أو تجربة أو تقييم أو تعليق',
                        'description': 'Guides technology choices company-wide. Prevents technology sprawl.',
                    },
                    {
                        'id': 'chaos_testing',
                        'label': 'Implement chaos engineering to continuously validate the architecture under failure conditions',
                        'label_ar': 'نفذ هندسة الفوضى للتحقق المستمر من البنية تحت ظروف الفشل',
                        'description': 'Proactive resilience testing. Find weaknesses before customers do.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # project-fullstack-app
    # ------------------------------------------------------------------
    def _project_fullstack_app(self):
        return [
            {
                'phase_id': 'project_kickoff',
                'title': 'Project Kickoff',
                'title_ar': 'انطلاقة المشروع',
                'order': 0,
                'narrative_prompt': (
                    'You are tasked with building a task management application from scratch as a '
                    'portfolio project. Requirements: user authentication, project and task CRUD, '
                    'real-time collaboration (multiple users can see task updates live), file attachments, '
                    'and a responsive UI. You have 4 weeks. Before writing any code, you need to choose '
                    'your tech stack and architecture pattern.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'react_node',
                        'label': 'React + Node.js/Express + PostgreSQL + Socket.io for real-time',
                        'label_ar': 'React + Node.js/Express + PostgreSQL + Socket.io للوقت الحقيقي',
                        'description': 'Industry standard stack. Massive ecosystem. Well-documented patterns.',
                    },
                    {
                        'id': 'nextjs_fullstack',
                        'label': 'Next.js 14 full-stack with Server Components, Prisma ORM, and Pusher for real-time',
                        'label_ar': 'Next.js 14 كاملة مع مكونات الخادم و Prisma ORM و Pusher للوقت الحقيقي',
                        'description': 'Modern approach with less boilerplate. Server Components reduce client JS.',
                    },
                    {
                        'id': 'django_htmx',
                        'label': 'Django + HTMX + Alpine.js + Channels for WebSocket — server-rendered with sprinkles of interactivity',
                        'label_ar': 'Django + HTMX + Alpine.js + Channels لـ WebSocket — تقديم خادم مع لمسات تفاعلية',
                        'description': 'Simpler stack, less JavaScript. Fast development but less "modern" for portfolio.',
                    },
                ],
                'transitions': {
                    'react_node': 'foundation_investigation',
                    'nextjs_fullstack': 'foundation_investigation',
                    'django_htmx': 'foundation_investigation',
                },
                'max_phase_score': 15,
            },
            {
                'phase_id': 'foundation_investigation',
                'title': 'Foundation & Investigation',
                'title_ar': 'الأساس والتحقيق',
                'order': 1,
                'narrative_prompt': (
                    'Stack chosen. Now you are setting up the project foundation: auth, database schema, '
                    'and API structure. The authentication decision is critical — it affects every feature. '
                    'You need to support email/password login plus OAuth (Google). The real-time feature '
                    'requires knowing which users are online in each project. Your database schema needs '
                    'to support nested tasks (subtasks), labels, due dates, and assignees.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'auth_service',
                        'label': 'Use a managed auth service (Clerk or Auth0) and focus development time on core features',
                        'label_ar': 'استخدم خدمة مصادقة مُدارة (Clerk أو Auth0) وركّز وقت التطوير على الميزات الأساسية',
                        'description': 'Fastest path. Trade-off: dependency on a third-party service.',
                    },
                    {
                        'id': 'custom_auth',
                        'label': 'Build custom auth with JWT, refresh tokens, and OAuth integration from scratch',
                        'label_ar': 'ابنِ مصادقة مخصصة مع JWT ورموز تحديث ودمج OAuth من الصفر',
                        'description': 'Full learning experience and portfolio showcase. Takes 3-4 days of the 4-week timeline.',
                    },
                    {
                        'id': 'nextauth_passport',
                        'label': 'Use NextAuth.js (or Passport.js) as a middle ground — library-assisted, not fully managed',
                        'label_ar': 'استخدم NextAuth.js (أو Passport.js) كحل وسط — بمساعدة مكتبة وليس مُداراً بالكامل',
                        'description': 'Balances control and speed. You understand the auth flow without building it from zero.',
                    },
                ],
                'transitions': {
                    'auth_service': 'core_feature_decision',
                    'custom_auth': 'core_feature_decision',
                    'nextauth_passport': 'core_feature_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'core_feature_decision',
                'title': 'Core Feature Decision',
                'title_ar': 'قرار الميزات الأساسية',
                'order': 2,
                'narrative_prompt': (
                    'Week 2: authentication works, basic task CRUD is functional, and the database schema '
                    'is solid. Now you hit the hardest feature: real-time collaboration. When User A drags '
                    'a task to "Done," User B should see it move instantly. You also need to handle '
                    'conflicts — what if two users edit the same task title simultaneously? This is the '
                    'feature that separates a basic CRUD app from an impressive portfolio project.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'websocket_broadcast',
                        'label': 'WebSocket room per project: broadcast all changes to connected clients, last-write-wins',
                        'label_ar': 'غرفة WebSocket لكل مشروع: بث جميع التغييرات للعملاء المتصلين، آخر كتابة تفوز',
                        'description': 'Simple and effective for most cases. Conflict resolution is basic but sufficient.',
                    },
                    {
                        'id': 'optimistic_crdt',
                        'label': 'Optimistic UI updates with CRDTs for conflict-free merging of concurrent edits',
                        'label_ar': 'تحديثات واجهة متفائلة مع CRDTs لدمج خالٍ من التعارض للتعديلات المتزامنة',
                        'description': 'Impressive technically. CRDTs are complex to implement correctly.',
                    },
                    {
                        'id': 'polling_sse',
                        'label': 'Server-Sent Events with optimistic UI: simpler than WebSockets, one-directional but sufficient',
                        'label_ar': 'أحداث مرسلة من الخادم مع واجهة متفائلة: أبسط من WebSockets واتجاه واحد لكنه كافٍ',
                        'description': 'Easier to implement and debug. No bidirectional complexity.',
                    },
                ],
                'transitions': {
                    'websocket_broadcast': 'polish_execution',
                    'optimistic_crdt': 'polish_execution',
                    'polling_sse': 'polish_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'polish_execution',
                'title': 'Polish & Execution',
                'title_ar': 'التلميع والتنفيذ',
                'order': 3,
                'narrative_prompt': (
                    'Week 3: core features work. Real-time updates are functional, file uploads work via '
                    'S3 pre-signed URLs, and the UI is responsive. But the app feels "rough" — loading '
                    'states are missing, error handling shows raw messages, there is no onboarding flow, '
                    'and the mobile experience has layout issues. You have 1 week left. Portfolio projects '
                    'are judged on polish as much as functionality.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'ux_polish',
                        'label': 'Focus on UX polish: loading skeletons, toast notifications, empty states, and keyboard shortcuts',
                        'label_ar': 'ركز على تلميع تجربة المستخدم: هياكل تحميل وإشعارات وحالات فارغة واختصارات لوحة مفاتيح',
                        'description': 'Makes the app feel professional. These details differentiate senior from junior work.',
                    },
                    {
                        'id': 'testing_ci',
                        'label': 'Add comprehensive tests (unit + integration + E2E) and a CI/CD pipeline',
                        'label_ar': 'أضف اختبارات شاملة (وحدة + تكامل + شامل) وأنبوب CI/CD',
                        'description': 'Demonstrates engineering maturity. Tests are what hiring managers look for.',
                    },
                    {
                        'id': 'extra_features',
                        'label': 'Add wow features: Kanban board with drag-and-drop, activity timeline, and dark mode',
                        'label_ar': 'أضف ميزات مبهرة: لوحة كانبان بالسحب والإفلات وجدول نشاط ووضع داكن',
                        'description': 'Visual impact in demos. Risk: more features means more bugs in a tight timeline.',
                    },
                ],
                'transitions': {
                    'ux_polish': 'project_outcome',
                    'testing_ci': 'project_outcome',
                    'extra_features': 'project_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'project_outcome',
                'title': 'Project Outcome',
                'title_ar': 'نتائج المشروع',
                'order': 4,
                'narrative_prompt': (
                    'Week 4: the application is deployed on Vercel (frontend) and Railway (backend). '
                    'You need to present it effectively. The README, demo video, and live deployment '
                    'are what hiring managers will see first. A technically excellent project with a bad '
                    'README gets ignored. How do you package and present the project?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'demo_video',
                        'label': 'Record a 3-minute demo video showing the real-time features with two browser windows side by side',
                        'label_ar': 'سجّل فيديو عرض مدته 3 دقائق يظهر الميزات الفورية بنافذتي متصفح جنباً لجنب',
                        'description': 'Visual proof of the most impressive feature. Embedded in the README for instant impact.',
                    },
                    {
                        'id': 'architecture_doc',
                        'label': 'Write a detailed architecture document: system diagram, tech decisions, trade-offs, and what you would change',
                        'label_ar': 'اكتب وثيقة بنية مفصلة: مخطط النظام وقرارات التقنية والمقايضات وما ستغيره',
                        'description': 'Shows engineering thinking, not just coding ability. Senior-level presentation.',
                    },
                    {
                        'id': 'blog_post',
                        'label': 'Write a technical blog post about the hardest challenge (real-time sync) and how you solved it',
                        'label_ar': 'اكتب تدوينة تقنية عن أصعب تحدٍ (المزامنة الفورية) وكيف حللته',
                        'description': 'Content marketing for your career. Demonstrates communication skills and depth.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # project-api-design
    # ------------------------------------------------------------------
    def _project_api_design(self):
        return [
            {
                'phase_id': 'api_requirements',
                'title': 'API Requirements Gathering',
                'title_ar': 'جمع متطلبات الواجهة البرمجية',
                'order': 0,
                'narrative_prompt': (
                    'You are designing a public REST API for a marketplace platform that connects '
                    'freelancers with clients. The API will be consumed by a web app, mobile apps '
                    '(iOS and Android), and third-party integrations. Key resources: users, projects, '
                    'proposals, contracts, payments, and reviews. The API must support pagination, '
                    'filtering, real-time notifications, and file uploads. Expected traffic: 10K requests '
                    'per minute at peak.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'rest_first',
                        'label': 'Design a RESTful API with OpenAPI 3.0 specification and versioned endpoints',
                        'label_ar': 'صمم واجهة RESTful بمواصفة OpenAPI 3.0 ونقاط نهاية مُصدّرة',
                        'description': 'Industry standard. Well-understood by all client platforms. Easy to document.',
                    },
                    {
                        'id': 'graphql',
                        'label': 'Use GraphQL to let clients request exactly the data they need — reduce over-fetching for mobile',
                        'label_ar': 'استخدم GraphQL للسماح للعملاء بطلب البيانات المطلوبة فقط — قلل جلب البيانات الزائد للجوال',
                        'description': 'Flexible queries. Complex to secure and optimize. Mobile apps benefit from reduced payloads.',
                    },
                    {
                        'id': 'hybrid',
                        'label': 'REST for CRUD operations + GraphQL for complex querying + WebSockets for real-time',
                        'label_ar': 'REST لعمليات CRUD + GraphQL للاستعلامات المعقدة + WebSockets للوقت الحقيقي',
                        'description': 'Best of both worlds. Higher complexity but each protocol used where it shines.',
                    },
                ],
                'transitions': {
                    'rest_first': 'design_investigation',
                    'graphql': 'design_investigation',
                    'hybrid': 'design_investigation',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'design_investigation',
                'title': 'API Design Investigation',
                'title_ar': 'التحقيق في تصميم الواجهة البرمجية',
                'order': 1,
                'narrative_prompt': (
                    'You start designing the resource models and endpoint structure. A tricky design '
                    'question arises: the "project" resource has nested "proposals" which have nested '
                    '"messages." A client needs to display a project page that shows the project details, '
                    'its top 5 proposals with author info, and the latest message in each proposal. '
                    'In REST, this requires 1 + 5 + 5 = 11 requests (the N+1 problem). How do you '
                    'solve the data fetching efficiency without breaking REST principles?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'compound_document',
                        'label': 'Use JSON:API compound documents with ?include=proposals.author,proposals.latest_message',
                        'label_ar': 'استخدم مستندات JSON:API المركبة مع ?include=proposals.author,proposals.latest_message',
                        'description': 'Standard solution to N+1 in REST. Client controls inclusion depth.',
                    },
                    {
                        'id': 'view_endpoints',
                        'label': 'Create purpose-built view endpoints: GET /projects/:id/overview returns everything in one call',
                        'label_ar': 'أنشئ نقاط نهاية عرض مخصصة: GET /projects/:id/overview يرجع كل شيء في استدعاء واحد',
                        'description': 'Optimized for the use case. Trade-off: API surface grows with each view.',
                    },
                    {
                        'id': 'sparse_fieldsets',
                        'label': 'Implement sparse fieldsets: ?fields[project]=title,budget&fields[proposal]=id,author_name',
                        'label_ar': 'نفذ مجموعات حقول متناثرة: ?fields[project]=title,budget&fields[proposal]=id,author_name',
                        'description': 'Reduce payload size per request. Does not solve the number of requests.',
                    },
                ],
                'transitions': {
                    'compound_document': 'security_decision',
                    'view_endpoints': 'security_decision',
                    'sparse_fieldsets': 'security_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'security_decision',
                'title': 'API Security Decision',
                'title_ar': 'قرار أمان الواجهة البرمجية',
                'order': 2,
                'narrative_prompt': (
                    'The API is taking shape. Now you need to design the security layer. The API serves '
                    'three types of consumers: (1) First-party web and mobile apps with user sessions, '
                    '(2) Third-party integrations with API keys, (3) Webhooks that send data to external '
                    'systems. Each has different authentication and authorization requirements. A freelancer '
                    'should only see their own proposals; a client should only see proposals on their projects; '
                    'admins see everything.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'oauth2_rbac',
                        'label': 'Implement OAuth 2.0 with RBAC: scoped tokens for apps, API keys for integrations, HMAC for webhooks',
                        'label_ar': 'نفذ OAuth 2.0 مع RBAC: رموز محددة النطاق للتطبيقات ومفاتيح API للتكامل و HMAC للويب هوكس',
                        'description': 'Industry standard. Each consumer type gets the right auth mechanism.',
                    },
                    {
                        'id': 'jwt_abac',
                        'label': 'Use JWT with Attribute-Based Access Control: embed permissions in the token based on resource ownership',
                        'label_ar': 'استخدم JWT مع التحكم بالوصول القائم على السمات: ضمّن الأذونات في الرمز بناءً على ملكية المورد',
                        'description': 'Fine-grained authorization. Complex to implement but very flexible.',
                    },
                    {
                        'id': 'api_gateway',
                        'label': 'Put an API gateway (Kong or AWS API Gateway) in front: handle auth, rate limiting, and routing centrally',
                        'label_ar': 'ضع بوابة API (Kong أو AWS API Gateway) أمام الخدمة: تعامل مع المصادقة وتحديد المعدل والتوجيه مركزياً',
                        'description': 'Centralized security. The API itself trusts the gateway. Adds infrastructure.',
                    },
                ],
                'transitions': {
                    'oauth2_rbac': 'implementation_execution',
                    'jwt_abac': 'implementation_execution',
                    'api_gateway': 'implementation_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'implementation_execution',
                'title': 'Implementation & Execution',
                'title_ar': 'التنفيذ والتطبيق',
                'order': 3,
                'narrative_prompt': (
                    'The API is implemented and in beta testing. Third-party developers report issues: '
                    '(1) Error responses are inconsistent — some return {error: "message"}, others return '
                    '{detail: "message"}, and some return HTML on 500 errors. (2) Pagination uses different '
                    'patterns across endpoints — some use offset/limit, others use cursor-based pagination. '
                    '(3) The rate limiter returns 429 but does not include Retry-After headers. These '
                    'inconsistencies frustrate developers and increase integration time.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'rfc7807',
                        'label': 'Standardize errors using RFC 7807 Problem Details format across all endpoints',
                        'label_ar': 'وحّد الأخطاء باستخدام صيغة RFC 7807 تفاصيل المشكلة عبر جميع النقاط',
                        'description': 'Standard error format with type, title, status, detail, and instance.',
                    },
                    {
                        'id': 'api_style_guide',
                        'label': 'Create an API style guide enforced by linting: consistent naming, pagination, errors, and headers',
                        'label_ar': 'أنشئ دليل أسلوب API مفروضاً بالتحقق الآلي: تسمية واترقيم صفحات وأخطاء وترويسات متسقة',
                        'description': 'Prevents future inconsistencies. The linter catches violations in PRs.',
                    },
                    {
                        'id': 'sdk_generation',
                        'label': 'Generate client SDKs from the OpenAPI spec — SDKs abstract away the API inconsistencies for developers',
                        'label_ar': 'ولّد حزم SDK للعملاء من مواصفة OpenAPI — تجرّد حزم SDK التناقضات عن المطورين',
                        'description': 'Developers use the SDK, not raw HTTP. Fixes the developer experience without fixing every endpoint.',
                    },
                ],
                'transitions': {
                    'rfc7807': 'api_outcome',
                    'api_style_guide': 'api_outcome',
                    'sdk_generation': 'api_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'api_outcome',
                'title': 'API Design Outcome',
                'title_ar': 'نتائج تصميم الواجهة البرمجية',
                'order': 4,
                'narrative_prompt': (
                    'The API is live with 45 third-party integrations, handling 8K requests per minute. '
                    'Developer satisfaction surveys show the documentation is rated 4.1/5 but the '
                    'onboarding experience is rated 2.8/5 — developers struggle to go from "I have an '
                    'API key" to "I made my first successful call." The product team wants to improve '
                    'developer adoption. How do you improve the developer experience?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'interactive_docs',
                        'label': 'Build an interactive API explorer with pre-filled examples and a "Try It" button for every endpoint',
                        'label_ar': 'ابنِ مستكشف API تفاعلي بأمثلة معبأة مسبقاً وزر "جرّبه" لكل نقطة نهاية',
                        'description': 'Developers can test without writing code. Reduces time to first call dramatically.',
                    },
                    {
                        'id': 'quickstart_guides',
                        'label': 'Create language-specific quickstart guides: "Build your first integration in 10 minutes" for Python, Node, PHP',
                        'label_ar': 'أنشئ أدلة بدء سريع لكل لغة: "ابنِ تكاملك الأول في 10 دقائق" لـ Python و Node و PHP',
                        'description': 'Meet developers where they are. Copy-paste examples in their language.',
                    },
                    {
                        'id': 'developer_portal',
                        'label': 'Launch a full developer portal with sandbox environment, webhook testing, and usage analytics',
                        'label_ar': 'أطلق بوابة مطورين كاملة ببيئة تجريبية واختبار ويب هوكس وتحليلات استخدام',
                        'description': 'Complete developer experience. Investment-heavy but creates a competitive moat.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]

    # ------------------------------------------------------------------
    # project-brand-identity
    # ------------------------------------------------------------------
    def _project_brand_identity(self):
        return [
            {
                'phase_id': 'brand_discovery',
                'title': 'Brand Discovery',
                'title_ar': 'اكتشاف العلامة التجارية',
                'order': 0,
                'narrative_prompt': (
                    'A health-tech startup building an AI-powered mental wellness app needs a complete '
                    'brand identity. The founders are two psychologists and a tech entrepreneur. Their '
                    'target audience is working professionals aged 25-40 experiencing burnout. They want '
                    'to feel "calming but not clinical, tech-forward but not cold." Competitors use either '
                    'sterile medical aesthetics or overly playful wellness vibes. You are the brand '
                    'designer tasked with finding the unique positioning.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'audience_research',
                        'label': 'Conduct user interviews with 15 target users to understand their emotional associations with wellness apps',
                        'label_ar': 'أجرِ مقابلات مستخدمين مع 15 مستخدماً مستهدفاً لفهم ارتباطاتهم العاطفية بتطبيقات العافية',
                        'description': 'Primary research reveals unmet emotional needs. Users define what "calming but not clinical" means to them.',
                    },
                    {
                        'id': 'competitive_audit',
                        'label': 'Audit 20 competitor brands: map their visual language, tone, and positioning on a 2x2 matrix',
                        'label_ar': 'دقق في 20 علامة تجارية منافسة: ارسم لغتهم البصرية ونبرتهم وموقعهم على مصفوفة 2×2',
                        'description': 'Finds the white space in the market. Shows founders exactly where they can differentiate.',
                    },
                    {
                        'id': 'brand_workshop',
                        'label': 'Facilitate a brand strategy workshop with the founders: values, personality, archetypes, and vision',
                        'label_ar': 'يسّر ورشة استراتيجية علامة تجارية مع المؤسسين: القيم والشخصية والأنماط الأصلية والرؤية',
                        'description': 'Aligns the founders before any visual work begins. Prevents subjective "I don\'t like it" feedback.',
                    },
                ],
                'transitions': {
                    'audience_research': 'identity_investigation',
                    'competitive_audit': 'identity_investigation',
                    'brand_workshop': 'identity_investigation',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'identity_investigation',
                'title': 'Identity Investigation',
                'title_ar': 'التحقيق في الهوية',
                'order': 1,
                'narrative_prompt': (
                    'Research complete. Key findings: (1) Target users associate "calm" with muted earth '
                    'tones and organic shapes — not the stereotypical lavender/pastel of wellness apps. '
                    '(2) They want to feel "taken care of" not "fixed" — the tone should be a wise friend, '
                    'not a therapist. (3) The competitive gap is between clinical/cold and fluffy/unserious. '
                    'The founders agree on the archetype: "The Sage" — wise, trustworthy, knowledgeable '
                    'but warm. Now translate this into visual identity.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'moodboard_options',
                        'label': 'Create 3 moodboard directions: "Warm Sage" (earth tones), "Modern Zen" (minimalist), "Human Tech" (geometric + organic)',
                        'label_ar': 'أنشئ 3 اتجاهات لوحات مزاجية: "الحكيم الدافئ" و"زن حديث" و"تقنية إنسانية"',
                        'description': 'Gives founders tangible options to react to. Easier to choose than to describe.',
                    },
                    {
                        'id': 'type_first',
                        'label': 'Start with typography: the typeface sets the emotional tone more than any other element',
                        'label_ar': 'ابدأ بالطباعة: الخط يحدد النبرة العاطفية أكثر من أي عنصر آخر',
                        'description': 'Typography-first design ensures the brand feels right before colors and imagery.',
                    },
                    {
                        'id': 'naming_first',
                        'label': 'Re-evaluate the app name first: "MindSpace" sounds too generic; the name shapes all visual decisions',
                        'label_ar': 'أعد تقييم اسم التطبيق أولاً: "MindSpace" يبدو عاماً جداً؛ الاسم يشكل كل القرارات البصرية',
                        'description': 'A strong name makes the visual identity easier. "MindSpace" blends in with 100 similar apps.',
                    },
                ],
                'transitions': {
                    'moodboard_options': 'design_decision',
                    'type_first': 'design_decision',
                    'naming_first': 'design_decision',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'design_decision',
                'title': 'Design System Decision',
                'title_ar': 'قرار نظام التصميم',
                'order': 2,
                'narrative_prompt': (
                    'The founders chose the "Warm Sage" direction with earth tones and organic shapes. '
                    'The logo concept features an abstract leaf form that doubles as a speech bubble '
                    '(symbolizing both growth and conversation). Now you need to build this into a '
                    'complete design system: color palette (primary, secondary, accent, semantic colors), '
                    'typography scale, spacing system, component library, and illustration style. The app '
                    'must also work in Arabic for the MENA market launch planned for next year.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'token_based',
                        'label': 'Build a design token system: define colors, spacing, and typography as abstract tokens that adapt to light/dark/RTL modes',
                        'label_ar': 'ابنِ نظام رموز تصميم: عرّف الألوان والمسافات والطباعة كرموز مجردة تتكيف مع الأوضاع الفاتحة/الداكنة/RTL',
                        'description': 'Maximum flexibility for multi-platform and multi-language. Future-proof architecture.',
                    },
                    {
                        'id': 'component_first',
                        'label': 'Design the 10 most-used components first (buttons, cards, inputs, modals) and derive the system from them',
                        'label_ar': 'صمم أكثر 10 مكونات استخداماً أولاً (أزرار وبطاقات ومدخلات ونوافذ) واستنتج النظام منها',
                        'description': 'Practical approach — the system emerges from real needs, not abstract theory.',
                    },
                    {
                        'id': 'platform_specific',
                        'label': 'Create platform-specific guidelines: iOS follows Human Interface, Android follows Material, web is custom',
                        'label_ar': 'أنشئ إرشادات خاصة بكل منصة: iOS يتبع Human Interface وأندرويد يتبع Material والويب مخصص',
                        'description': 'Native feel on each platform. Risk: maintaining 3 slightly different design systems.',
                    },
                ],
                'transitions': {
                    'token_based': 'brand_execution',
                    'component_first': 'brand_execution',
                    'platform_specific': 'brand_execution',
                },
                'max_phase_score': 25,
            },
            {
                'phase_id': 'brand_execution',
                'title': 'Brand Execution',
                'title_ar': 'تنفيذ العلامة التجارية',
                'order': 3,
                'narrative_prompt': (
                    'The design system is built in Figma with 120 components. The dev team has implemented '
                    '80% of them in React Native. But a critical issue: the "warm" color palette that looks '
                    'beautiful on the Figma canvas looks washed out on actual mobile screens, especially '
                    'on budget Android devices with lower color accuracy. The muted earth tones lose '
                    'their warmth and look dull. Meanwhile, the founders want to use the brand for '
                    'a conference booth next month — print materials are needed urgently.'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'screen_calibration',
                        'label': 'Adjust the digital palette: increase saturation by 15% for screens while keeping print colors accurate',
                        'label_ar': 'عدّل اللوحة الرقمية: زد التشبع 15% للشاشات مع الحفاظ على ألوان الطباعة دقيقة',
                        'description': 'Separate palettes for screen and print. Common practice in professional brand systems.',
                    },
                    {
                        'id': 'contrast_system',
                        'label': 'Redesign with contrast ratios: ensure all color combinations meet WCAG AA on low-end screens',
                        'label_ar': 'أعد التصميم بنسب التباين: تأكد أن جميع مجموعات الألوان تلبي WCAG AA على الشاشات المنخفضة',
                        'description': 'Accessibility-first fixes the screen issue and makes the product more inclusive.',
                    },
                    {
                        'id': 'accent_boost',
                        'label': 'Add a vibrant accent color (warm amber) to bring energy without changing the core palette',
                        'label_ar': 'أضف لون تمييز نابض (كهرماني دافئ) لإضافة طاقة دون تغيير اللوحة الأساسية',
                        'description': 'Strategic pops of color guide attention and add warmth. Minimal system change.',
                    },
                ],
                'transitions': {
                    'screen_calibration': 'brand_outcome',
                    'contrast_system': 'brand_outcome',
                    'accent_boost': 'brand_outcome',
                },
                'max_phase_score': 20,
            },
            {
                'phase_id': 'brand_outcome',
                'title': 'Brand Identity Outcome',
                'title_ar': 'نتائج الهوية التجارية',
                'order': 4,
                'narrative_prompt': (
                    'The brand launches at the conference. Attendee feedback: "It feels different from '
                    'every other wellness app I\'ve seen" (the differentiation worked). App store '
                    'screenshots increase download conversion by 40% compared to the pre-brand placeholder. '
                    'The founders are thrilled but now face a new challenge: they are hiring their first '
                    'in-house designer who needs to extend the brand system without you. How do you '
                    'ensure the brand stays consistent as the team scales?'
                ),
                'input_mode': 'choices',
                'available_actions': [
                    {
                        'id': 'brand_guidelines',
                        'label': 'Deliver a comprehensive brand book: usage rules, do/don\'t examples, tone of voice guide, and asset library',
                        'label_ar': 'قدّم كتاب علامة تجارية شامل: قواعد الاستخدام وأمثلة افعل/لا تفعل ودليل نبرة الصوت ومكتبة أصول',
                        'description': 'The definitive reference. Any designer can produce on-brand work by following it.',
                    },
                    {
                        'id': 'figma_handoff',
                        'label': 'Organize the Figma library as a self-service system with auto-layout templates and documented variants',
                        'label_ar': 'نظّم مكتبة Figma كنظام خدمة ذاتية مع قوالب تخطيط تلقائي ومتغيرات موثقة',
                        'description': 'The new designer works within the system, not outside it. Constraints enforce consistency.',
                    },
                    {
                        'id': 'mentorship_handoff',
                        'label': 'Do a 2-week mentorship handoff: work alongside the new designer on real tasks to transfer tacit knowledge',
                        'label_ar': 'قم بتسليم إرشادي لأسبوعين: اعمل جنباً لجنب مع المصمم الجديد على مهام حقيقية لنقل المعرفة الضمنية',
                        'description': 'Documents never capture the "why" fully. Pairing transfers judgment and taste.',
                    },
                ],
                'transitions': {'default': 'final_outcome'},
                'max_phase_score': 15,
                'is_terminal': True,
            },
        ]
