# ADR-P12-004: Release notes and release report tooling

Status: proposed (docs only). Default taken, owner may change.

## Context
The pack (A1, A8) wants each phase report to state: merged commit, staging date, production commit on the host, verified date and by whom. It wants `docs/releases/RELEASE_<date>.md`. That folder does not exist. No CHANGELOG file was found at depth 3. Release notes today are written by hand in the deploy sheets under `usam-ops-status/outputs/eusam/` (for example `DEPLOY_RELEASE_1_v5.md`), outside the repo. Those sheets have a section "Release notes" with hand-written facts (stale approvals, idle docker, no worker, flags off).

## Options
1. Keep hand-written notes only.
2. A shell script that builds the report skeleton from git, and a template for the hand-written parts.
3. A changelog generator package (conventional commits). The repo does not use that commit style, and a new dependency is not needed.

## Decision
Option 2. `scripts/release_notes.sh FROM_SHA TO_SHA`:
- PR numbers and titles from `git log --first-parent --merges` between the two shas (merge subjects only).
- New migration files by path (`backend/api/*/migrations/*.py`), with names. Migration numbers are not invented; they are listed as found.
- Changed names in `.env.example` files (names only, never values; the script prints only the name before `=`).
- Blank sections: staging (date or "none"), production sha on the host, who verified, evidence, known issues, flags and their state, owner decisions pending, rollback point (previous sha, dump file name and size).
- It writes `docs/releases/RELEASE_<date>.md` and refuses to overwrite an existing file.

The deploy sheet keeps its role (the paste block). The release file records what shipped. The sheet's Release notes section is copied into the file by hand.

Hard rules: the script uses no network, deletes nothing, and prints no secret. A phase is not marked DONE until the file has "verified" filled in and the 24 hour watch (`release_watch`) result is pasted.

## Consequences
The report skeleton depends on merge commit subjects; a squash-merged PR shows the squash subject (works if it carries the PR number, not checked). Owner decisions and known issues stay manual.

## Rollback
Delete nothing. Stop using the script; the files it wrote stay as history.
