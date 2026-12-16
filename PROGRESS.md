# E-USAM PROGRESS: verified handover (refreshed 2026-12-17; PR map and CI states for 432 to 447 from chat-3/accept_eval, 2026-12-16 morning; PRs 448 to 463 from the Lead's brief of 2026-12-16)

## 0. Refresh 2026-12-17 (per Lead/supervisor, not re-checked on GitHub)

- **Merged to main:** PR 432 (RG1 part 1, 13 rows), PR 467 (WT-01 sitemap), PR 468 (RG0 dark 404, WT-03). Main is `87766c77`. **RG0 is complete on main.**
- **Not deployed.** Live is still r15 `29d17ac`. The r16 tag `release-20261215-16` (`925afb88`) waits for the owner.
- **Open PRs, all non-draft:** 433 to 466 and 469 to 489. New since the last update: 473 WT-09, 474 WT-04, 475 WT-28, 476 WT-12, 477 WT-08, 478 WT-02a, 479 WT-07, 480 WT-15, 481 WT-05a, 482 WT-17, 483 WT-16, 484 WT-06, 485 REG-3, 486 WT-05b, 487 WT-18a, 488 cron settings fix, 489 SEO on 5 account pages. PRs 464 to 466, 469 to 472, 488 and 489 are not matched to any of the 256 rows here (no row id was given), so they change no count.
- **Release groups:** RG2 = main after PR 465. RG3 = 466, 469 to 479, 489. RG4 = 480 to 488. Deploy sheets: RG2 fix-4, RG3 fix-3, RG4 fix-5; all SHA pending.
- **Built, no PR yet:** WT-14 live regions (head `d9a1047c`, built and reviewed). In fix/review: WT-40 motion switch, WT-02b nginx bot routing. All three are counted PARTIAL.
- **New finding:** the 8 CRONJOBS in settings are most likely never installed on the live host. A cron-install step is a later item after PR 488.
- **Counts now (from the Status cells of section 6): DONE 15, PARTIAL 68, NOT STARTED 162, BLOCKED 11, total 256.** The old counts (0 / 65 / 180 / 11) in the next section are from 2026-12-16 and are kept as history. Rule used: Done = merged to main + tests + checked; DONE rows are "merged, not deployed". An open PR is PARTIAL.
- PR 432 is merged, so the 13 rows tagged "PR 432" in the older text below are now DONE. Older text in sections 1 and 7 still says "open" for PRs 432, 467 and 468; section 6 is the current truth.

This file replaces the earlier progress file. Every status below was matched to git on this host (`git -C /home/ec2-user/projects/E_USAMM`, ref `origin/main` = `925afb88c28ab41ac553c7f2c9e8c28626c36b6c`). Nothing was fetched, pushed, merged, deployed or run on a server. Tests are quoted from build reports and were NOT re-run by the writer. The local `origin/*` refs were not refreshed. PR numbers, heads and CI states are copied from chat-3/accept_eval (all 15 PRs, 432 to 447 except 433, are now GREEN 3/3 after the 8 red ones were fixed); the writer did not read GitHub. All 15 are open and none is merged. PR 433 is docs at `69f7d1a8` with no checks.

## 1. Morning summary

