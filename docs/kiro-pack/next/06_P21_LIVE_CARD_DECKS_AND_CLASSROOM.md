# P21 — Live Card Decks: USAM cards replace slides and PowerPoint for every lecture (instructor presents from cards, the class plays along, learners review the same deck afterwards)

Send with `01`, `07`, `09`, `ADR_EDUCATION_OS_INTO_USAM.md`, `P17`, `P19` and `P20`. **Extends P17 cards. It is not a new content system.**

## 0. Owner decision (authoritative)
- **No slides and no PowerPoint anywhere** in programs, diplomas or initiatives. The USAM card experience is the signature of the brand. **Every lecture's material is a Card Deck.**
- A lecture that would normally be about 30 slides becomes a deck of N cards with:
  - explanation in beats;
  - examples;
  - thinking prompts;
  - challenges for the people in the room.
  The deck is built to the highest quality bar.
- **The same deck has four modes:**
  1. **Presenter** (projector/screen);
  2. **Presenter console** (instructor device);
  3. **Audience** (learners' phones join live);
  4. **Self-study** (the learner's guided path before/after class).
- Assessments, tips & tricks, templates and resources live on the platform as usual (P20 A6, P19 A2).
- The admin sets, per program: number of lectures, lecture length and card density. Decks are generated from that.

## 1. What exists (verified) and what is missing
- **Exists:**
  - `courses.Card` + `experience` (P17: beats, scene spec, blocks, card grammar, EN/AR parity, Scene Studio);
  - guided path / explore map (P01/P17);
  - practice items (P14);
  - XP rules (P03);
  - `programs.ProgramSession`;
  - Masar AI companion (`ai_coach`, `masar_personalization_service`).
- **Missing:** a deck concept for lectures, presenter modes, live audience interaction (no real-time layer exists in the code today), speaker notes, live engagement scoring.

## 2. PART A — EXECUTE

### A1. Lecture Deck model (additive)
- `LectureDeck`:
  - program_version, session (FK to `ProgramSession`, nullable for templates);
  - title/_ar, objectives (links to concepts/objectives);
  - target duration (minutes), target card count, density (light | standard | dense);
  - status: draft | review | published;
  - version.
- `DeckCard`:
  - deck, order, `card` FK (reuses `courses.Card` + P17 experience);
  - `segment`: hook | concept | example | think | challenge | practice | recap | exit;
  - `live_kind` (A3, nullable);
  - `speaker_notes` / `speaker_notes_ar` (facilitator script, what to ask, expected answers, common misconceptions, transition line);
  - `timing_minutes`;
  - `audience_visibility`: synced | hidden | after_reveal.
- Program settings (admin): `lectures_count`, `lecture_minutes`, `cards_per_lecture` (default rule: about 1 card per 2–3 minutes, interaction every 5–8 minutes), `languages`, `interaction_level` (low | medium | high).

### A2. Deck grammar (extends P17 Card Grammar; enforced by validator + Quality Bar)
1. A deck opens with a **hook** (question, story, surprising data, prediction) and the **agenda** card.
2. One idea per card. Beats for build-up. No walls of text: this is not a slide-dump.
3. Each concept is followed by an **example** (local/Egyptian when relevant) and, every 5–8 minutes, an **interaction card** (A3).
4. Use the misconceptions from the Canon (P16) for prediction and poll cards.
5. At least one **challenge** per lecture (team or individual) and a **practice** link (P14).
6. Ends with **recap** (sketchnote summary) + **exit ticket** (1–3 questions) + "what's next" and the related assignment (P20 A6).
7. Speaker notes are mandatory for every card (EN and AR). Timing must sum to within ±10% of the lecture length.
8. EN/AR parity, accessibility, reduced motion, readable from the back of a room (projector type scale, high contrast).

### A3. Live interaction cards (new P17 blocks with a `live` flavour)
| live_kind | What happens in the room |
|---|---|
| `poll` | everyone votes from their phone; the results bar animates on screen |
| `quiz` | timed question, points for correct and speed, top-5 shown (optional) |
| `predict` | the room predicts → presenter reveals the animation/answer (P17 predict_reveal) |
| `debate` | two sides vote, then re-vote after the discussion (shows the shift) |
| `word_cloud` / `brainstorm` | short text answers, moderated before display |
| `rank` / `order` | drag to order; the room's average order is shown |
| `case_decision` | mini case with choices, consequences revealed (light version of the simulation engine) |
| `team_challenge` | teams formed automatically or by table; timed task; team leaderboard |
| `think_pair_share` | timer + prompt; optional upload of the pair's answer |
| `confidence_check` | "how sure are you?" 1–4; feeds the instructor's pacing |
| `exit_ticket` | final questions; results go to the tracking dashboard |
Answer keys stay server-only until reveal (P02 protections).

### A4. Four modes of one deck
1. **Presenter view** (`/present/:deckId`):
   - full-screen and keyboard/clicker friendly (→ next beat/card, ← back, B black screen, T timer);
   - a big QR + join code on the agenda card and any interaction card;
   - live results rendered as animated cards.
2. **Presenter console** (`/present/:deckId/console`, on the instructor's laptop or tablet):
   - current and next card preview, speaker notes, timer vs plan;
   - controls: open/close interaction, reveal answer, pick a random participant, start team challenge, skip/insert backup card;
   - attendance count, live confidence meter.
3. **Audience view** (`/join/:code` from the phone; logged-in learners, or guests if the session allows):
   - shows the current card (synced or hidden per card) and interaction inputs;
   - private score and feedback.
   - Works on low bandwidth (text-first, assets cached).
4. **Self-study view**:
   - after (or before) the lecture, the deck appears in the learner's program path as a guided sequence with Next;
   - interaction cards become self-check cards; speaker notes are hidden;
   - instructor-only cards are hidden.

### A5. Real-time layer (new infrastructure, minimal)
- Add **Django Channels** with the existing Redis as the channel layer (verify licence/versions at adoption; ADR in `docs/decisions/`), behind nginx WebSocket proxying. Run as an ASGI service beside the current WSGI app; the deploy block updates nginx + systemd.
- `LiveSession`:
  - deck version, cohort session, presenter;
  - `join_code` (rotating), state (current card, beat, open interaction);
  - settings: anonymous answers, guests allowed, team mode, leaderboard on/off.
- `LiveResponse` (participant, card, answer, correct, latency, points).
- Server-authoritative state. Clients reconnect and resync. Rate limits. Moderation queue for open text.
- **Fallback:** if WebSockets fail, the audience polls every 2 s (SSE/long-poll). If the venue has no internet, the presenter runs the deck from a cached offline bundle and interactions are skipped or done by show of hands.

### A6. Gamification in the room and after it
- Session points (correctness + speed + participation), team points, streak bonus.
- Projected leaderboard (opt-in, nicknames allowed).
- Badges ("Top predictor", "Debate shifter").
- All of it converted to XP through the P03 rules engine (caps, no parallel XP system).
- Participation and exit-ticket results feed P19/P20 tracking as attendance + engagement evidence and the at-risk score.

### A7. AI Deck Builder (inside P19 A3 Program Builder)
1. From the approved outline, generate for each lecture a deck that respects A1 settings + A2 grammar:
   - cards with beats/scenes;
   - examples;
   - interaction cards with keys;
   - speaker notes;
   - timing.
   Grounded in the KB (P15/P16) with citations, and Quality Bar gates.
2. **Instructor tools:**
   - edit in Scene Studio;
   - "simplify / add example / add interaction here / translate check";
   - **rehearsal mode** (timer + notes, no audience);
   - per-lecture **run-of-show** summary.
3. Backup exports (never the primary material):
   - printable PDF handout from cards (static frames + key points);
   - offline presenter bundle.
   **No .pptx export.**

### A8. Admin control
- Program settings (A1).
- Deck list per program/lecture with status.
- Approve/publish.
- Assign the instructor.
- Schedule linked to `ProgramSession`.
- Live session monitor (active rooms, participants, issues).
- Post-lecture report: attendance, participation %, per-card confusion (poll/quiz wrong %), pacing vs plan, exit-ticket results, suggested review cards for the next lecture.
- Feature keys (P13B), each with values in every package:
  - `programs.live_decks`;
  - `programs.live_audience_max`;
  - `programs.deck_ai_builder` (AI credits).

### A9. Tests and gates
- Deck validator (grammar, timing sum, notes present, EN/AR parity).
- Presenter keyboard flow.
- Sync for 200 simulated audience clients (load test).
- Reconnect/resync, answer keys hidden until reveal, moderation, guest rules.
- Offline bundle opens without network.
- RTL presenter layouts.
- Playwright: presenter + console + 3 audience devices.

**Gate:**
1. One pilot lecture deck (about 25 cards, about 60 minutes) is generated, edited and published.
2. It is presented live with 10+ devices joined: polls, quiz, team challenge, exit ticket.
3. The post-lecture report shows the results.
4. The deck appears as self-study in the learners' path.

## 3. Open source (verify licences at adoption; patterns or separate services only for copyleft)
- **In code:**
  - Django Channels + channels-redis (BSD, verify);
  - `qrcode`;
  - existing Motion/React Flow/Recharts renderers (P17);
  - WeasyPrint for the PDF handout.
- **Patterns only:**
  - reveal.js (MIT): speaker view, fragments and multiplex ideas;
  - Slidev (MIT): presenter/remote-control ideas;
  - ClassQuiz (open-source quiz game; check its licence): live quiz flow;
  - AhaSlides/Mentimeter/Kahoot: UX references only.

## 4. PART B — THINK & EXTEND
1. Physical clicker / phone-as-remote for the presenter.
2. Live captions (EN/AR) for accessibility.
3. "Replay the lecture": a deck timeline with the room's results, for absent learners.
4. Instructor marketplace: external instructors teach from USAM decks.
