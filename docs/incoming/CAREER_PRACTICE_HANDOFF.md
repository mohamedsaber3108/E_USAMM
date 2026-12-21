# Incoming: Practice/Training pages moving from E-Career to E-USAM

## Status: notice only — no code has landed yet

Owner decision (Mohamed, 2026-12-21): the practice/training pages currently
living inside the E-Career (jobs.usamif.com) product are being moved out of
Career entirely and consolidated into E-USAM / Education (edu.usamif.com).
Nothing is to be deleted from Career until this repo's own developer has
reviewed and decided how to merge it.

## What is coming

Claude (working on E_Careerr) has been asked to extract Career's
practice/training feature — code, models, migrations, and any seed data —
into a clean, documented, self-contained package at:

  `E_Careerr/docs/exports/education-practice-hub/`

That extraction is a separate, in-progress task and is **not yet confirmed
complete** as of this note. Once it is ready, the package (or a link/diff to
it) will be shared here, or pushed to a follow-up branch in this repo.

## Why this needs a human decision, not an automatic merge

A repo survey done from this branch found that E_USAMM **already has
overlapping, production features**, not a blank space to drop code into:

- `backend/api/practice/` — a full practice-item app already live
  (`PracticeProblem`/`PracticeAttempt`, and a v2 in progress per
  `docs/kiro-pack/P14_PRACTICE_ENGINE.md`: `ItemTemplate`, `ItemInstance`,
  deterministic auto-grading for code/SQL/numeric/regex items, Elo-based
  difficulty, spaced repetition) with a matching frontend at
  `frontend/src/components/practice/*` and `frontend/src/pages/Practice.tsx`.
- `backend/api/simulations/` — a separate, large whole-task scenario engine
  (stakeholder runs, phased simulations across many domains), documented in
  `docs/DIGITAL_SIMULATION_ARCHITECTURE_PLAN.md` and
  `docs/kiro-pack/P04_SIMULATION_ENGINE_CORE.md` / `P05_...`.

So whatever Career currently calls "training/practice" very likely overlaps
in purpose (and maybe in data shape) with one or both of these existing
engines. A blind copy-paste merge risks duplicate models, duplicate XP/
gamification hooks, and two competing UIs for the same concept.

## Ask for this repo's developer

When the Career extraction package arrives:

1. Compare it against `backend/api/practice/` and `backend/api/simulations/`
   (and their docs under `docs/kiro-pack/` and `docs/decisions/`).
2. Decide the merge strategy — e.g. map Career's content into existing
   `ItemTemplate`/`PracticeProblem` records, keep it as a distinct module,
   or discard duplicated parts in favor of what's already here.
3. This decision belongs to whoever owns E_USAMM's roadmap (this repo's
   coder), not to the Career-side agent doing the extraction — that agent
   was explicitly told not to assume a destination data model or push a
   final cutover.

No code changes are made in this commit. This is a handoff note only.
