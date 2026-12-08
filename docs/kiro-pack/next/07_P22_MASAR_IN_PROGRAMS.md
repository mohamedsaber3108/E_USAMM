# P22 — Masar (the USAM AI companion) inside programs, diplomas and initiatives: roles, knowledge, limits

Send with P19, P20 and P21. **Extends the existing Masar** (`api/ai_coach`: chat / help / recommend / tutor; `services/masar_personalization_service.py`; role mapping Guide / Tutor / Coach from the pack). There is **one Masar voice** for each learner across courses and programs. Do not create a second assistant.

## 1. What Masar knows in a program (context it may read, scoped to the learner's own cohort)
- Program and cohort: schedule, sessions, location/link, rules, completion criteria.
- Released lecture decks (P21) and released materials, plus card-level progress.
- Assignments: what is due, status, rubric (**never** answer keys, model solutions or internal items).
- The learner's attendance, participation, exit-ticket results, at-risk flags.
- P20 automations already sent to the learner, so it **never duplicates** a reminder.

## 2. Roles in programs
| Role | What Masar does | Limits |
|---|---|---|
| **Guide** | welcome and orientation, "what's next in my diploma", schedule questions, where materials are, reminders inside the app | no changes to enrolment/payments; links to the right page |
| **Tutor** | explains lecture content using the cards + KB (cited), gives hints on assignments (Socratic, stepwise) | **never** gives the solution or graded answers before the release rule; no grading |
| **Coach** | motivation, study plan around sessions, recovery plan after absences, celebrates progress | does not send emails itself: proposes messages into the P20 Approval Center, or the P20 automation sends them; respects frequency caps |
| **Assistant for staff** (instructor/coordinator, admin only) | summarizes a lecture's live results, lists at-risk learners with reasons, drafts follow-up messages and next-lecture review cards | drafts only; human approves |

## 3. Behaviour rules
1. Grounded answers only (cohort content + KB). "I don't know, I'll ask your instructor" creates an inbox item for staff.
2. Never reveals internal, instructor-only or answer-key content (API-enforced; tests).
3. Escalates to humans: payments, disputes, complaints, legal/privacy requests, crisis signals (policy).
4. Same language as the learner (EN/AR), same tone as USAM, adults only.
5. Every Masar action and message is logged to the learner timeline (P20 A1), with cost in `AIUsageLog`.

## 4. Admin control
Per program/cohort:
- Masar ON/OFF;
- roles enabled (Guide / Tutor / Coach);
- tutor strictness (hint levels);
- proactive nudges ON/OFF (in-app only; email via P20);
- daily message cap;
- staff assistant ON/OFF.

Feature keys: `masar.programs`, `masar.staff_assistant`.

## 5. Tests and gate
- Answer-key leakage tests.
- Grounding/citation test on the golden set.
- No duplicate nudges with P20.
- Escalation categories.
- EN/AR.

**Gate:** a pilot cohort where Masar answers 20 real-style questions with citations and zero leaks, and drafts 5 follow-ups that the coordinator approves in the Approval Center.
