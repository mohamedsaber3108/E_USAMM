# PROGRESS (the only tracker)

Owner order 2026-12-06: this file is the only tracker. It replaces `docs/EXECUTION_CHECKLIST.md`, which stays as a one-line pointer with its old text under "Archived". Update this file in the same PR as the work.

Updated 2026-12-06 14:10 UTC (round 4, second update) from: `docs/decisions/*-SLICE1-PLAN.md`, `docs/kiro-pack/07_CONSISTENCY_AND_OWNERSHIP.md`, `docs/closeout/REMAINING.md`, the owner visibility report of 2026-12-06 (files checked in tag `release-20261206-3`), and the Lead's facts of 14:10 UTC (releases, tags, open PR list). Main is `090ae91`. PR state was not re-read from GitHub for this file. PR link form: `https://github.com/mohamedsaber3108/E_USAMM/pull/<number>`.

## UPDATE 2026-12-10, main `4e5b16c0`: release 14 contents and release 15 queue (tracker)

Release 14 contents, all merged to main, not live (no release tag after `release-20261213-13` was read): PRs 379, 380, 381, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 392.
- 379 presenter view (RQ-042), 380 live blocks (RQ-063), 381 owner actions r13 (docs), 382 learner state (RQ-058), 383 AI deck builder (RQ-043), 384 cohort automations (RQ-051), 385 Masar program context (RQ-068), 386 assignments (RQ-060), 387 learner path and teach page (RQ-054), 388 cohort dashboard (RQ-059), 389 Masar staff assistant (RQ-070), 390 dashboard CSV guard (fix), 391 `SECRET_KEY_FALLBACKS` (chore), 392 tutor hints (RQ-069).

Release 15 queue, all "approved, not merged" (no PR in this list is on main):
- 394 AI-COST-A (cost control engine and limits API).
- 397 AI-COST-B (read API and CSV).
- AI-COST-C (Budgets & Limits page). No PR number given yet.
- 393 RQ-081.
- 395 RQ-110 (permissions). Needs every superuser to have `is_staff` first: OA-37.
- 396 RQ-064 (live classroom). Needs a new dependency approved by the owner: OA-36.
- 398 hint lows (small fixes after PR 392).

