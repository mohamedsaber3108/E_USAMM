# Explanation Pattern Library (P23-A1)

24 patterns that decide how an idea is explained. The code source of truth is `backend/services/card_patterns.py` (ids, beats, elements). This file is the author guide. A card names its pattern in `details["pattern"]`.

Rules for every pattern:
- One core idea per card, stated as a claim.
- EN and AR are written together. Do not translate word for word; keep the same beats.
- A pattern is only used if the card has its required elements (`validate_pattern_use`).
- In one lesson: no pattern three times in a row, at least 4 different patterns, at least one interactive element.

Objective type to pattern (A5, `OBJECTIVE_PATTERNS`, best first):

| Objective type | Patterns |
|---|---|
| concept | contrasting_cases, analogy_bridge, zoom_levels |
| principle | predict_observe_explain, systems_loop, explorable_parameter |
| procedure | worked_faded, flow_with_tokens, scale_up_story |
| decision | decision_tree_tradeoff, mini_case, compare_three |
| fact | timeline_evolution, anatomy_hotspot, data_story |
| skill | find_the_error, micro_simulation, socratic_chain |
| attitude | persona_journey, mini_case, misconception_confrontation |

The classifier (`classify_objective`) is rule-based (keywords, EN and AR). It makes no AI call.

Evidence base (ideas only, no copied text): Mayer multimedia principles; Schwartz and Bransford 1998; Predict-Observe-Explain; Renkl and Atkinson on fading; refutation texts; Chi (self-explanation, ICAP); Ainsworth (multiple representations); Paivio (dual coding); Bret Victor (explorable explanations); Mazur (peer instruction).

Entry format: Use when / Beats / Elements / Instruction / Validator / Example EN / Example AR.

## 1. scale_up_story: Scale-up story
- Use when: system design, growth, operations, funnels.
- Beats: simplest, add_load, what_breaks, fix, trade_off.
- Elements: scale_stepper, metric_panel. Optional: failure_injector, explainer_canvas.
- Instruction: start with one user. Add one load per beat. Show what breaks before the fix. End with the cost of the fix.
- Validator: both required elements present; at least 3 load steps.
- Example EN: A shop site grows from 1 to 10,000 orders a day.
- Example AR: متجر إلكتروني ينمو من طلب واحد إلى عشرة آلاف طلب في اليوم.

## 2. zoom_levels: Zoom levels
- Use when: architecture, organisations, anatomy of a page or process.
- Beats: overview, zoom_in, detail, back_out.
- Elements: layered_zoom. Optional: explainer_canvas.
- Instruction: three levels at most. Keep a breadcrumb. Always return to the big picture.
- Validator: layered_zoom present; levels in order.
- Example EN: A company, then one team, then one weekly meeting.
- Example AR: الشركة، ثم فريق واحد، ثم اجتماعه الأسبوعي.

## 3. contrasting_cases: Contrasting cases
- Use when: ideas that are easy to confuse.
- Beats: case_a, case_b, spot_difference, name_principle.
- Elements: compare_split, micro_check.
- Instruction: two cases that differ in one feature. Ask the learner to find it before naming it.
- Validator: exactly two cases; one stated difference.
- Example EN: Two ads, one with a clear offer and one without.
- Example AR: إعلانان، أحدهما بعرض واضح والآخر بدون عرض.

## 4. predict_observe_explain: Predict, observe, explain
- Use when: counter-intuitive ideas.
- Beats: predict, observe, explain_gap.
- Elements: predict_reveal. Optional: what_if_slider.
- Instruction: the learner commits first. The reveal shows the truth. Then explain the gap.
- Validator: a prediction prompt and an outcome exist.
- Example EN: Will a bigger discount raise profit?
- Example AR: هل الخصم الأكبر يرفع الربح؟

## 5. worked_faded: Worked to faded example
- Use when: procedures, calculations, code.
- Beats: full_solution, fade_one, fade_more, learner_completes.
- Elements: step_diagram, micro_check. Optional: code_trace_stepper.
- Instruction: show a full solution. Remove one step at a time.
- Validator: at least 3 versions with fewer steps each.
- Example EN: Compute a loan payment, then hide one step, then two.
- Example AR: احسب قسط قرض، ثم أخفِ خطوة، ثم خطوتين.

