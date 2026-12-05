# ADR-P10-005: Training programs: what waits, and live sessions as links

Status: proposed. Default taken, owner may change. Phase P10 (A3, PART B 1).

## Context
A3 asks for sessions, pre-work, attendance (manual or QR), assignments with rubric, an instructor role and view, and completion rules from attendance and assignments. Code facts: no session, attendance or assignment model exists. `Course.instructor` is a required FK to User and carries a bio only. The permission catalogue and audit rules are P06 and are not merged. Spaced review items need P03 (not merged). Pack 07 says P06 owns permissions and P03 owns review and events; consumers must not rebuild them.

## Options
1. Build sessions and attendance now with a simple `is_staff` check.
2. Wait for P06 and P03 for everything that needs permissions or events; build only data and rules in slice 1.
3. Build a private instructor role inside `programs`.

## Decision
Option 2. Option 3 would duplicate P06 and break the ownership map (07 section 1). Option 1 hard-codes a check that P06 later replaces and risks leaking rosters.

- Slice 1 covers only the diploma path (courses, completion, certificate record) and the free-access flow.
- Sessions, attendance, assignments, the instructor view and cohort analytics are slice 2 tasks that name P06 (instructor permission), P03 (LearningEvent, FSRS) and the session table as dependencies (plan section 4).
- Live sessions: store a link only (Meet, Zoom or another URL the instructor pastes). No embedded video, no video server (PART B 1; the pack says no heavy video infra now). The link is shown only to enrolled learners and instructors, never on a public page.
- Attendance QR (later): a signed short-lived code per session. Details go in a slice 2 ADR when it is built.
- Defaults for owner review: attendance at least 80 percent, assignment pass 60. Label: default taken, owner may change.
- AI pre-grade of assignments is a suggestion shown to the instructor. A person sets the grade (rule 4: AI proposes, rules decide).

## Consequences
- The training half of the gate cannot pass until slice 2.
- No student data from sessions is stored in slice 1, so no new privacy surface exists yet.
