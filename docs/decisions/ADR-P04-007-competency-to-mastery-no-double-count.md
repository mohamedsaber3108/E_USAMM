# ADR-P04-007: Competency estimates into ConceptMastery and the Career Track

Status: proposed, not for slice 1. Phase P04 (Part B 7). Depends on P02 (ConceptMastery) and P03 (Career Track). Neither is on main.

## Context
Simulation evidence could raise concept mastery and career-track progress. If every layer adds its own credit for the same decision, learners get counted twice.

## Decision
- One owner per fact. The engine owns `CompetencyEvidence` rows. Each row has a unique `evidence_key` (session, rule id, tick range). A consumer reads rows; it never recomputes them.
- Feed into `ConceptMastery` is one-way and goes through the P02 service, as a low-weight observation tagged `source=simulation` and the `evidence_key`. The service ignores a key it has already seen.
- Per concept, simulation evidence is capped at a share of the mastery score (starting guess 30 percent, owner may change), so a simulation cannot replace direct practice.
- Career Track (P03) reads the Performance Profile (competency estimate and confidence). It does not read concept mastery that came from simulation evidence a second time. Rule: a track step counts either the profile or the mastery, never the sum.
- Practice (P14) writes its own evidence with its own tag and a low weight (07 addendum). Not mixed with simulation tags.

## Consequences
- Replays and repeated finishes do not add credit twice.
- Needs the P02 and P03 services to accept a source tag and a key. Not built in slice 1.
