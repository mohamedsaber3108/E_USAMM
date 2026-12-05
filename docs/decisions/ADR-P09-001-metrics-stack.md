# ADR-P09-001: Prometheus and Grafana or in-app metrics

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
P09 PART B item 1. Today health comes from `AdminSystemHealthView` (db, cache, rq, AI probe, AI usage). Grafana is AGPL and Prometheus needs its own host, disk and upkeep. The live host has 2.9 GB free disk and low RAM (`docs/closeout/REMAINING.md`). There is one server.

## Options
1. Prometheus plus Grafana on the same host. Rich charts. Costs RAM and disk, adds AGPL software (kept separate, never vendored), one more thing to patch.
2. Prometheus plus Grafana on a paid host. Owner spend, not approved.
3. In-app: extend the health endpoint and store daily counters in the database. No new service. Few charts.

## Decision
Option 3 for now. Add fields to the health response and daily rows only where a question needs them (queue depth, failed jobs, AI usage, error counts).

## Consequences
- No new process, no licence issue, no spend.
- No long history or alert rules engine. Revisit when there is more than one server or the owner funds a monitoring host.
- Any later Grafana must run as a separate service and never be copied into this repo (`01_GLOBAL_RULES.md` rule 8).
