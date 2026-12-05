# ADR-P02-004: Remediation list for existing seed courses

Status: proposed. Phase P02 (Part B 4).

## Context
Main has many seed courses (`seed_c26` to `seed_c56`, `seed_courses*`, `seed_course_2`, `load_sample_courses`) and live courses. Seed quiz cards use `options`, `correctAnswer`, `explanation`; many have no `wrongAnswerExplanations`. None have objectives, concepts or variants. The new quality rules (plan task 7) would flag most of them. Mass regeneration would change live content and Arabic text.

## Options
1. Regenerate all courses with the new generator.
2. Block publish on old courses until fixed.
3. Rules run in warning mode on old courses; a read-only report lists what to fix; owners fix course by course.

## Decision
Option 3.
- The quality rules for cards (plan task 7) start as warnings and apply to a course only when `structure_version == 2` or when an admin runs them by hand.
- A management command (plan task 14) prints, per course: cards over the word limit, quiz cards without per-option feedback, graded items without objective or concept, lessons under 50% constructive, and the count of fixes. It writes nothing.
- Order of fixing: the two pilot courses first (D12: JavaScript Essentials and one Marketing course), then by enrolment count.
- Fixes go through the admin editor or a reviewed management command per course. No bulk rewrite.

## Consequences
- Old courses keep working and keep their current publish state.
- The list is a worklist for content managers, not an automatic change.
- Arabic text of old courses is not touched.
