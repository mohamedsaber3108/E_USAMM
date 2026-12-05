# ADR-P17-004: TermBase and bilingual parity

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
Pack A4 wants `knowledge.Term` and blocking parity checks. Pack 07 says P17 creates TermBase and P15 and P16 generators use it. Real code: no `Term` model in `backend/api/knowledge/models.py`. `Concept` has a terminology link. `terminology_resolver.resolve_terms_for_plan` and `parity_checker.check_parity` exist (counts and terms, no meaning check). The LLM judge in the publish gate is off by default (P16 plan).

## Decision
1. Add a small `knowledge.Term` model (en, ar, ar_variants, definitions, `keep_english_in_parentheses`, domain, notes). No seed data in slice 1. The resolver is not changed.
2. Scene parity is structural and pure: equal counts of beats, elements and labels; AR/EN length ratio 0.8 to 1.5 per beat; numbers, units and code text equal by value; glossary terms used when a Term exists.
3. Meaning equivalence (back-translation and judge) is reported `not_run`, never `pass`. It is a slice 2 task.
4. Publish is blocked on a structural failure. Warnings for grammar rules stay warnings until the owner turns on enforcement (same pattern as P16 `QUALITY_BAR_MODE`).

## Consequences
- Generators can read Terms later without a schema change.
- A missing meaning check cannot look green.
- Arabic reviewer sampling stays a human step (P16 gate 9).
