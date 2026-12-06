# ADR-P05-008: PART B items (domains, inkjs, team sync, B2B, auto-adaptation)

Status: proposed (default taken, owner may change). Date: 2026-12-05. These are decisions for later slices. Nothing here is built in slice 1.

## 1. Remaining domains and hero scenarios

Not decided with data. The pack asks to rank by learner demand using `analytics` and `CourseRequest`, and to list `Domain` and `CourseCategory` rows. Those tables were not read. Default taken: keep the pack order (marketing, startup, finance, sales, project management, operations, incident, data analysis, cross-domain) and add other domains only after the demand query is run on real data. Owner input needed on the demand source.

## 2. inkjs for authored narrative branches

Default taken: not in slice 1. Use plain JSON dialogue trees inside the presentation record first. Reason: no new dependency, EN/AR text stays in one place, tests are simple. Revisit when an author needs variables and loops in dialogue. If adopted: record licence (MIT), version and alternatives in `docs/decisions/DEPENDENCIES.md` first (global rule 8). The licence was not verified here.

## 3. Team missions and multiplayer

Default taken: asynchronous, turn-based. Each role controls its own levers on one shared session. A tick advances when every role has submitted or a deadline passes. The server resolves the tick; clients never agree among themselves. Needs a role model and a deadline job. Moderation: no free chat in v1, only preset messages. This needs P03 notification and P06 moderation tools and is not in slice 1.

## 4. B2B custom scenarios

Default taken: a company or university sends a brief; staff create a draft through the Studio; scenarios are tagged with an organisation id and shown only to its members. The engine is not changed, because the definition and presentation records already separate content from code. Seat and pricing rules belong to P13A/B and P10.

## 5. Difficulty auto-adaptation between attempts

Default taken: manual difficulty choice in slice 1. Later: suggest a level from the T7 competency means, and fade scaffolding (fewer hints, advisors cost more) after consistent evidence. Suggestions are shown to the learner, who decides. No hidden change of difficulty, so leaderboard keys stay fair (ADR-P05-005).
