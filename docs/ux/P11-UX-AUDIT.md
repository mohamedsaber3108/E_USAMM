# P11 UX consistency audit (P11-S2-T09)

Date: 2026-12-07. Base: main 3f26330. Scope: `frontend/src`, static scan only.
No browser run, no screen reader run, no contrast measurement. Items marked
"verify" need a browser check before work starts.

Measured by `grep` over `*.tsx` (tests excluded unless noted). Counts are files.

| Rank | Fix | Evidence | Impact | Effort | Cluster |
|---|---|---|---|---|---|
| 1 | Replace palette colour classes (`bg-white`, `text-gray-*`, `bg-red-*`, `border-slate-*` and similar) with theme tokens | Found in about 110 files, in Admin pages, simulation interfaces, Player pages | High: breaks dark theme and brand | L | Tokens |
| 2 | Fix `alert()` and `confirm()` calls: use the dialog component | 6 files: AdminUserInsights, AdminPricing, Analysis, Communication, Dashboard, Workspace interfaces | High: not themed, not translated, blocks screen readers | S | Dialogs |
| 3 | Replace hard-coded hex colours with tokens | 15 files, incl. Landing, CoursePlayer, Leaderboard, AdminDashboard, chart.tsx, KpiChart | Medium | M | Tokens |
| 4 | Shrink the RTL baseline to zero | `src/test/rtl-guard-baseline.json` still lists files with physical `ml-/mr-/pl-/pr-/left-/right-` classes | High for Arabic | M | RTL |
| 5 | One loading and one error pattern: `LoadingSkeletons` plus a shared error block with a retry action | Pages show bare `<p>` text for loading and errors (for example SimulationPlayV2 loading and error lines) | Medium | M | States |
| 6 | Reduced-motion check for `animate-spin`, `animate-pulse`, `animate-bounce` | Used in about 60 files. Verify that the global rule in `index.css` or `motion-tokens.css` covers them | Medium (a11y) | S | Motion |
| 7 | Use `OptimizedImage` for raw `<img>` tags | MasarSuggestions, MyLearning use raw `<img>` | Low | S | Images |
| 8 | Lazy load the rest of the heavy libraries | Done for DashboardInterface and AnalysisInterface (T05). Still static: `KpiChart` (via `LeverPanel` importing `formatNumber`), `ui/chart.tsx`, AdminDashboard charts | Medium | M | Perf |
| 9 | Move `formatNumber` out of `KpiChart.tsx` into a small helper | LeverPanel imports it, which pulls recharts into the sim operate chunk | Medium | S | Perf |
| 10 | Empty states with a next action on list pages | Verify per page: Notifications, MyLearning, SimulationHistory, Certificates, Badges | Medium | M | States |
| 11 | Focus order and visible focus ring in Player cards | Plan item P01-S2-T04; verify with axe | High (a11y) | M | A11y |
| 12 | Admin pages: one table, one form-row, one status badge component | Admin pages each style their own (AdminShared is used by some only) | Medium | L | Admin |
| 13 | Heading order: one `h1` per page | Verify per page with axe | Medium (a11y) | S | A11y |
| 14 | Add axe checks to key Playwright pages (P11-S2-T03) | Not started | Medium | M | Tests |
| 15 | Add RTL screenshot tests (P11-S2-T04) | Not started | Medium | M | Tests |

## Done in batch 1

- Rank "empty and error states, no coming soon" (P11-S2-T06): the
  "coming next" text in SimulationPlayV2 is replaced by a back link, the unused
  Settings keys were removed, and `src/test/no-coming-soon.test.ts` scans
  `en.json` and `ar.json`.
- Rank 8, first part (P11-S2-T05): two chunks now load on demand.

## Cluster PRs proposed for P11-S2-T10

1. Dialogs (rank 2). 2. Tokens (ranks 1 and 3), split Admin and learner.
3. RTL (rank 4). 4. States (ranks 5 and 10). 5. Perf (ranks 8 and 9).
6. A11y and motion (ranks 6, 11, 13).
