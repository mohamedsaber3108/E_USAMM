# T-16 Part A: Learning product research

Date fetched: 2026-11-27. Research only. No code changed.

Tags: **[V]** fetched today. **[IN]** from the owner pack, via `/home/ec2-user/projects/_shared/PRICING_RESEARCH.md`. **[A]** my judgment.

## 1. Limit of this study

The brief asks for 5 to 8 products, each with a source and a date. **That count is not met.** Only 3 products were seen today (almentor, Rwaq, Coursera home page). Edraak returned an empty notice. Udemy, Nagwa, Twal, Doroob and DEPI were not fetched.

Most competitor pages blocked the fetch or showed only a home page. Home pages do not show features like captions or adaptive paths. So I score only what I saw. "Not fetched" means I did not guess. Part B must not rest on this file alone. A human with a browser should check the "not fetched" cells before Part B starts.

Prices are not redone. See `/home/ec2-user/projects/_shared/PRICING_RESEARCH.md` section 4.1. Examples there: almentor EGP 399.99 a month [IN, V in that file], Coursera Plus EGP 929.99 a month [IN], Nagwa EGP 400-520 a month per subject [IN], Edraak, Rwaq, Doroob, DEPI free [IN]. Twal Academy is in section 5.2 of the same file: 3 recorded courses for SAR 399, 2 months access [V in that file, fetched 2026-11-26, not re-fetched today].

## 2. Fetch log

| Product | URL | Result today | Date | Tag |
|---|---|---|---|---|
| almentor | https://www.almentor.net/ and https://www.almentor.net/en/plans | Fetched. | 2026-11-27 | V |
| Rwaq | https://rwaq.org/ | Fetched (www redirect followed to rwaq.org). | 2026-11-27 | V |
| Coursera | https://www.coursera.org/ | Fetched. Accessibility page: 404. Plus page: 404. Help centre: redirect to another site, not followed. | 2026-11-27 | V |
| Edraak | https://www.edraak.org/ and /en/ | Fetched but only a "browser not supported" notice. No content. | 2026-11-27 | V (empty) |
| Udemy | https://www.udemy.com/ and /accessibility/ | Not fetched (403). | 2026-11-27 | - |
| Nagwa | https://www.nagwa.com/en/, /ar/, /en/plans/ | Not fetched (403). | 2026-11-27 | - |
| Twal | https://learn.twal.sa/ (found in the pricing file section 5.2, fetched there on 2026-11-26, not re-fetched today). https://twal.org/ is a different site (a researcher's page). https://www.twal.academy/ does not resolve. https://www.twalacademy.com/ has an expired certificate. | Not fetched today. | 2026-11-27 | - |
| Doroob | https://doroob.sa/ and /en | Page returned no readable text. | 2026-11-27 | - |
| DEPI | https://depi.gov.eg/ (418), /en (418), https://learn.depi.gov.eg/ (no DNS) | Not fetched. | 2026-11-27 | - |

## 3. What I saw, per product

| Product | Core learning features seen | Source tag |
|---|---|---|
| almentor | 1,000+ video courses in Arabic. Offline download. Short "clips" mode. Audio-only listening ("close the screen"). Exam-prep course with Google Cloud (Generative AI Leader). Business plan with learner progress reports. Plans list: all courses, ad-free, many devices, offline. Not seen: adaptive path, AI feedback, projects, practice engine. | V |
| Rwaq | 1,000+ courses, 300+ lecturers, 5.5M learners (their claim). Completion certificate with issue date. Business plan with learner progress reports. Not seen: adaptive path, AI feedback, projects, practice. | V |
| Coursera | Home page only: Black Friday offer, "AI Series", a goal chooser that asks why the visitor came (options "Start my career", "Grow in my current role"). Not seen on the home page: Coach, graded practice, peer review, captions. | V (home only) |
| Edraak | Not seen. | V (empty) |
| Udemy, Nagwa, Twal, Doroob, DEPI | Not fetched. | - |

Feature claims from memory (for example Coursera has transcripts and graded quizzes) are [A] and are not scored below.

## 4. Accessibility and Arabic UX score

Scale: 0 to 3 per item. "n/s" = not seen, not scored. A score needs something I saw on a fetched page.

