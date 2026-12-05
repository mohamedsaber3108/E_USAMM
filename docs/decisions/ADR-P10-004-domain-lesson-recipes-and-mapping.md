# ADR-P10-004: Domain lesson recipes and the mapping of every Domain

Status: proposed. Default taken, owner may change. Phase P10 (A4).

## Context
The pack wants `Domain.lesson_recipe` JSON used by generation, Studio defaults and quality checks, and an ADR that maps every existing `Domain` to a recipe (new recipes where none fit). `courses.Domain` has no such field. `Domain.DOMAIN_SLUGS` lists 12 slugs. Seed commands also create other slugs with `get_or_create` (`product-management`, `ux-ui-design`, `technology` appear in code). The live Domain table was not read, so the real set is UNKNOWN. The step names in the pack match P02 card variants, which are not merged.

## Options
1. Nullable JSON field on `Domain`; recipes defined in code as named presets; a seed command fills empty fields from a slug map.
2. A new `LessonRecipe` table and an FK from `Domain`.
3. Recipes in code only, no DB field.

## Decision
Option 1. It is the pack's shape, needs one nullable column, and admin can edit a recipe without a deploy. A table (option 2) adds joins for five to six presets. Code only (option 3) cannot be edited by admin.

Recipe shape: `{"recipe": "<name>", "version": 1, "steps": ["<step>", ...]}`. Steps are checked against a constant list in code. The list holds step names from the pack (predict_output, worked_example_trace, code_challenge, spot_the_error, decision_dilemma, framework, case_study, scenario, build_artifact, predict_behavior, visual_explainer, equation, worked_example, simulation, mixed_problems, compare_examples, principle, real_examples, sketch, simulation_pack, dialogue_situation, models_and_mistakes, ai_socratic, flashcard_deck). The check does not need the P02 variant to exist. A step with no matching variant at use time is skipped and logged.

Presets (from the pack, A4):

| Preset | Steps |
|---|---|
| programming | predict_output, worked_example_trace, code_challenge, spot_the_error |
| business | decision_dilemma, framework, case_study, scenario, build_artifact |
| engineering_science | predict_behavior, visual_explainer, equation, worked_example, simulation, mixed_problems |
| marketing_design | compare_examples, principle, real_examples, build_artifact, sketch, simulation_pack |
| languages_soft | dialogue_situation, models_and_mistakes, ai_socratic, flashcard_deck |
| investigation (new, proposed) | scenario, evidence_review, hypothesis, spot_the_error, simulation |

Mapping of the 12 slugs in `DOMAIN_SLUGS`:

| Domain slug | Preset | Why |
|---|---|---|
| programming | programming | The pack's own example. |
| ai-ml | programming | Code and notebooks are the main work. Weak fit for theory-heavy courses; owner may change. |
| data | investigation | Work is finding the cause in data. Proposed new preset. |
| cybersecurity | investigation | Hidden root cause and clues; matches the `investigation` simulation kind (decision S2). |
| business | business | Pack. |
| entrepreneurship | business | Decisions and artifacts. |
| freelancing | business | Client cases and scenarios. |
| marketing | marketing_design | Pack. |
| design | marketing_design | Pack. |
| soft-skills | languages_soft | Pack. |
| productivity | languages_soft | Habits and dialogue practice fit better than systems work. Weak fit. |
| personal-dev | languages_soft | Same. |

Not mapped, by rule: any Domain whose slug is not in this table (for example `product-management`, `ux-ui-design`, `technology` if they exist live). Their field stays null and behaviour is as today. The seed command lists them in its dry-run output so admin can choose. `engineering_science` has no matching slug in the current list; it is kept for a future Engineering or Science domain. No domain named Languages exists in the list; `languages_soft` is used by soft skills only.

Seed rule: dry run is the default. `--apply` fills only empty `lesson_recipe`. It never overwrites an admin edit and never deletes.

## Consequences
- Generation, Studio and quality checks do not read the field in slice 1. Each consumer is a later task that waits for P02 variants, P16 gates and P07 Studio.
- The `investigation` preset and the two weak fits are proposals. They carry the label "default taken, owner may change".
- Domain slugs outside the list get no recipe until someone maps them.
