# ADR-P02-001: Code grading tiers

Status: proposed. Phase P02 (Part B 1). Related: PE2 in `02_FINAL_DECISIONS.md`, P14 owns the Practice code runner.

## Context
The pack wants `code_challenge` cards graded by tests. PE2 says server scoring is authoritative and client output is never trusted. What exists today:
- `backend/api/sandbox/views.py` runs code in a local subprocess with resource limits. Its own docstring says production needs a container sandbox (nsjail, gVisor, Firecracker).
- `SANDBOX_STAFF_ONLY` defaults on (`config/settings/base.py`), so learners cannot call it.
- `frontend/src/components/CodeSandbox.tsx` calls it and compares one `expectedOutput` string in the browser.
- No rq queue job runs learner code.

## Options
1. rq job plus a restricted Python subprocess (what exists, moved into a queue). Cheap. A subprocess is not an isolation boundary: untrusted code can read files and use the network unless the host is locked down.
2. Judge0-style isolated runner (container per run, no network, cpu and memory caps). Real isolation. New service to host, patch and pay for. Needs owner spend approval.
3. Client-only run (iframe or worker in the browser). No server cost, no server risk. The learner can fake the result, so it cannot be proof.

## Decision
Tier by risk:
| Use | Grader | Label in UI |
|---|---|---|
| Practice, formative, in-lesson | Option 3 (client run, visible and hidden tests) | "Practice only" |
| Anything that adds to a certificate, mastery gate or leaderboard | Option 2, when it exists. Until then: not allowed, so those cards use a non-code variant | none |
| Option 1 | Not used for learners | |

The server still stores the submitted code and the client test-result hash on each attempt for audit, but never uses them for gating. The hidden tests and `solution` stay out of the learner payload (see ADR-P02-005).

## Consequences
- Slice 1 ships no learner code execution on the server and no dependency.
- A cheating learner can mark a practice challenge as passed; that is accepted because it carries no gate or certificate.
- A real isolated runner is an owner spend decision (new service). P14 and P02 share it.
- If the owner later enables Option 2, the grader interface in `card_grading.py` stays the same; only the `code_challenge` branch changes.
