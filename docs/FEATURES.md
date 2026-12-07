# Features on main

Written 2026-12-07 from main `5588299`. Live server = tag `release-20261206-5` (`090ae91`).

How to read the State column:

- **live in -5**: the code is in `090ae91`, which is what runs on the server.
- **on main, not deployed**: merged after `090ae91` (the `-6` batch).
- **flag off**: the code is live (or on main) but a flag keeps it hidden. Live flag values were not read on the server, so "flag off" means the default is off.

Sources: `frontend/src/App.tsx` (routes), `frontend/src/admin/design/navConfig.ts` (admin pages), `backend/config/settings/base.py` and `backend/api/admin_ai/flags.py` (flags), the `urls.py` files, and `/home/ec2-user/projects/usam-ops-status/outputs/eusam/reports/VISIBILITY_2026-12-06.md`. Every URL below exists in one of those. "Package key" is "none" when no billing package or feature key is named in the code. FeatureFlag keys are switches in `/admin/feature-flags`; in this code no feature reads them yet, so changing one only changes `/api/v1/flags/`.

## Learner features

| Feature | What it does | URL | Admin page | Flag (default) | Package key | State |
|---|---|---|---|---|---|---|
| Course catalog | Lists courses and categories | `/courses`, `/categories`, API `/api/v1/courses/` | `/admin/courses` | FeatureFlag `courses` (on) | none | live in -5 |
| Course page | One course with details and reviews | `/courses/:slug` | `/admin/courses` | FeatureFlag `courses` (on) | none | live in -5 |
| Classic course player | Old card player | `/player/:slug` | `/admin/courses` | none | none | live in -5 |
| Journey player | New step-by-step player, server grades answers | `/learn/:slug` (sign-in needed), API `/api/v1/courses/<slug>/journey/outline/`, `next/`, `card/<id>/`, `card/<id>/attempt/` | `/admin/courses` (learning mode: `/api/v1/admin/courses/<id>/learning-mode/`) | `JOURNEY_V2_ENABLED` (off) | none | live in -5, flag off. Shows only for courses with structure_version 2; none are converted |
| Order and match cards | Drag-to-order and match cards inside the journey player | `/learn/:slug` | `/admin/courses` | `JOURNEY_V2_ENABLED` (off) | none | live in -5, flag off |
| Course assessment | Test at the end of a course | `/course/:slug/assessment` | `/admin/courses` | none | none | live in -5 |
| My learning | Learner's enrolled courses | `/my-learning` (sign-in) | none | none | none | live in -5 |
| Learning paths | Ordered course lists | `/learning-paths` | `/admin/learning-paths` | FeatureFlag `learning_paths` (on) | none | live in -5 |
| Career roadmaps | Career paths and roadmap pages | `/careers`, `/careers/:slug`, `/my-path` (sign-in) | `/admin/roadmaps` | FeatureFlag `roadmaps` (on) | none | live in -5 |
| Bundles | Course bundles | `/bundles`, `/bundles/:id`, API `/api/v1/bundles/` | `/admin/bundles` | FeatureFlag `bundles` (on) | none | live in -5 |
| Practice | Practice problems, server grades | `/practice`, API `/api/v1/practice/problems/`, `/api/v1/practice/history/` | none | `PRACTICE_V2_ENABLED` (off) for the new item generator; FeatureFlag `practice` (on) | none | live in -5. New generator: flag off, no new screen |
| Simulations | List, play and history of simulations | `/simulations`, `/simulations/:slug`, `/simulations/play/:slug`, `/simulations/dynamic/:sessionId`, `/simulations/result/:sessionId`, `/simulations/history` | `/admin/simulations/generate` | FeatureFlag `simulations` (on) | none | live in -5 |
| Simulation engine v2 (API) | New simulation runtime; API only, no React screen | `/api/v1/simulations/sim/v2/sessions/`; `/api/v1/simulations/sim/v2/scenarios/` (new in -6) | none | `SIM_ENGINE_V2_ENABLED` (off) | none | sessions: live in -5, flag off. scenarios list: on main, not deployed, flag off |
| AI coach | Chat coach | `/ai-coach` | none | FeatureFlag `ai_coach` (on) | none | live in -5 |
| Leaderboard | Ranking with privacy setting | `/leaderboard` | `/admin/leaderboard-analytics` | FeatureFlag `gamification` (on) | none | live in -5 |
| Challenges | Learner challenges | `/challenges` | `/admin/challenges` | FeatureFlag `gamification` (on) | none | live in -5 |
| Badges | Badge list | `/badges` | none | FeatureFlag `gamification` (on) | none | live in -5 |
| XP rules | Table of XP amounts per event, seeded by `seed_xp_rules`. Nothing reads it yet | none (backend only; Django admin `/admin/` on the backend host) | none | none | none | on main, not deployed. Invisible |
| Certificates | Certificates and public verify page | `/certificates`, `/certificates/verify/:certificate_id` | `/admin/certificates` | FeatureFlag `certificates` (on) | none | live in -5 |
| Notifications | In-app notifications | `/notifications` | `/admin/notifications` | none | none | live in -5 |
| Analytics | Learner analytics page | `/analytics` (sign-in) | none | FeatureFlag `analytics` (on) | none | live in -5 |
| Learning events | Event log of learner actions | none (backend only) | `/admin/feature-flags` | FeatureFlag `learning_events` (off) | none | live in -5, flag off. Invisible |
| Knowledge library | Public list of knowledge sources | `/knowledge`, API `/api/v1/knowledge/sources/` | `/admin/knowledge` | `KB_PUBLIC_LIBRARY_ENABLED` (off); FeatureFlag `knowledge_library` (on) | none | live in -5. Anonymous users see sources only with the flag on |
| Onboarding | First-use questions | `/onboarding` | none | none | none | live in -5 |
| Profile | Account page | `/profile`, `/profile/edit` (sign-in) | `/admin/users` | none | none | live in -5 |
| Age gate (18+) | Sign-up needs an age checkbox; under-18 blocked | `/register`, API `/api/v1/auth/register/` | `/admin/users` | `AGE_GATE_EFFECTIVE_AT` (empty) | none | live in -5. The variable is set on the server |
| Legal center | Terms and policies | `/legal`, `/legal/:slug`, API `/api/v1/legal/policies/current/` | Legal admin (Django admin) | none | none | live in -5 |
| Privacy center | Data and consent page | `/privacy-center` (sign-in) | none | none | none | live in -5 |
| Pricing page | Course and bundle prices | `/pricing`, API `/api/v1/pricing/courses/`, `/api/v1/pricing/bundles/` | `/admin/pricing` | none | none | live in -5 |
| Checkout | Pay for a course; only the `manual` provider works | `/checkout/:slug` (sign-in), API `/api/v1/payments/checkout/`, `/api/v1/payments/providers/` | `/admin/finance` | `PAYMENTS_ENABLED` (off) | none | live in -5. Other providers return 503 |
| Promo code preview | Shows a discount before paying | field on `/checkout/:slug`, API `/api/v1/payments/promo/preview/` | `/admin/finance` | `PROMO_ENGINE_V2` (off) | none | live in -5, flag off |
| Order numbers v2 | New order number form E-YYYY-XXXXXXXX | `/admin/finance`, API `/api/v1/payments/orders/` | `/admin/finance` | `ORDER_REF_V2` (off) | none | live in -5, flag off |
| Receipts | Receipts and credit notes for paid orders | `/admin/finance` | `/admin/finance` | `RECEIPTS_ENABLED` (off) | none | live in -5, flag off |
| Bundle orders v2 | Order a bundle as one order | API `/api/v1/payments/` | `/admin/finance` | `ORDER_BUNDLE_V2_ENABLED` (off) | none | live in -5, flag off |
| Entitlements | Package and feature registry; resolves what a user may use | none (backend; seed command `seed_entitlement_registry`) | `/admin/feature-flags` | `ENTITLEMENTS_ENFORCE` (off); FeatureFlag `entitlements.enforce` (off) | The registry names packages and features; see `backend/api/access/seed.py` and `backend/api/billing/models.py` | live in -5, flag off. Invisible. The packages editor (PR 256) is not on main yet |
| Marketing pages | Landing, About, FAQ, Contact, Solutions, Features | `/`, `/about`, `/faq`, `/contact`, `/solutions`, `/solutions/individuals`, `/solutions/business`, `/solutions/government`, `/features` | none | none | none | live in -5 |