- **CI update:** the 8 red PRs (435 to 441 and 443) were fixed and are now GREEN 3/3 with new heads. All 15 code PRs are green, open and NOT merged. Nothing is deployed from them.
- **Live now:** release 15, `29d17ac2` (supervisor statement, not checked from here). Release 16 (`release-20261215-16`, `925afb88`, PR 431) is on `main` but NOT live. The owner run rolled back to r15. The fixed sheet (r16 fix-3) waits for your retry. See `DEPLOY.md` section 1.
- **Evening update (wave 2 and Arabic admin):** 15 more rows are built and each has an open PR, none merged: WG-2 to WG-7 (PRs 449 to 454), G1k (PR 448), AR7a, AR7b, AR7c (PRs 456, 457, 455), AR8 with AR8b (PRs 458, 459) and AR9a to AR9d (PRs 460 to 463). The Arabic admin pages AR7, AR8 and AR9 are all built and reviewed with lows parked. A time-zone audit (`ar-tz-audit.md`) found 11 pages that had moved to Cairo time. The fix reports (`ar8-tzfix.md`, `ar9a-tzfix.md`, `ar9b-tzfix.md`, `ar9c-tzfix.md`, `ar9d-fix1.md`) restored browser-time dates; the PR heads below include them (from the Lead's brief; the writer did not re-check the code). All Arabic text is an AI draft and needs your review (section 4). D2 is in progress locally and is not counted. CI for PRs 448 to 463 was not read by the writer.
- **Done: 0 of 256.** Rule: Done = merged to main AND tests pass AND checked. No task meets it. Nothing is merged, so 0 is expected.
- **Built: 64 code + 1 report = 65 partial of 256 = 25.4%; code only 64 of 256 = 25.0%.** **Remaining: 191 of 256 = 74.6%** (180 not started = 70.3%, plus 11 blocked on you = 4.3%). The counts were taken from the Status cells of section 6 with grep after this edit (earlier file: 50 / 195 / 11).
- **Counting rule:** Built = every PARTIAL row. Per the report list, 49 of the 50 have code committed on a branch and a build report. Some reports name no test count (E5, WT-01, WT-03), and test counts were read from the first part of each report only (section 9). The 50th, WT-VAL-0, is a report only (nothing in the repo); it is counted PARTIAL, so Built without it is 49 of 256 = 19.1%. An empty branch counts as Not started (`feat-g1k-card-blocks`). "Built" is never "Done": partial is not done. Percent = count / 256 (the 256 PR items of `PACK-BUILD-ADR.md`).

| Status | Count | Share of 256 |
|---|---|---|
| DONE (merged + tests pass + checked) | 15 | 5.9% |
| PARTIAL (built, stage in the row) | 68 | 26.6% |
| NOT STARTED | 162 | 63.3% |
| BLOCKED (needs you) | 11 | 4.3% |
| Total | 256 | 100% |

(Table refreshed 2026-12-17. The bullets above it and the stage table below it are the 2026-12-16 text: 0 / 65 / 180 / 11.)

Where the 65 PARTIAL tasks sit (exact stage). The first 7 rows add to 50; the last row is the 15 new rows:

| Stage | Tasks | Count |
|---|---|---|
| In open PR 432 (head `2966be85`), checks GREEN (chat-3), not merged | J01, REG-1, WIRE-AUDIT, AR1, AR2, AR3, AR4, AR5, B3, E1, E2, AR12a, J03 | 13 |
| In open PR 434 (head `ffa81cc8`), checks GREEN (chat-3), not merged | C2, C4a, C4b, C4c, D5, J04a, J08a, J06, J10, AR6a, AR6b, J07a, B1a, CLOSE-1 | 14 |
| Own open PR, checks GREEN (chat-3): 442, 444, 445, 446, 447 | J13a, J04b, J07b, G1a, G1j | 5 |
| Own open PR, checks GREEN 3/3 (chat-3/accept_eval; fixed from red): 435, 436, 437, 438, 439, 440, 441, 443 | E4, G2, G4, J05, I1a, I1b, I1c, J15, H1, E3 | 10 |
| Commit inside PR 439 branch; its own branch was skipped by chat-3 (head already contained), so no branch of that name on GitHub | REG-2 | 1 |
| Branch pushed to GitHub by chat-3 (live result), no PR opened, not merged, CI not run | B1b, B1c, C9, E5, WT-01, WT-03 | 6 |
| Report only, nothing in repo | WT-VAL-0 | 1 |
| Own open PR 448 to 463, built and judged, CI not read, not merged | G1k (448); WG-2 (449), WG-3 (450), WG-4 (451), WG-5 (452), WG-6 (453), WG-7 (454); AR7c (455), AR7a (456), AR7b (457); AR8 (458, with AR8b 459); AR9a (460), AR9b (461), AR9c (462), AR9d (463) | 15 |

PR map (chat-3/accept_eval, GREEN 3/3 for 432 and 434 to 447; branch and head matched to the local refs; all open, none merged, all mergeable):

| PR | Branch | Head | CI (chat-3) | Tasks |
|---|---|---|---|---|
| 432 | eusam/release-rg1-batch | `2966be85` | GREEN | 13 tasks above |
| 433 | eusam/docs-progress-20261215 | `69f7d1a8` | docs only, no checks | this docs branch (remote head; local has newer commits not on GitHub) |
| 434 | eusam/release-rg1b-batch | `ffa81cc8` | GREEN | 14 tasks above |
| 435 | eusam/feat-e4-room-points | `fcb0b2ad` | GREEN | E4 |
| 436 | eusam/feat-g2-card-ai-judge | `ba489a03` | GREEN | G2 |
| 437 | eusam/feat-g4-domain-packs | `4547f0a8` | GREEN | G4 |
| 438 | eusam/feat-j05-doer-kpi | `af961847` | GREEN | J05 |
| 439 | eusam/feat-i1-agent-plans | `63a8384f` | GREEN | I1a, I1b, I1c (REG-2 commit inside) |
| 440 | eusam/feat-j15-experiments | `d59a27ed` | GREEN | J15 |
| 441 | eusam/feat-h1-content-checks | `e74368f1` | GREEN | H1 |
| 442 | eusam/feat-j13a-lia-import | `041a18e6` | GREEN | J13a |
| 443 | eusam/feat-e3-offline-bundle | `0db54b55` | GREEN | E3 |
| 444 | eusam/feat-j04b-hints-ui | `4674809c` | GREEN | J04b |
| 445 | eusam/feat-j07b-sim-a11y | `7b66224d` | GREEN | J07b |
| 446 | eusam/feat-g1a-card-blocks | `43bbe291` | GREEN | G1a |
| 447 | eusam/feat-g1j-card-blocks | `86efd55c` | GREEN | G1j |
| 448 | eusam/feat-g1k-card-blocks | `4ce81cb8` (commit read from g1k-review.md) | not read | G1k |
| 449 | not recorded | not given | not read | WG-2 |
| 450 | not recorded | not given | not read | WG-3 |
| 451 | not recorded | not given | not read | WG-4 |
| 452 | eusam/feat-wg5-campaigns | `74279dcc` | not read | WG-5 |
| 453 | eusam/feat-wg6-funnels | `3b0ee577` | not read | WG-6 |
| 454 | eusam/feat-wg7-cohort-tabs | `e112bd9f` | not read | WG-7 |
| 455 | eusam/feat-ar7-admin-arabic | `e860df9e` | not read | AR7c |
| 456 | eusam/feat-ar7a-admin-arabic | `5e016da9` | not read | AR7a |
| 457 | eusam/feat-ar7b-admin-arabic | `ddf72b0e` | not read | AR7b |
| 458 | eusam/feat-ar8-admin-arabic | `b4076383` | not read | AR8 |
| 459 | eusam/feat-ar8b-admin-arabic | `ccdc286a` | not read | AR8b (second half of the AR8 row) |
| 460 | eusam/feat-ar9-admin-arabic | `8728e4fe` | not read | AR9a |
| 461 | eusam/feat-ar9b-admin-arabic | `05214e81` | not read | AR9b |
| 462 | eusam/feat-ar9c-admin-arabic | `3ce7a99b` | not read | AR9c |
| 463 | eusam/feat-ar9d-admin-arabic | `15afd60c` | not read | AR9d |

Rows 448 to 463 come from the Lead's brief of 2026-12-16 (heads as given). Branch names for 449 to 451 were not in the reports the writer read. Rows 455 to 463 use the branch names of the build reports; they were not matched to GitHub.

How the PR numbers were matched: by branch name and head sha against the local refs (heads of 435 to 441 and 443 are the new heads from chat-3; the local refs for those are stale). "GREEN" is chat-3/accept_eval's word; the writer did not open a CI run. All PRs are green and open; none is merged.

What changed since the last file (11:50): G1a, G1j, J04b and J07b are built and tested (reports at 12:01 to 12:44); E3 and J13a have fix-1 commits; B1a, CLOSE-1 and the other RG1b items are now inside PR 434 (the old file said local). REG-1b (WT flags registry, `eusam/chore-reg1b-wt-flags` `671a3b0c`) is built but is not one of the 256 rows.

Nothing outside the 256 rows is counted.

## 2. What is missing, why, and what each needs

| Group | Not started | Why not built | What it needs |
|---|---|---|---|
| Registry and close (REG-3..5, CLOSE-2..5) | 7 | Each closes a wave that has not merged | The wave merged first |
| Programs (B2, B4, B6, B7, B8a, B8b, B9, B10) | 8 | Wave 2 to 6; depend on B1a..c and B3 merged | PR 432 and PR 434 merged |
| Learner ops and email (C1, C3, C5a, C5b, C6, C7, C8, C10) | 8 | Depend on C4 chain (PR 434) and S0 checks | PR 434 merged. Mail send needs SES production (OA-01, OA-02) |
| Admin commerce (D1, D2, D3, D4, D6, D7) | 6 | D2, D3 need an S0 duplicate check first | PR 434; AR5 from PR 432 |
| Live decks (E6) | 1 | After E1 to E4 merge | PR 432 |
| Wiring (WG-1, OPS-ASGI, C5a-dep) | 3 | WG-2 to WG-7 are now built (PRs 449 to 454); OPS-ASGI is a Lead PR | Backends merged. OPS-ASGI also needs OA-36 |
| Card richness (G1b..G1i, G3, G5..G9) | 14 | Wave 2 to 6 | G1a, G1j, G2 merged first |
| Simulations v3 (H2..H5, H4b, H7, H8, H9a..k, H10) | 19 | Wave 3 to 6 | H1 merged; exemplars need owner review of content |
| Admin AI Copilot (I2a..I12) | 20 | Depend on I1 (not merged) | I1 merged; high-risk tools need 3 judges |
| P27 learning science (J02, J08b, J08c, J09, J11, J12, J13b, J14, J16..J20) | 13 | Depend on J01, J03, J05 merged | PR 432 and PR 434 merged |
| Arabic admin (AR10a..AR12b except built) | 9 | AR7 to AR9 are now built (PRs 455 to 463); the rest are wave 3 and 4 | PR 432 merged (loader, parity test) |
| Website WT | 72 | Waves 1 to 6; 3 of 82 are built | Registry REG-1 merged; WT-DOCS follow the code |

Why most is not built: one heavy test run fits on this host at a time (memory and disk: root disk about 3 GB free at 11:50, OA-04), every built item needs judges and a CI run on a fresh base, and no merge is allowed tonight, so stacked work cannot start from merged code. Items marked BLOCKED need an owner decision (section 4).

## 3. Blocked (11): what each needs

| Task | Needs |
|---|---|
| E7, E8, H6 | OA-36: approval for Channels and ASGI (live class over WebSocket) |
| WT-32, WT-36a, WT-44a | OA-WT9: licence read and OK for `@axe-core/playwright`, `web-vitals`, `pywebpush` |
| WT-44a, WT-44b | OA-WT3: VAPID key names and opt-in wording |
| WT-52a, WT-52b | OA-WT10: a staging environment |
| WT-54 | OA-WT6: sound assets and licence |
| AR13 | OA-AR10: you read the AI-written Arabic admin help and approve it |

Specs under `docs/kiro-pack/`: there is no `tasks.md` and no `.kiro/specs` folder (find over the worktree returned none). The task list is the 256 rows of `PACK-BUILD-ADR.md` plus the P19..P26 "next" specs. P00 to P18 task status was not re-audited (the older sync report counts 159 of 306 older tasks merged by code presence, 52%, not by tests; UNVERIFIED).

## 4. Needs from me

No secret values here. Never paste values in chat.

| Id | What | What to give |
|---|---|---|
| r16 retry | Paste the fixed r16 sheet again | `DEPLOY.md` section 1, parts 01 to 06, R, R2, 09 to 16 |
| Account usage limit | The AI account usage limit stopped or slowed the helper chats (from the handover order; not verified by the writer) | Raise the limit or tell the Lead when it resets |
| Trust mode | Shell approval cards stall helpers because nobody clicks them (from the handover order) | Turn on Trust mode for the workers, or confirm they stay read-only |
| OA-01 | SES Easy DKIM for `usamif.com` | Create the identity in AWS SES (eu-north-1), add the 3 CNAME records in Hostinger DNS, say when it shows Successful |
| OA-02 | SES production access | Request it in SES. Then `SES_PRODUCTION_READY=yes`. No mail flag before this |
| OA-03, OA-33 | Rotate leaked keys (AWS key ids ending `7LON`, `JKLB`, `SECRET_KEY`, Postgres password) | New key in IAM; type it only at a hidden server prompt. Old key inactive only after a PASS |
| OA-04 | Root disk almost full | Snapshot, resize in EC2, then grow the filesystem on the host. Say done |
| OA-05 | 5 test accounts: Free, Plus, Pro, Org, Super Admin | Names `E2E_FREE_EMAIL`, `E2E_FREE_PASSWORD` and the same for PLUS, PRO, ORG, ADMIN in the server env file |
| OA-06, OA-WT10 | Staging host decision and cost | Pick the option; the doc recommends a small new EC2 (about 30 to 40 USD/month) |
| OA-36 | Channels and ASGI | Approve or decline (blocks E7, E8, H6) |
| OA-WT9, OA-WT3, OA-WT6 | Licence read, VAPID names, sound assets | See section 3 |
| OA-AR10 | Read the AI-written Arabic admin help (marked `draft_ai`) | Approve or change each string. Unblocks AR13 |
| Arabic draft review (AR7 to AR9) | All Arabic text in these side files is an AI draft (each has a `draft_ai` marker). Paths are under `frontend/src/i18n/modules/` in each branch: `ar7a.ar.json` (PR 456), `ar7b.ar.json` (PR 457), `ar7c.ar.json` (PR 455), `ar8.ar.json` (PR 458), `ar8b.ar.json` (PR 459), `ar9.ar.json` (PR 460), `ar9b.ar.json` (PR 461), `ar9c.ar.json` (PR 462), `ar9d.ar.json` (PR 463) | Read each file and approve or change the words. Nothing is live, so no rush before merge, but read before the Arabic gate goes to fail (AR13) |
| G4 review | 11 draft domain packs, Arabic is machine-drafted | Read and approve before any pack goes live |
| E5 font | DejaVu font on the host for the Arabic PDF | Install the font package or give the path |
| Other owner questions | OA-08 (enrol 3 staff in MFA first), OA-15 (payments to live), P27 questions 3, 5, 9, 10, 11 (defaults taken, section 5) | Confirm or change |

## 5. Decisions I made (defaults taken; owner may change)

| Decision | Reason |
|---|---|
| Status uses only DONE / PARTIAL / NOT STARTED / BLOCKED; PARTIAL always names the stage | Owner handover order. Partial is never counted as done |
| No task is DONE | Owner rule: no merges tonight; nothing is merged |
| An empty branch (`feat-g1k-card-blocks`, same commit as G1j) counts as NOT STARTED | It has no commit of its own |
| "On GitHub" is read from local `origin/*` refs only | No network allowed. May be stale |
| PR numbers 431 to 447 come from chat-3's live map (chat-3/accept_eval), matched to branches by name and head sha | No `gh` or network access here; chat-3 map not re-read from GitHub |
| DEPLOY.md: only the reviewed r16 sheet is copied; later releases stay PENDING with no sha | A sheet with a PENDING line refuses to run |
| P27 Q3: review limit 10 per day free, 30 per day paid; Q9 licences CC BY and CC0 only; Q10 paid only; Q11 serve H5P at `/h5p-content/` from the same site | Defaults in `P27-PLAN.md`; one registry row each to change |
| axe-core instead of vitest-axe (J07a); lone `<` and `>` kept in the LiaScript parser (J10) | Reviewer decisions |
| Session AI in the program builder runs only on a human-approved outline (B1b); unknown model price shows "unknown", not 0 (B1c) | Lead decisions |
| E5 uses its own Arabic shaping (no new package) | Avoids a new licence read; needs the DejaVu font |
| Release order r16, RG1 part 1 (PR 432), RG0, RG1 part 2 (PR 434) | RG0 changes nginx, so it goes after the DB-light PR 432 |
| `WT_DARK_404_ENABLED` OFF; `kb.url_fetch`, `CARD_QUALITY_BLOCKING`, `PROGRAMS_CERT_RULES_ENABLED`, `LIVE_REALTIME_ENABLED` stay OFF | No review, owner call, or no approval (OA-36) |
| `users 0019` has `db_default=False` | r16 code can still insert profiles after a rollback |
| Deploy only by owner-run paste sheets | No `deploy.yml`, no workflow scope |
| Admin dates stay in browser time on AR8 and AR9 pages; AR9d dates too | The time-zone audit found Cairo time was an unannounced change. Fixes restored the old formatter page by page. One choice for all admin pages (keep Cairo, per `formatAdmin.ts`) is still open: default taken, owner may change |
| G1k counts as built (PR 448) | It now has its own commit `4ce81cb8` and an APPROVE in `g1k-review.md` |
| AR8b has no row of its own; it is counted inside the AR8 row | The 256 rows have one AR8 line (ADR line 331) |

## 6. Every task (256 rows)

Status words: DONE, PARTIAL (with the exact stage), NOT STARTED, BLOCKED. "Pushed to GitHub?" = the PR number, or the branch state. Tests are quoted from build reports (not re-run). Item ids and wave order come from `PACK-BUILD-ADR.md`.

### REG and CLOSE (10)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| REG-1 W1 registry (flags, entitlement keys, permission codes) | DONE: merged to main in PR 432, not deployed | eusam/chore-reg1-w1-registry 65e4f1fc | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | reg1-build.md |
| REG-2 W2 registry | PARTIAL: commit inside open PR 439 (checks GREEN, chat-3), not merged | eusam/chore-reg2-w2-registry f7fcb63d | inside PR 439 (branch eusam/feat-i1-agent-plans, head 63a8384f). Its own branch was skipped by chat-3 (head already contained in PR 439), so it has no branch or PR of its own | reg2-build.md |
| REG-3 W3 registry (cron lines C8, D3) | PARTIAL: in open PR 485, not merged | head not given | PR 485 (per Lead/supervisor; CI not read) | W3 start |
| REG-4 W4 registry | NOT STARTED | - | no | W4 start |
| REG-5 W5 registry (+WT-53..55 keys) | NOT STARTED | - | no | W5 start |
| CLOSE-1 Wave 1 route recount, help keys | PARTIAL: in open PR 434 (RG1b), not merged | eusam/release-rg1b-batch 554f2e5d | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | close1-build.md |
| CLOSE-2 Wave 2 close | NOT STARTED | - | no | After W2 |
| CLOSE-3 Wave 3 close | NOT STARTED | - | no | After W3 |
| CLOSE-4 Wave 4 close | NOT STARTED | - | no | After W4 |
| CLOSE-5 Wave 5 close | NOT STARTED | - | no | After W5 |

### Phase B, programs (12)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| B1a Program builder: brief and outline | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-b1a-program-builder b9cca130 | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | programs 0020; judge verdict not seen (log only); fix report b1a-fix1.md. Real Postgres lock and real model not tested |
| B1b Builder per-session job, fix queue | PARTIAL: branch on GitHub (pushed by chat-3), no PR, not merged | eusam/feat-b1b-builder-sessions 6f05da24 | branch on GitHub (pushed by chat-3, same head), no PR opened; no CI result | judge verdict not seen (log only) |
| B1c Builder price band, cost log | PARTIAL: branch on GitHub (pushed by chat-3), no PR, not merged | eusam/feat-b1c-builder-pricing 2f646d2e | branch on GitHub (pushed by chat-3, same head), no PR opened; no CI result | judge verdict not seen (log only). Unknown model price shows unknown, not 0 |
| B2 Builder wizard UI | NOT STARTED | - | no | W3, after B1a-c |
| B3 Cohort admin page, 9 tab shells | DONE: merged to main in PR 432, not deployed | eusam/feat-b3-cohort-admin-shells 385e0a57 | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | b3-build.md |
| B4 Register button, roster tab | NOT STARTED | - | no | W3, after B3, WG-7, WG-4 |
| B6 Owner overview, sponsor aggregate | NOT STARTED | - | no | W3, after B4 |
| B7 Manual instructor/venue costs, cost page | NOT STARTED | - | no | W4, after B1c, B8a |
| B8a Sponsor CRM and proposals backend | NOT STARTED | - | no | W3, after B1a |
| B8b Sponsor/proposal page | NOT STARTED | - | no | W4, after B8a |
| B9 Pilot script | NOT STARTED | - | no | W6 |
| B10 Playwright 7 roles, GATE-S3..S7 screenshots | NOT STARTED | - | no | W6 |

### Phase C, learner ops and email (13)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| C1 Learner 360 page | NOT STARTED | - | no | W5, after C3, D2, J12 |
| C2 Segments, funnels, heatmap backend | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-c2-segments-funnels e80374d1 | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | judge verdict not seen (log only); fix report c2-fix1.md. Small-count privacy rule NOT built; flag must stay OFF |
| C3 Timeline entries | NOT STARTED | - | no | W4, after C4a, C8 |
| C4a Campaign models (notifications 0008) | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-c4a-campaign-models 9857fc1b | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | notifications 0008; c4a-build.md |
| C4b Campaign engine | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-c4b-campaign-engine b170e202 | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | c4b-build.md |
| C4c Campaign send path | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-c4c-campaign-send-path 17d5cd79 | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | c4c-build.md, c4-fix1.md. Mail stays OFF until SES production |
| C5a Inbox fetch, link, strip quotes | NOT STARTED | - | no | W2, after C4c, C5a-dep |
| C5b Inbox classify and AI draft | NOT STARTED | - | no | W3, after C5a |
| C6 Inbox page (extends AdminInbox) | NOT STARTED | - | no | W4, after C5b, AR9c |
| C7 Approval Center UI | NOT STARTED | - | no | W3, after AR9c |
| C8 Pause and daily digest | NOT STARTED | - | no | W3 S0 first |
| C9 Feedback via outbox | PARTIAL: branch on GitHub (pushed by chat-3), no PR, not merged | eusam/feat-c9-feedback-outbox 536481df | branch on GitHub (pushed by chat-3, same head), no PR opened; no CI result | judge verdict not seen (log only). Mail: SES production first |
| C10 Assessments page | NOT STARTED | - | no | W4, after C9, WG-1 |

### Phase D, admin commerce (7)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| D1 Mount people import in course and campaign pages | NOT STARTED | - | no | W3 |
| D2 AdminUsers filters and UI | NOT STARTED | - | no | W2 S0 first, after AR5. In progress locally (per Lead); no commit or report seen, so not counted as built |
| D3 Scheduled sends, prospect sequence | NOT STARTED | - | no | W5 S0 first |
| D4 Calendar page | NOT STARTED | - | no | W5, after D3 |
| D5 Partner attribution (payments 0018) | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-d5-partner-attribution 6a8d94d0 | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | payments 0018; d5-fix1.md: 16 tests pass (report) |
| D6 New-order sale schedule, renewal notice | NOT STARTED | - | no | W4, after AR9d, D5 |
| D7 Second approval for price changes | NOT STARTED | - | no | W5, after D6 |

### Phase E, live decks (8)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| E1 Program deck settings (decks 0005) | DONE: merged to main in PR 432, not deployed | eusam/feat-e1-program-deck-settings 6339ecce | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | decks 0005; e1-build.md |
| E2 Deck grammar validator, Quality Bar hook | DONE: merged to main in PR 432, not deployed | eusam/feat-e2-deck-grammar 6323c6d9 | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | e2-build.md; no caller of run_quality_bar yet |
| E3 Offline bundle | PARTIAL: in open PR 443 (checks GREEN, chat-3), not merged | eusam/feat-e3-offline-bundle 0db54b55 | PR 443 (branch eusam/feat-e3-offline-bundle, head 0db54b55), checks GREEN (chat-3) | E3-build.md, E3-fix-1.md: 13 vitest pass (report). Build flag VITE_DECK_OFFLINE default OFF. No judge verdict file found |
| E4 Room points and tracking feed | PARTIAL: in open PR 435 (checks GREEN, chat-3), not merged | eusam/feat-e4-room-points fcb0b2ad | PR 435 (branch eusam/feat-e4-room-points, head fcb0b2ad), checks GREEN (chat-3) | judge verdict not seen (log only). E4-fix-1.md: 227 tests (report). Exit-ticket feed NOT built |
| E5 PDF handout | PARTIAL: branch on GitHub (pushed by chat-3), no PR, not merged | eusam/feat-e5-pdf-handout 3e005641 | branch on GitHub (pushed by chat-3, same head), no PR opened; no CI result | Approval not seen in a file. Needs DejaVu font on the host |
| E6 Admin deck list | NOT STARTED | - | no | W3 |
| E7 Live monitor and report | BLOCKED | - | no | Needs owner: needs GATE-ASGI / OA-36 |
| E8 Load test and Playwright | BLOCKED | - | no | Needs owner: needs GATE-ASGI / OA-36 |

### Wiring gaps and ops (10)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| WIRE-AUDIT List merged backend with no UI | DONE: merged to main in PR 432, not deployed | eusam/docs-wire-audit 503683f5 | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | wire-audit-build.md |
| WG-1 Grader queue page | NOT STARTED | - | no | W3 |
| WG-2 Segments page | PARTIAL: in open PR 449, not merged | branch name not recorded here | PR 449 (head not given to the writer); CI not read | wg2-engineering.md: MERGE-WITH-LOWS (judge read only, tests not re-run). Lows parked (section 8b) |
| WG-3 Automations page | PARTIAL: in open PR 450, not merged | branch name not recorded here | PR 450 (head not given to the writer); CI not read | wg3-engineering.md: MERGE-WITH-LOWS. Lows parked (section 8b) |
| WG-4 People-import pages (`/admin/people-import`) | PARTIAL: in open PR 451, not merged | branch name not recorded here | PR 451 (head not given to the writer); CI not read | wg4-engineering.md: MERGE-WITH-LOWS. Lows parked (section 8b) |
| WG-5 Campaign page | PARTIAL: in open PR 452, not merged | eusam/feat-wg5-campaigns 74279dcc | PR 452 (head 74279dcc, per Lead); CI not read | wg5-engineering.md, wg5-fix1-delta.md, wg5-admingate-fix.md. Fix 1 applied. Lows parked (section 8b) |
| WG-6 Funnel and heatmap UI | PARTIAL: in open PR 453, not merged | eusam/feat-wg6-funnels 3b0ee577 | PR 453 (head 3b0ee577, per Lead); CI not read | wg6-engineering.md: MERGE-WITH-LOWS; wg6-fix1.md. wg67-merge-74279dcc.md (older head 559fd15e) showed adminGate.test 1 failing (3 G2 hits in AdminFunnels.tsx); the later head was not re-read here |
| WG-7 Cohort tabs wired to endpoints | PARTIAL: in open PR 454, not merged | eusam/feat-wg7-cohort-tabs e112bd9f | PR 454 (head e112bd9f, per Lead); CI not read | wg67-merge-74279dcc.md (older head 8245d207): adminGate.test 1 failing (b3.ar.json line 85 holds placeholders only); AdminCohort.test 35 pass. Later head not re-read here |
| OPS-ASGI nginx WebSocket + systemd ASGI deploy PR | NOT STARTED | - | no | W3 (Lead) |
| C5a-dep `imapclient` dependency PR | NOT STARTED | - | no | W2 |

### Phase G, card richness (19)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| G1a Blocks: metric_panel, toggle_compare, scale_stepper, tradeoff_matrix, layered_zoom, timeline_scrub | PARTIAL: in open PR 446 (checks GREEN, chat-3), not merged | eusam/feat-g1a-card-blocks 43bbe291 | PR 446 (branch eusam/feat-g1a-card-blocks, head 43bbe291), checks GREEN (chat-3) | G1a-build.md. Blocks already existed; added AI templates and tests (10 backend, vitest per block). No judge found |
| G1b Blocks: failure_injector, decision_tree, framework_builder (dagre) | NOT STARTED | - | no | W2, after J08b |
| G1c Blocks: annotated_chart, equation_build (KaTeX) | NOT STARTED | - | no | W2, after G1b |
| G1d Block: code_trace_stepper (Shiki) | NOT STARTED | - | no | W3 |
| G1e Block: terminal_sim (xterm) | NOT STARTED | - | no | W3 |
| G1f Block: network_graph (Cytoscape) | NOT STARTED | - | no | W3 |
| G1g Block: map_layer (MapLibre) | NOT STARTED | - | no | W3 |
| G1h Block: physics_mini (Matter.js) | NOT STARTED | - | no | W3 |
| G1i Block: model_3d (three.js, optional) | NOT STARTED | - | no | W3 |
| G1j Blocks: document_annotate, conversation_sim, persona_card | PARTIAL: in open PR 447 (checks GREEN, chat-3), not merged | eusam/feat-g1j-card-blocks 86efd55c | PR 447 (branch eusam/feat-g1j-card-blocks, head 86efd55c), checks GREEN (chat-3) | G1j-build.md: 18 backend + 42 vitest pass (report). Stacked on G1a |
| G1k Blocks: self_explanation, confidence_slider, source_note, expert_tip, common_mistake | PARTIAL: in open PR 448, not merged | eusam/feat-g1k-card-blocks 4ce81cb8 | PR 448 (per Lead); CI not read | g1k-review.md: APPROVE (change itself), 4 lows parked (section 8b). 27 tests OK in the build report, not re-run. Stacked on G1j (PR 447); the diff base must be 86efd55c |
| G2 AI judge for cards | PARTIAL: in open PR 436 (checks GREEN, chat-3), not merged | eusam/feat-g2-card-ai-judge ba489a03 | PR 436 (branch eusam/feat-g2-card-ai-judge, head ba489a03), checks GREEN (chat-3) | G2-fix-1.md: 75 tests OK (report). Flag OFF; real-model smoke test not done |
| G3 Lesson rule and generator loop | NOT STARTED | - | no | W3, after G2, E2, J05 |
| G4 Domain packs (draft data) | PARTIAL: in open PR 437 (checks GREEN, chat-3), not merged | eusam/feat-g4-domain-packs 4547f0a8 | PR 437 (branch eusam/feat-g4-domain-packs, head 4547f0a8), checks GREEN (chat-3) | G4-build.md: 4 tests OK. 11 draft packs; Arabic machine-drafted, owner must review |
| G5 Exemplars (draft) | NOT STARTED | - | no | W3 |
| G6 Admin patterns page | NOT STARTED | - | no | W4 |
| G7 CI regression test | NOT STARTED | - | no | W4 |
| G8 Diagram styles | NOT STARTED | - | no | W4 |
| G9 Playwright snapshots | NOT STARTED | - | no | W6 |

### Phase H, simulations v3 (21)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| H1 Content checks | PARTIAL: in open PR 441 (checks GREEN, chat-3), not merged | eusam/feat-h1-content-checks e74368f1 | PR 441 (branch eusam/feat-h1-content-checks, head e74368f1), checks GREEN (chat-3) | H1-build.md: 18 tests OK. No caller yet (needs I7) |
| H2 Element kit in briefing | NOT STARTED | - | no | W3 |
| H3 Studio editors, version diff, rollback | NOT STARTED | - | no | W4 |
| H4 Playtest report page | NOT STARTED | - | no | W4 |
| H4b Migration queue view, badge, post-launch checks | NOT STARTED | - | no | W5 |
| H5 Instructor run, teaching note | NOT STARTED | - | no | W3 |
| H6 Teams (real time) | BLOCKED | - | no | Needs owner: needs GATE-ASGI / OA-36 |
| H7 Convert pipeline | NOT STARTED | - | no | W3 |
| H8 Migration job to v3 | NOT STARTED | - | no | W4 |
| H9a Exemplars: marketing | NOT STARTED | - | no | W5 |
| H9b Exemplars: business strategy | NOT STARTED | - | no | W5 |
| H9c Exemplars: data | NOT STARTED | - | no | W5 |
| H9d Exemplars: cybersecurity | NOT STARTED | - | no | W5 |
| H9e Exemplars: product | NOT STARTED | - | no | W5 |
| H9f Exemplars: entrepreneurship | NOT STARTED | - | no | W5 |
| H9g Exemplars: freelancing | NOT STARTED | - | no | W5 |
| H9h Exemplars: design and UX | NOT STARTED | - | no | W5 |
| H9i Exemplars: soft skills, leadership | NOT STARTED | - | no | W5 |
| H9j Exemplars: AI and ML | NOT STARTED | - | no | W5 |
| H9k Exemplars: diverse | NOT STARTED | - | no | W5 |
| H10 Simulation test suite | NOT STARTED | - | no | W6 |

### Phase I, Admin AI Copilot (23)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| I1a Plan model (admin_ai 0019) | PARTIAL: in open PR 439 (checks GREEN, chat-3), not merged | eusam/feat-i1-agent-plans 63a8384f | PR 439 (branch eusam/feat-i1-agent-plans, head 63a8384f), checks GREEN (chat-3) | admin_ai 0019. I1-fix-1.md: api.admin_ai 717 tests OK (report). judge verdict not seen (log only) |
| I1b Plan lifecycle service | PARTIAL: in open PR 439 (checks GREEN, chat-3), not merged | eusam/feat-i1-agent-plans 63a8384f | PR 439 (branch eusam/feat-i1-agent-plans, head 63a8384f), checks GREEN (chat-3) | same branch and head as I1a |
| I1c Approval model, rights intersection | PARTIAL: in open PR 439 (checks GREEN, chat-3), not merged | eusam/feat-i1-agent-plans 63a8384f | PR 439 (branch eusam/feat-i1-agent-plans, head 63a8384f), checks GREEN (chat-3) | same branch and head as I1a |
| I2a Executor | NOT STARTED | - | no | W3, after J14 |
| I2b Undo | NOT STARTED | - | no | W3 |
| I2c Audit | NOT STARTED | - | no | W3 |
| I3a Read tools: catalogue, analytics, reports | NOT STARTED | - | no | W3 |
| I3b Read tools: KB, pricing, cohorts, flags | NOT STARTED | - | no | W3 |
| I4a Draft tools: course | NOT STARTED | - | no | W4 |
| I4b Draft tools: simulation | NOT STARTED | - | no | W4 |
| I4c Draft tools: program, cohort, decks | NOT STARTED | - | no | W4 |
| I5a High risk: price, promo, bundle | NOT STARTED | - | no | W5 |
| I5b High risk: import | NOT STARTED | - | no | W5 |
| I5c High risk: campaign send | NOT STARTED | - | no | W5 |
| I5d High risk: publish and unpublish | NOT STARTED | - | no | W5 |
| I5e High risk: flags | NOT STARTED | - | no | W5 |
| I6 Copilot write path | NOT STARTED | - | no | W5 |
| I7 Quality gate wrapper | NOT STARTED | - | no | W5 |
| I8 New page `AdminCopilot.tsx` (`/admin/ai`) | NOT STARTED | - | no | W5 |
| I9 Security tests | NOT STARTED | - | no | W6 |
| I10 Per-admin memory, recipes, cost before run | NOT STARTED | - | no | W5 |
| I11 P26 gate (Tester) | NOT STARTED | - | no | W6 |
| I12 AI Control "Copilot" tab, banner, redirect | NOT STARTED | - | no | W5 |

### Phase J, P27 learning-science (25)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| J01 Plumbing: flags, entitlement keys, licences, learner-data registry | DONE: merged to main in PR 432, not deployed | eusam/feat-p27-01-plumbing 7814dfaf | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | Reviewer APPROVE not seen in a file (memory log only). Report p27-01-build.md |
| J02 FSRS review queue backend | NOT STARTED | - | no | W2 |
| J03 BKT core (pure) | DONE: merged to main in PR 432, not deployed | eusam/feat-p27-03-bkt-core a767f29d | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | Reviewer APPROVE not seen in a file (memory log only). Not benchmarked against pyBKT |
| J04a Hints backend (learning 0002) | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-j04a-p27-04a 848836b6 | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | learning 0002; j04a-fix1.md |
| J04b Hints frontend | PARTIAL: in open PR 444 (checks GREEN, chat-3), not merged | eusam/feat-j04b-hints-ui 4674809c | PR 444 (branch eusam/feat-j04b-hints-ui, head 4674809c), checks GREEN (chat-3) | J04b-fix-1.md: 36 backend + 19 vitest pass (report). Needs J04a (PR 434) first |
| J05 Doer KPI (gate 12) | PARTIAL: in open PR 438 (checks GREEN, chat-3), not merged | eusam/feat-j05-doer-kpi af961847 | PR 438 (branch eusam/feat-j05-doer-kpi, head af961847), checks GREEN (chat-3) | admin_ai 0018. J05-fix-1.md: 24 + 39 tests OK. Full suites and lint not run |
| J06 Masar tutor pedagogy | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-j06-p27-06 d7d64e28 | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | j06-build.md: no real-model run yet |
| J07a A11y kit (axe) | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-j07a-a11y-kit 05f49e98 | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | j07a-build.md; axe-core is a dev package |
| J07b A11y for simulation visuals | PARTIAL: in open PR 445 (checks GREEN, chat-3), not merged | eusam/feat-j07b-sim-a11y 7b66224d | PR 445 (branch eusam/feat-j07b-sim-a11y, head 7b66224d), checks GREEN (chat-3) | J07b-fix-1.md: 29 vitest pass (report). Needs J07a (PR 434) first |
| J08a H5P model, upload, approve | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-j08a-p27-08a 1e857e9c | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | courses 0129; j08a-fix1.md: 43 tests pass (report) |
| J08b H5P player, sandbox, nginx, CSP | NOT STARTED | - | no | W2 |
| J08c `h5p_embed` block, xAPI | NOT STARTED | - | no | W4 |
| J09 `ink_story` block | NOT STARTED | - | no | W5 |
| J10 LiaScript parser | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-j10-p27-10 2050bd61 | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | j10-fix2.md: 38 tests pass (report) |
| J11 Today's review UI | NOT STARTED | - | no | W3 |
| J12 BKT persistence, nightly fit | NOT STARTED | - | no | W3 |
| J13a LiaScript import backend (knowledge 0015) | PARTIAL: in open PR 442 (checks GREEN, chat-3), not merged | eusam/feat-j13a-lia-import 041a18e6 | PR 442 (branch eusam/feat-j13a-lia-import, head 041a18e6), checks GREEN (chat-3) | knowledge 0015. J13a-fix-1.md: 32 tests + 449 route tests OK (report). judge verdict not seen; fix-1 delta not found |
| J13b LiaScript import admin UI | NOT STARTED | - | no | W4 |
| J14 Learning gain (proxy) | NOT STARTED | - | no | W3 |
| J15 A/B experiments | PARTIAL: in open PR 440 (checks GREEN, chat-3), not merged | eusam/feat-j15-experiments d59a27ed | PR 440 (branch eusam/feat-j15-experiments, head d59a27ed), checks GREEN (chat-3) | analytics 0006. J15-fix-1.md: 35 tests OK. Admin page not built |
| J16 FSRS pilot prep | NOT STARTED | - | no | W4 |
| J17 Hint pilot content (draft) | NOT STARTED | - | no | W4 |
| J18 Masar golden set and run log | NOT STARTED | - | no | W4 |
| J19 H5P and ink pilot content | NOT STARTED | - | no | W5 |
| J20 QA and release | NOT STARTED | - | no | W6 |

### Arabic admin (26)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| AR1 Gate in report mode, helpers (DirIcon, formatAdmin, Bdi) | DONE: merged to main in PR 432, not deployed | eusam/feat-ar1-admin-i18n-gate 2c285531 | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | ar1-build.md |
| AR2 Side-file loader, parity test, adminHelp | DONE: merged to main in PR 432, not deployed | eusam/feat-ar2-i18n-loader 33340539 | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | ar2-build.md |
| AR3 Per-user admin language (users 0019) | DONE: merged to main in PR 432, not deployed | eusam/feat-ar3-admin-language 2770da7a | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | users 0019; db_default fix bc9ea866 after review; ar3-build.md |
| AR4 Admin shell strings | DONE: merged to main in PR 432, not deployed | eusam/feat-ar4-admin-shell-strings 82770cef | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | Reviewer APPROVE not seen in a file (memory log only); ar4-build.md |
| AR5 Fix 44 admin baseline keys | DONE: merged to main in PR 432, not deployed | eusam/fix-ar5-admin-baseline-keys 9e15cdaf | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | ar5-build.md |
| AR6a Courses, Certificates pages in Arabic | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-ar6a-admin-arabic 71af0ffe | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | ar6a-build.md |
| AR6b Notifications, Bundles pages in Arabic | PARTIAL: in open PR 434 (RG1b), not merged | eusam/feat-ar6b-admin-arabic 3799a913 | PR 434 (branch eusam/release-rg1b-batch, head ffa81cc8), checks GREEN (chat-3) | ar6b-build.md |
| AR7a ContentStandards, Roadmaps, LearningPaths, LeaderboardAnalytics | PARTIAL: in open PR 456, not merged | eusam/feat-ar7a-admin-arabic 5e016da9 | PR 456 (head 5e016da9, per Lead); CI not read | ar7a-build.md: 27 i18n + 5 + 11 vitest pass (report). Arabic is an AI draft |
| AR7b CohortDashboard, PracticeTemplates, Programs | PARTIAL: in open PR 457, not merged | eusam/feat-ar7b-admin-arabic ddf72b0e | PR 457 (head ddf72b0e, per Lead); CI not read | ar7b-build.md: 27 + 5 + 8 + 2 + 2 pass (report). Arabic is an AI draft |
| AR7c Masar, Scenarios, SimulationDaily | PARTIAL: in open PR 455, not merged | eusam/feat-ar7-admin-arabic e860df9e | PR 455 (head e860df9e, per Lead); CI not read | ar7-build.md (older head c43ac3f4); ar7c-merge-ffa81cc8.md. Arabic is an AI draft |
| AR8 Dashboard, Challenges, SimulationGenerator, Knowledge | PARTIAL: in open PR 458 (AR8) and PR 459 (AR8b), not merged | eusam/feat-ar8-admin-arabic b4076383; eusam/feat-ar8b-admin-arabic ccdc286a | PR 458 (head b4076383), PR 459 (head ccdc286a), per Lead; CI not read | ar8-build.md (Challenges, Knowledge page, SimulationGenerator), ar8b-build.md (learner Dashboard, chart, 4 Knowledge panels), ar8-tzfix.md, ar8b-merge-b4076383.md. Arabic is an AI draft. AR8b has no row of its own in the 256; it is the second half of this row |
| AR9a AIControl, Finance, Backup, SystemHealth | PARTIAL: in open PR 460, not merged | eusam/feat-ar9-admin-arabic 8728e4fe | PR 460 (head 8728e4fe, per Lead); CI not read | ar9-build.md (older head c71b1561), ar9a-tzfix.md. Arabic is an AI draft |
| AR9b Integrations, FeatureFlags, Sessions, StaffMFA | PARTIAL: in open PR 461, not merged | eusam/feat-ar9b-admin-arabic 05214e81 | PR 461 (head 05214e81, per Lead); CI not read | ar9b-build.md (older head 8b1a3aac), ar9b-tzfix.md. Arabic is an AI draft |
| AR9c Approvals, Inbox, Mailboxes, LiveNow | PARTIAL: in open PR 462, not merged | eusam/feat-ar9c-admin-arabic 3ce7a99b | PR 462 (head 3ce7a99b, per Lead); CI not read | ar9c-build.md (older head b886dc9c), ar9c-tzfix.md. Arabic is an AI draft |
| AR9d Packages, Pricing, PromoCodes, Audit | PARTIAL: in open PR 463, not merged | eusam/feat-ar9d-admin-arabic 15afd60c | PR 463 (head 15afd60c, per Lead); CI not read | ar9d-build.md (older head 7cc270ca), ar9d-fix1.md (restored browser-time dates). Arabic is an AI draft. No AdminPricing page test |
| AR10a Page and field help, group a | NOT STARTED | - | no | W3 |
| AR10b Page and field help, group b | NOT STARTED | - | no | W3 |
| AR10c Page and field help, group c | NOT STARTED | - | no | W3 |
| AR10d Page and field help, group d | NOT STARTED | - | no | W3 |
| AR11a RTL pass, files 1-7 | NOT STARTED | - | no | W4 |
| AR11b RTL pass, files 8-14 | NOT STARTED | - | no | W4 |
| AR11c RTL pass, files 15-21 | NOT STARTED | - | no | W4 |
| AR11d RTL pass, files 22-28 | NOT STARTED | - | no | W4 |
| AR12a Staff error codes (backend half 1) | DONE: merged to main in PR 432, not deployed | eusam/feat-ar12a-staff-error-codes 3d9a0870 | PR 432 (branch eusam/release-rg1-batch, head 2966be85), checks GREEN (chat-3) | ar12a-build.md |
| AR12b Staff language middleware, `.po` files | NOT STARTED | - | no | W4 |
| AR13 Flip Arabic gate to fail | BLOCKED | - | no | Needs owner: OA-AR10 |

### Website transformation WT (68 PRs + 7 docs + 7 validation = 82)

| Task | Status | Branch and head | Pushed to GitHub? (PR) | Notes |
|---|---|---|---|---|
| WT-01 Real `/sitemap.xml` (nginx + view) | DONE: merged to main in PR 467, not deployed | eusam/feat-wt01-sitemap 32ff4667 | PR 467 merged (per Lead/supervisor, not re-checked on GitHub) | wt-01-build.md, wt-01-https-test.md. For RG0 |
| WT-02a SEO shell route (Django) | PARTIAL: in open PR 478, not merged | head not given | PR 478 (per Lead/supervisor; CI not read) | W1, after REG-1 |
| WT-02b Bot routing in nginx | PARTIAL: built, in fix/review, no PR yet | head not given | no PR (per Lead/supervisor) | W1, after WT-01, WT-02a |
| WT-03 Dark-mode 404 readable | DONE: merged to main in PR 468 (RG0 dark 404), not deployed | eusam/fix-wt03-dark-404 3e10db3b | PR 468 merged (per Lead/supervisor, not re-checked on GitHub) | wt-03-build.md. Flag OFF. For RG0 |
| WT-04 Colour tokens and dark values | PARTIAL: in open PR 474, not merged | head not given | PR 474 (per Lead/supervisor; CI not read) | W0 |
| WT-05a Type scale, Arabic line height | PARTIAL: in open PR 481, not merged | head not given | PR 481 (per Lead/supervisor; CI not read) | W1 |
| WT-05b Font swap and preload | PARTIAL: in open PR 486, not merged | head not given | PR 486 (per Lead/supervisor; CI not read) | W1 |
| WT-06 Motion token system | PARTIAL: in open PR 484, not merged | head not given | PR 484 (per Lead/supervisor; CI not read) | W1 |
| WT-07 Lint guard for raw colours | PARTIAL: in open PR 479, not merged | head not given | PR 479 (per Lead/supervisor; CI not read) | W1 |
| WT-08 Share image, icons, manifest | PARTIAL: in open PR 477, not merged | head not given | PR 477 (per Lead/supervisor; CI not read) | W1 |
| WT-09 SEO component fixes, noindex list | PARTIAL: in open PR 473, not merged | head not given | PR 473 (per Lead/supervisor; CI not read) | W1 |
| WT-10 Page titles on learner pages | NOT STARTED | - | no | W3 |
| WT-11 One service-worker rule | NOT STARTED | - | no | W2 |
| WT-12 Accessible names for icon controls | PARTIAL: in open PR 476, not merged | head not given | PR 476 (per Lead/supervisor; CI not read) | W1 |
| WT-13 Nested interactive fix, logical classes | NOT STARTED | - | no | W3 |
| WT-14 Live regions, spinner role | PARTIAL: built and reviewed, no PR yet (local) | head d9a1047c (per Lead) | no PR (per Lead/supervisor) | W3 |
| WT-15 Error boundaries | PARTIAL: in open PR 480, not merged | head not given | PR 480 (per Lead/supervisor; CI not read) | W2 |
| WT-16 Query retry and toast rules | PARTIAL: in open PR 483, not merged | head not given | PR 483 (per Lead/supervisor; CI not read) | W2 |
| WT-17 Button cursor, no-custom-cursor test | PARTIAL: in open PR 482, not merged | head not given | PR 482 (per Lead/supervisor; CI not read) | W1 |
| WT-18a Lazy widgets | PARTIAL: in open PR 487, not merged | head not given | PR 487 (per Lead/supervisor; CI not read) | W2 |
| WT-18b Bundle budget script | NOT STARTED | - | no | W2 |
| WT-18c Fast admin page transitions | NOT STARTED | - | no | W2 |
| WT-19 LazyMotion sweep 1 | NOT STARTED | - | no | W4 |
| WT-20 LazyMotion sweep 2 | NOT STARTED | - | no | W4 |
| WT-21 LazyMotion sweep 3 | NOT STARTED | - | no | W6 |
| WT-22 Save-data setting | NOT STARTED | - | no | W3 |
| WT-23 Route prefetch | NOT STARTED | - | no | W5 |
| WT-24 Streak freeze and repair (gamification 0013) | NOT STARTED | - | no | W3 |
| WT-25a Free preview endpoint | NOT STARTED | - | no | W4 |
| WT-25b Free preview player route | NOT STARTED | - | no | W4 |
| WT-26 Learner notes (learning 0005) | NOT STARTED | - | no | W4 |
| WT-27a Arabic-aware search backend (courses 0130) | NOT STARTED | - | no | W3 |
| WT-27b Search filters UI | NOT STARTED | - | no | W3 |
| WT-28 EmptyState component | PARTIAL: in open PR 475, not merged | head not given | PR 475 (per Lead/supervisor; CI not read) | W1 |
| WT-29 EmptyState on first pages | NOT STARTED | - | no | W4 |
| WT-30 EmptyState on next pages | NOT STARTED | - | no | W5 |
| WT-31a Certificate share image | NOT STARTED | - | no | W4 |
| WT-31b Share and LinkedIn buttons | NOT STARTED | - | no | W4 |
| WT-32 Playwright axe helper | BLOCKED | - | no | Needs owner: OA-WT9 (licence read, chat-3 OK) |
| WT-33 Focus not obscured, target size | NOT STARTED | - | no | W3 |
| WT-34 Drag alternatives | NOT STARTED | - | no | W4 |
| WT-35 Paste and password-manager support | NOT STARTED | - | no | W4 |
| WT-36a Field performance reporter (analytics 0008) | BLOCKED | - | no | Needs owner: OA-WT9 |
| WT-36b Client health admin page | NOT STARTED | - | no | W4, after WT-36a |
| WT-37 Learner command palette actions | NOT STARTED | - | no | W5 |
| WT-38 Player keyboard shortcuts (opt-in) | NOT STARTED | - | no | W5 |
| WT-39 Reading preferences | NOT STARTED | - | no | W4 |
| WT-40 Reduce-motion setting | PARTIAL: built, in fix/review, no PR yet | head not given | no PR (per Lead/supervisor) | W3 |
| WT-41a Placement API (learning 0006) | NOT STARTED | - | no | W5 |
| WT-41b Placement onboarding UI | NOT STARTED | - | no | W5 |
| WT-42 Learner digest (S0-gated) | NOT STARTED | - | no | W5 |
| WT-43 Path graph | NOT STARTED | - | no | W5 |
| WT-44a Push backend (notifications 0013) | BLOCKED | - | no | Needs owner: OA-WT9, OA-WT3 (VAPID names) |
| WT-44b Push service worker and opt-in | BLOCKED | - | no | Needs owner: OA-WT3 |
| WT-45 Saved views (admin_ai 0024) | NOT STARTED | - | no | W5 |
| WT-46a Client error reporter backend (analytics 0009) | NOT STARTED | - | no | W4 |
| WT-46b Client errors admin section | NOT STARTED | - | no | W4 |
| WT-47 Token sweep, area a | NOT STARTED | - | no | W3 |
| WT-48 Token sweep, area b | NOT STARTED | - | no | W5 |
| WT-49 Token sweep, area c | NOT STARTED | - | no | W5 |
| WT-50 RTL fixes (RT3, RT4, RT5) | NOT STARTED | - | no | W5 |
| WT-51 Auth flow, landing after sign-up | NOT STARTED | - | no | W3 |
| WT-52a Route/guard S0 check (read-only) | BLOCKED | - | no | Needs owner: OA-WT10 (staging) |
| WT-52b Route guard fix | BLOCKED | - | no | Needs owner: OA-WT10 |
| WT-52c `<a href>` reload fix | NOT STARTED | - | no | W4 |
| WT-53 Prototype: server text-to-speech (OPP-19) | NOT STARTED | - | no | W6 |
| WT-54 Prototype: sound (OPP-29) | BLOCKED | - | no | Needs owner: OA-WT6 (sound assets, licence) |
| WT-55 Prototype: view transitions (OPP-28) | NOT STARTED | - | no | W6 |
| WT-DOCS-1a Move 3 audit files to docs/, banner | NOT STARTED | - | no | W1, after WT-VAL-1 |
| WT-DOCS-1b Create the other 13 docs | NOT STARTED | - | no | W1 |
| WT-DOCS-2 Docs update, group 2 (+S2 live check) | NOT STARTED | - | no | W2 |
| WT-DOCS-3 Docs update, group 3 | NOT STARTED | - | no | W3 |
| WT-DOCS-4 Docs update, group 4 | NOT STARTED | - | no | W4 |
| WT-DOCS-5 Docs update, group 5 | NOT STARTED | - | no | W5 |
| WT-DOCS-6 Docs update, group 6, final "Not built" list | NOT STARTED | - | no | W6 |
| WT-VAL-0 Baseline of live site before RG0 | PARTIAL: report only, nothing in repo | - | no | reports/wt-val-0-baseline.md; must be committed as docs/benchmarks/wt/baseline.md in a PR |
| WT-VAL-1 Validation, group 1 | NOT STARTED | - | no | After CLOSE-1 |
| WT-VAL-2 Validation, group 2 | NOT STARTED | - | no | After CLOSE-2 |
| WT-VAL-3 Validation, group 3 | NOT STARTED | - | no | After CLOSE-3 |
| WT-VAL-4 Validation, group 4 | NOT STARTED | - | no | After CLOSE-4 |
| WT-VAL-5 Validation, group 5 | NOT STARTED | - | no | After CLOSE-5 |
| WT-VAL-6 Validation, group 6 | NOT STARTED | - | no | After W6 |

## 7. Local branches with commits not on origin/main

The inventory is `/home/ec2-user/projects/E_USAMM/.usam-ops/plan/reports/github-handover-20261215.md` (62 branches; local refs, may be stale). The "On GitHub?" column for the other branches is from local `origin/*` refs and was not re-read. Chat-3's live push result (after the inventory): **9 pushed, 28 skipped**, no force, gitleaks clean, no PR opened, nothing merged. Pushed: `chore-deploy-release-1-script`, `-2-script`, `-3-script`, `feat-b1b-builder-sessions`, `feat-b1c-builder-pricing`, `feat-c9-feedback-outbox`, `feat-e5-pdf-handout`, `feat-wt01-sitemap`, `fix-wt03-dark-404` (heads equal the heads in the table). Skipped 28: their heads are already contained in pushed branches (most inside `feat-e3`, `feat-e4`, `feat-g1a`, i.e. the rg1b base; `chore-reg1b-wt-flags` and `chore-reg2-w2-registry` inside `feat-i1-agent-plans`, PR 439), so no work is lost, but they have no branch of that name on GitHub. 29 rows below have no branch of that name on GitHub: 28 non-empty branches skipped by chat-3 because their heads are contained, plus the empty `eusam/feat-g1k-card-blocks` (identical to G1j `86efd55c`), which was not pushed and is not one of the 28. PR numbers are from chat-3's map (432 to 447).

Read with `git for-each-ref` and `git rev-list --count origin/main..<branch>` on `/home/ec2-user/projects/E_USAMM`.

| Branch | Full head sha | Commits ahead of origin/main | On GitHub? (local ref) | PR |
|---|---|---|---|---|
| eusam/chore-deploy-release-1-script | b0d087801f290f1bf1474b1596261a420616e95b | 3 | pushed by chat-3 (live result), same head | none: pushed, no PR opened |
| eusam/chore-deploy-release-2-script | 55629a521cbc8eec6de62fc73699b49d08824bb1 | 1 | pushed by chat-3 (live result), same head | none: pushed, no PR opened |
| eusam/chore-deploy-release-3-script | 5219e58d0f2e6825672e431270c16e9f1bd2050a | 1 | pushed by chat-3 (live result), same head | none: pushed, no PR opened |
| eusam/chore-deploy-release-4-script | 64c7cd383a4db874fcd5993d5cce6dd56c6feaf0 | 2 | yes, same head on origin/eusam/chore-deploy-release-4-script | none known (not in chat-3's map) |
| eusam/chore-deploy-release-5-script | 48e6fb5ca8d28b03e889a93a9603bf21f6b5e645 | 3 | yes, same head on origin/eusam/chore-deploy-release-5-script | none known (not in chat-3's map) |
| eusam/chore-deploy-release-6-script | 1dbb9e40fc263f14730335cacc5522e46b26c228 | 6 | yes, same head on origin/eusam/chore-deploy-release-6-script | none known (not in chat-3's map) |
| eusam/chore-deploy-release-7-script | b4ba634731b203a9ac0eb5eb140d395f4b816a78 | 7 | yes, same head on origin/eusam/chore-deploy-release-7-script | none known (not in chat-3's map) |
| eusam/chore-deploy-release-8-script | 463ced5cfe6c0d72145432f6554d525b9e43cd23 | 8 | yes, same head on origin/eusam/chore-deploy-release-8-script | none known (not in chat-3's map) |
| eusam/chore-flags-on-v1 | e7bf1f0b9bdc61d8714a85b432f42c10d6f3fc8c | 1 | yes, same head on origin/eusam/chore-flags-on-v1 | none known (not in chat-3's map) |
| eusam/chore-reg1-w1-registry | 65e4f1fcba6ab988b23ed0461b3eadcb9a45f324 | 4 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/chore-reg1b-wt-flags | 671a3b0c5c11b97b8719b5578fc8bc9bc307f4d7 | 36 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-i1-agent-plans | no own PR known; commits are inside the PR 439 branch |
| eusam/chore-reg2-w2-registry | f7fcb63d6e02ffafca8ff51f2dc80e4d063a9656 | 35 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-i1-agent-plans | no own PR known; commits are inside the PR 439 branch |
| eusam/docs-progress-20261215 | 69f7d1a8 (chat-3) | 6 | yes, remote head 69f7d1a8 per chat-3 | PR 433 (docs only, no checks; local has more commits than the remote head `69f7d1a8`) |
| eusam/docs-wire-audit | 503683f56c3b3c491403a7ab1940cd4f076aac29 | 1 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-ar1-admin-i18n-gate | 2c2855313fcfe3d590396c023797136d46f232e0 | 2 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-ar12a-staff-error-codes | 3d9a0870b16ffb31c33899aa3558de5d20509768 | 1 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-ar2-i18n-loader | 33340539ff5e1073e449d943fb6f52777b535f8d | 5 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-ar3-admin-language | 2770da7a6bef66eee23599877f7ae745d6481fd1 | 6 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-ar4-admin-shell-strings | 82770cefa7eccb44a67cdcba945b22ea074359d4 | 7 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-ar6a-admin-arabic | 71af0ffeec6d9848301f871f485ff85c56dcf93d | 35 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-ar6b-admin-arabic | 3799a913f92e81917806473da79dd43536bb459a | 36 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-b1a-program-builder | b9cca130817658be6015daf385cadebf062fe673 | 36 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-b1b-builder-sessions | 6f05da24448ba85bd651d6fbf720689ac535a575 | 38 | pushed by chat-3 (live result), same head | none: pushed, no PR opened |
| eusam/feat-b1c-builder-pricing | 2f646d2ee739d5cdd3da078bf0aae20c2f723f14 | 40 | pushed by chat-3 (live result), same head | none: pushed, no PR opened |
| eusam/feat-b3-cohort-admin-shells | 385e0a57fd5a82757cb5f7b673361843cd8b3348 | 6 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-c2-segments-funnels | e80374d1d47a7cc8586994f87e64f83506af0552 | 2 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-c4a-campaign-models | 9857fc1bf8be5c476a99f3851f6196c5e47cf5dd | 1 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-c4b-campaign-engine | b170e2025762a0c9f2b4b0e2d812d742d6a15742 | 2 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-c4c-campaign-send-path | 17d5cd792d2addba114938e439264190ad8372d4 | 4 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-c9-feedback-outbox | 536481dfeddae9fe8ec698541e84c07e0e639c1a | 69 | pushed by chat-3 (live result), same head | none: pushed, no PR opened |
| eusam/feat-d5-partner-attribution | 6a8d94d01459059032bf229e718a22e4b281d346 | 2 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-e1-program-deck-settings | 6339ecce9ef1be304e3e4bfb2a7d90a9cf41a7ad | 1 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-e2-deck-grammar | 6323c6d9115683d13da5b34ade1eb51514b236ab | 2 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-e3-offline-bundle | 0db54b55 | 72 | yes, new head from chat-3 (local origin ref is stale) | PR 443 (GREEN, chat-3) |
| eusam/feat-e4-room-points | fcb0b2ad | 70 | yes, new head from chat-3 (local origin ref is stale) | PR 435 (GREEN, chat-3) |
| eusam/feat-e5-pdf-handout | 3e0056415d29ce4ba87a644b0a51d85d1a224dee | 37 | pushed by chat-3 (live result), same head | none: pushed, no PR opened |
| eusam/feat-g1a-card-blocks | 43bbe291f6d4fb7e72f15ab2229e2263777d6081 | 71 | yes, same head on origin/eusam/feat-g1a-card-blocks | PR 446 (GREEN, chat-3) |
| eusam/feat-g1j-card-blocks | 86efd55c997983bb348828523c1182d916bb5334 | 72 | yes, same head on origin/eusam/feat-g1j-card-blocks | PR 447 (GREEN, chat-3) |
| eusam/feat-g1k-card-blocks | 86efd55c997983bb348828523c1182d916bb5334 | 72 | empty branch, not pushed (no branch of this name on GitHub); same head as G1j | none (empty; G1j is PR 447) |
| eusam/feat-g2-card-ai-judge | ba489a03 | 70 | yes, new head from chat-3 (local origin ref is stale) | PR 436 (GREEN, chat-3) |
| eusam/feat-g4-domain-packs | 4547f0a8 | 69 | yes, new head from chat-3 (local origin ref is stale) | PR 437 (GREEN, chat-3) |
| eusam/feat-h1-content-checks | e74368f1 | 69 | yes, new head from chat-3 (local origin ref is stale) | PR 441 (GREEN, chat-3) |
| eusam/feat-i1-agent-plans | 63a8384f | 75 | yes, new head from chat-3 (local origin ref is stale) | PR 439 (GREEN, chat-3) |
| eusam/feat-j04a-p27-04a | 848836b673c12fff39816ecb652ed484fe6f7ebd | 36 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-j04b-hints-ui | 4674809c0717ecb217f9993028bbc8d1fbee7b6b | 72 | yes, same head on origin/eusam/feat-j04b-hints-ui | PR 444 (GREEN, chat-3) |
| eusam/feat-j05-doer-kpi | af961847 | 70 | yes, new head from chat-3 (local origin ref is stale) | PR 438 (GREEN, chat-3) |
| eusam/feat-j06-p27-06 | d7d64e2823ebc6fe35ed481831c39300a74143bf | 35 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-j07a-a11y-kit | 05f49e9843822402964c0983ad854fe7e7570827 | 35 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-j07b-sim-a11y | 7b66224d0e289c201e9629acc4491027d4f72a0b | 72 | yes, same head on origin/eusam/feat-j07b-sim-a11y | PR 445 (GREEN, chat-3) |
| eusam/feat-j08a-p27-08a | 1e857e9c428f0a1d7e56cd34ccb4c0cddce28ada | 38 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-j10-p27-10 | 2050bd61a860342d9446fdcf812f56ba8d5678a1 | 37 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-j13a-lia-import | 041a18e60510b737d372bb586f3695f335194979 | 72 | yes, same head on origin/eusam/feat-j13a-lia-import | PR 442 (GREEN, chat-3) |
| eusam/feat-j15-experiments | d59a27ed | 72 | yes, new head from chat-3 (local origin ref is stale) | PR 440 (GREEN, chat-3) |
| eusam/feat-p14-next | 854482a8b2a88e856dc856c6b55ff362cc1bb833 | 1 | yes, same head on origin/eusam/feat-p14-next | none known (not in chat-3's map) |
| eusam/feat-p15-t6-ingestion | c688da2aca0e91c0b18220c9db1c8cc296ea2a8c | 1 | yes, same head on origin/eusam/feat-p15-t6-ingestion | none known (not in chat-3's map) |
| eusam/feat-p27-01-plumbing | 7814dfaf3dd726152544e9a537da68f92c9cdfc7 | 3 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-p27-03-bkt-core | a767f29d49612782f6db1e6c78d7118aa1086e18 | 1 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/feat-wt01-sitemap | 32ff4667187088d6b7b3b16a9e1cdba6c5a09938 | 2 | pushed by chat-3 (live result), same head | none: pushed, no PR opened |
| eusam/fix-ar5-admin-baseline-keys | 9e15cdaf736b16cc0c7e33751cefcae8a1d4a49f | 6 | no branch of this name on GitHub (skipped by chat-3, head already contained); contained in origin/eusam/feat-e3-offline-bundle | no own PR known; commits are inside the PR 443 branch |
| eusam/fix-wt03-dark-404 | 3e10db3b5264fbdafb4f025b3a0a9d28934f23ac | 1 | pushed by chat-3 (live result), same head | none: pushed, no PR opened |
| eusam/release-rg1-batch | 2966be855df70b6871ec2e3413e53faab39a7057 | 35 | yes, same head on origin/eusam/release-rg1-batch | PR 432 |
| eusam/release-rg1b-batch | ffa81cc8b71a840a64d114db9e256a1585efe4e8 | 70 | yes, same head on origin/eusam/release-rg1b-batch | PR 434 |

Push state: the old "38 branches to push" list is removed. Chat-3 pushed 9 and skipped 28 (see above). Nothing is left to push for these branches. The 9 pushed branches have no PR and no CI result.

Notes for chat-3:
- Branches that are ahead but are only a stack of others (the W2 stacked branches inside PR 443 and PR 439 have no own PR): `eusam/feat-b1b-builder-sessions` contains B1a, `eusam/feat-b1c-builder-pricing` contains B1b, and the W2 branches are cut from RG1b `ffa81cc8` or later. Push order should follow section 6 stages: PR 432, PR 434, then the stacked branches.
- `eusam/chore-reg1b-wt-flags` (REG-1b) and `eusam/chore-reg2-w2-registry` (REG-2) are inside `eusam/feat-i1-agent-plans` only.
- `eusam/feat-g1k-card-blocks` has no commit of its own (same sha as G1j).
- Older branches (`chore-deploy-release-1..8-script`, `feat-p14-next`, `feat-p15-t6-ingestion`, `chore-flags-on-v1`) are from earlier work and are not part of the 256.
- Uncommitted or untracked files exist in these worktrees (not part of any branch head): `/home/ec2-user/projects/E_USAMM` (1 tracked change, branch `eusam/docs-kiro-pack`), `/home/ec2-user/worktrees/eusam-p10` and `eusam-pl-p03` (1 tracked change each), and 7 worktrees with 1 untracked file each (`eusam-ar1`, `eusam-ar12a`, `eusam-ar5`, `eusam-c4a`, `eusam-d5`, `eusam-e1`, `eusam-rg1-int`). Contents were not inspected.
- This docs branch `eusam/docs-progress-20261215` has local commits not pushed. PR 433 shows remote head `69f7d1a8` (chat-3); later local commits are not pushed.

## 8b. Parked lows (fine to merge; fix later)

Source files are in `/home/ec2-user/projects/E_USAMM/.usam-ops/plan/reports/`. None blocks a merge.

| Area | Parked low | Report |
|---|---|---|
| WG-2 | Test depends on seeded users being active and non-staff; the dash for hidden counts is explained only by a tooltip | wg2-engineering.md (L5, L7) |
| WG-3 | No tests for `platform_switch_on`, `effective_mode`, `trigger_known=false`, the 403 for plain staff, or the save-error alert | wg3-engineering.md (low 6) |
| WG-4 | Form shows while the list loads; failed or stalled batches hidden from the list; more than 20 open batches cut silently | wg4-engineering.md (lows 1, 4) |
| WG-5 | Flag names in the registry differ from the engine's `EMAIL_CAMPAIGNS_ENABLED`; new-draft form not reset at 100 rows; 429 shows a generic error | wg5-engineering.md (lows 2, 3, 7) |
| WG-6 | `refetchOnWindowFocus` runs two live queries; weak keyboard and plural tests; `alert` variable shadows the browser global; Segments page shows the same data | wg6-engineering.md (lows 1, 5, 6, 7) |
| G1k | `source_note` "no link" not enforced; `expert_tip` and `common_mistake` are prompt guidance only; shared alt text; weak "No AI" test | g1k-review.md (lows 2 to 5) |
| AR7 to AR9 | No browser RTL check; tsc, eslint, full vitest, Playwright and build not run in the build reports; AdminPricing has no page test; Pricing sub-tabs not reviewed for dates and numbers; AdminAIControl keeps raw provider and task ids; `AdminShared.tsx` keeps an `isAr` branch; backup "when" input is browser-local | ar7-build.md, ar7a-build.md, ar7b-build.md, ar8-build.md, ar8b-build.md, ar9-build.md, ar9b-build.md, ar9c-build.md, ar9d-build.md, ar-tz-audit.md |
| WG-6, WG-7 | Older heads showed `adminGate.test` failing (3 G2 hits in AdminFunnels.tsx; `b3.ar.json` line 85). Not re-checked at the PR heads 3b0ee577 and e112bd9f | wg67-merge-74279dcc.md |

## 8. Not counted in the 256 (parked, outside this plan)

P19 to P26 owner tasks (A-T3 Langfuse; A4-T2 paid cohort signup; A5-T6 inbox reading link; A9-T4 Arabic PDF; privacy text; service-account JSON; Gmail read; pilot gates; ADMIN_MFA_REQUIRED), P27 owner questions, website owner questions OA-WT1, OA-WT2, OA-WT4, OA-WT5, OA-WT7, OA-WT8, and the hard stops of `00_EXECUTE_NOW_PROMPT.md` section 6 (payments to live, first-time legal text). Source: `full-status-20261215.md` section (c). Not re-read line by line.

## 9. What I could not verify

1. GitHub: PR state and CI results are copied from chat-3/accept_eval, not read from GitHub. The push of the 9 branches (B1b, B1c, C9, E5, WT-01, WT-03 and deploy scripts 1 to 3) and the skip of 28 is chat-3's live result, not re-read here. No network.
2. Live server state (r15 live, r16 not live) comes from the supervisor.
3. Test results: quoted from build and fix reports under `/home/ec2-user/projects/usam-ops-status/outputs/eusam/reports/`. Test counts in the Notes cells are what the reports say, read from the first part of each report only. They may be partial and targeted, not full suites. Some reports name no count. Nothing was re-run (no test, build or lint), and the fix commits that made PRs 435 to 441 and 443 green are not covered by those reports.
4. Judge and reviewer verdicts: taken from the earlier status log and memory. No judge or reviewer file was opened, so Notes say "verdict not seen".
5. P00 to P18 status, and the older 306-task count.
7. 2026-12-17 refresh: merges of PRs 432, 467, 468, main `87766c77`, PRs 473 to 489, the release groups and the cron finding are from the Lead/supervisor and were not re-checked on GitHub. Heads and CI of PRs 473 to 487 were not given. "Checked" for DONE rows means merged with green tests per chat-3; no post-deploy check exists because nothing is deployed. What PRs 464 to 466, 469 to 472, 488 and 489 contain was not given.
6. The wave labels in NOT STARTED rows come from the ADR via the 11:50 audit; not re-derived.