## 6. concrete_representational_abstract: Concrete, representational, abstract
- Use when: math, finance, statistics.
- Beats: concrete, diagram, rule.
- Elements: explainer_canvas, equation_build.
- Instruction: real object first, then a diagram, then the rule.
- Validator: all three levels present, in order.
- Example EN: Ten coins, then a bar chart, then the average formula.
- Example AR: عشر عملات، ثم رسم بياني، ثم قانون المتوسط.

## 7. analogy_bridge: Analogy bridge
- Use when: abstract technical ideas.
- Beats: analogy, mapping, where_it_breaks.
- Elements: analogy_bridge. Optional: common_mistake.
- Instruction: map each part. Always say where the analogy fails.
- Validator: mapping table and a "breaks" line.
- Example EN: A cache is a desk drawer; the archive is the basement.
- Example AR: الكاش مثل درج المكتب، والأرشيف مثل المخزن.

## 8. misconception_confrontation: Misconception confrontation
- Use when: topics with known misconceptions.
- Beats: common_belief, evidence, correct_model.
- Elements: predict_reveal, common_mistake.
- Instruction: state the belief fairly. Show evidence against it. Give the better model.
- Validator: belief, evidence and model all present.
- Example EN: "More features always mean more sales."
- Example AR: "كل ميزة جديدة تعني مبيعات أكثر."

## 9. systems_loop: Systems loop
- Use when: economics, habits, marketing, management.
- Beats: stocks_flows, feedback, intervene, delayed_effect.
- Elements: step_diagram, what_if_slider. Optional: metric_panel.
- Instruction: show the loop. Let the learner push one lever. Show the late effect.
- Validator: at least one feedback link and one delay.
- Example EN: Discounts raise sales now and lower price trust later.
- Example AR: الخصومات ترفع المبيعات الآن وتُضعف الثقة بالسعر لاحقًا.

## 10. flow_with_tokens: Flow with tokens
- Use when: processes, networks, supply chains, pipelines.
- Beats: tokens_enter, travel, bottleneck.
- Elements: explainer_canvas, metric_panel. Optional: failure_injector.
- Instruction: tokens are requests, orders or leads. Make the slowest step visible.
- Validator: one bottleneck is named.
- Example EN: Leads move through a sales pipeline and pile up at the demo step.
- Example AR: العملاء المحتملون يمرون بمراحل البيع ويتكدسون عند مرحلة العرض.

## 11. timeline_evolution: Timeline and evolution
- Use when: history of methods, tools, rules.
- Beats: origin, step_change, why_each_step.
- Elements: timeline_scrub. Optional: timeline.
- Instruction: each step gets a reason, not only a date.
- Validator: at least 3 steps, each with a reason.
- Example EN: From paper invoices to e-invoices.
- Example AR: من الفواتير الورقية إلى الفاتورة الإلكترونية.

## 12. decision_tree_tradeoff: Decision tree and trade-off matrix
- Use when: choosing tools, strategies, designs.
- Beats: situation, options, criteria, choose_when.
- Elements: decision_tree, tradeoff_matrix.
- Instruction: say when each option wins. No option wins always.
- Validator: at least 2 options and 2 criteria.
- Example EN: Pick a database for a small shop or a large marketplace.
- Example AR: اختر قاعدة بيانات لمتجر صغير أو لسوق كبير.

## 13. find_the_error: Find the error
- Use when: debugging, critique, compliance.
- Beats: flawed_artefact, find_fault, expert_fix.
- Elements: document_annotate, micro_check. Optional: code_trace_stepper.
- Instruction: plant one clear fault. Let the learner find it. Show the expert fix.
- Validator: fault location is stored; fix is stated.
- Example EN: A contract clause with a missing deadline.
- Example AR: بند عقد ينقصه موعد التسليم.

## 14. mini_case: Mini case
- Use when: management, sales, ethics, leadership.
- Beats: situation, dilemma, choices, consequences, principle.
- Elements: character_moment, decision_tree.
- Instruction: a real-feeling story, local when it fits. Each choice has a cost.
- Validator: at least 2 choices, each with a consequence.
- Example EN: A client asks for a discount after delivery.
- Example AR: عميل يطلب خصمًا بعد التسليم.

