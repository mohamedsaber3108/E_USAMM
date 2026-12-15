"""P14 T7: validator for practice item templates (ADR-P14-002, ADR-P14-003).

Renders 50 seeds per template and checks, with the real generator and graders:

* the reference answer from ``answer_spec`` grades correct;
* every wrong mutant grades not correct (``mcq_param``: every other option;
  ``numeric_calc``: off by tolerance, sign flip, unit swap, off by one);
* exactly one option is correct (``mcq_param``);
* duplicate stems stay under ``MAX_DUPLICATE_RATIO``;
* English and Arabic both render (Arabic text must hold Arabic letters).

``validate_template`` returns a plain dict (the ``validation_report``). It
carries ``content_hash``: the report only counts while the template content
still hashes the same, so an edit after validation needs a new run. The
publish guard in ``ItemTemplate`` reads ``report_allows_publish``.

Takes any object with the template fields (a model row or a stub). No DB access.

Mutation check (P14 S2 T08): every family sends wrong answers to the real grader
(multi_select and design_critique: dropped, added, swapped and all-wrong picks).
A wrong answer that grades correct fails the template. The report carries
``mutation: {tried, killed}`` and the ``mutation_ran`` check needs tried > 0.

shortcut: the mutants are fixed rules (one wrong thing at a time). Add
author-written wrong solutions when code runs on the server (P14-S2-T01).
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from decimal import Decimal

from services.practice_generator import (
    GeneratorError,
    evaluate_expression,
    generate_instance,
    render_stem,
)
from services.practice_graders import (
    GraderSpecError,
    build_mcq_options,
    grade_code_trace,
    grade_mcq_param,
    grade_multi_select,
    grade_numeric_calc,
    normalize_trace,
    parse_number,
)
from services.practice_sql_expr import (
    grade_expression,
    grade_sql_query,
    reference_result,
    same_result,
    sql_rows,
)
from services.practice_sql_runner import RunnerFault
from services.practice_visuals import build_chart, build_log, build_regions, grade_design_critique

FAMILIES = (
    "mcq_param", "numeric_calc", "multi_select", "code_trace",
    "chart_read", "diagnosis_logs", "design_critique", "sql_query", "expression",
)

SEEDS = 50
MAX_DUPLICATE_RATIO = 0.5  # at least half of the 50 stems must differ
MIN_MCQ_OPTIONS = 3
SEED_MOD = 2 ** 62  # same as the learner view: ItemInstance.seed is a BigIntegerField
VALIDATOR_USER = "validator"
_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")
_HASH_FIELDS = ("family", "stem", "stem_ar", "title", "title_ar", "param_schema", "answer_spec")
MAX_FAILURE_LINES = 20


def content_hash(tpl) -> str:
    """sha256 of the fields that decide what a learner sees and how it is graded."""
    data = {name: getattr(tpl, name, None) for name in _HASH_FIELDS}
    raw = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def report_allows_publish(tpl) -> bool:
    """True only for a passing report made for the current content and version."""
    rep = getattr(tpl, "validation_report", None)
    return (
        isinstance(rep, dict)
        and rep.get("passed") is True
        and rep.get("content_hash") == content_hash(tpl)
        and rep.get("version") == getattr(tpl, "version", None)
    )


def _split_schema(param_schema):
    """The view accepts a list or ``{"params": [...], "constraints": [...]}``."""
    if isinstance(param_schema, dict):
        return param_schema.get("params"), param_schema.get("constraints") or []
    return param_schema, []


class _Run:
    def __init__(self):
        self.checks = {}
        self.failures = []
        self.tried = 0  # wrong answers sent to the grader (mutants)
        self.killed = 0  # of those, how many the grader refused

    def check(self, name, ok, detail=""):
        if name.startswith("mutant"):
            self.tried += 1
            self.killed += 1 if ok else 0
        slot = self.checks.setdefault(name, {"passed": True, "detail": ""})
        if not ok:
            slot["passed"] = False
            if not slot["detail"]:
                slot["detail"] = detail
            if len(self.failures) < MAX_FAILURE_LINES:
                self.failures.append("%s: %s" % (name, detail))


def _tolerance_step(spec, expected: Decimal) -> Decimal:
    tol = spec.get("tolerance") or {}
    t_abs = parse_number(tol.get("abs", 0)) or Decimal(0)
    t_rel = parse_number(tol.get("rel", 0)) or Decimal(0)
    return max(t_abs, t_rel * abs(expected))


def _check_mcq(run, spec, inst):
    params, seed = inst["params"], inst["seed"]
    try:
        options = build_mcq_options(spec, params, seed)
        want = render_stem(spec.get("correct"), {k: str(v) for k, v in params.items()}, "option")
    except (GraderSpecError, GeneratorError) as exc:
        run.check("answer_spec", False, "seed %s: %s" % (seed, exc))
        return
    run.check("options_count", len(options) >= MIN_MCQ_OPTIONS, "needs at least %d options" % MIN_MCQ_OPTIONS)
    right = [o["id"] for o in options if o["text"].strip() == want.strip()]
    if len(right) != 1:
        run.check("one_correct", False, "seed %s: %d options match the reference answer" % (seed, len(right)))
        return
    graded = {o["id"]: grade_mcq_param(spec, params, seed, {"choice": o["id"]})["correct"] for o in options}
    run.check("reference_correct", graded[right[0]] is True, "seed %s: reference option grades wrong" % seed)
    survivors = [i for i, ok in graded.items() if ok and i != right[0]]
    run.check("mutants_fail", not survivors, "seed %s: wrong option(s) %s grade correct" % (seed, survivors))
    run.check("one_correct", sum(graded.values()) == 1, "seed %s: %d options grade correct" % (seed, sum(graded.values())))


def _check_numeric(run, spec, inst):
    params, seed = inst["params"], inst["seed"]
    unit = spec.get("unit")
    try:
        expected = parse_number(evaluate_expression(spec.get("expression"), params))
    except GeneratorError as exc:
        run.check("answer_spec", False, "seed %s: %s" % (seed, exc))
        return
    if expected is None:
        run.check("answer_spec", False, "seed %s: expression gives no number" % seed)
        return

    def grade(value, unit_text=unit):
        sub = {"value": format(Decimal(value), "f")}
        if unit_text is not None:
            sub["unit"] = unit_text
        return grade_numeric_calc(spec, params, sub)["correct"]

    try:
        run.check("reference_correct", grade(expected) is True, "seed %s: reference answer grades wrong" % seed)
        step = _tolerance_step(spec, expected)
        mutants = {"off_by_one": [expected + max(Decimal(1), 2 * step), expected - max(Decimal(1), 2 * step)]}
        if step > 0:
            mutants["off_by_tolerance"] = [expected + step * Decimal("1.5") + Decimal("0.0001")]
        if expected != 0:
            mutants["sign_flip"] = [-expected]
        for name, values in mutants.items():
            alive = [str(v) for v in values if grade(v)]
            run.check("mutant_" + name, not alive, "seed %s: wrong value %s grades correct" % (seed, ", ".join(alive)))
        if unit is not None:
            run.check("mutant_unit_swap", not grade(expected, unit + "-x"), "seed %s: wrong unit grades correct" % seed)
            run.check("mutant_unit_missing", not grade(expected, None), "seed %s: missing unit grades correct" % seed)
    except GraderSpecError as exc:
        run.check("answer_spec", False, "seed %s: %s" % (seed, exc))


def _check_multi(run, options, right, grade, seed):
    """Mutants for a pick-many item: every wrong set of picks must grade not correct."""
    options, right = [str(o) for o in options], [str(r) for r in right]
    wrong = [o for o in options if o not in right]
    run.check("reference_correct", grade(right) is True, "seed %s: reference picks grade wrong" % seed)
    mutants = {}
    if len(right) > 1:
        mutants["drop_one"] = right[:-1]
    if wrong:
        mutants["add_wrong"] = right + wrong[:1]
        mutants["swap_one"] = right[1:] + wrong[:1]
        mutants["only_wrong"] = wrong
    for name, picks in mutants.items():
        run.check("mutant_" + name, not grade(picks), "seed %s: wrong picks (%s) grade correct" % (seed, name))


def _check_visual(run, family, spec, inst):
    """The visual part must build for this seed, and the key checks run on the real graders."""
    params, seed = inst["params"], inst["seed"]
    try:
        if family == "chart_read":
            build_chart(spec, params)
            _check_numeric(run, spec, inst)
        elif family == "diagnosis_logs":
            build_log(spec, params)
            _check_mcq(run, spec, inst)
        else:  # design_critique
            ids = [r["id"] for r in build_regions(spec)]
            _check_multi(
                run, ids, spec["flawed"],
                lambda picks: grade_design_critique(spec, {"selected": list(picks)})["correct"], seed,
            )
    except (GraderSpecError, GeneratorError) as exc:
        run.check("answer_spec", False, "seed %s: %s" % (seed, exc))


def _check_trace(run, spec, inst):
    params, seed = inst["params"], inst["seed"]
    mode = spec.get("whitespace", "lines")
    try:
        want = normalize_trace(render_stem(spec.get("expected"), {k: str(v) for k, v in params.items()}, "expected"), mode)
        if not want:
            run.check("answer_spec", False, "seed %s: expected output is empty" % seed)
            return

        def grade(text):
            return grade_code_trace(spec, params, {"output": text})["correct"]

        run.check("reference_correct", grade(want) is True, "seed %s: reference output grades wrong" % seed)
        mutants = {"extra_char": want + "x", "missing_char": want[:-1], "indent": "  " + want}
        if want.swapcase() != want:
            mutants["case"] = want.swapcase()
        if mode == "lines" and " " in want:
            mutants["inner_space"] = want.replace(" ", "  ", 1)
        for name, text in mutants.items():
            if normalize_trace(text, mode) == want:
                continue  # the whitespace rule makes this one equal on purpose
            run.check("mutant_" + name, not grade(text), "seed %s: wrong output (%s) grades correct" % (seed, name))
    except (GraderSpecError, GeneratorError) as exc:
        run.check("answer_spec", False, "seed %s: %s" % (seed, exc))


def _check_sql(run, spec, inst):
    """Reference query grades correct; fixed wrong queries (no rows, one row short, doubled, a constant) do not."""
    seed = inst["seed"]
    run.check(
        "arabic_present", bool(_ARABIC_RE.search(str(spec.get("schema_text_ar") or ""))),
        "schema_text_ar is empty or has no Arabic letters",
    )
    try:
        _, rows = reference_result(spec)
        ref = spec["expected_sql"].strip().rstrip(";")
        run.check("reference_correct", grade_sql_query(spec, {"sql": ref})["correct"] is True,
                  "seed %s: reference query grades wrong" % seed)
        mutants = {
            "no_rows": "SELECT * FROM (%s) LIMIT 0" % ref,
            "doubled": "SELECT * FROM (%s) UNION ALL SELECT * FROM (%s)" % (ref, ref),
            "constant": "SELECT 1",
        }
        if rows:
            mutants["one_short"] = "SELECT * FROM (%s) LIMIT %d" % (ref, len(rows) - 1)
        want = sql_rows(spec, ref)
        for name, text in mutants.items():
            got = sql_rows(spec, text)
            if got is None or same_result(spec, want, got):
                continue  # same result as the reference, or not runnable: not a wrong answer
            run.check("mutant_" + name, not grade_sql_query(spec, {"sql": text})["correct"],
                      "seed %s: wrong query (%s) grades correct" % (seed, name))
    except RunnerFault as exc:  # busy or no child: the report fails with a clear line and validation is run again later
        run.check("sql_runner", False, "SQL runner not available (%s). Validate again in a minute." % exc.kind)
    except GraderSpecError as exc:
        run.check("answer_spec", False, "seed %s: %s" % (seed, exc))


def _check_expression(run, spec, inst):
    """Reference text grades correct; reference plus one, negated, doubled and halved do not."""
    params, seed = inst["params"], inst["seed"]
    ref = spec.get("expression")
    try:
        if not isinstance(ref, str):
            raise GraderSpecError("expression must be text")

        def grade(text):
            return grade_expression(spec, params, {"expression": text}, seed)["correct"]

        run.check("reference_correct", grade(ref) is True, "seed %s: reference expression grades wrong" % seed)
        mutants = {"plus_one": "(%s)+1" % ref, "negated": "-(%s)" % ref, "doubled": "2*(%s)" % ref,
                   "halved": "(%s)/2" % ref}
        for name, text in mutants.items():
            run.check("mutant_" + name, not grade(text), "seed %s: wrong expression (%s) grades correct" % (seed, name))
    except GraderSpecError as exc:
        run.check("answer_spec", False, "seed %s: %s" % (seed, exc))


def validate_template(tpl, seeds: int = SEEDS) -> dict:
    """Run every check. Never raises for a bad template: failures go in the report."""
    run = _Run()
    family = getattr(tpl, "family", "")
    schema, constraints = _split_schema(getattr(tpl, "param_schema", None))
    spec = getattr(tpl, "answer_spec", None)
    tpl_id = getattr(tpl, "pk", None) or getattr(tpl, "code", "t")

    run.check("family", family in FAMILIES, "unsupported family %r" % (family,))
    run.check("answer_spec", isinstance(spec, dict) and bool(spec), "answer_spec must be a non-empty object")
    run.check("arabic_present", bool((getattr(tpl, "stem_ar", "") or "").strip()), "stem_ar is empty")
    run.check("arabic_present", bool((getattr(tpl, "title_ar", "") or "").strip()), "title_ar is empty")
    run.check("english_present", bool((getattr(tpl, "stem", "") or "").strip()), "stem is empty")

    stems = []
    if run.checks["answer_spec"]["passed"] and run.checks["family"]["passed"]:
        for n in range(1, seeds + 1):
            try:
                inst = generate_instance(
                    template_id=tpl_id, user_id=VALIDATOR_USER, attempt_no=n, param_schema=schema,
                    constraints=constraints, stem=tpl.stem, stem_ar=tpl.stem_ar or "",
                )
            except GeneratorError as exc:
                run.check("render", False, "seed %d: %s" % (n, exc))
                break
            inst["seed"] = inst["seed"] % SEED_MOD
            stems.append(inst["stem"])
            run.check("english_present", bool(inst["stem"].strip()), "seed %d: English stem is empty" % n)
            run.check(
                "arabic_present", bool(_ARABIC_RE.search(inst["stem_ar"])),
                "seed %d: Arabic stem has no Arabic letters" % n,
            )
            if family == "mcq_param":
                _check_mcq(run, spec, inst)
            elif family == "numeric_calc":
                _check_numeric(run, spec, inst)
            elif family == "code_trace":
                _check_trace(run, spec, inst)
            elif family == "sql_query":
                _check_sql(run, spec, inst)
            elif family == "expression":
                _check_expression(run, spec, inst)
            elif family == "multi_select":
                try:
                    _check_multi(
                        run, spec.get("options") or [], spec.get("correct") or [],
                        lambda picks: grade_multi_select(spec, {"selected": list(picks)})["correct"], inst["seed"],
                    )
                except GraderSpecError as exc:
                    run.check("answer_spec", False, "seed %s: %s" % (inst["seed"], exc))
            else:
                _check_visual(run, family, spec, inst)

    if stems:
        dup_ratio = 1 - len(set(stems)) / len(stems)
        run.check(
            "duplicate_stems", dup_ratio <= MAX_DUPLICATE_RATIO,
            "%.0f%% of %d stems repeat (limit %.0f%%)" % (dup_ratio * 100, len(stems), MAX_DUPLICATE_RATIO * 100),
        )
    if stems:
        run.check("reference_correct", "reference_correct" in run.checks, "reference answer was never graded")
        # P14 S2 T08: a template that sent no wrong answer to the grader proves nothing.
        run.check("mutation_ran", run.tried > 0, "no wrong answer was tried against the grader")
    passed = all(c["passed"] for c in run.checks.values()) and len(stems) == seeds
    if not passed and not run.failures:
        run.failures.append("render: fewer than %d seeds rendered" % seeds)
    return {
        "passed": passed,
        "seeds": len(stems),
        "version": getattr(tpl, "version", None),
        "content_hash": content_hash(tpl),
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mutation": {"tried": run.tried, "killed": run.killed},
        "checks": run.checks,
        "failures": run.failures,
    }
