# ADR-P14-001: Code execution tiers and runner choice

Status: proposed. Phase P14 (A4, Part B 1). Related: ADR-P02-001, PE2 in `02_FINAL_DECISIONS.md`. Needs an owner decision on spend.

## Context
- `backend/api/sandbox/views.py` runs `python3` or `node` through `subprocess.run` with a 10 s timeout and a 10 000 character output cap. Its own docstring says there is no memory limit and no network isolation and that production needs nsjail, gVisor or Firecracker.
- `SANDBOX_STAFF_ONLY` defaults on and fails closed (`sandbox/flags.py`), so learners get 403 (`sandbox/tests.py`).
- Legacy practice trusts the output the browser sends (`PracticeSubmitView`) and `CodeSandbox.tsx` matches `expectedOutput` in the browser.
- The pack wants scored attempts on a server runner (Judge0 CE or Piston, separate container, no network, rq queue).
- ADR-P02-001 already decided: client run for practice, "practice only" label, no server execution until an isolated runner exists.

## Options
1. Keep the subprocess runner and queue it in rq. Cheap. Not an isolation boundary; learner code could read files and use the network.
2. Judge0 CE (self-hosted, separate container). Many languages, queue and limits built in. Heavy to host (needs privileged containers and its own database). License to be verified at adoption; never vendor its code.
3. Piston (self-hosted). Lighter than Judge0, fewer features, project activity and license to be verified at adoption.
4. Own runner on gVisor or Firecracker. Strongest control, highest build and ops cost.
5. Client-only run (worker or iframe in the browser, Pyodide later). No server cost or risk. The learner can fake the result.

## Decision
Tier by what the result is used for (same table as ADR-P02-001):
| Use | Grader |
|---|---|
| Practice drills, no gate, no leaderboard, no certificate | Option 5, labelled "practice only". Result stored for audit, not trusted. |
| Anything that sets mastery, exam prep score, ranked level or a certificate | Server grading on an isolated runner (option 2 or 3). Not allowed until it exists. |
| Option 1 | Never for learners. |
Slice 1 ships no code execution and no code family. Task T15 adds `code_trace` (a text answer graded by exact match on the server, no run). `code_function`, `code_debug` and `code_refactor` wait.
Recommendation for the owner: when the spend is approved, evaluate Piston first for cost and size, and Judge0 CE if more languages or a queue API are needed; run it on a separate host with no route to the database. The grader interface in `practice_graders.py` stays the same; only a new family branch is added. Marked "default taken, owner may change".

## Consequences
- No new service, no new dependency, no new spend in slice 1.
- The gate sentence in the pack ("code_function live") is not met by slice 1. Slice 1 meets it for `mcq_param` and `numeric_calc` only.
- The legacy expected-output leak and the browser match stay until a server match endpoint exists (row in REMAINING.md).
- A runner needs its own tests: network, fork bomb, file write and long loop (pack A10). Those are written with the runner, not before.