## 15. explorable_parameter: Explorable parameter
- Use when: pricing, budgets, probability, performance.
- Beats: change_number, live_outcome, find_threshold.
- Elements: what_if_slider, metric_panel.
- Instruction: one slider, one visible outcome. Ask for the tipping point.
- Validator: a threshold value is defined.
- Example EN: At what price does profit turn negative?
- Example AR: عند أي سعر يتحول الربح إلى خسارة؟

## 16. data_story: Data story
- Use when: analytics and market data.
- Beats: chart_builds, annotate, so_what.
- Elements: annotated_chart. Optional: data_story.
- Instruction: build the chart in steps. End with what to do about it.
- Validator: a "so what" line exists.
- Example EN: Monthly signups with the launch week marked.
- Example AR: التسجيلات الشهرية مع تمييز أسبوع الإطلاق.

## 17. peer_instruction_cycle: Peer instruction cycle
- Use when: live decks, concept questions in class.
- Beats: vote, discuss, revote, explain.
- Elements: micro_check, confidence_slider.
- Instruction: vote alone, talk to a neighbour, vote again, then explain.
- Validator: two votes recorded.
- Example EN: Which design is faster to use?
- Example AR: أي تصميم أسرع في الاستخدام؟

## 18. socratic_chain: Socratic chain
- Use when: reasoning and critical thinking.
- Beats: question, reveal, question, reveal.
- Elements: predict_reveal, micro_check.
- Instruction: each question builds on the last answer.
- Validator: at least 3 question and reveal pairs.
- Example EN: Why did sales fall after the price rise?
- Example AR: لماذا انخفضت المبيعات بعد رفع السعر؟

## 19. persona_journey: Persona journey
- Use when: UX, customer success, career, sales.
- Beats: persona, stages, emotions, tools.
- Elements: persona_card, step_diagram. Optional: timeline_scrub.
- Instruction: the persona is fictional. Show feelings and tools at each stage.
- Validator: at least 3 stages.
- Example EN: A new customer from first visit to first renewal.
- Example AR: عميل جديد من أول زيارة حتى أول تجديد.

## 20. framework_builder: Framework builder
- Use when: business frameworks and methods.
- Beats: piece, example, piece, example, assemble.
- Elements: framework_builder.
- Instruction: add one piece at a time, each with an example.
- Validator: every piece has an example.
- Example EN: Build a SWOT from four pieces.
- Example AR: ابنِ تحليل سوات من أربعة أجزاء.

## 21. compare_three: Compare three approaches
- Use when: methods, tools, strategies.
- Beats: same_problem, three_ways, metrics.
- Elements: compare_split, metric_panel.
- Instruction: same problem, three ways, same metrics.
- Validator: exactly three approaches.
- Example EN: Email, ads and referrals for the same goal.
- Example AR: البريد والإعلانات والتوصيات لنفس الهدف.

## 22. anatomy_hotspot: Anatomy and hotspots
- Use when: screens, documents, devices, reports.
- Beats: labelled_parts, explore_part.
- Elements: hotspot_image.
- Instruction: label parts. The learner opens each one.
- Validator: each hotspot has a label and alt text.
- Example EN: The parts of an invoice.
- Example AR: أجزاء الفاتورة.

## 23. micro_simulation: Micro-simulation
- Use when: decisions under limits.
- Beats: setup, move_1, move_2, move_3, outcome.
- Elements: what_if_slider, metric_panel. Optional: micro_check.
- Instruction: a tiny fixed model, 3 to 5 moves, same result for same moves.
- Validator: deterministic; outcome stated.
- Example EN: Split a small budget across three channels.
- Example AR: وزّع ميزانية صغيرة على ثلاث قنوات.

## 24. recap_transfer: Recap and transfer
- Use when: the end of every lesson.
- Beats: recap, use_it_here.
- Elements: sketchnote_summary, self_explanation.
- Instruction: recap the beats in one picture. Then a task in a new setting.
- Validator: the task uses a new context.
- Example EN: Use the pricing idea on a different product.
- Example AR: طبّق فكرة التسعير على منتج مختلف.