Percent: the whole-pack figure is unchanged at 15.7% (140 of 891; slice 1 stays 48.0%). Method (the file's own rule): live = code in a live tag AND flag on. Nothing new is live since `release-20261213-13`, so the live count stays 140. The 14 release-14 PRs and the queue are merged or approved only, so they add 0. Old 15.7% -> new 15.7%. Not run: GitHub, server, tests.

## LIVE UPDATE 2026-12-09, tag `release-20261213-13` (`935622a5`) is live (tracker)

Live since 2026-12-09 about 19:30 UTC (Lead's check: health 200, commit `935622a`, no pending migrations; users 46, courses 70, enrolments 38). The tag includes release 12 (`release-20261212-12`, `db2a97c0`) and release 13. Main is `30af06ab`; PRs 379 and 380 are on main after the tag, so they are merged, not live.

Moved from merged-not-live to live:
- Release 12 PRs: 333, 335, 336, 337, 338, 339, 340, 341, 342, 354, 364, 365, 370, 371.
- Release 13 PRs: 349, 372, 373, 374, 375, 376, 377, 378.
- Still merged, not live: PR 379 (presenter view, RQ-042) and PR 380 (live blocks, RQ-063).

Flags ON live (in `/etc/eusam/flags.env`): `EMAIL_UNSUBSCRIBE_LIVE`, `PEOPLE_IMPORT_ENABLED`, `MAILBOX_ADMIN_API_ENABLED`. Older live flags (`JOURNEY_V2_ENABLED`, `SIM_ENGINE_V2_ENABLED`, `PRACTICE_V2_ENABLED`, `PROGRAMS_ENABLED`) were not re-read. `ADMIN_MFA_REQUIRED` is off. `AI_CREDENTIALS_MASTER_KEY` is set (OA-07 done). Live `backend/.env` uses production settings names.

Recount, same rule as below (live = code in a live tag AND its flag on, or no flag). I counted only the 36 rows that `docs/decisions/ALL-SLICES-PLAN.md` marks `MND` (the plan shows state at main `cb6840f`). Rows from PRs 339 to 378 are not mapped to task ids in the plan, so they are not counted: the numbers are a floor. Not run: tests, build, GitHub; flag states other than the three above were not read.
- Newly live, 16 rows: P24-A1-T1, T2, T3, T4, T5, T7, T11 (7, `PEOPLE_IMPORT_ENABLED` on); P20-A3-T3 (1, `EMAIL_UNSUBSCRIBE_LIVE` on); P20-A2-T2 (1, `MAILBOX_ADMIN_API_ENABLED` on); P26-A0-T1, T2 (2, no flag); P20-A2-T1 (1, bug fix, no flag); ADR-T1 (1, runbook and guard, no flag); P10-S2-T01, T06, T15 (3, `PROGRAMS_ENABLED` on).
- Left as not live, flag state unknown or off, 20 rows: P19-A1-T1, T4; P20-A1-T1, T2; P20-A3-T1; P20-A5-T1; P20-A7-T1; P23-A4-T1, T3, T4; P24-A5-T1, T2; P25-A1-T1, T3 to T9.

| Number | Live | Of | Percent | Before |
|---|---|---|---|---|
| Slice 1 (254 tasks) | 122 | 254 | 48.0% | 122 of 254 = 48.0% (none of the 16 is slice 1) |
| Whole pack (891 tasks) | 140 | 891 | 15.7% | 124 of 891 = 13.9% |
| Whole pack before P19 to P26 (606 tasks) | 127 | 606 | 21.0% | 124 of 606 = 20.5% |

Check: 140 live + 26 flag off + 119 on main not live (135 - 16) + 606 not started = 891. The 119 and 26 are the old figures minus the 16 moved rows, not a new count.

## TRUE PROGRESS REFRESH 2026-12-08, main `cb6840f` (tracker)

Same counting rule as below, unchanged: live = code present in a live tag AND its flag on live (or no flag). One task = one count. Main `cb6840f` has everything up to PR 339. Tags `release-20261207-7` to `release-20261211-11` exist (tag -11 = PR 334 merge `06bc84a`), but no file in the repo says which of them the server runs, and flags ON live are still the four listed below. So the live count is held at the tag -6 reading and not raised. If tag -11 is the live tag, every task below that has no flag and sits at or before PR 334 becomes live; the Lead must read the live sha and the flags and then move those rows.

| Number | Live | Of | Percent | Old live percent (before refresh) |
|---|---|---|---|---|
| Slice 1 (the 254 tasks of the slice-1 plans) | 122 | 254 | 48.0% | 48.0% |
| Whole pack incl. P19 to P26 and the ADR | 124 | 891 | 13.9% | 13.9% |
| Whole pack before P19 to P26 (254 + 352) | 124 | 606 | 20.5% | 20.5% |

Merged, not yet live (on main, not live; shown apart from the two numbers above):

| Number | On main, not live | Flag off at tag -6 | Of | Percent of the pack that is on main but not live | Old |
|---|---|---|---|---|---|
| Slice 1 | 38 | 25 | 254 | 15.0% | 15 of 254 = 5.9% |
| Whole pack | 135 | 26 | 891 | 15.2% | 19 of 891 = 2.1% |
| Code on main in total (live + flag off + on main not live) | 285 | | 891 | 32.0% | 169 of 891 = 19.0% |

Reading: 116 task ids were found on main that the plan still showed as not started or open PR (found with `git log`, `git grep`, `git ls-files` on main; the per-row evidence is the St column of `docs/decisions/ALL-SLICES-PLAN.md`, the package view is `docs/decisions/REMAINING-QUEUE.md`). Nothing of them is live by this file's rule. Not run: tests, build, server, GitHub.

Per phase, whole pack (891 tasks):

| Phase | Total | Live | Flag off | On main, not live | Open PR | Not started |
|---|---|---|---|---|---|---|
| P00 | 6 | 4 | 0 | 0 | 0 | 2 |
| P01 | 18 | 11 | 0 | 4 | 0 | 3 |
| P02 | 27 | 10 | 0 | 3 | 0 | 14 |
| P03 | 37 | 2 | 2 | 11 | 0 | 22 |
| P04 | 18 | 9 | 0 | 3 | 0 | 6 |
| P05 | 41 | 6 | 0 | 9 | 0 | 26 |
| P06 | 29 | 8 | 1 | 3 | 0 | 17 |
| P07 | 46 | 2 | 5 | 5 | 0 | 34 |
| P08 | 35 | 2 | 3 | 5 | 0 | 25 |
| P09 | 27 | 7 | 0 | 3 | 0 | 17 |
| P10 | 19 | 5 | 0 | 3 | 0 | 11 |
| P11 | 14 | 1 | 0 | 2 | 0 | 11 |
| P12 | 23 | 10 | 2 | 2 | 0 | 9 |
| P13A | 22 | 1 | 0 | 0 | 0 | 21 |
| P13B | 25 | 2 | 3 | 4 | 0 | 16 |
| P13C | 36 | 11 | 0 | 6 | 0 | 19 |
| P14 | 36 | 11 | 0 | 7 | 0 | 18 |
| P15 | 17 | 7 | 2 | 4 | 0 | 4 |
| P16 | 23 | 7 | 0 | 3 | 0 | 13 |
| P17 | 38 | 0 | 4 | 9 | 0 | 25 |
| P18 | 69 | 8 | 4 | 16 | 0 | 41 |
| P19 | 69 | 0 | 0 | 2 | 0 | 67 |
| P20 | 41 | 0 | 0 | 8 | 0 | 33 |
| P21 | 30 | 0 | 0 | 0 | 0 | 30 |
| P22 | 18 | 0 | 0 | 0 | 0 | 18 |
| P23 | 19 | 0 | 0 | 3 | 0 | 16 |
| P24 | 36 | 0 | 0 | 9 | 0 | 27 |
| P25 | 39 | 0 | 0 | 8 | 0 | 31 |
| P26 | 29 | 0 | 0 | 2 | 0 | 27 |
| ADR (Education OS) | 4 | 0 | 0 | 1 | 0 | 3 |
| Total | 891 | 124 | 26 | 135 | 0 | 606 |

Check: 124 + 26 + 135 + 0 + 606 = 891. Open PR is 0 because every branch that had commits is merged. Fifteen branches were cut with no commit yet (agents working: P19 roster, signup and sessions with QR, segments with Learner 360, mailbox adapters with pool, promo switch with price UI, copilot read-only, RQ-003, RQ-004, RQ-008, RQ-032, RQ-040, RQ-045 and P25 kinds 9 and 10 with playtest). They count as not started here. Three tasks went back from open PR to not started because the merged PR does not contain them: P14 T14 (no mastery or event hook), P17 T8 (map built client-side, no `journey/map/` endpoint), P20-A1-T4 (the "Live now" API is on main, the page is not).

Queue view (`docs/decisions/REMAINING-QUEUE.md`, 199 packages): done on main 7, in progress 18, partly on main 48, not started 124, blocked by owner with free part done 2.

Older tables below are history. Where they disagree with this block, this block is right.

## TRUE PROGRESS AFTER RELEASE -6 (2026-12-07)

Two numbers. Same method for both: live = code present at tag `release-20261207-6` (`613e0b3`) AND its flag on live (or no flag: staff page, data model, script, doc, test). Flags ON live: `JOURNEY_V2_ENABLED`, `SIM_ENGINE_V2_ENABLED`, `PRACTICE_V2_ENABLED`, `PROGRAMS_ENABLED`. Payments OFF. `KB_PUBLIC_LIBRARY_ENABLED` OFF. One task = one count. Main is `9508352`.

| Number | Live | Of | Percent |
|---|---|---|---|
| Slice 1 (the 254 tasks of the slice-1 plans) | 122 | 254 | 48.0% |
| Whole pack incl. P19 to P26 and the ADR (254 + 352 + 285 tasks) | 124 | 891 | 13.9% |
| Whole pack before P19 to P26 (254 + 352), for comparison with the 2026-12-07 figure (616 rows, 20.1%) | 124 | 606 | 20.5% |

Update 2026-12-08 (main `dd11b52`): the owner order `docs/kiro-pack/next/00_SEND_FIRST_OWNER_ORDER.md` added P19 to P26 and the Education OS ADR. 276 task ids were added to the plan (section 3A of `docs/decisions/ALL-SLICES-PLAN.md`; audit and rulings in `docs/decisions/NEXT-PHASES-AUDIT-AND-PLAN.md`). The whole-pack percentage fell from 20.1% to 13.9% because the denominator grew by 276 and the live count did not change. Slice 1 is unchanged.

Update 2026-12-08, plan review round 2: 13 duplicate rows were marked superseded and removed from the denominator (3 of the 276 new rows, 10 of the 616 old rows: P04 7, P05 1, P10 2), and 12 rows were added (P24-A1-T11, three step-up MFA rows P26-A0-T1 to T3, five P19 gate rows, and the P20, P21 and P24 gate rows). 892 - 13 + 12 = 891. The new rows are 285. P10 was recounted: P10-S2-T01, T06 and T15 are on main (PR 300) and not in tag -6, so they moved from not started to merged, not deployed. The live count is still 124 and the whole-pack percentage is still 13.9% (124 of 891; it was 124 of 892). The older pack alone is 124 of 606 = 20.5% (it was 20.1% of 616 because 10 duplicates left the denominator). Superseded rows stay visible in the plan with status X and are in no count.

Counting rule (same for every row): one task = one count, whatever its size. A task is live only if its code is in tag `release-20261207-6` (`613e0b3`) AND its flag is on live (or it has no flag). Code on main but not in the tag, code on a branch, and code with its flag off are not live. None of the 285 new tasks is in that tag, so all 285 count as not live. Ten of them are in progress on branches today (P24-A1-T1 to T3, P24-A5-T1 and T2, P20-A1-T1, T2 and T4, P20-A2-T1, ADR-T1) and show under "Open PR / in progress". When one is merged and deployed with its flag on, move it to Live and recompute both numbers with the same formula: live divided by total.

The whole-pack list is `docs/decisions/ALL-SLICES-PLAN.md` (every task has an id, done-condition, dependency and size). The earlier 34% (86 of 254 at tag -5) counted slice 1 only and is retired. Older boards below stay as history.

### Per phase, whole pack (all slices)
"Flag off" = code is at tag -6, the flag that makes it act is off. It is not live.

| Phase | Total | Live | Flag off | Merged, not deployed | Open PR | Not started |
|---|---|---|---|---|---|---|
| P00 | 6 | 4 | 0 | 0 | 0 | 2 |
| P01 | 18 | 11 | 0 | 0 | 1 | 6 |
| P02 | 27 | 10 | 0 | 0 | 0 | 17 |
| P03 | 37 | 2 | 2 | 3 | 1 | 29 |
| P04 | 18 | 9 | 0 | 0 | 0 | 9 |
| P05 | 41 | 6 | 0 | 6 | 0 | 29 |
| P06 | 29 | 8 | 1 | 0 | 0 | 20 |
| P07 | 46 | 2 | 5 | 0 | 2 | 37 |
| P08 | 35 | 2 | 3 | 0 | 2 | 28 |
| P09 | 27 | 7 | 0 | 0 | 0 | 20 |
| P10 | 19 | 5 | 0 | 3 | 0 | 11 |
| P11 | 14 | 1 | 0 | 0 | 0 | 13 |
| P12 | 23 | 10 | 2 | 0 | 0 | 11 |
| P13A | 22 | 1 | 0 | 0 | 0 | 21 |
| P13B | 25 | 2 | 3 | 1 | 0 | 19 |
| P13C | 36 | 11 | 0 | 0 | 3 | 22 |
| P14 | 36 | 11 | 0 | 0 | 3 | 22 |
| P15 | 17 | 7 | 2 | 1 | 0 | 7 |
| P16 | 23 | 7 | 0 | 0 | 0 | 16 |
| P17 | 38 | 0 | 4 | 5 | 2 | 27 |
| P18 | 69 | 8 | 4 | 0 | 5 | 52 |
| P19 | 69 | 0 | 0 | 0 | 0 | 69 |
| P20 | 41 | 0 | 0 | 0 | 4 | 37 |
| P21 | 30 | 0 | 0 | 0 | 0 | 30 |
| P22 | 18 | 0 | 0 | 0 | 0 | 18 |
| P23 | 19 | 0 | 0 | 0 | 0 | 19 |
| P24 | 36 | 0 | 0 | 0 | 5 | 31 |
| P25 | 39 | 0 | 0 | 0 | 0 | 39 |
| P26 | 29 | 0 | 0 | 0 | 0 | 29 |
| ADR (Education OS) | 4 | 0 | 0 | 0 | 1 | 3 |
| Total | 891 | 124 | 26 | 19 | 29 | 693 |

Check: 124 + 26 + 19 + 29 + 693 = 891. Before P19 to P26: 606 total, 19 merged not deployed, 19 open PR, 418 not started (same rows as above). Slice 1 alone: 122 live, 25 flag off, 15 merged not deployed, 17 open PR, 75 not started = 254. In P19 to P26 and the ADR, "Open PR" means a task being built on a branch with no merged PR yet.

How it was counted: merge history `e33d772..613e0b3`, files added in that range, `git grep` at `613e0b3`, and unmerged branches on origin (open PRs 239 259 263 267 268 270 271 273 274 275 277 278 258; mapped to tasks by branch name, numbers not re-read from GitHub). Not run: tests, build, server. The live-versus-flag-off split is a judgement; see section 2 of the plan file.

Main-only (merged, not in -6): PR 236 (leaderboard nearby), PR 265 (admin approvals and XP rules pages), PR 269 (P05 advisors, what-if, debrief), PR 272 and PR 276 (P17 beat player, beat progress, termbase; P15 ingestion job).

Finish estimate: see `/home/ec2-user/projects/usam-ops-status/outputs/eusam/reports/ALL-SLICES-NUMBERS.md`.

## Rule for "live" (board legend)

- Method, stated once: real % = tasks whose code is in the live tag `release-20261206-3` (`e33d772`) divided by the tasks in the phase slice-1 plan. Every task counts as one, whatever its size. It does not measure quality, and it does not mean a visitor can see the feature. Most new code is behind flags that are off.
- Live = the code is in the tag on the live server. Nothing else is called live.
- Tagged, not deployed = in tag `release-20261206-4` (release 2, `253f358`) or in `090ae91` (tag `release-20261206-5`, release 1.2). Merged, but the server does not run it.
- Open PR = a PR is open and not merged. Not started = no PR.
- No claim without a PR number or other evidence. A task with no PR is "not started".
- Planned = the task table of the phase slice-1 plan. Counts for P03, P05, P12, P13A, P13C, P14 and P17 come from the visibility report (plan files read there).
- The task table at the bottom still shows the status of the earlier snapshot (main `0a8638c`) in its Status and Deployed columns. Where it disagrees with the per-phase table, the per-phase table is right. Row-by-row update is still to do.

## Top board

### Releases
| Release | Content | Tag | Status |
|---|---|---|---|
| Release 1 | PR 174, release/1 to main | `release-20261206-1` at `0a8638c` | Live |
| Release 1.1 | PRs 198, 200, 201 (practice graded on the server, hint level set by the server, leaderboard privacy) | `release-20261206-2` at `2064cfb` | Live |
| Release 1.1.1 | Fixes on top of 1.1 | `release-20261206-3` at `e33d772` | Live. This is what the server runs now. |
| Release 2 | Batch 2 merges (PRs 196, 197, 199, 202, 207, 208, 209, 211, 214, 215, 203 and others) | `release-20261206-4` at `253f358` | Tagged, not deployed |
| Release 1.2 | The 18+ gate | `release-20261206-5` at `090ae91` (main) | Tagged, not deployed |
| Release 3 (batch) | Open PRs 218, 220, 224, 225, 226, 227, 228, 229 | no tag | Open PRs, not merged |

### Overall
Method: tasks in live code (tag -3) / tasks in the plans. 75 of 254 = 29.5%, shown as 30%.

| Count | Tasks |
|---|---|
| Planned (slice 1, all 21 phase plans) | 254 |
| Live (in tag -3) | 75 (30%) |
| Tagged, not deployed (-4 or -5) | 11 |
| Open PR, not merged | 35 |
| Not started (no PR) | 133 |

Check: 75 + 11 + 35 + 133 = 254.
After -4 and -5 are deployed: 86 of 254 = 34%.
Before this update (live count of 2026-12-06 13:40 against the old board): the old board counted merged tasks, 73 of 136 = 54%. That number is retired. It counted tasks merged to main, not tasks live, and covered 7 phases fewer.
Caveats: PR 220 is counted as P08 T2 and T4 together (the old board said so). PR 224 is a P12 PR and is counted as one task. PR 237 (privacy 400d), PR 194 (P18 launch plan doc), PR 235's P10 side and the 18+ gate are not plan tasks and are not counted. P12 tasks in tag -4 (deploy scripts, RQ worker unit, synthetic checks) have no confirmed task ids, so they sit under Not started for P12 (7). P00 and P11 live counts come from the earlier board, not re-checked in -3.

### Per phase (P00 to P18)
| Phase | Live (-3) | Tagged, not deployed | Open PR | Not started | Planned | Real % (live) | Note |
|---|---|---|---|---|---|---|---|
| P00 | 4 | 0 | 0 | 0 | 4 | 100% | all live |
| P01 | 11 | 0 | 0 | 1 | 12 | 92% | T12 pilot courses not started. No course is converted, so the learner sees 0% |
| P02 | 9 | 1 | 0 | 5 | 15 | 60% | T9 (PR 202) in -4. T10 to T14 not started |
| P03 | 0 | 1 | 3 | 17 | 21 | 0% | T1 in -4. PRs 233 (T3), 236 (T9), 243 (T2) open |
| P04 | 6 | 3 | 0 | 1 | 10 | 60% | T8, T9, T10 in -4. T6 AI skin not started |
| P05 | 0 | 0 | 6 | 11 | 17 | 0% | PRs 229 (T1), 238 (T2), 245 (T3+T4), 249 (T5+T6) open |
| P06 | 9 | 0 | 0 | 1 | 10 | 90% | T3 not started |
| P07 | 6 | 1 | 1 | 7 | 15 | 40% | T10 (PR 199) in -4. PR 239 (T11) open |
| P08 | 0 | 0 | 5 | 5 | 10 | 0% | PRs 218 (T1), 220 (T2+T4), 228 (T5), 235 (T9) open |
| P09 | 7 | 0 | 0 | 2 | 9 | 78% | T4, T7 not started |
| P10 | 0 | 0 | 4 | 2 | 6 | 0% | PRs 191 (T1), 248 (T2+T3), 250 (T6) open |
| P11 | 1 | 0 | 0 | 2 | 3 | 33% | shares the P09-P11 plan |
| P12 | 2 | 0 (see note) | 4 | 7 | 13 | 15% | PRs 224, 231 (T11), 232 (T8), 241 (T7) open. Scripts, RQ unit and synthetic checks are in -4, task ids not confirmed, counted under Not started |
| P13A | 0 | 0 | 0 | 13 | 13 | 0% | 17 pricing inputs wait for the owner |
| P13B | 1 | 2 | 1 | 3 | 7 | 14% | T2, T3 in -4. PR 240 (T4) open |
| P13C | 0 | 0 | 0 | 22 | 22 | 0% | |
| P14 | 0 | 2 | 7 | 6 | 15 | 0% | T1, T3 in -4. PRs 234 (T4), 242 (T2), 246 (T5+T6), 247 (T9), 251 (T7+T11) open |
| P15 | 7 | 0 | 1 | 3 | 11 | 64% | PR 225 (T11) open. T2, T6, T9 not started |
| P16 | 3 | 1 | 1 | 3 | 8 | 38% | T3 in -4. PR 227 (T4) open |
| P17 | 0 | 0 | 1 | 16 | 17 | 0% | PR 226 (T1) open |
| P18 | 9 | 0 | 1 | 6 | 16 | 56% | PR 244 (T15, AI Control page) open. PR 194 (launch plan doc) is not a task |
| Total | 75 | 11 | 35 | 133 | 254 | 30% | 34% once -4 and -5 are deployed |

Not in the table: PR 237 (privacy 400d) is outside the plan task lists. The 18+ gate (-5, release 1.2) is not a plan task.

### Per track (tracks from `docs/kiro-pack/07_CONSISTENCY_AND_OWNERSHIP.md` and the owner order)
P00 and P12 are outside the tracks.
| Track | Phases | Live | Tagged, not deployed | Open PR | Not started | Planned | Real % (live) |
|---|---|---|---|---|---|---|---|
| T1 | P06 + P18 | 18 | 0 | 1 | 7 | 26 | 69% |
| T2 | P01 + P02 | 20 | 1 | 0 | 6 | 27 | 74% |
| T3 | P07, P13B, P13A, P13C | 7 | 3 | 2 | 45 | 57 | 12% |
| T4 | P15 + P16 | 10 | 1 | 2 | 6 | 19 | 53% |
| T5 | P17 | 0 | 0 | 1 | 16 | 17 | 0% |
| T6 | P04, P05, P14 | 6 | 5 | 13 | 18 | 42 | 14% |
| T7 | P09, P11, P03 | 8 | 1 | 3 | 21 | 33 | 24% |
| T8 | P08 + P10 | 0 | 0 | 9 | 7 | 16 | 0% |
| Outside | P00 + P12 | 6 | 0 | 4 | 7 | 17 | 35% |
| Overall | | 75 | 11 | 35 | 133 | 254 | 30% |

Track sums: live 18+20+7+10+0+6+8+0+6 = 75. Tagged 0+1+3+1+0+5+1+0+0 = 11. Open 1+0+2+2+1+13+3+9+4 = 35. Not started 7+6+45+6+16+18+21+7+7 = 133. Planned 26+27+57+19+17+42+33+16+17 = 254.

### What the owner can SEE now (live = tag -3, `e33d772`)
Paths are on the live site host (OWNER: check the host name, the report gives paths only). Public pages, no login: `/courses` and `/courses/<slug>` (58 courses), `/player/<slug>` (old player), `/simulations` and `/simulations/<slug>`, `/practice`, `/pricing`, `/knowledge`, `/learning-paths`, `/careers`, `/certificates/verify/<certificate_id>`.
Needs a learner login: `/checkout/<slug>` (manual payment only), `/learn/<slug>` (shows nothing until the journey flag is on and a course is converted).
Needs a staff login: `/admin`, `/admin/feature-flags`, `/admin/audit-log`, `/admin/system-health`, `/admin/finance`, `/admin/pricing`, `/admin/users`, `/admin/courses`, `/admin/knowledge`, with the grouped sidebar. The admin assistant chat works (read only).
Not there: `/programs`, `/admin/ai-control`, any new simulation engine screen, any new practice screen. All new engines sit behind flags that are off. Changing a flag in `/admin/feature-flags` only changes `/api/v1/flags/`, because the -3 code does not read the flags yet.
Flags the owner could turn on today for a visible change: `KB_PUBLIC_LIBRARY_ENABLED` (public knowledge library), `PROMO_ENGINE_V2` (promo code box at checkout). `JOURNEY_V2_ENABLED` shows nothing until a course is converted. Do not turn on `PAYMENTS_ENABLED` or `AI_VAULT_ENABLED` yet. Source: the visibility report of 2026-12-06.

### Next releases
1. Release 2 (-4, `253f358`): tagged, not deployed. Adds drag-and-drop cards, simulation certificate, balance job, `PRACTICE_V2_ENABLED` and item templates, entitlement registry and `UserPackage`, bundle orders, quality-gate storage, learning events. Mostly behind flags: little the owner can see.
2. Release 1.2 (-5, `090ae91`): tagged, not deployed. The 18+ gate.
3. Release 3 batch: PRs 218, 220, 224, 225, 226, 227, 228, 229. Review, merge, tag, deploy.
4. Visible batch, in this order: PR 244 (AI Control page), PRs 245 and 249 (simulation scenarios and screens, P05), PRs 246, 247 and 251 (practice screens, P14, including the Drill tab), PRs 248 and 250 (programs, P10, `/programs` pages).
Each deploy needs a database backup first, and its id recorded. Also open: PRs 231 to 236, 237, 238, 239, 240, 241, 242, 243, and 191. They go into the releases above as they merge.

### Agents running now (the Lead fills this)
Nothing in progress without a PR as of 14:10 UTC. The Lead fills this table.

| Agent / chat | Task or PR | Branch | Started (UTC) | Budget | Last report |
|---|---|---|---|---|---|
| | | | | | |

### Ready queue
Ready = not started, and the plan names no dependency, or the dependency is merged or in review as named. Order as given by the lead on 2026-12-06. "After NNN" means start when that PR is merged, or stack on it.

| Order | Task | After | Note |
|---|---|---|---|
| 1 | P08 T3, T6 | PR 220 | |
| 2 | P13B T5, T6, T7 | PR 240 | |
| 3 | P10 T4, T5 | PRs 191, 248 | |
| 4 | P15 T9 | | |
| 5 | P16 T6 to T8 | PR 227 | |
| 6 | P09 T7 | | |
| 7 | P01 T12 | | pilot courses, needed before the journey shows anything |

The queue of 2026-12-06 morning (P13B T4, P12 T7 and T11, P07 T11, P14 T2, P03 T2 and others) is now all open PRs. Not in this queue, still not started: P02 T10 to T14, P04 T6, P06 T3, P07 T1, T3 to T5, T13 to T15, and the follow-up rows in `docs/closeout/REMAINING.md` marked P1 and P2.

Plans in progress or open (no task table on main yet): P03, P05 (PR 182), P12 (PR 183), P13A (PR 185), P13C, P14 (PR 184), P17, P18-full.

### Migration numbers assigned
| App | Number | PR |
|---|---|---|
| users | 0012 | 201 |
| payments | 0012 | 199 |
| payments | 0013 | planned for P07 T11 (after 199) |
| simulations | 0014 | 197 |
| billing | 0002 | 209 |
| core | 0005 | 210 |
| practice | 0004 | 214 |
| analytics | 0002 | 215 |

### Blocked items and owner asks
1. Deploy releases 2 (-4) and 1.2 (-5) when the Lead sends the block. Agents have no server access.
2. Login check after each deploy (owner, in a browser).
3. Bedrock IAM role: later. Keep the env keys until then.
4. Rotate the old secrets (the AWS key and 2 others that were in old docs; PR 92 only redacted them).
5. Mastercard env values: see `docs/kiro-pack/06_MASTERCARD_GATEWAY_INPUTS.md`. Payments stay off until the sandbox E2E (PR 141 holds the kill switch).
6. 17 pricing inputs from PR 185 (P13A plan).
7. Also open from REMAINING: `AI_CREDENTIALS_MASTER_KEY` generation on the server (blocks the P18 vault use); disk 95-96% full on the server; owner checks after earlier deploys. See `docs/closeout/REMAINING.md` "Blocked or owner decision".

### Deploys
- Live now: tag `release-20261206-3` at `e33d772` (release 1.1.1), after releases 1 (`0a8638c`) and 1.1 (`2064cfb`). Server data of the Lead at 13:40 UTC.
- Tagged, not deployed: `release-20261206-4` (`253f358`, release 2) and `release-20261206-5` (`090ae91`, release 1.2, the 18+ gate).
- Older line, kept for the record: deploy `5f1493c` of 2026-12-05 17:27 UTC (frontend `bcd0f21` at 14:54 UTC per REMAINING).
- One live hotfix, by hand: on 2026-12-05 at 22:50 UTC, migrations `users.0009` and `courses.0111` were applied to the live database `eusam_db`. The code for them is not deployed.
- Production runtime: systemd `eusam-backend.service` on host `postgres`. Not docker.
- Releases 1, 1.1 and 1.1.1 are live. Before each deploy: backup first, and record its id.

## Package table

Status words: merged (on main) / PR open (open PR in review, not merged) / in progress (work running, no PR) / not started (no PR). This table is the snapshot of main `0a8638c`. Its Deployed column says `no` for all rows, which is out of date: rows merged through PR 174 and releases 1.1 and 1.1.1 are live, and rows in -4 are tagged, not deployed. The per-phase table above has the current counts. Evidence = the PR (link form above) or the plan file. Rows that were "in release 1" are now "merged" through PR 174 (`0a8638c`).

| Phase | Track | Task | Title | Layer | Owner files / apps | PR | Status | Merged | Deployed | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|
| P00 | - | P00-R | Code-only audit report | docs | docs/audit | 90 | merged | yes | no | PR 90 |
| P00 | - | P00-F01 | Redact AWS key id from 4 old docs | docs | docs | 92 | merged | yes | no | PR 92 |
| P00 | - | P00-F02 | Default DRF throttles, permission guard test | backend | config settings, tests | 91 | merged | yes | no | PR 91 |
| P00 | - | P00-F03 | Per-user AI budget on workspace, practice, dynamic sim | backend | ai, ai_workspace, practice, simulations | 93 | merged | yes | no | PR 93, via 174 |
| P01 | T2 | P01-T1 | structure_version, JOURNEY_V2_ENABLED flag | backend | courses | 95 | merged | yes | no | PR 95 |
| P01 | T2 | P01-T2 | unlock_policy, mastery_threshold | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T3 | LearningObjective model | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T4 | Card lesson, phase, variant, estimated_seconds | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T5 | Lesson and Module additive fields | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T6 | CardProgress fields, CardAttempt | backend | courses | 103 | merged | yes | no | PR 103 |
| P01 | T2 | P01-T7 | LessonProgress, ModuleProgress | backend | courses | 103 | merged | yes | no | PR 103 |
| P01 | T2 | P01-T8 | journey_service | backend | courses | 108 | merged | yes | no | PR 108 |
| P01 | T2 | P01-T9 | Journey API behind the flag | backend | courses | 108 | merged | yes | no | PR 108 |
| P01 | T2 | P01-T10 | journeyize_courses command, JourneyMigrationLog | backend | courses | 106 | merged | yes | no | PR 106 |
| P01 | T2 | P01-T11 | /learn/:slug journey player | frontend | frontend learn pages | 111 | merged | yes | no | PR 111, via 174 |
| P01 | T2 | P01-T12 | Pilot courses | data | courses | - | not started | no | no | P01-SLICE1-PLAN.md |
| P02 | T2 | P02-T1 | Variant registry and validators | backend | courses cards | 118 | merged | yes | no | PR 118, via 174 |
| P02 | T2 | P02-T2 | Deterministic grader | backend | courses cards | 118 | merged | yes | no | PR 118, via 174 |
| P02 | T2 | P02-T3 | Learner-safe card read, no answer keys | backend | courses journey | 119 | merged | yes | no | PR 119, via 174 |
| P02 | T2 | P02-T4 | Grade attempts server-side | backend | courses journey | 121 | merged | yes | no | PR 121, via 174 |
| P02 | T2 | P02-T5 | Card.objectives M2M, Card.concept FK | backend | courses | 151 | merged | yes | no | PR 151, via 174 |
| P02 | T2 | P02-T6 | Card registry, McqCard renderer | frontend | frontend learn | 120 | merged | yes | no | PR 120, via 174 |
| P02 | T2 | P02-T7 | Card quality rules in warning mode | backend | courses cards | 144 | merged | yes | no | PR 144, via 174 |
| P02 | T2 | P02-T8 | ConceptMastery, mastery rule | backend | learning | 162 | merged | yes | no | PR 162, via 174 |
| P02 | T2 | P02-T9 | Drag-and-drop and other renderers | frontend | frontend learn | 202 | PR open | no | no | PR 202, in review |
| P02 | T2 | P02-T10 | Exit ticket with confidence | backend+frontend | courses, frontend learn | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T11 | code_challenge, practice-only | backend | courses, practice | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T12 | Module Mastery Check, remediation, question bank | backend | courses | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T13 | Generation emits the journey schema | backend | courses generation | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T14 | Read-only remediation list for seed courses | docs/data | courses | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T15 | Legacy answer-key leak follow-up | backend | courses serializers | 123 | merged | yes | no | PR 123, via 174 |
| P04 | T6 | P04-T1 | Bound and validate legacy AI output (KPI clamp) | backend | simulations | 134 | merged | yes | no | PR 134, via 174 |
| P04 | T6 | P04-T2 | Engine core, engine_version, seed | backend | simulations | 138 | merged | yes | no | PR 138, via 174 |
| P04 | T6 | P04-T3 | definition_v2 validator, tick snapshots | backend | simulations | 147 | merged | yes | no | PR 147, via 174 |
| P04 | T6 | P04-T4 | stocks_flows kind, events engine, fixture | backend | simulations | 156 | merged | yes | no | PR 156, via 174 |
| P04 | T6 | P04-T5 | Runtime API behind SIM_ENGINE_V2_ENABLED | backend | simulations | 158 | merged | yes | no | PR 158, via 174 |
| P04 | T6 | P04-T6 | AI skin: narrator and classifier | backend | simulations | - | not started | no | no | P04-SLICE1-PLAN.md |
| P04 | T6 | P04-T7 | Competency engine v1 | backend | simulations | 170 | merged | yes | no | PR 170, via 174 |
| P04 | T6 | P04-T8 | Certification rule model and evaluator | backend | simulations | 197 | PR open | no | no | PR 197, in review. Migration simulations 0014 |
| P04 | T6 | P04-T9 | Balance job | backend | simulations | 208 | PR open | no | no | PR 208, in review |
| P04 | T6 | P04-T10 | Legacy adapter proof | backend | simulations | 207 | PR open | no | no | PR 207, in review |
| P06 | T1 | P06-T1 | Permission catalogue, finance adapter | backend | core permission_catalogue | 96 | merged | yes | no | PR 96, via 174 |
| P06 | T1 | P06-T2 | DRF HasPermission class | backend | core | 98 | merged | yes | no | PR 98, via 174 |
| P06 | T1 | P06-T3 | Replace local IsSuperuser with HasPermission | backend | admin views | - | not started | no | no | P06 plan on PR 96 |
| P06 | T1 | P06-T4 | Audit extra columns | backend | core audit | 98 | merged | yes | no | PR 98, via 174 |
| P06 | T1 | P06-T5 | FeatureFlag rollout columns, evaluator, /api/v1/flags/ | backend | admin_ai | 100 | merged | yes | no | PR 100 |
| P06 | T1 | P06-T6 | access app: roles and grants | backend | access | 107 | merged | yes | no | PR 107, via 174 |
| P06 | T1 | P06-T7 | ops app: ApprovalRequest and policy | backend | ops | 110 | merged | yes | no | PR 110, via 174 |
| P06 | T1 | P06-T8 | Admin capability matrix doc | docs | docs | 105 | merged | yes | no | PR 105 |
| P06 | T1 | P06-T9 | Admin shell, grouped sidebar | frontend | frontend admin | 113 | merged | yes | no | PR 113, via 174 |
| P06 | T1 | P06-T10 | Staff TOTP MFA, recovery codes, step-up | backend | users | 140 | merged | yes | no | PR 140, via 174 |
| P07 | T3 | P07-T1 | Finance audit trail | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T2 | Order reference v2 behind ORDER_REF_V2 | backend | payments | 149 | merged | yes | no | PR 149, via 174 |
| P07 | T3 | P07-T3 | Transaction center API | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T4 | Transaction center UI | frontend | frontend admin | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T5 | sandbox_fake gateway | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T6 | PAYMENTS_ENABLED kill switch | backend | payments | 141 | merged | yes | no | PR 141, via 174 |
| P07 | T3 | P07-T7 | Promo engine core, BundlePromotion adapter | backend | payments, bundles | 155 | merged | yes | no | PR 155, via 174 |
| P07 | T3 | P07-T8 | Promo preview endpoint, checkout field | backend+frontend | payments, frontend checkout | 165 | merged | yes | no | PR 165, via 174 |
| P07 | T3 | P07-T9 | BundleAdapter, read only | backend | bundles, courses | 171 | merged | yes | no | PR 171, via 174 |
| P07 | T3 | P07-T10 | Order can point at bundles.Bundle (bundle_v2) | backend | payments, bundles | 199 | PR open | no | no | PR 199, in review. Migration payments 0012 |
| P07 | T3 | P07-T11 | Pending order expiry and price lock | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md. After 199, migration payments 0013 |
| P07 | T3 | P07-T12 | Receipt numbers, credit notes | backend | payments | 168 | merged | yes | no | PR 168, via 174 |
| P07 | T3 | P07-T13 | Refund and export approval wiring | backend | payments, ops | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T14 | Checkout return, cancel, expired, failed states | frontend | frontend checkout | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T15 | Metric dictionary | docs/backend | analytics | - | not started | no | no | P07-SLICE1-PLAN.md |
| P08 | T8 | P08-T1 | AIUsageLog writer, one row per model call | backend | services/ai_usage_log, ai_service | - | in progress | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T2 | Tool registry core | backend | services/agent_tools, operator_policy | - | in progress | no | no | P08-SLICE1-PLAN.md. Together with T4 |
| P08 | T8 | P08-T3 | Agent permission codes and flag ai.agent | backend | core permission_catalogue, admin_ai | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T4 | Prompt-injection fence | backend | services/agent_tools | - | in progress | no | no | P08-SLICE1-PLAN.md. Together with T2 |
| P08 | T8 | P08-T5 | AgentPlan and AgentToolCall records | backend+data | admin_ai models | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T6 | Agent budget and stop | backend | services/ai_budget | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T7 | draft_course_from_brief tool | backend | agent_tools, tasks | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T8 | Trends read model, ContentOpportunity | backend+data | admin_ai trends | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T9 | Certificate template drafts | backend+data | courses | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T10 | draft_certificate_templates tool | backend | agent_tools, courses admin | - | not started | no | no | P08-SLICE1-PLAN.md |
| P09 | T7 | P09-T1 | System Health page reads the API shape | frontend | frontend admin | 136 | merged | yes | no | PR 136 |
| P09 | T7 | P09-T2 | i18n EN/AR parity test | test | frontend i18n | 142 | merged | yes | no | PR 142, via 174 |
| P09 | T7 | P09-T3 | Rate limiter with Redis down | backend | core ratelimit | 139 | merged | yes | no | PR 139, via 174 |
| P09 | T7 | P09-T4 | Origin check readiness test, runbook | test/docs | config, docs | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P09 | T7 | P09-T5 | X-Request-ID middleware | backend | core middleware | 161 | merged | yes | no | PR 161, via 174 |
| P09 | T7 | P09-T6 | Error capture backend | backend | admin_ai/core | 146 | merged | yes | no | PR 146, via 174 |
| P09 | T7 | P09-T7 | Error capture frontend | frontend | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P09 | T7 | P09-T8 | model_gaps card on System Health | frontend+backend | admin health | 167 | merged | yes | no | PR 167, via 174 |
| P09 | T7 | P09-T12 | Incident runbooks | docs | docs | 164 | merged | yes | no | PR 164 |
| P10 | T8 | P10-T1 | programs app: Program, ProgramItem, flag programs | backend+data | programs, settings, admin_ai flags | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T2 | completion_rules, ProgramEnrollment, recompute | backend+data | programs | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T3 | Learner API behind the flag | backend | programs, api urls | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T4 | ProgramCertificate model and evaluator | backend+data | programs | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T5 | Domain.lesson_recipe, seed_domain_recipes | backend+data | courses | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T6 | Learner pages /programs | frontend | frontend pages, i18n | - | not started | no | no | P10-SLICE1-PLAN.md |
| P11 | T7 | P11-T9 | Design tokens doc and guard test | docs/test | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P11 | T7 | P11-T10 | Accessibility gate (axe, jsx-a11y) | test | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P11 | T7 | P11-T11 | RTL guard, shrink-only baseline | test | frontend | 166 | merged | yes | no | PR 166, via 174 |
| P13B | T3 | P13B-T1 | billing app skeleton, features, packages | backend+data | billing | 173 | merged | yes | no | PR 173, via 174 |
| P13B | T3 | P13B-T2 | Registry seed command | backend | billing | 196 | PR open | no | no | PR 196, in review (approved) |
| P13B | T3 | P13B-T3 | UserPackage, overrides, resolver | backend+data | billing | 209 | PR open | no | no | PR 209, in review. Migration billing 0002 |
| P13B | T3 | P13B-T4 | UsageCounter, consume, refund_usage | backend+data | billing | - | not started | no | no | P13B-SLICE1-PLAN.md. After 209 |
| P13B | T3 | P13B-T5 | Credits wallet and ledger | backend+data | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P13B | T3 | P13B-T6 | grant_package, revoke_package | backend | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P13B | T3 | P13B-T7 | DRF helpers, /me/entitlements | backend | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P15 | T4 | P15-T1 | Rights fields on KnowledgeSource | backend+data | knowledge | 143 | merged | yes | no | PR 143, via 174 |
| P15 | T4 | P15-T2 | Rights in serializers, admin write path | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T3 | kb.public_library flag (API part) | backend | knowledge | 137 | merged | yes | no | PR 137, via 174 |
| P15 | T4 | P15-T4 | SourceDocument and SourceChunk | backend+data | knowledge | 143 | merged | yes | no | PR 143, via 174 |
| P15 | T4 | P15-T5 | Deterministic chunker | backend | knowledge | 143 | merged | yes | no | PR 143, via 174 |
| P15 | T4 | P15-T6 | Ingestion job | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T7 | Keyword retrieve() with rights filters | backend | knowledge | 150 | merged | yes | no | PR 150, via 174 |
| P15 | T4 | P15-T8 | Grounded generation, citations, overlap guard | backend | knowledge, courses generation | 159 | merged | yes | no | PR 159, via 174 |
| P15 | T4 | P15-T9 | Embeddings | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T10 | Certification blueprints and coverage | backend | knowledge | 169 | merged | yes | no | PR 169, via 174 |
| P15 | T4 | P15-T11 | KnowledgeUpdateAlert, KB manager additions | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P16 | T4 | P16-T1 | Review gate reads GenerationAudit | backend | courses/qa | 160 | merged | yes | no | PR 160, via 174 (Lead to confirm, last review: changes) |
| P16 | T4 | P16-T2 | Card count floor of 35 | backend | courses/qa | 160 | merged | yes | no | PR 160, via 174 (Lead to confirm, last review: changes) |
| P16 | T4 | P16-T3 | Store the gate result | backend+data | courses/qa | 203 | PR open | no | no | PR 203, in review |
| P16 | T4 | P16-T4 | Quality Bar gate registry | backend | courses/qa | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T5 | One publish decision for all routes | backend | courses | 172 | merged | yes | no | PR 172, via 174 (Lead to confirm, last review: changes) |
| P16 | T4 | P16-T6 | Canon file, seed_knowledge_canon | backend/data | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T7 | QualityStandard fill | data | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T8 | quality_bar_report command | backend | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P18 | T1 | P18-T1 | Bedrock client uses default credential chain | backend | services/ai_service | 101 | merged | yes | no | PR 101, via 174 |
| P18 | T1 | P18-T2 | ai_probe accepts default chain | backend | admin_ai | 102 | merged | yes | no | PR 102, via 174 |
| P18 | T1 | P18-T3 | ai_control permission codes | backend | core permission_catalogue | 102 | merged | yes | no | PR 102, via 174 |
| P18 | T1 | P18-T4 | secret_box MultiFernet helper | backend | ai | 104 | merged | yes | no | PR 104, via 174 |
| P18 | T1 | P18-T5 | Vault models | backend+data | admin_ai | 109 | merged | yes | no | PR 109, via 174 |
| P18 | T1 | P18-T6 | Log scrubber | backend | admin_ai | 109 | merged | yes | no | PR 109, via 174 |
| P18 | T1 | P18-T7 | Step-up service | backend | users, admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T8 | Credential resolver, client cache | backend | admin_ai | 116 | merged | yes | no | PR 116, via 174 |
| P18 | T1 | P18-T9 | Credentials API, write-only and masked | backend | admin_ai | 148 | merged | yes | no | PR 148, via 174 |
| P18 | T1 | P18-T10 | Model discovery per credential | backend | admin_ai | 157 | merged | yes | no | PR 157, via 174 |
| P18 | T1 | P18-T11 | Routing from AITaskRoute | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T12 | Budgets in USD and tokens | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T13 | Kill switches | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T14 | Redis invalidation for rotation | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T15 | /admin/ai-control frontend | frontend | frontend admin | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T16 | Rotation reminders | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |

Task ids follow each plan file. P09 and P11 use the T1-T12 numbering of the shared P09-P11 plan.

### Batch 2 PRs in phases with no plan on main (PR open, not counted in the %)
These PRs are open and in review. The phase plan is not on main, so no planned total exists. Task names are as given by the lead, titles not known here.

| Phase | Task | PR | Status | Note |
|---|---|---|---|---|
| P03 | T1 | 215 | PR open | migration analytics 0002. T2 queued after 215 |
| P12 | T1 | 206 | PR open | T10 queued after 206 |
| P12 | T2+T12 | 213 | PR open | |
| P12 | T4 | 204 | PR open | |
| P12 | T5+T6 | 210 | PR open | migration core 0005. T7 and T11 queued after 210 |
| P12 | T9 | 205 | PR open | |
| P14 | T1 | 214 | PR open | migration practice 0004. T2 queued after 214 |
| P14 | T3 | 211 | PR open | |

### Phases with a plan not yet on main (no task rows until the plan merges)
| Phase | Track | Plan | PR | Status |
|---|---|---|---|---|
| P03 | T7 | slice 1 plan | - | in progress |
| P05 | T6 | slice 1 plan | 182 | plan PR open |
| P12 | - | slice 1 plan | 183 | plan PR open |
| P13A | T3 | slice 1 plan (17 pricing inputs for the owner) | 185 | plan PR open |
| P13C | T3 | slice 1 plan | - | in progress |
| P14 | T6 | slice 1 plan | 184 | plan PR open |
| P17 | T5 | slice 1 plan | - | in progress |
| P18-full | T1 | go-live plan | - | in progress |

### Release 1.1 and fixes outside the plan tables (not counted in the %)
| PR | Title | Status | Note |
|---|---|---|---|
| 201 | Leaderboard privacy | in review | release 1.1, migration users 0012 |
| 200 | Hint level set by the server | in review | release 1.1 |
| 198 | Practice graded on the server | in review | release 1.1 |
| 212 | django.request logging fix | PR open, in review | batch 2 |

### Unmapped (no planned slice-1 task, not counted in the %)
Were "in release 1", now merged to main with PR 174 (`0a8638c`). Lead to confirm.
| PR | Title | Note |
|---|---|---|
| 126 | fix(ai_workspace): strip server-only card keys before chat and hint prompts | REMAINING P2 item |
| 128 | fix(cards): lows of PRs 123 and 126 | review fixes |
| 131 | feat(p06): owner approval thresholds, seed_approval_policies | follow-up to P06-T7 |
| 135 | feat(p18): multi-provider AI vault (ADR-P18-005) | not in the P18 plan table |
| 178, 179, 180, 181 | not in the input files | Lead to fill in title and task |

Merged to main, no task (docs, plans, ADRs, hotfixes): 127 (health hotfix), 152 (backup drill), 133, 175, 176, 177 (plans), 89, 94, 88, 124, 114, 129, 130, 132, 153, 154, 117, 112, 115, 122, 125, 145, 163, 97, and 174 (release 1 itself).
Merged to main before the pack (not part of P00-P18): PRs 20 to 87 as listed in `MERGED_PRS.tsv`. Their live status was not checked; `5f1493c` is the last known deploy.

Open PRs outside release 1: 182, 183, 184, 185 (plan PRs), the batch 2 PRs above (196 to 199, 202 to 215), and 198, 200, 201 (release 1.1).

### Other open work (not packages)
See `docs/closeout/REMAINING.md` for the follow-up rows: P1 items include the legacy answer-key leak (PR 123 is merged with 174), TOTP key encryption (after PR 104), the gates before `ADMIN_MFA_REQUIRED`, disk space, and npm audit triage.
