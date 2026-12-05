# E-USAM / USAM Education — Kiro Execution Pack

> حزمة تنفيذ نهائية لـ Kiro. كل ملف = Spec مستقل. نفّذها بالترتيب، ولا تنتقل لملف قبل اجتياز الـ Gate الخاص به.
> Final decisions are already made in `02_FINAL_DECISIONS.md`. Kiro must NOT re-open them unless the code proves one impossible; in that case it must stop and report, not improvise.

> اسم المنصة الرسمي: **USAM** (يُنطق «يوزم»). استخدم USAM دائمًا في الكود والواجهات والوثائق؛ `E-USAM` اسم الـ repo فقط.

## كيف تستخدم الحزمة

0. ابدأ بإرسال `00_KICKOFF_PROMPT.md` كأول رسالة.
1. افتح Kiro على `M:\E-USAM` (الـ repo الحالي: Django 5.2 + DRF + React/Vite/TS).
2. ابدأ كل Session جديدة بإرسال **`01_GLOBAL_RULES.md` + ملف المرحلة فقط**. لا ترسل كل الملفات مرة واحدة (هذا ما كان يملأ الـ context سابقًا).
3. كل ملف مرحلة فيه قسمان:
   - **PART A — EXECUTE**: أوامر مباشرة، لا نقاش.
   - **PART B — THINK & EXTEND**: أشياء يجب أن يحللها ويقترح كيف يضيفها، ويكتب قراره في `docs/decisions/` قبل التنفيذ.
4. بعد كل مرحلة: Kiro يكتب `docs/phase-reports/PHASE_X_REPORT.md` (ما تم، ما لم يتم، الاختبارات، الـ migrations، طريقة الـ rollback).
5. `05_COVERAGE_MATRIX.md` يربط كل طلب بمكان تنفيذه.
6. `03_REPOS_CATALOG.md` و `04_RESEARCH_BASIS.md` مراجع. أرسلها فقط عندما تطلبها المرحلة.

## الترتيب

