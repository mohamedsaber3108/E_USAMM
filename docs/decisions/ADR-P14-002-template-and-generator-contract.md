# ADR-P14-002: Template and generator contract

Status: proposed. Phase P14 (A1, A3). Related: PE3, rule 4 and rule 8 in `01_GLOBAL_RULES.md`.

## Context
- The pack stores `generator_code` (sandboxed Python with `random`, `sympy`, `pandas`) per template and runs it server side.
- No `sympy`, `pandas`, `hypothesis` or `jinja` is in `backend/pyproject.toml` or `requirements.txt`. `django-rq` is present.
- There is no isolation boundary for stored code (ADR-P14-001). Running admin-authored or AI-drafted Python on the app server would let a template author run code in the app process.
- Rule 8 needs a licence record in `docs/decisions/DEPENDENCIES.md` for any new dependency.

## Options
1. Store Python in `generator_code` and `exec` it. Matches the pack. Unsafe without a sandbox.
2. Declarative generator: `param_schema` (int range, decimal range with step, choice list, constraints) and an expression string for the answer, run by a small whitelist evaluator written with the standard library `ast` module. No dependency.
3. Add `sympy` now. Gives symbolic checks. One dependency (BSD-3), larger attack surface if used on untrusted text.

## Decision
Option 2 for slice 1. Contract:
- `ItemTemplate.param_schema` lists named params. Kinds: `int` (min, max), `decimal` (min, max, step), `choice` (values). Constraints are expressions over the param names and must be true.
- `answer_spec` is JSON with a `family` and its data. `numeric_calc`: `expression`, `tolerance` (abs and rel), `unit` (optional), `decimals`. `mcq_param`: `correct` (text with slots), `distractors` (list of text with slots and an optional misconception tag), `shuffle` true.
- The evaluator accepts numbers, param names, `+ - * / // % **` (exponent limited), `abs`, `round`, `min`, `max`. It rejects attribute access, calls to other names, comprehensions, strings over a size and any expression over a node limit. Tests cover each rejection.
- The seed is `sha256(user_id, template_id, attempt_no)`; the same seed gives the same instance. Constraint failure retries up to a limit, then raises.
- Slots in the stem use `{name}`; EN and AR stems use the same names. A missing slot fails validation.
- A template edit after publish creates version + 1. Instances keep the version they were made from, so a past attempt can be explained.
- `sympy` (family `expression`) and `generator_code` need their own ADR with an isolation answer. Not in slice 1.

## Consequences
- No new dependency, no code execution from stored text.
- Fewer template shapes than the pack (no free-form generators). Enough for ROAS, CAC, LTV, unit conversion, simple statistics and parameterized MCQ. Families that need a program stay for later.
- The validator (plan T7) can render 50 seeds fast because the evaluator is pure.
- Shortcut: the evaluator is not a full math engine; upgrade when `expression` family is scheduled.
