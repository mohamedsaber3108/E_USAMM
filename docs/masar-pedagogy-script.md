# Masar tutor pedagogy script (P27-06)

Flag: `MASAR_TUTOR_PEDAGOGY_ENABLED` (default off). Off means the tutor prompt is the old one, byte for byte.

## The script (EN and AR in `services/masar_pedagogy.py`)

1. Activate prior knowledge.
2. One guiding question first.
3. Help one small step at a time.
4. Check understanding.
5. Short summary (two sentences at most).

Arabic uses the `tutor_respond` register from `services/dialect_policy.py`.

## No answer before an attempt

`TutorHelpView` reads `card_id` (the Card id) from the request. It asks the database for a
`CardAttempt` of this user on this card. Found: the prompt lets Masar explain the answer step by step.
Not found, or no `card_id`: the prompt forbids stating the answer. Anything else the client sends
(`attempted`, a draft answer) is ignored.

## Score replies

```
python manage.py eval_masar_tutor --golden golden.json --mock
```

Golden file: a JSON list of `{"id","lang","question","card_content","answer_key","attempted","mock_reply"}`.
Rules: answer key not in the reply (unless attempted), a question mark, at most 5 list steps, reply language
matches `lang`. Exit code is non-zero when a case fails.

Live run (manual, spends AI budget): drop `--mock`, set `MASAR_TUTOR_PEDAGOGY_ENABLED=True` in the
environment, then record the results in the same style as `docs/masar-pilot-run-notes.md`.