| # | الملف | المحور | يعتمد على |
|---|---|---|---|
| 00 | `P00_AUDIT_BASELINE.md` + `AUDIT.md` | فحص شامل للكود والأمان والوظائف قبل أي تطوير؛ إصلاح P0/P1 أولًا | — |
| 0 | `01_GLOBAL_RULES.md` | قواعد ثابتة تُرسل مع كل مرحلة | — |
| 1 | `P01_LEARNING_JOURNEY_FOUNDATION.md` | Course→Module→Lesson→Card + Player جديد | — |
| 2 | `P02_INTERACTIVE_CARDS_AND_MASTERY.md` | Card variants + Mastery + Feedback | P01 |
| 3 | `P03_RETENTION_COMPANION_GAMIFICATION.md` | FSRS + AI Companion + Gamification | P02 |
| 4 | `P04_SIMULATION_ENGINE_CORE.md` | محرك المحاكاة الجديد (Deterministic core) | P01 |
| 5 | `P05_SIMULATION_EXPERIENCE_AND_PACKS.md` | تجربة المحاكاة + Domain Packs + Studio | P04 |
| 6 | `P06_ADMIN_FOUNDATION.md` | RBAC + Audit + MFA + Shell + Notifications | — (ممكن بالتوازي مع P01) |
| 7 | `P07_ADMIN_EDUCATION_OPERATIONS.md` | Content Studio + CMS + Pricing/Promo + Transactions + Analytics + Win-back | P06 |
| 8 | `P08_ADMIN_AI_AGENT_AND_TRENDS.md` | Education AI Agent + Trends Engine + Certificate Designer | P06, P07, P05 |
| 9 | `P09_QUALITY_MONITORING_SECURITY.md` | Testing center + Synthetic monitoring + Security mentor | P06 |
| 10 | `P10_PROGRAMS_DIPLOMAS_TRAINING.md` | Diplomas + Training Programs | P02 |
| 11 | `P11_UX_DESIGN_SYSTEM_POLISH.md` | توحيد التصميم + Accessibility + RTL | مستمر |
| 13B | `P13B_ENTITLEMENT_ENGINE.md` | محرك ربط التسعير بكل الفيتشرز (حدود، كريدت، صلاحيات وصول) | P06, P07 |
| 13A | `P13A_PRICING_STRATEGY_PRICEBOOK.md` | التسعير المبدئي مقارنة بالسوق المصري + زرع البيانات | P13B |
| 13C | `P13C_ADMIN_PRICING_CONTROL_CENTER.md` | لوحة التحكم الكاملة في الأسعار والباقات والفيتشرز والعروض | P13B, P06 |
| 14 | `P14_PRACTICE_ENGINE.md` | محرك البراكتس: مئات التمارين المولّدة والمصححة آليًا في كل المجالات، جنب السيميوليشن | P02, P13B |
| 16 | `P16_KNOWLEDGE_CANON_AND_QUALITY_BAR.md` | قاعدة المعرفة المرجعية لكل المجالات + بوابات الجودة ومؤشر جودة الكورس | P15 |
| 18 | `P18_GO_LIVE_FULL_ACTIVATION_AND_AI_KEYS.md` | **إلزامي:** تفعيل وربط كل الفيتشرز بالباكدجات والأدمن + قسم مفاتيح الـ AI والموديلات في السوبر أدمن | كل المراحل |
| 17 | `P17_CARD_EXPERIENCE_ENGINE.md` | الكارت كتجربة كاملة: خطوات وأنيميشن وايت بورد، قواعد الكارت، تطابق عربي/إنجليزي، مسار موجّه + وضع استكشاف | P01, P02 |
| 09 | `09_DEV_QUALITY_KIT.md` | طريقة شغل Kiro: TDD وخطط، اختبارات Playwright، مراجعة أمنية للـ PRs | — |
| 15 | `P15_KNOWLEDGE_BASE_RAG.md` | تحويل المكتبة لقاعدة معرفة داخلية (RAG) لتوليد الكورسات + مخططات الشهادات | P06 |
| 12 | `P12_RELEASE_AND_PRODUCTION_VERIFICATION.md` | نشر وتحقق على Production (بعد كل مرحلة) | كل مرحلة |
| ∞ | `99_THINK_AND_EXTEND.md` | ما لم نذكره: Kiro يحلله ويقترح | بعد P05 |

> **الترتيب النهائي وحسم أي تداخل** في `07_CONSISTENCY_AND_OWNERSHIP.md`. حالات التسعير الحرجة في `08_PRICING_EDGE_CASES.md`.
> **P00 أولًا**: لا يبدأ P01 أو P06 قبل إصلاح نتائج P0/P1 من الـ Audit.
> P06 يمكن أن يبدأ بالتوازي مع P01 لأنهما لا يلمسان نفس الملفات. باقي الترتيب إلزامي.

## ما تم استبعاده عمدًا (لا تنفذه في هذا المشروع)

من ملف `USAM_Super_Admin_Control_Plane_Master_Spec.md` أخذنا **فقط** ما يخص Education + الأجزاء المشتركة (Admin, RBAC, Payments, Analytics, AI Agent, Testing, Monitoring, Security). استُبعد:
- Career scraping, Candidate/Company dashboards → مشروع Career.
- Freelancing marketplace → مشروع Freelancing.
- Kids / Communities → مشاريعهم.
- Cross-product SSO / Keycloak / OpenFGA / Temporal → قرار Ecosystem لاحق، لا يُفرض هنا.
- ملف `PROJECT_COMPLETE_AUDIT.md` (Flowly) **ليس عن E-USAM**؛ لا يُستخدم كمرجع للكود.

ومن اقتراح الـ Simulation Architecture (NestJS / Next.js / Three.js / Gymnasium / PettingZoo / OASIS) رُفضت التقنيات التي تتعارض مع الـ stack الحالي. السبب مكتوب في `02_FINAL_DECISIONS.md` §4.
