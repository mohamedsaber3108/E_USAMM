# CARD_AI_JUDGE_ENABLED: two options for the owner (row 23)

## What is true today

- The judge is `backend/services/card_ai_judge.py`. It rates one card on 6 criteria (levels 0 to 3) and returns a score out of the richness points. It is advisory: it saves nothing and gates nothing.
- **No production code calls it.** Only its tests and the flag registry mention it (`grep judge_card backend`). Turning `CARD_AI_JUDGE_ENABLED` ON today changes nothing for anyone.
- When called, it goes through the AI switch, the budgets (`ai_budget.breach`) and the per-user daily cap, then the model router. It needs a user id; with no user it refuses (`no_user`).
- Model: the router picks for the `evaluation` task Amazon Nova Lite first, Nova Micro as fallback (`backend/services/ai_service.py`, lines 270 to 273). Price in the code: Nova Lite 0.00006 USD per 1,000 input tokens and 0.00024 per 1,000 output tokens.
- Results are cached for 7 days per card version, so an unchanged card is not paid for twice.

So the owner question "where does the judge run" is really: **who or what calls it**. Both options need a small code change.

## Cost per card (estimate, not measured)

The router returns no token counts, so the code itself estimates tokens as characters divided by 4. Same method here.

| case | input tokens | output tokens | cost per card |
|---|---|---|---|
| typical card (about 3,500 characters sent, 6 short reasons in 2 languages) | about 900 | about 500 | about 0.0002 USD |
| worst card (field limits reached, 2 tries because the first reply was unreadable) | about 2 x 5,400 | about 2 x 900 | about 0.0011 USD |

Per 1,000 cards: about 0.2 USD typical, at most about 1.1 USD. Real spend shows at `/admin/ai-control` (usage) once it runs. The number of cards in production is not in the repo, so totals below use examples.

## Option A: on demand, in the staff card or course page

- Who calls it: a staff member presses "AI review" on one card (or one course). The request runs inside the web backend. The staff member's own daily AI cap applies.
- Code needed: one staff endpoint plus one button and result panel (EN and AR), flag-gated. No migration if the result is only shown, not stored.
- Cost: only when pressed. One course of 35 cards is about 0.007 USD typical (about 0.04 USD worst).
- Risk: a person waits a few seconds per card; reviewing a whole course means 35 calls, so it should go through the job queue or run one card at a time.
- Kill switch: the flag, plus the existing AI switch and budgets.

## Option B: automatic, in the background job (worker `eusam-rq-worker`)

- Who calls it: a job scores every new or edited card after generation, and stores the score. Needs a system account, because the judge refuses calls with no user and the per-user cap needs an id. That account's daily cap must be sized for the batch.
- Code needed: the job, a table to store the score (an additive migration), and a column in course health. More code than A.
- Cost: every card once, then only edited cards (cache per version). Example: 10,000 existing cards is about 2 USD typical (at most about 11 USD) for the first pass.
- Risk: spend scales with content volume; a bad prompt version re-scores everything (cache key includes `PROMPT_VERSION`).
- Kill switch: the flag, the AI budgets, and removing the job from the schedule.

## Recommendation

Start with **Option A**. It is the smaller change, costs money only when someone uses it, and shows whether the scores are useful before any batch spend. Move to B if staff ask for scores on all cards.

## What you decide

Reply with "Option A" or "Option B". Kiro then builds it in one PR with the flag OFF, tests for ON and OFF, and a smoke test line in `docs/ops/SMOKE_TESTS.md`. Until then leave `CARD_AI_JUDGE_ENABLED` OFF.

## Not checked

- Token counts were not measured with a real call. The prices come from the code table, not from the AWS bill.
- The number of cards in production was not read.
