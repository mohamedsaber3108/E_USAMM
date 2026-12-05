# ADR-P08-005: Trends engine starts with internal data and suggests only

Status: proposed (default taken, owner may change).

## Context

Pack A3 lists internal inputs and external approved sources. In code: `CourseRequest`, `CourseAnalytics`, `UserActivity` and enrolments exist. No search-query log was found. No list of external sources exists, and the pack says to respect terms and store source and date.

## Decision

- Slice 1 reads internal tables only.
- Output is `ContentOpportunity` rows: kind (new course, update course, new simulation, new bundle), evidence JSON with dates and counts, confidence, estimated creation cost, status `suggested`.
- A row without evidence is not written. No invented market data.
- The job writes no `Course`, no draft and no notification. Auto-draft per category is off and needs an owner choice (plan, owner input 2).
- External sources, the search-query log and the content calendar are slice 2. They need an owner-approved source list.
- Weekly run uses rq; the scheduler was not checked (plan, section 7).

## Alternatives

- Scrape the web now: needs terms review and an approved list. Rejected.
- Let an LLM guess trends with no data: the pack bans invented data. Rejected.

## Risks and undo

Small data in early weeks gives weak rankings; evidence counts show that. Undo: stop the job; one table stays.
