# P10 Slice 1 Plan: Programs (diplomas and training) and domain lesson recipes

Base: main 38045db. Branch: eusam/docs-p10-plan. Docs only: no code, tests or migrations were changed.

Method: read the pack files (01, 02, 07, 08, P10) and real code. Status docs were not trusted. Nothing was run: no tests, no Postgres, no browser, no production data. P01 journey work is on main (PR 99, 103, 106, 108). P02, P04, P06, P07 and P13B code is NOT on main (only their plans and ADRs are). I read the P13B plan and ADR-P04-008 from main. Unmerged branches were not opened.

Code read in full or in large part: `backend/api/courses/models.py` (Domain, Course header and fields, CourseEnrollment, Certificate, CertificateTemplate head, CourseBundle head), `backend/api/courses/views.py` (card complete and certificate block), `backend/api/courses/urls.py` (certificate routes), `backend/services/certificate_service.py` (whole file), `backend/api/core/engines/certificates.py` (top), `backend/api/bundles/models.py` (Bundle, UserBundle head), `backend/api/simulations/models.py` (class list, `is_capstone`), `backend/api/payments/models.py` (`grant_entitlement`), `backend/api/admin_ai/flags.py` (MODULES), `backend/api/careers/models.py` (class list). Read by grep only: `courses/views.py` other parts, `simulations/views*.py`, seed commands for Domain.

## 1. Facts that change the plan (code against pack)

| # | Pack says | Code says | Effect |
|---|---|---|---|
| 1 | New `programs.Program`, `ProgramItem`, `ProgramEnrollment` | No `programs` app. `INSTALLED_APPS` has courses, careers, simulations, bundles, payments (`config/settings/base.py`). grep for `Program(` models, `attendance` and `cohort` finds nothing in `backend/api` except one simulation seed text. | All new. New app `api.programs` (ADR-P10-001). |
| 2 | "Certificate template" on the program, diploma certificate | `courses.Certificate.course` is a non-null FK and `unique_together (user, course)`. `CertificateService.generate_certificate(user, course, enrollment)` is course-only. `certificate_id` is `EUSAM-YYYY-XXXXXX`. The pack and global rules say the brand is USAM. | A program certificate cannot be a `Certificate` row without editing a live table. New `ProgramCertificate` (ADR-P10-002), same choice P04 took in ADR-P04-008. |
| 3 | Certificates for a diploma shown to Arabic learners | `certificate_service.py` draws every string with `Helvetica` and `Helvetica-Bold`. No `registerFont`, no shaping or bidi library (grep in the file and `requirements.txt`, empty). An Arabic name or title will not draw as Arabic. | Not fixed in slice 1. A program PDF needs an Arabic-capable font and shaping. A new dependency and font licence are an owner input (section 6). |
| 4 | Capstone: whole-task simulation required for the diploma | `SimulationTemplate.is_capstone` exists with help text "Required for course certificate", plus a `course` FK. Only `simulations/admin.py` and `services/ai_context.py` use it. Nothing in `courses/views.py` or `CourseEnrollment.update_progress` checks it. | The existing flag is a label only. Do not rely on it. A program capstone is its own `ProgramItem` and its own rule (ADR-P10-003). The course-level flag is not changed. |
| 5 | "Progress materialization" | Three progress records already exist: `CourseEnrollment` (`status`, `progress_percentage`, `completed_at`, with `require_assessment` holding completion back), P01 `LessonProgress` and `ModuleProgress`, and `bundles.UserBundle` (`progress_percentage`, `completed_courses` JSON list). `UserBundle` stores progress in JSON lists that cannot be queried per item. | A program reads `CourseEnrollment.status == "completed"` for course items. It does not copy `UserBundle` JSON. It stores its own per-item rows (ADR-P10-003). |
| 6 | "Bundles remain the commercial wrapper (a bundle may point to a program)" | `payments.Order.item_type` is `course` or `bundle` and `bundle` is an FK to `courses.CourseBundle` only. `Order.grant_entitlement` enrols courses. `bundles.Bundle` (courses, simulations, career journeys, `UserBundle`) cannot be ordered today (P07 plan fact 5). No P13B code on main. | Slice 1 sells nothing. A program is free-access or staff-enrolled only. A paid program waits for P07 T10 and P13B T6 (ADR-P10-006). |
| 7 | "Price via existing pricing" | Course prices are limited to a point list (`validate_whole_egp_amount`, points 200 to 450 in the field help text). `Bundle.price` is a free Decimal. P13A/C own the price book. | The Program model gets no price field. |
| 8 | Instructor role with roster, attendance, grading queue | `Course.instructor` is a required FK to User (`PROTECT`), shown as a bio. There is no instructor permission, no roster and no attendance model. P06 permission catalogue is not on main. | Training sessions, attendance and the instructor view are slice 2, after P06 (ADR-P10-005). |
| 9 | Spaced review items auto-created after a session | No `LearningEvent` or FSRS on main (P03 owns them). | Not in slice 1 or in the first part of slice 2. |
| 10 | `Domain.lesson_recipe` JSON | Not present (grep `lesson_recipe` in backend and frontend, empty). `Domain` has name, slug, descriptions, icon, color, `display_order`, `active`. `DOMAIN_SLUGS` lists 12 slugs, but seeds also create other slugs by `get_or_create` (`product-management`, `ux-ui-design`, `technology` appear in code). | Which rows exist in the live DB is UNKNOWN. The mapping must handle unknown slugs (ADR-P10-004). |
| 11 | Recipe steps use card variants (predict output, worked example, spot the error, ai_socratic) | The variants are P02 work. Card `variant` field is in the P01 plan (task 4); the grader and renderers are on unmerged P02 branches. | A recipe stores step names only. It does not require the variant to exist yet. Consumers come after P02 (section 4, slice 2). |
| 12 | Diploma needs a simulation-verified competency set | P04 T8 (`SimCertificationRule`, `SimulationCertificate`) is a plan only. | The rule flag is stored and defaults to off. The check is a stub until P04 T8 is merged (ADR-P10-002). |
| 13 | `careers` roadmaps | `careers` has `CareerGoal`, `Roadmap`, `RoadmapStage`, `RoadmapMilestone`, `UserCareerGoal`, `UserSkillProfile`, `JobPosting`. `simulations.CareerJourney` with `JourneySimulation` and `UserCareerJourney` is an ordered path of simulations with its own progress. | Both look like paths. Pack 07 says careers is learner goals and not jobs. Programs do not reuse them. A `ProgramItem` may point to a simulation template, not to a `CareerJourney`. Merging the two is not decided here. |
| 14 | Course counts | The repo rule is "minimum 35 courses, not a fixed target". | No code in this plan fixes or caps a course count. The diploma size is `completion_rules`, set by admin. "3 courses + capstone" is the gate demo, not a rule. |