| Product | Captions | Transcripts | RTL video player | Reading level | What I saw |
|---|---|---|---|---|---|
| almentor | n/s | n/s | n/s | n/s | Arabic text present on the page. Audio-only mode exists (a non-visual way to learn) [V]. |
| Rwaq | n/s | n/s | n/s | n/s | Arabic text page. Certificate shows Arabic date [V]. |
| Coursera | n/s | n/s | n/s | n/s | English home page. No access page found (404). |
| Edraak | n/s | n/s | n/s | n/s | The fetch returned a "browser not supported" notice. The cause is not known (it may come from the fetch tool) [V]. |
| Udemy, Nagwa, Twal, Doroob, DEPI | not fetched | not fetched | not fetched | not fetched | - |

Result: **no competitor can be scored on captions, transcripts, RTL player or reading level from today's fetch.** [A] Do this as a manual check in a browser (Arabic and English, 360 px, keyboard only, one lesson each) before Part B copies any design.

## 5. Adopt / adapt / hold / reject for USAM

Rule used: adopt only if I saw it today and it is cheap. Adapt if the idea is sound and I saw some evidence, but too little. "No evidence, hold" if I saw nothing. Reject if I saw it and it does not fit. Rows marked "Any" are not tied to a Part B candidate. All other rows are.

| Part B candidate | Idea | Evidence | Decision | Why |
|---|---|---|---|---|
| Practice in every domain | Short clips and audio-only mode (almentor) | almentor home page, "clips" and "listen with screen off" [V]. These are not practice. | **No evidence, hold** | No competitor practice engine was seen. Audio-only is a good non-visual path. USAM exercises need their own text or audio alternative (Part B rule). |
| Progress tracking | Progress reports for teams (almentor, Rwaq) | Both business sections [V] | **Adapt** | Seen only for businesses. For a single learner, show lesson completion = completed / started (PLAN T-16 metric). Must survive page reload. |
| Progress tracking | Completion certificate with date (Rwaq) | Rwaq certificate sample [V] | **Adopt** | A low-cost default, pending learner feedback (see section 7, gap 3). Whether learners value it is not known [A]. Needs a text version, not an image only. |
| Adaptive path | Goal chooser at the start (Coursera) | Coursera home page goal chooser that asks why the visitor came [V] | **Adapt** | Use the goal answer as the first input for the path. Result of each step must change the next step (PLAN T-16 test). |
| Adaptive path | Full adaptive engines | Not seen at any product | **Reject for now** | No evidence today. Wait for Part A re-check. [A] |
| AI explanation and rubric feedback | AI tutor and graded feedback | Only the "AI Series" and Google exam prep names were seen. A tutor was not seen on the pages fetched [V] | **Adapt** | The pricing file section 4.1 reads USAM as needing to compete on Arabic AI tutoring [A]. That is a reading, not a plan. Feedback must cite the rubric. Use the T-05c cost cap before launch. |
| Project and challenge mode | Projects, challenges | Not seen at any product | **No evidence, hold** | No competitor evidence. Build from USAM course action cards, human approval before publish (PLAN T-16 Part B). Needs a text-only way to do each challenge. |
| Any | Offline download (almentor) | almentor plans page [V] | **Adapt** | Useful for weak connections [A]. Not tied to a Part B candidate. Note for later. |
| Any | Pages that show nothing on older browsers (Edraak) | Edraak notice [V]. The cause is not known. | **Hold, no evidence** | USAM must show content on any browser, with a plain fallback. |

## 6. Part B rules (carried from PLAN T-16)

- Each interactive exercise has a non-visual alternative (text or audio).
- Animation respects reduced motion.
- AI features use the T-05c cost cap before launch.
- No "3x" target. Any target needs metric, baseline, tool, sample. Candidate metric: lesson completion = completed / started lessons from `analytics`. Baseline first.

## 7. Gaps to close before Part B starts

1. Manual check of almentor, Rwaq, Coursera, Udemy, Nagwa, Twal Academy (https://learn.twal.sa/), Edraak, Doroob, DEPI in a real browser. Fill section 4. This also closes the 5 to 8 product count in section 1.
2. Ask the owner which learner feedback exists (surveys, support tickets), because competitor pages did not show what learners value. Part B waits for that (PLAN T-16 r1).

Not done: no learner interviews, no hands-on use of any product, no live USAM check.
