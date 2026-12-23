# Career practice content: merge plan (FT-25 step 3)

Status: proposal with working code. Nothing is active. Nothing in `backend/api/practice/` models, views, graders or
migrations changed, and `backend/api/simulations/` is untouched. The owner of this repo decides whether to keep it.

## What E-Career had

| Career part | What it is | Where it lands here |
|---|---|---|
| Assessments and questions (`apps/assessment`) | Fixed questions: single choice, multiple choice, essay, coding (starter code and test cases) | Imported as inactive `PracticeProblem` rows (this branch) |
| Attempts, results, badges | Personal data of Career users | **Not moved.** No file here holds it |
| Interview practice (`apps/interviews`, text and voice) | AI mock interview sessions | **Not merged.** Kept as its own module for now. Overlaps with `simulations`; that decision is yours |
| Coding practice (`coding_service`, `code_execution`) | AI-made coding tasks, run in a sandbox | **Not merged.** Needs the secure runner of P14 A4, which is not built yet |

The full snapshot of Career's code is in `docs/incoming/career-practice-export/` for reading. It is not installed and is
outside `backend/`, so no test or build picks it up.

## The choice made, and why

**Keep this repo's data model. Import into `PracticeProblem`, not `ItemTemplate`.**

- `services/practice_validator.py` needs a non-empty `param_schema` and at least half of 50 rendered stems to differ.
  A Career question is one fixed question, so it can never pass. Forcing it in would need a fake parameter.
- `PracticeProblem` is the static exercise this repo already runs (P14 doc, section 0: the old model keeps working as a
  "static template").
- Every imported row is **inactive** and tagged `career-import` and `career:<assessment id>:<question id>`. Nothing
  reaches a learner until a person reviews and switches it on.
- The other reading: turn each good question into a parameterised `ItemTemplate`. That is authoring (choose the numbers,
  write distractors, pass the validator), not an import. Do it later, per question, for the ones worth it.

If you prefer the other reading, delete this branch's command. Nothing else depends on it.

## How a question maps

| Career type | `problem_type` | Notes |
|---|---|---|
| `single_choice`, `multiple_choice` | `conceptual` | Options listed in the prompt. The correct answer goes in `evaluation_guidance` and `solution`, never in the prompt |
| `essay` | `written` | Generic guidance. A reviewer should add a real rubric |
| `coding` | `coding` | `language` is set to `python` (Career's coding service defaults to it). Starter code is kept. Test cases go in `evaluation_guidance` as reference. They are not run |
| anything else (`practical`) | skipped | Reported by the command with a reason |

A question with no text, no id, fewer than two options, or no correct answer is skipped and reported. It is never guessed.

## How to run it

1. In E-Career: `python manage.py export_practice_content --out career_practice_content.json` (read only, no user data).
2. Here, dry run: `python manage.py import_career_practice --file career_practice_content.json`
3. Here, create: `python manage.py import_career_practice --file career_practice_content.json --commit`
4. Review the rows in the admin (filter by the `career-import` tag), fix the prompt and the guidance, then switch on.

A second `--commit` creates nothing new: a question that has its `career:` tag is skipped. Existing problems are never
edited or deleted.

## Risks to check on review

- Career text is untrusted (an author could have written anything). It is stored as data. The AI evaluator reads the
  guidance, so read it before switching a row on.
- Arabic: the export has one language. `title_ar` and `prompt_ar` stay empty.
- Duplicates with your own problems are not detected by meaning, only by the Career tag.

## Undo

The import only adds rows. To undo it, delete the rows tagged `career-import` in the admin. Nothing else changed.

## Still waiting

Deleting the Career copy waits for your confirmation of this plan and the owner's go-ahead (FT-25 step 4).
