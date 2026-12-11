# queue_ops benchmark note (P25-A1-T2, RQ-033)

Closes the open part of ADR-P04-003: does the in-house tick model pass, or is SimPy needed?

## Target (from ADR-P04-003)
1,000 ticks, 500 rollouts, one rollout under 50 ms. The ADR says the number is a target, not a measurement.

## How it was measured
- Reference spec: arrival_rate 3.0, service_rate 2.0, start_servers 2 (action 3 for the timing runs), max_servers 5, queue_cap 50, patience 8, sla_ticks 3, cost_per_server 10, max_ticks 200.
- `max_ticks` is capped at 200 in `queue_ops.py`. So one "1,000-tick rollout" is 5 seeded worlds of 200 ticks run back to back.
- Timing: `time.perf_counter()` around each rollout, 500 rollouts, `servers=3` every tick, one script run, Python from `/home/ec2-user/.venvs/eusam/bin`. The script was a throwaway (not committed). Host is the dev box, not the production-size host.
- Model checks: 20 seeds (0 to 19) x 200 ticks each, pooled.

## Numbers
| Item | Value | Label |
|---|---|---|
| 1,000-tick rollout, mean | 35.2 ms | OBSERVED |
| 1,000-tick rollout, p95 | 35.3 ms | OBSERVED |
| 1,000-tick rollout, max | 54.5 ms (one outlier over 50) | OBSERVED |
| 200-tick world, mean | 7.0 ms | OBSERVED |
| Mean arrivals per tick (target 3.0) | 2.951 | OBSERVED |
| 1 server (capacity 2 < load 3): on time | 4.06 percent, 3296 jobs gave up | OBSERVED |
| 2 servers (capacity 4 > load 3): on time | 99.9 percent, 0 lost | OBSERVED |
| 3 servers: on time / score | 100 percent / 82.0 | OBSERVED |
| 5 servers: on time / score | 100 percent / 70.0 | OBSERVED |
| Production-size host would stay under 50 ms | likely, not measured | INFERRED |

## Verdict
The mean and p95 are under 50 ms on the dev box, so SimPy is not needed. This is INFERRED for the production host: the run was not done there. Re-run there before closing ADR-P04-003 for good. The single 54.5 ms outlier is one noisy rollout.

## Tests
`backend/api/simulations/tests_queue_ops_reference.py` checks the model with seeded counts only (arrival mean, job conservation, stable and overloaded cases, exact score formula, snapshot/restore). It reads no clock, so it cannot flake. Timing stays in this note, not in CI.
