# ADR-P05-002: Advisors, What-if forecast and Rewind

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context

The pack asks for advisors that may disagree, a What-if Lab comparing up to 3 plans with a median and an uncertainty band, and checkpoints with rewind that creates a new attempt. Facts from the T5 branch: state is rebuilt by replay from the seed and the decision log (`decisions.rebuild`); one snapshot per tick is stored (`SimulationTickSnapshot`, migration 0012, unique session and tick); the RNG has independent named streams from one seed. `SimulationSession` has no `parent_session`. Global rule 4: AI may narrate, never change state.

## Decisions

1. **Advisors** are text only. Advice may come from a model, with a template fallback per advisor. Advice reads state and log. It cannot call lever endpoints. The cost of a consult (time ticks or budget) is a deterministic rule from `AdvisorProfile.consult_cost`, charged once per consult id. Each consult is stored in the session log so the debrief can cite it.
2. **What-if** runs the engine, not the model. It starts from the snapshot of the current tick, applies the plan's levers, and runs seeded rollouts. Plans: at most 3. Runs per plan: capped (default 50, owner may change). Output: median and a 10th to 90th percentile band per variable. Forecasts do not write the decision log or the session state. A per-session forecast count is stored for the P13B limit. Large runs move to an rq job later (global rule 7).
3. **Rewind** creates a new session with `parent_session` and `branch_point_tick`, the same seed, and the decision log cut at that tick. The old session is never edited. A cap on branches per session applies. Attempt comparison reads both sessions.
4. **Limits** pass through one seam, `sim_access.consume(feature, user)`. It denies by default except tutorial scenarios and the daily challenge, until P13B is on main. No plan name is checked in P05 code.

## Consequences

- No new engine code. All three features reuse P04 replay and snapshots.
- The forecast is a forecast of the model, not of the world. The UI says so, and shows the band, not one number.
- Forecast cost is CPU. It needs the caps above and a rate limit; speed was not measured.
- Migrations: `ForecastUse` (T9) and the two nullable session fields (T10). Both add-only; numbers from the Lead.
