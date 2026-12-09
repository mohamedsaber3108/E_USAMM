# ADR-P21-001: Lecture decks are ordered cards on the one card engine

Status: accepted (RQ-040, P21-A1). Date: 2026-12-08.

## Context
P21 needs lecture decks for live teaching. The audit
(`docs/decisions/next-audit/AUDIT-P21-P23-P25-P26.md`, P21) found one card engine
(`courses.Card` + `courses.CardExperience`, P17), no slide model, no PowerPoint
path, and no Channels or ASGI service yet.

## Decision
1. **No second card engine, no slides.** A deck is an ordered list of existing
   `courses.Card` rows (`decks.DeckCard`). The scene of a card stays in
   `CardExperience`. The learner view reuses `services.card_public.public_card`, so
   answer keys stay on the server and the experience flag still applies. No
   `.pptx` export.
2. **New app `api.decks`.** Models: `Deck` (title EN/AR, optional course, lesson,
   program, cohort, owner, status draft or published), `DeckCard` (deck, card,
   order; unique card and unique order per deck), `DeckSettings` (target minutes,
   target card count, density, interaction level, languages).
3. **`Course.is_internal`** (additive, default False, indexed). Internal courses
   are the container for deck-only cards. They are hidden from the catalog list
   and detail, global search, RSS, JSON-LD, the SEO page, the sitemap, the career
   API list, onboarding recommendations and AI coach suggestions. Staff admin lists
   and enrolled-learner paths are not changed.
4. **Access.** Staff CRUD under `/api/v1/decks/admin/decks/` (`IsAdminUser`, audited
   with `api.core.audit.record`). Learner read `/api/v1/decks/<id>/`: signed in,
   deck published, and entitled (active or completed course enrolment, or a
   non-dropped program enrolment, matching the cohort when the deck has one).
   Otherwise 404, so ids do not leak. Staff can preview drafts.
5. **Flag `DECKS_ENABLED`, off by default** (settings value, else env var). Order
   of checks: sign-in and role (401/403), then the flag (404).
6. **No realtime in this slice.** Channels, ASGI, live sessions and audience sync
   are RQ-064 and RQ-065. Nothing here depends on them.

## Names
The spec calls the model `LectureDeck`. The queue package asks for `Deck`. We use
`Deck`. Fields the spec lists that are not here yet (segment, live_kind, speaker
notes, timing, program_version, session, version, review status) arrive in RQ-041
and RQ-063 as additive columns.

## Rollback
Leave `DECKS_ENABLED` unset. The migrations are additive: `courses 0126` adds one
boolean column, `decks 0001` adds three tables. Nothing existing is changed.

## Consequences
Internal-course filtering is applied per query, not in a manager. A new public
course query must add `is_internal=False`. The test file
`api/courses/tests_internal_course.py` guards the known paths.
