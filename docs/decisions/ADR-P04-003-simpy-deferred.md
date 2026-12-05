# ADR-P04-003: SimPy (MIT) for the `queue_ops` kind

Status: proposed, deferred. Phase P04 (Part B 2). Matches decision S2 and section 4 of the final decisions ("optional").

## Context
`queue_ops` needs arrivals, servers, queues, SLAs and backlog on a tick clock. SimPy is a continuous-time event library. Our runner steps by discrete tick and snapshots each tick.

## Decision
Build a small internal tick-based queue model first (arrivals drawn from the seeded RNG, fixed servers, FIFO queue, SLA counters). It is not in slice 1.

Benchmark to decide later: run a reference queue scenario for 1,000 ticks, 500 rollouts, on the production-size host. Accept the internal model if one rollout takes under 50 ms. If it fails, or if authors need priorities, preemption or shared resources, evaluate SimPy behind the same `kinds/queue_ops.py` interface.

## Consequences
- No dependency now.
- The benchmark number is a target set here, not a measurement. Nothing has been measured.