## 2. PART A classification

| Task | Status | Evidence |
|---|---|---|
| A1 `Program` model (kind, bilingual text, outcomes, level, duration, status, certificate template, completion rules) | MISSING | No `programs` app (fact 1). |
| A1 `ProgramItem` (course, simulation, session, assignment, capstone; order, required, unlock rule) | MISSING | Same. Nearest: `bundles.Bundle` M2M lists (unordered, no required flag) and `simulations.JourneySimulation` (ordered, simulations only). |
| A1 `ProgramEnrollment` and progress | MISSING | See fact 5. |
| A1 Bundle points to a program | MISSING | `bundles.Bundle` has no program link. Needs P07 T10 first (fact 6). |
| A2 Courses as task classes, final capstone | PARTIAL | Courses and simulations exist. `is_capstone` is not enforced (fact 4). |
| A2 Diploma certificate rule (all required + capstone + sim-verified set) | MISSING | Facts 2, 3, 12. |
| A3 Sessions (date, place or link, instructor, materials) | MISSING | Fact 8. |
| A3 Attendance (manual or QR) | MISSING | Fact 8. |
| A3 Assignments with rubric, AI pre-grade | MISSING | No assignment model. A rubric-based AI grader exists only inside simulations. |
| A3 Per-session discussions | PARTIAL | `Card` type `discussion` exists inside courses. No per-session thread model seen. |
| A3 Instructor view and permission | MISSING | Fact 8. |
| A3 Completion requirements (attendance %, assignments, final assessment) | MISSING | No data to compute from. |
| A4 `Domain.lesson_recipe` | MISSING | Fact 10. |
| A4 Recipe used by generation | MISSING | `services/course_generator.py` exists; no recipe read. Not opened in depth. |
| A4 Recipe in Studio defaults and quality checks | MISSING | Studio is P07 slice 2. Quality rules are P02/P16. |
| A4 ADR mapping every Domain to a recipe | MISSING | ADR-P10-004 now written. Live domain list not read. |
| Gate: one diploma and one training program end to end with certificates | MISSING | Not reached by slice 1. See section 4 end. |

## 3. Pack versus code conflicts and the rule taken

