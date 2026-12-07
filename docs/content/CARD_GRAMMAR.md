# Card Grammar (P17 T2)

Rules for a scene (a card with beats). The machine checks live in `backend/services/card_grammar.py`.
Mode: warn. Findings are shown to the author and the publish gate adds them as warnings. Nothing blocks.

| Rule | What it means | Machine check |
|---|---|---|
| Beat count | 3 to 9 beats | `beat_count` (the validator also enforces it) |
| Words per beat | At most 25 English words and 30 Arabic words | `words_per_beat` |
| Hook first | Beat 1 asks a question or starts with an active moment | `hook_first` (ends with `?` or the Arabic question mark, or is active) |
| Takeaway last | The last beat states the point. It is not a check | `takeaway_last` (last beat has no check and is not a predict or check block) |
| Active moment | The learner does something at least once in every 3 beats | `active_moment` (active = has a check, reveal is click, or block is predict_reveal or micro_check) |
| Alt text | Every element label is real text in both languages, not its id | `alt_text` |
| Glossary | A glossary term used in English uses the glossary Arabic term (or a listed variant) in the same beat | `glossary` (runs only when a glossary is passed) |

Findings look like `{"rule", "severity": "warn", "path", "message"}`.
A scene that fails the validator (`services/scene_spec.py`) returns one `spec_invalid` finding.

Limits (shortcut): hook and takeaway are heuristics on punctuation and beat type. A meaning check needs a person or the later meaning judge.
Narration, captions and Arabic reviewer sign-off are slice 2.
