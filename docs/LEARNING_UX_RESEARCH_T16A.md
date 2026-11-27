# T-16 Part A: Learning product research

Date fetched: 2026-11-27. Research only. No code changed.

Tags: **[V]** fetched today. **[IN]** from the owner pack, via `/home/ec2-user/projects/_shared/PRICING_RESEARCH.md`. **[A]** my judgment.

## 1. Limit of this study

Most competitor pages blocked the fetch or showed only a home page. Home pages do not show features like captions or adaptive paths. So I score only what I saw. "Not fetched" means I did not guess. Part B must not rest on this file alone. A human with a browser should check the "not fetched" cells before Part B starts.

Prices are not redone. See `/home/ec2-user/projects/_shared/PRICING_RESEARCH.md` section 4.1. Examples there: almentor EGP 399.99 a month [IN, V in that file], Coursera Plus EGP 929.99 a month [IN], Nagwa EGP 400-520 a month per subject [IN], Edraak, Rwaq, Doroob, DEPI free [IN].

## 2. Fetch log

| Product | URL | Result today | Tag |
|---|---|---|---|
| almentor | https://www.almentor.net/ and https://www.almentor.net/en/plans | Fetched. | V |
| Rwaq | https://rwaq.org/ | Fetched (www redirect followed to rwaq.org). | V |
| Coursera | https://www.coursera.org/ | Fetched. Accessibility page: 404. Plus page: 404. Help centre: redirect to another site, not followed. | V |
| Edraak | https://www.edraak.org/ and /en/ | Fetched but only a "browser not supported" notice. No content. | V (empty) |
| Udemy | https://www.udemy.com/ and /accessibility/ | Not fetched (403). | - |
| Nagwa | https://www.nagwa.com/en/, /ar/, /en/plans/ | Not fetched (403). | - |
| Twal | https://twal.org/ is a different site (a researcher's page). https://www.twal.academy/ does not resolve. https://www.twalacademy.com/ has an expired certificate. | Not fetched. Twal Academy price is in the pricing file only [IN]. | - |
| Doroob | https://doroob.sa/ and /en | Page returned no readable text. | - |
| DEPI | https://depi.gov.eg/ (418), /en (418), https://learn.depi.gov.eg/ (no DNS) | Not fetched. | - |

## 3. What I saw, per product

| Product | Core learning features seen | Source tag |
|---|---|---|
| almentor | 1,000+ video courses in Arabic. Offline download. Short "clips" mode. Audio-only listening ("close the screen"). Exam-prep course with Google Cloud (Generative AI Leader). Business plan with learner progress reports. Plans list: all courses, ad-free, many devices, offline. Not seen: adaptive path, AI feedback, projects, practice engine. | V |
| Rwaq | 1,000+ courses, 300+ lecturers, 5.5M learners (their claim). Completion certificate with issue date. Business plan with learner progress reports. Not seen: adaptive path, AI feedback, projects, practice. | V |
| Coursera | Home page only: Black Friday offer, "AI Series", career-goal chooser ("Start my career", "Grow in my current role"). Not seen: Coach, graded practice, peer review, captions. | V (home only) |
| Edraak | Not seen. | V (empty) |
| Udemy, Nagwa, Twal, Doroob, DEPI | Not fetched. | - |

Feature claims from memory (for example Coursera has transcripts and graded quizzes) are [A] and are not scored below.

## 4. Accessibility and Arabic UX score

Scale: 0 to 3 per item. "n/s" = not seen, not scored. A score needs something I saw on a fetched page.

| Product | Captions | Transcripts | RTL video player | Reading level | What I saw |
|---|---|---|---|---|---|
| almentor | n/s | n/s | n/s | n/s | Arabic page is real text and reads right to left in the extract. Audio-only mode exists (a non-visual way to learn) [V]. |
| Rwaq | n/s | n/s | n/s | n/s | Arabic text page. Certificate shows Arabic date [V]. |
| Coursera | n/s | n/s | n/s | n/s | English home page. No access page found (404). |
| Edraak | n/s | n/s | n/s | n/s | Page gives only a "browser not supported" message. A learner on an old phone gets nothing [V]. |
| Udemy, Nagwa, Twal, Doroob, DEPI | not fetched | not fetched | not fetched | not fetched | - |

Result: **no competitor can be scored on captions, transcripts, RTL player or reading level from today's fetch.** [A] Do this as a manual check in a browser (Arabic and English, 360 px, keyboard only, one lesson each) before Part B copies any design.

## 5. Adopt / adapt / reject for USAM

Rule used: adopt only if I saw it today. Adapt if the idea is sound but I saw too little. All rows are tied to a Part B candidate.

| Part B candidate | Idea | Evidence | Decision | Why |
|---|---|---|---|---|
| Practice in every domain | Short clips and audio-only mode (almentor) | almentor home page, "clips" and "listen with screen off" [V] | **Adapt** | Audio-only is a good non-visual path. USAM exercises need their own text or audio alternative (Part B rule). |
| Progress tracking | Progress reports for teams (almentor, Rwaq) | Both business sections [V] | **Adapt** | Seen only for businesses. For a single learner, show lesson completion = completed / started (PLAN T-16 metric). Must survive page reload. |
| Progress tracking | Completion certificate with date (Rwaq) | Rwaq certificate sample [V] | **Adopt** | Cheap, learners value it [A]. Needs text version, not image only. |
| Adaptive path | Goal chooser at the start (Coursera) | Coursera home "What brings you to Coursera today?" [V] | **Adapt** | Use the goal answer as the first input for the path. Result of each step must change the next step (PLAN T-16 test). |
| Adaptive path | Full adaptive engines | Not seen at any product | **Reject for now** | No evidence today. Wait for Part A re-check. [A] |
| AI explanation and rubric feedback | AI tutor and graded feedback | Only "AI Series" and Google exam prep names seen. No tutor seen [V] | **Adapt** | USAM already plans Arabic AI tutoring [IN, pricing file section 4.1]. Feedback must cite the rubric. Use the T-05c cost cap before launch. |
| Project and challenge mode | Projects, challenges | Not seen at any product | **Adapt** | No competitor evidence. Build from USAM course action cards, human approval before publish (PLAN T-16 Part B). Needs a text-only way to do each challenge. |
| Any | Offline download (almentor) | almentor plans page [V] | **Adapt** | Useful for weak connections [A]. Not a Part B candidate. Note for later. |
| Any | Pages that show nothing on older browsers (Edraak) | Edraak message [V] | **Reject** | USAM must show content on any browser, with a plain fallback. |

## 6. Part B rules (carried from PLAN T-16)

- Each interactive exercise has a non-visual alternative (text or audio).
- Animation respects reduced motion.
- AI features use the T-05c cost cap before launch.
- No "3x" target. Any target needs metric, baseline, tool, sample. Candidate metric: lesson completion = completed / started lessons from `analytics`. Baseline first.

## 7. Gaps to close before Part B starts

1. Manual check of almentor, Rwaq, Coursera, Udemy, Nagwa, Twal Academy, Edraak, Doroob, DEPI in a real browser. Fill section 4.
2. Find the right Twal Academy web address (not twal.org).
3. Ask the owner which learner feedback exists (surveys, support tickets), because competitor pages did not show what learners value. Part B waits for that (PLAN T-16 r1).

Not done: no learner interviews, no hands-on use of any product, no live USAM check.