1. **Certificate shape.** Do not edit `Certificate` or `CertificateService`. New `ProgramCertificate` with its own verification code and a verify route that is added later (ADR-P10-002). Revoke fields copy the course certificate.
2. **Item references.** Pack: "ref id". Rule taken: typed nullable FKs (`course`, `simulation_template`) with a check that exactly one is set for those two types. Other item types get their own tables later. An untyped integer would let a deleted course leave a dead item (ADR-P10-001).
3. **Where progress lives.** Program rows are the only place that stores program progress. Course status is read, never copied or written by the program code. A program never marks a course complete (ADR-P10-003).
4. **Paid access.** Slice 1 has `access_mode` free or paid. Paid refuses self-enrolment with a clear "purchase required" answer until P07 and P13B are merged (ADR-P10-006). Staff can enrol a user by hand with a reason and an audit row.
5. **Flag.** New key `programs` in `admin_ai/flags.py` MODULES, default off. Off means 404 on the new API and no new route in the UI.
6. **Capstone.** The existing `is_capstone` flag is left alone. The program capstone is a required `ProgramItem` of type `capstone` that points to a simulation template (slice 2 task).
7. **Recipes are advice, not gates.** A missing or unknown recipe means "behave as today". The step names are checked against a constant list in code, not against the P02 variant table (ADR-P10-004).
8. **Migration numbers.** Courses migrations are shared with P01 and P02 branches. Take the next number from main at branch cut. Recheck before opening the PR.

## 4. Ordered small tasks (all additive, behind the flag `programs`)

Each task is one branch and one PR. "Dep" names what must be on main first. Everything in slice 1 depends only on main as of 38045db. No task builds on an unmerged PR.

| # | Task | Files (new unless marked) | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T1 | App `api.programs` with `Program` (kind diploma or training, bilingual title and description, outcomes JSON, level, duration hours, status draft or published or archived, `access_mode`, `completion_rules` JSON, nullable `certificate_template` FK to `CertificateTemplate`) and `ProgramItem` (program, order, required, unlock_rule, item_type course or simulation in slice 1, nullable FKs, check constraint). Django admin with inline items. Flag key `programs` default off. | `backend/api/programs/{__init__,apps,models,admin}.py`; edit `config/settings/base.py` (INSTALLED_APPS), `api/admin_ai/flags.py` (MODULES) | yes (2 tables) | exactly one ref per item; order unique per program; draft is not listed; flag defaults off; existing tests unchanged | none (main) |
| T2 | `completion_rules` validator and `ProgramEnrollment` plus `ProgramItemProgress`; service `recompute(enrollment)` reads `CourseEnrollment.status` for course items, applies `min_required_items` (default: all required) and an order rule. Idempotent, no writes to courses. | `programs/rules.py`, `programs/services.py`, models add, `programs/tests_progress.py` | yes (2 tables) | bad JSON rejected; recompute twice gives the same rows; dropped enrollment is not complete; optional item does not block; no cap or fixed count on items | T1 |
| T3 | Learner API behind the flag: list published programs, detail with item states, `POST enroll` (free only; paid answers 402 with code `purchase_required`), `GET me/programs`. Throttled. Public list shows no draft. | `programs/{serializers,views,urls}.py`; edit `api/urls.py` (one include) | no | flag off 404; anonymous list rules; enrol twice once; paid refused; owner-only progress; query count fixed | T2 |
| T4 | `ProgramCertificate` model and evaluator only: all required items complete, then a certificate row with `verification_code`, revoke fields. Stub for the sim-verified rule (`requires_sim_verified` stored, default false; if true the stub denies). No PDF, no email. | `programs/certificates.py`, models add, `programs/tests_certificate.py` | yes (1 table) | incomplete gives none; complete gives one; second call returns the same row; revoked is not valid; sim rule true denies | T2 |
| T5 | `Domain.lesson_recipe` nullable JSON, schema check (list of steps from a constant list), command `seed_domain_recipes` (dry run default, `--apply`; sets only empty fields; never overwrites an admin edit; never deletes). Read helper `get_recipe(domain)`. | edit `courses/models.py`, `courses/admin.py`; new `courses/recipes.py`, `courses/management/commands/seed_domain_recipes.py`, `courses/tests_recipes.py` | yes (one AddField) | unknown step rejected; dry run writes nothing; apply twice same result; edited value kept; unmapped domain stays null; every slug in `DOMAIN_SLUGS` maps (ADR-P10-004) | none (main) |
| T6 | Learner pages `/programs` and `/programs/:slug` (list, outcomes, item list with state, enrol button, bilingual and RTL), hidden when the flag is off. Reads T3 only. | `frontend/src/pages/Programs*.tsx`, `App.tsx`, `en.json`, `ar.json` | no | vitest render (EN and AR), RTL snapshot, flag off shows no route link, paid shows the purchase-required state | T3 |

Order: T1, T2, then T3, T4 and T5 (T5 can run any time, in parallel), then T6. A stop after T4 already gives a tested diploma path with no payment.

Slice 2 and later (named, not planned in detail). Each names its dependency.

