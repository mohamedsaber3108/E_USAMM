# ADR-P11-003: UX consistency audit method and first candidates

Status: proposed. Date: 2026-12-05.

## Context
P11 PART B item 3 asks for the top 15 fixes by impact and effort across all pages. A real ranking needs a browser pass in English and Arabic, which this docs-only task did not do. A list made from file reads alone would be a guess, so this ADR gives the method and only the candidates the code already proves.

## Method (slice 2)
1. Walk each route in EN and AR at 360 px and 1280 px. Note: raw keys, English text in Arabic mode, overflow, missing focus ring, missing empty or error state.
2. Score impact (1-3: how many users, how bad) and effort (1-3). Rank by impact divided by effort.
3. Record each as a row in `docs/closeout/REMAINING.md` form.

## Candidates proved by code now
| Candidate | Proof | Impact | Effort |
|---|---|---|---|
| System Health page throws on real data | `AdminSystemHealth.tsx` vs `views_ops.py` | admin | S (plan T1) |
| Error screen is English only and shows the raw message | `App.tsx:112-141` | all users | S (T7) |
| No EN/AR key parity check | no test in `frontend/src/i18n/` | AR users | S (T2) |
| Hard-coded Tailwind colours bypass tokens | `tailwind.config.ts` `accent.*`, `teal` | consistency | M |
| Looping decorative animations outside the motion tokens | `float`, `pulse-glow`, `shimmer` keyframes | motion comfort | S |
| Physical direction classes in one page | `pages/Bundles.tsx` | AR layout | S (T11) |
| Frontend type errors | `REMAINING.md` baselines (tsc 72, ESLint 161) | maintainability | M |

## Decision
Do the browser pass after Playwright or an owner-run manual pass exists (ADR-P09-004). Until then only the proved rows are worked.
