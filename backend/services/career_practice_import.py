"""Map E-Career practice content onto the existing ``PracticeProblem`` model (FT-25 step 3).

Pure Python: no Django models, no network, no database. The management command ``import_career_practice`` calls
``map_assessment`` and saves what it returns.

Why ``PracticeProblem`` and not ``ItemTemplate``: the v2 validator (``services/practice_validator.py``) needs a
non-empty ``param_schema`` and at least half of 50 rendered stems to differ. A Career question is one fixed
question, so it can never pass that check. ``PracticeProblem`` is the static exercise this repo already runs. A
developer can later turn a good question into a parameterised ``ItemTemplate``; that is authoring work, not an import.

Input is the file written by E-Career's ``manage.py export_practice_content`` (schema ``career-practice-content/v1``).
Every imported problem is created INACTIVE (``is_active=False``). Nothing reaches a learner until a person reviews it.
Career content is untrusted text: it is stored as data, never run, never used as an instruction.
"""
from __future__ import annotations

import json

SCHEMA = "career-practice-content/v1"
TAG_IMPORT = "career-import"
TAG_PREFIX = "career:"
MAX_TITLE = 200
MAX_SKILL = 120
DIFFICULTIES = {"beginner", "intermediate", "advanced"}
CHOICE_TYPES = {"single_choice", "multiple_choice"}


class ImportFileError(ValueError):
    """The file is not a Career practice export this importer understands."""


def load_export(text: str) -> dict:
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ImportFileError("not valid JSON: %s" % exc) from None
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ImportFileError("unknown schema; expected %r" % SCHEMA)
    if not isinstance(data.get("assessments"), list):
        raise ImportFileError("assessments must be a list")
    return data


def source_tag(assessment_id, question_id) -> str:
    """The one tag that names a Career question. A second import finds the problem by it and skips it."""
    return "%s%s:%s" % (TAG_PREFIX, assessment_id, question_id)


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _option_text(option) -> str:
    """Options come as plain strings or as {id, text} / {label} objects."""
    if isinstance(option, str):
        return option.strip()
    if isinstance(option, dict):
        for key in ("text", "label", "value", "title"):
            if isinstance(option.get(key), str):
                return option[key].strip()
    return ""


def _option_id(option, index):
    if isinstance(option, dict) and "id" in option:
        return option["id"]
    return index


def correct_texts(options, correct) -> list[str]:
    """The text of every correct option, whether the key is a text, a position, an id or a list of those."""
    texts = [_option_text(o) for o in options]
    ids = [_option_id(o, i) for i, o in enumerate(options)]
    keys = correct if isinstance(correct, list) else [correct]
    out = []
    for key in keys:
        found = None
        if isinstance(key, str) and key.strip() in texts:
            found = key.strip()
        elif key in ids:  # an id or a 0-based position
            found = texts[ids.index(key)]
        elif isinstance(key, str) and key.strip().isdigit() and int(key) in ids:
            found = texts[ids.index(int(key))]
        elif isinstance(key, str) and key.strip():
            found = key.strip()  # free text the exporter could not match to an option
        if found and found not in out:
            out.append(found)
    return out


def _difficulty(value) -> str:
    return value if value in DIFFICULTIES else "intermediate"


def _pass_score(value) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 100 else 60


def _problem(assessment: dict, question: dict, **fields) -> dict:
    skills = [s for s in (assessment.get("skills") or []) if isinstance(s, str) and s.strip()]
    base = {
        "title": (_text(question.get("title")) or _text(assessment.get("title")) or "Career question")[:MAX_TITLE],
        "difficulty": _difficulty(assessment.get("difficulty")),
        "skill": (skills[0] if skills else "")[:MAX_SKILL],
        "pass_score": _pass_score(assessment.get("passing_score")),
        "tags": [TAG_IMPORT, source_tag(assessment.get("id"), question.get("id"))] + skills[:5],
        "is_active": False,  # reviewed by a person before any learner sees it
        "title_ar": "",
        "prompt_ar": "",
        "language": "",
        "starter_code": "",
        "expected_output": "",
        "evaluation_guidance": "",
        "solution": "",
    }
    base.update(fields)
    return base


def map_question(assessment: dict, question: dict):
    """One ``PracticeProblem`` field dict, or ``(None, reason)`` when the question cannot be mapped honestly."""
    if not isinstance(question, dict) or not question.get("id"):
        return None, "question has no id"
    kind = question.get("type")
    prompt = _text(question.get("description")) or _text(question.get("title"))
    if not prompt:
        return None, "question has no text"
    if kind == "coding":
        cases = question.get("test_cases") if isinstance(question.get("test_cases"), list) else []
        guidance = "Reference test cases (not shown to the learner): %s" % json.dumps(cases, ensure_ascii=False) if cases else ""
        return _problem(
            assessment, question, problem_type="coding", prompt=prompt, language="python",
            starter_code=question.get("starter_code") if isinstance(question.get("starter_code"), str) else "",
            evaluation_guidance=guidance,
            objective="Solve the task so that the reference test cases pass.",
        ), None
    if kind in CHOICE_TYPES:
        options = question.get("options") if isinstance(question.get("options"), list) else []
        texts = [t for t in (_option_text(o) for o in options) if t]
        right = correct_texts(options, question.get("correct_answer"))
        if len(texts) < 2 or not right:
            return None, "choice question without options or without a correct answer"
        listed = "\n".join("- %s" % t for t in texts)
        how = "Choose all the correct options." if kind == "multiple_choice" else "Choose the one correct option."
        return _problem(
            assessment, question, problem_type="conceptual", prompt="%s\n\n%s\n%s" % (prompt, how, listed),
            evaluation_guidance=("The correct answer is: %s. Mark the answer correct only when the learner's choice "
                                 "matches exactly. Do not reveal the answer before they submit." % "; ".join(right)),
            solution="; ".join(right),
            objective="Pick the right answer and know why.",
        ), None
    if kind == "essay":
        return _problem(
            assessment, question, problem_type="written", prompt=prompt,
            evaluation_guidance="A strong answer addresses every part of the question with reasons and an example.",
            objective="Explain your answer in your own words.",
        ), None
    return None, "question type %r has no matching problem type" % (kind,)


def map_assessment(assessment: dict):
    """Return ``(problems, skipped)``. ``skipped`` is a list of ``(question_id, reason)``."""
    problems, skipped = [], []
    for question in assessment.get("questions") or []:
        problem, reason = map_question(assessment, question)
        if problem is None:
            skipped.append((question.get("id") if isinstance(question, dict) else None, reason))
        else:
            problems.append(problem)
    return problems, skipped
