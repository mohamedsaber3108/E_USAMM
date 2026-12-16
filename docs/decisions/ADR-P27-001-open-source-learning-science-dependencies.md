# ADR-P27-001: Dependencies for the open source and learning science phase

Status: accepted (P27-01). Defaults taken, owner may change. Plan: P27-PLAN section 3 and section 11.

## Context
Phase P27 adds a review queue (FSRS), mastery estimates (BKT), hint ladders, H5P and ink cards, and a LiaScript import. Global rule 8 asks for a record of name, licence, reason and alternatives before any dependency is added. This record covers all of them in one place. No package is installed by P27-01. Every version is TODO until the Lead reads the package index (newest release older than 7 days, outside advisories, `pip-audit`, `npm audit --omit=dev`).

## Decisions

| Item | Decision | Why | Alternative rejected |
|---|---|---|---|
| FSRS scheduler | ADD `fsrs` (py-fsrs, MIT) in P27-02, WITHOUT the `[optimizer]` extra | Server owns due dates. The optimizer pulls torch and pandas; parameter fitting is out of scope. P27-02 checks the lock for torch, pandas, numpy. | Own SM-2 (worse retention); see ADR-P03-002 |
| FSRS in the browser | REJECT `ts-fsrs` | A learner can change client code. The server shows due dates. | Client preview (ADR-P03-002 option 3) |
| BKT | OWN pure-Python BKT (`services/bkt.py`, stdlib only) | pyBKT needs numpy, scipy, pandas, scikit-learn and a compiled extension. The disk is almost full and the web image should stay small. | pyBKT in the web image |
| BKT check | pyBKT only offline, in a separate venv, to make golden numbers (`scripts/offline/gen_bkt_golden.py`, never run in CI) | Proves our forward update matches a published implementation (tolerance 1e-3). | No cross-check |
| LiaScript | OWN stdlib parser of a documented subset (P27-10). No dependency, no vendored code. | LiaScript is BSD-3-Clause and Elm based. No maintained Python parser is known. Script, iframe, object, embed, style import and code macros reject the whole file. | Vendor the Elm parser |
| H5P player | ADD `h5p-standalone` (MIT player; content types carry their own licences) in P27-08b | Plays packages without a full H5P server. Runs inside a sandboxed iframe with no `allow-same-origin`. | Full H5P server (large, PHP or Node) |
| ink runtime | ADD `inkjs` (MIT), runtime only, lazy loaded, in P27-09 | Authors compile stories in Inky. Runtime only keeps the bundle small. | Compiler in the browser |
| Accessibility checks | ADD `vitest-axe` (MIT), dev only, in P27-07a | axe checks in unit tests, EN and AR. | Manual checks only |
| Patterns only | OATutor, Oppia, Perseus, Mathigon, SceneryStack/PhET | Ideas only. No code or content copied. | none |

## Licence rules
- GPL and AGPL code or content is reference only. It is never copied, linked or vendored. SceneryStack and PhET simulations are GPLv3, so reference only.
- H5P content: only CC BY or CC0 packages, with source and licence recorded. A library or content licence containing GPL or AGPL is rejected at upload. LGPL is rejected by default (owner may change). Partner content needs written permission (owner question 9).
- Every added package gets a row in `docs/decisions/DEPENDENCIES.md` and in `THIRD_PARTY_LICENSES.md` in the PR that adds it, with the version pinned with `==` (Python) or an exact version (npm) and the lock file refreshed.

## Flags and rollout
All P27 flags are off by default and fail closed (only an exact `True`). Merging code never turns one on. Flag list, readers and the review-queue course allowlist are in `backend/services/p27_flags.py` and `backend/config/settings/base.py`. New entitlement keys (`review.items_per_day`, `cards.h5p`, `cards.ink_story`) reach the database only when `manage.py seed_entitlement_registry` runs, so each deploy block that ships P27-01 lists that command.

## Consequences
- At most two new Python or JS runtime dependencies per wave, one per PR, each with its own licence and audit check.
- Our own BKT and LiaScript parser are code we must maintain; both are small, pure and tested.
- The `self_reported` learning-event verb (H5P xAPI) must never feed mastery, BKT, FSRS, XP, certificates or gating. A test in `api/core/tests_p27_flags.py` fails if non-doer code names it.
