# ADR-P16-005: KnowledgeAsset waits for chunks and TermBase (slice 2)

Status: proposed (default taken, owner may change).

## Context
- Pack A3 adds `KnowledgeAsset` (definition, misconception, worked and faded example, analogy, local case, expert heuristic, prerequisite check, transfer task) linked to `Concept` and to chunks, drafted by AI, reviewed by a human, with citations.
- Chunks (`SourceChunk`) exist only on the unmerged P15 branch. `knowledge.Term` (TermBase) is created by P17 and is not built. Generators must use it (file 07).
- `Concept` exists, but `CourseConceptMap` is written nowhere in code outside admin (grep), and the Card model has no concept link on main (P01 and P02 add one).
- The Bar rule "at least 2 misconceptions per objective" has no data source today.

## Options
| Option | For | Against |
|---|---|---|
| A. Build the model in slice 1 | Early start | Citations point to chunks that do not exist on main; assets would be empty or uncited |
| B. Wait for P15 chunks and the P01/P02 concept link, then build | Assets can carry real citations | Slice 1 has no content-type richness |
| C. Free-text assets with no citation | Fast | Breaks rights and grounding rules |

## Decision
B. Slice 1 adds nothing for assets. Slice 2 starts when P15 task 4 (chunks) is on main. Fields planned: `kind`, `concept` FK, `language`, `text`, `text_ar`, `status` (draft, approved, retired), `citations` to chunks, `created_by`, `reviewed_by`. AI drafts stay draft until a human approves (project rule). The per-objective quota check is a Bar gate 5 input and stays `not_run` until then.

## Consequences
- The Bar reports the misconception quota as `not_run`, not as a pass.
- Undo: nothing to undo in slice 1.
- Risk: later slices depend on P15 and P17 order. File 07 already places P15 before P16 and P17 after P02.
