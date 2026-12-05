# ADR-P04-006: AI rival (competitor company)

Status: proposed, not for slice 1. Phase P04 (Part B 6).

## Context
Competitive scenarios (pricing, marketing) need a rival that reacts to the learner. An LLM rival would make numbers non-deterministic and cost per tick (S1, and the rejection of OASIS in section 4).

## Decision
The rival is a block in the definition: a few numeric state variables (share, price, budget) and a small rule policy, for example "if the learner price is below mine by more than 10 percent for 2 ticks, cut price by 5 percent, floor at cost". Rules use the same expression language (ADR-P04-001) and the seeded `npc` RNG stream for noise. Difficulty profiles change reaction delay and noise.

The LLM may write the rival's press release or tone after the numbers are fixed. It cannot change them.

Gymnasium or other RL tools are not used (section 4).

## Consequences
- Rival moves are reproducible and can be replayed against the expert policy.
- Behavior is simple. Authors can tune it without code.
