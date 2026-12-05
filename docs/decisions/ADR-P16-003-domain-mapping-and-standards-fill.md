# ADR-P16-003: Map canon domains to existing Domain rows, fill only empty standards

Status: proposed (default taken, owner may change).

## Context
- Pack A1 lists 13 canon domains. Pack A4 gives per-domain `QualityStandard` seeds and says "update existing rows only where empty".
- Real data: `Domain` rows come from simulation seed commands and scripts, not from a migration. `0002_seed_knowledge_library.py` seeds standards for 12 slugs and skips any slug whose `Domain` row is missing.
- Seeded rows already hold minimum sources, score, cards, outcomes, peer review and temperature. They leave `required_minimum_tier`, `recency_penalty_rate` and `domain_evidence_profile` empty.
- Nothing reads `max_ai_temperature`. Slugs and temperature values differ from the pack (for example cybersecurity 0.6 seeded, 0.3 in the pack).

## Options
| Option | For | Against |
|---|---|---|
| A. Create the 13 domains and standards from code | Matches the pack names | Pack says create domains only via admin; duplicates existing ones |
| B. Mapping table in the canon file; fill only the three empty Phase 1.2 fields | No new domains; no overwrite; safe | Pack temperature and review values stay as proposals |
| C. Overwrite seeded values with pack values | Pack-exact | Destroys admin edits; no effect on temperature anyway |

## Decision
B. The canon file holds `domain_map`: canon name to a list of existing slugs (for example `cloud_devops` to none yet, reported as "no Domain row"). `seed_knowledge_canon --standards` sets `required_minimum_tier`, `recency_penalty_rate`, `domain_evidence_profile` only when empty, for rows that exist. Pack temperature and peer-review values are kept in the file as `proposed_*` keys and printed in the report. Missing domains are reported, not created.

## Consequences
- The source-authority check (`validate_source_authority`) starts to work for seeded domains once the tier is set. This can add blocking issues on courses whose cited sources are below the tier. Slice 1 runs it in warn mode (ADR-P16-001) first.
- Undo: clear the three fields in admin.
- Risk: a wrong mapping gives a domain the wrong tier. The dry run lists each change.