## Staff features

| Feature | What it does | URL | Admin page | Flag (default) | Package key | State |
|---|---|---|---|---|---|---|
| Admin dashboard | Stats and side menu | `/admin`, API `/api/v1/admin/dashboard/` | `/admin` | none | none | live in -5 |
| Users | Users, notes, grants, access | `/admin/users`, API `/api/v1/admin/users/` | `/admin/users` | none | none | live in -5 |
| Courses admin | List, status, learning mode | `/admin/courses` | `/admin/courses` | none | none | live in -5 |
| Knowledge admin | Sources, concepts, audits | `/admin/knowledge` | `/admin/knowledge` | `KB_GROUNDING_ENABLED` (off) for course generation from chunks; `PUBLISH_FLOOR_MODE` (warn) | none | live in -5 |
| Knowledge manager tab | Rights queue, chunk preview, test retrieval, update alerts | `/admin/knowledge`, tab "manager"; API `/api/v1/knowledge/kb-manager/rights-queue/`, `chunks/`, `test-retrieval/`, `alerts/`, `alerts/<id>/status/` | `/admin/knowledge` | none | none | on main, not deployed (PR 225). Staff only |
| Content standards | Rules for content | `/admin/content-standards` | `/admin/content-standards` | none | none | live in -5 |
| Pricing admin | Edit prices and rates | `/admin/pricing`, API `/api/v1/pricing/admin/...` | `/admin/pricing` | none | none | live in -5 |
| Finance | Orders, refunds, receipts | `/admin/finance` | `/admin/finance` | `PAYMENTS_ENABLED` (off) | none | live in -5 |
| Bundles admin | Edit bundles | `/admin/bundles` | `/admin/bundles` | none | none | live in -5 |
| Certificates admin | Manage certificates | `/admin/certificates` | `/admin/certificates` | none | none | live in -5 |
| Learning paths admin | Edit paths | `/admin/learning-paths` | `/admin/learning-paths` | none | none | live in -5 |
| Roadmaps admin | Edit roadmaps | `/admin/roadmaps` | `/admin/roadmaps` | none | none | live in -5 |
| Challenges admin | Edit challenges | `/admin/challenges` | `/admin/challenges` | none | none | live in -5 |
| Notifications admin | Send notifications | `/admin/notifications` | `/admin/notifications` | none | none | live in -5 |
| Simulation generator | Make a simulation with AI | `/admin/simulations/generate` | `/admin/simulations/generate` | none | none | live in -5 |
| Leaderboard analytics | Leaderboard numbers | `/admin/leaderboard-analytics` | `/admin/leaderboard-analytics` | none | none | live in -5 |
| System health | Health and server errors | `/admin/system-health`, API `/api/v1/admin/health/`, `/api/v1/health/` | `/admin/system-health` | none | none | live in -5 |
| Audit log | Who did what | `/admin/audit-log`, API `/api/v1/admin/audit-log/` | `/admin/audit-log` | none | none | live in -5. Audit text now drops NUL characters (in -6) |
| Feature flags | List and set FeatureFlag switches | `/admin/feature-flags`, API `/api/v1/admin/feature-flags/` | `/admin/feature-flags` | none | none | live in -5 |
| Integrations | Show integration state | `/admin/integrations` | `/admin/integrations` | none | none | live in -5 |
| Backup status | Backup info | `/admin/backup` | `/admin/backup` | none | none | live in -5 |
| Admin AI chat | Read-only assistant for staff | `/admin` chat, API `/api/v1/admin/chat/` | `/admin` | `ADMIN_AI_OPERATOR_ENABLED` (on; false stops it) | none | live in -5 |
| AI key vault | Store and route AI provider keys | API `/api/v1/admin/ai-control/credentials/`, `/api/v1/admin/ai-control/routes/` (no React page) | none | `AI_VAULT_ENABLED` (off), `AI_VAULT_STRICT` (off) | none | live in -5, flag off |
| AI usage log | One database row per model call, no prompt text | none (backend; Django admin) | none | none | none | on main, not deployed (PR 218). Invisible |
| Agent tool registry and text fence | Registry of agent tools; wraps untrusted text | none (backend only) | none | none | none | on main, not deployed (PR 220). Invisible |
| Agent plans | Saves admin agent plans and tool calls in the database | none (backend; Django admin) | none | `AGENT_PLANS_DB` (off) | none | on main, not deployed (PR 228), flag off. Invisible |
| Quality bar gates | Numbered quality gates (pass, warn, fail, not run) | none (backend only, no behaviour change) | none | none | none | on main, not deployed (PR 227). Invisible |
| Production check script | `scripts/verify_production.sh` accepts `/admin/` redirect to `/admin/login` | none | none | none | none | on main, not deployed (PR 224). Ops only |

Not on main yet (so not listed): `/programs`, nearby leaderboard, `/admin/packages` editor, `/admin/ai-control` page.