| Item | Dep (must be merged first) |
|---|---|
| Capstone item type pointing to a simulation template, and the capstone gate | T2; P04 T5 (v2 runtime) if a v2 scenario is used, else the legacy `SimulationSession` result |
| Diploma sim-verified rule, replace the T4 stub | P04 T8 (`SimulationCertificate`), then P13B T6 (`has("cert.sim_verified")`) |
| Program certificate PDF with Arabic text, verify route, email | Owner font and dependency decision (section 6); T4 |
| Admin program builder (tree, order, preview) in the admin shell | P06 admin shell; T1 |
| Paid programs: `Bundle.program` nullable FK, order of a program bundle, grant on verified payment | P07 T9 and T10; P13B T3 and T6 |
| Training sessions: `ProgramSession`, pre-work links, materials, session link | T1; P06 permission catalogue |
| Attendance (manual, then QR) and attendance percent in `completion_rules` | Sessions |
| Assignments with rubric and instructor grading queue; AI pre-grade as a suggestion only | Sessions; P06 (instructor permission) |
| Instructor view: roster, attendance, grading queue, cohort analytics | P06; sessions; P03 `LearningEvent` for analytics |
| Spaced review items after a session | P03 (FSRS) |
| Recipe consumers: generation prompt, Studio defaults, quality check | P02 variants merged; P16 quality gates; P07 Studio slice 2 |
| Cohort leaderboard and team missions (PART B 2) | P05; P03 |

Gate honesty: the pack gate (one diploma of 3 courses plus a capstone simulation, one 3-session training program, both with certificates, recipes applied in generation and Studio) is not reachable in slice 1. Slice 1 reaches a diploma path of courses with a certificate record. The capstone, PDF, training sessions and recipe use are slice 2.

ADRs (same folder): ADR-P10-001 program app and item references, 002 program certificate model, 003 completion rules and progress storage, 004 domain lesson recipes and the mapping, 005 training scope split and live sessions, 006 flag, access and pricing.

## 5. What will not change

- `courses.Certificate`, `CertificateTemplate`, `CertificateService`, the certificate engine and the verify route stay as they are. No `Certificate.course` change.
- `CourseEnrollment`, its completion rule, `require_assessment`, P01 progress tables and `SimulationTemplate.is_capstone` stay as they are.
- `bundles.Bundle`, `UserBundle`, `courses.CourseBundle`, `payments.Order` and `Order.grant_entitlement` stay as they are. No order, price or promo change.
- `careers` and `simulations.CareerJourney` stay. No program replaces them.
- Existing courses, enrolments and certificates keep working with the flag off and on.
- Payments stay off. No real provider call. AI content stays draft. No secret values in code, docs or env files.
- No deploy, no data change, no delete. No new dependency in slice 1 (the Arabic PDF font and shaping library are slice 2 and need the DEPENDENCIES.md record from global rule 8).

## 6. Owner inputs and status

| # | Input | Status |
|---|---|---|
| 1 | Which courses and which capstone simulation form the pilot diploma | Open. Default taken, owner may change: the Marketing pilot course (D12) plus two existing marketing courses and one marketing simulation. Not checked in the live DB. |
| 2 | Which training program content (3 sessions), instructor, venue or link, date | Open. Needed before slice 2 sessions. |
| 3 | Certificate wording, signatory and legal text for a diploma | Open. Legal text is a hard stop for the agent; not written here. |
| 4 | Arabic PDF font and shaping library (names, licence) | Open. Needed before a program PDF. See fact 3. |
| 5 | Program price points and refund rule for paid programs | Open (P13A/B, edge cases 11, 34). Not in slice 1. |
| 6 | Attendance percent, assignment pass mark, final assessment rule | Open. Defaults proposed: 80 percent attendance, assignment pass 60, no final assessment. Label: default taken, owner may change. Slice 2. |
| 7 | New recipe `investigation` for cybersecurity and data (ADR-P10-004) | Default taken, owner may change. |
| 8 | Live session tool (links only versus embedded) | Default taken: links only (ADR-P10-005). |
| 9 | Co-branded partner certificates (PART B 3) | Open. Needs a legal and brand decision. Not designed here. |
| 10 | Flag key name `programs` | Needs a yes. It is new. |

## 7. Not checked

Tests, migrations, Postgres, browser, production data (which Domain rows exist, how many courses and certificates). Not read in depth: `services/course_generator.py`, `courses/admin.py`, `courses/serializers.py`, `courses/views.py` beyond the card-complete block, `simulations/views*.py`, the course player frontend, `Certificate*ViewSet` bodies, `notifications`, the P13B and P04 task bodies beyond the lines quoted. Unmerged P02, P04, P06, P07 and P13B branches were not opened; their dependencies are named from the plans. origin/main has moved past 38045db (docs merges seen in the log); a rebase of these docs onto the new head is not needed, but file names in section 4 should be rechecked at branch cut. Risks: T1, T2, T4 and T5 add migrations; each needs an up, down, up check on Postgres. T5 touches the shared `courses` migration chain and can clash with an open P02 branch.
