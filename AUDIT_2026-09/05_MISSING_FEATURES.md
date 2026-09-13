# 05 — Missing / Incomplete Features (plans vs code)

Cross-referenced against the plan docs in `docs/` (MASTER_PRODUCT_PLAN, PREMIUM_TRANSFORMATION_AUDIT, COMPLETION_PLAN_REALISTIC, DIGITAL_SIMULATION_*, FEATURES_VERIFICATION_CHECKLIST, etc.) and verified against real code.

Legend: 🔴 blocking · 🟠 important · 🟡 nice-to-have

---

## Missing entirely (in plans, not in code)

| Feature | Planned in | Reality | Sev |
|---------|-----------|---------|-----|
| **Payment / checkout** | Pricing plans, MASTER_PRODUCT_PLAN | No provider integration. Paid enrollment = HTTP 402. | 🔴 |
| **Dynamic Bedrock model discovery** | AGENTS.md directive | Hardcoded model dicts in `ai_service.py` | 🟠 |
| **Profile OAuth account-linking** | PREMIUM_TRANSFORMATION_AUDIT | Buttons disabled "coming soon" (`Profile.tsx:416`) | 🟡 |
| **Landing Featured Courses** | Landing design | Dead-disabled `{false && ...}` (`Landing.tsx:719`) | 🟡 |
| **Arabic-aware search / indexing** | Bilingual plans | No Arabic analyzer / search backend found | 🟡 |
| **Certificate template management UI** | PREMIUM_TRANSFORMATION_AUDIT | Backend template model exists; admin UI thin | 🟡 |

## Partially built (works but incomplete)

| Feature | Gap | Sev |
|---------|-----|-----|
| **Publish quality gate** | Exists + comprehensive, but does **not block** publish (advisory only) | 🔴 |
| **Arabic content** | Engine + fields + serializers all built; **0% of content populated** | 🟠 |
| **Guided simulations** | Templates with `phase_count===0` show "Coming Soon" — need authored phases | 🟠 |
| **Notification scheduling** | RQ tasks exist; periodic scheduler not confirmed in-repo | 🟠 |
| **Admin API (frontend)** | Works via inline `client.get('/admin/...')`; no typed module | 🟡 |
| **Route/admin guards** | Enforced per-page inconsistently; no shared component | 🟠 |

## Built but should be removed / consolidated (debt)

| Item | Action |
|------|--------|
| Legacy `services/course_generator.py` (min-30) | Confirm unwired → delete; keep only `enhanced_course_generator.py` (min-35) |
| `api/courses/views_admin.py.disabled` | Leftover file — delete or restore intentionally |
| Duplicate Masar/character components | Keep `MasarCompanion`; delete the rest |
| `TourTestButton.tsx` | Dev-only — remove from prod |
| ~140 status/plan `.md` docs | Archive into a `docs/_archive/`; this audit folder is the new source of truth |

---

## Notes on Arabic (see 07 for full status)

The plan docs describe a "fully bilingual Arabic learning website with all roles and standards." As of this audit:
- **Infrastructure: DONE** — `_ar` fields across courses/simulations/careers/gamification/knowledge/bundles/onboarding/notifications; the unified `ArabicEngine`; dialect policy (MSA for content, Egyptian colloquial for coach/nudges); quality gate; parity checker; localized serializers.
- **Content: NOT DONE** — coverage report shows 0% Arabic on the current DB rows (courses, badges, simulations, knowledge sources). Run `python manage.py arabic_engine backfill --all` (needs AWS Bedrock credentials) to populate.
- **Frontend AR: MOSTLY DONE** — `ar.json` ~parity with `en.json`, RTL central handling, Arabic fonts loaded; gaps are the Regime-B pages' hardcoded left/right.
