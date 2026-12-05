# 04 — Research Basis (why the design is what it is)

Use these when writing ADRs and content standards. Effect sizes are from the cited syntheses; lab effects are usually larger than classroom effects, so measure inside E-USAM.

## Learning science
- Retrieval practice / testing effect — Adesope et al. 2017 (Review of Educational Research), g ≈ 0.70; Rowland 2014. → Check cards, exit tickets, review queue.
- Spaced retrieval — Latimier et al. 2021, g ≈ 0.74 vs massed. → FSRS review.
- Dunlosky et al. 2013 — practice testing & distributed practice = high utility; rereading/highlighting low. → No long reading cards.
- Mastery learning — Kulik, Kulik & Bangert-Drowns 1990, ~0.5 SD over 108 studies. → Mastery gates + remediation.
- Productive failure (PS-I) — Sinha & Kapur 2021, 53 studies/166 comparisons. → Explore/Predict before Explain; simulations before theory where appropriate.
- Worked examples & expertise reversal — Sweller; Kalyuga 2007. → Worked → faded → independent; skip for experts.
- Interleaving — Brunmair & Richter 2019, g ≈ 0.42, varies by material. → In reviews and module checks, not first exposure.
- ICAP — Chi & Wylie 2014. → ≥50% constructive/interactive per lesson.
- Merrill's First Principles; 4C/ID (van Merriënboer). → Lesson cycle; diplomas as whole-task progressions.
- Bloom's taxonomy, Constructive Alignment, Universal Design for Learning. → Objectives, aligned assessment, accessibility.

## Simulation-based learning
- Chernikova et al. 2020 (Review of Educational Research): 145 studies, simulations g = 0.85 for complex skills in higher education; scaffolding helps and differs by learner phase. 2025 follow-up (217 studies) on personalization via adaptivity/adaptability. → Scaffolding that fades with competency; adaptive difficulty.
- MIT Sloan System Dynamics / LearningEdge management flight simulators (Sterman 2014; Beer Game, Project Management, Platform Wars, Salt Seller). → `stocks_flows` kind, what-if lab, causal-loop debrief.
- Generative Agents — Park et al. 2023 (UIST): memory stream, reflection, planning for believable NPCs. → NPC dialogue memory; numbers remain deterministic.
- Kestin et al. 2025 (Harvard PS2 Pal RCT, N=194): structured AI tutor > active-learning class on learning gains. → Advisors/Companion are concise, scaffold, don't give answers first.

## Assessment
- Evidence-Centered Design — Mislevy, Steinberg & Almond 2003: competency model, evidence model, task model.
- Stealth assessment — Shute 2011; Shute & Rahimi (Physics Playground): measure inside gameplay with ECD + Bayesian evidence accumulation, validated against external measures. → Competency & Performance Engine (P04 A4).

## Gamification
- Sailer & Homner 2020: g ≈ 0.49 cognitive, 0.36 motivational; fiction and competition+collaboration help behavioral outcomes.
- SDT-based meta-analysis (2023, 35 interventions): small effect on intrinsic motivation; perceived competence and autonomy are the main challenges.
- Systematic mapping of negative effects (2023, 87 papers): leaderboards most linked to undesired effects. → Relative leagues, same-seed fairness, opt-out.

## Practice & KB additions
- Pelánek (2016), *Applications of the Elo rating system in adaptive educational systems*, Computers & Education — Elo for learner skill and item difficulty (P14 A5).
- Automatic item generation / question generators with randomized parameters (PrairieLearn, Univ. of Illinois) — anti-cheating and unlimited practice (P14 A1–A3).
- 4C/ID part-task vs whole-task practice (van Merriënboer) — division of labour practice ↔ simulation.
- Desirable difficulties, interleaving, retrieval practice (Bjork; Rohrer) — selection rules.
- RAG with citations; rights-aware ingestion — AWS docs on docs.aws.amazon.com are CC BY-SA 4.0 (code MIT-0) per AWS Site Terms; AWS Training content is licensed for personal training use only (AWS Learner Terms) → not ingested without agreement.

- Mayer, *Multimedia Learning* & Cambridge Handbook: coherence, signaling, redundancy, spatial/temporal contiguity, segmenting, pre-training, personalization → P17 Card Grammar.
