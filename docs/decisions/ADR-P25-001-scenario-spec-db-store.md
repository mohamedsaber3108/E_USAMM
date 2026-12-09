# ADR-P25-001: Scenario spec store in the database

Status: accepted (RQ-032, P25-A0-T1..T3).

## Context
Scenario specs live in a fixture file and a code allow-list (`SCENARIOS` in `views_v2.py`). `SimulationVersion` is only a changelog. P25 v3 needs specs that admins and the studio can create, version and publish without a deploy.

## Decision
- New table `ScenarioSpec` (migration 0019, additive): scenario, version, status (draft or published), kind, locale, spec JSON, checksum (sha256 of canonical JSON), timestamps. Unique on scenario + version + locale.
- `load_spec` reads the newest published row first, only when `SIM_DB_SPECS_ENABLED` is on (default off). If there is no row, the table is missing, or the flag is off, it uses the fixture and allow-list as before. v1 and v2 keep running.
- `manage.py import_scenario_specs` copies each fixture spec in as a draft. It is idempotent by checksum and never publishes.
- Publishing is a separate, later step (studio, P25-A6). A draft is never served.

## Not touched
Sessions, history, snapshots, assessments and certificates. They keep their stored data. A session replays from the spec that `load_spec` returns, so publishing a changed spec for a scenario with open sessions changes their replay. Publish a new scenario name or accept this before publishing over a live scenario.

## Rollback
Turn the flag off. The table can stay (additive).
