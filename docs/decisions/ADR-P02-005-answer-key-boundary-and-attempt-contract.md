# ADR-P02-005: Answer-key boundary and attempt contract

Status: proposed. Phase P02 (A1, A2). Related: PE2, ADR-P01-002.

## Context
- `CardSerializer` and `CardWithProgressSerializer` (`backend/api/courses/serializers.py`) return all of `Card.details`, including `correctAnswer`, to every client. `CoursePlayer.tsx` uses it to colour options.
- The P01 `LearnPlayer` loads cards the same way (`coursesApi.fetchContent`).
- New variants carry data that must stay on the server: hidden tests, `solution`, rubric, correct order or pairs.
- The P01 attempt endpoint returns `is_correct`, `score`, `feedback`, `attempts`, `lesson`, `next_card_id`. A2 wants more.

## Options
1. Strip keys in the existing serializers. Breaks `CoursePlayer`, which reads `correctAnswer` client-side.
2. A new learner-safe card read for the journey player only; legacy serializers stay.
3. Keep sending keys and trust the client.

## Decision
Option 2.
- New service `card_public.py` returns `details` with a per-variant list of server-only keys removed (`correctAnswer`, `solution`, hidden tests, rubric, correct order/pairs/blanks). The list is part of the variant registry in `card_variants.py`.
- The journey card endpoint uses it, under the existing journey flag and checks (flag, auth, v2 course, enrolment 403, unlock 423).
- The attempt response is extended additively. Old keys stay. New keys: `per_option_feedback`, `misconception_id` (optional), `review_card_id` (optional), `next_step {type, target_id}`, `mastery_delta` (after plan task 8). The explanation and per-option text are shown only after an attempt, so they come from the attempt response, not the card read.
- Legacy `reveal`/`complete` endpoints and `CoursePlayer` are not changed. The old player still exposes keys; that is a known limit until v1 courses move to the journey player (later P01/P02 slice).

## Consequences
- For v2 courses, a learner cannot read the answer before answering.
- Two read paths for cards exist until the old player is retired.
- Tests must assert the answer keys are absent from the learner read for each variant.
