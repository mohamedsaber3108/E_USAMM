# P16 — Knowledge Canon + USAM Quality Bar: a strong, rights-clean knowledge base that every generator must use

Send with `01_GLOBAL_RULES.md` + `07_CONSISTENCY_AND_OWNERSHIP.md`. Runs right after P15 (needs `allowed_use`, chunks, retrieval). Used by P02 (course/card generation), P14 (practice templates), P05 (scenario studio), P08 (agent), P09 (quality monitoring).

## 0. Final code review — what we build on (verified, do not duplicate)
- `knowledge.KnowledgeSource` already has `source_type` (book, paper, article, url, video, standard, expert, course, documentation, dataset), `credibility` 1–5, `authority_tier` (official / professional / secondary / community), `recency_decay_domain` (slow / moderate / fast).
- `services/source_authority_service.py`: `BASE_SCORES` official 90 / professional 70 / secondary 50 / community 30; `DECAY_RATES` slow 0.02 / moderate 0.05 / fast 0.12; GRADE-style `SourceScoreModifier` (corroboration bonus, conflict-of-interest penalty, practitioner validation bonus, recency penalty, methodology bonus); CEBMa evidence profile (literature, organizational data, practitioner judgment, stakeholder values).
- `QualityStandard` per domain: `min_learning_outcomes`, `require_peer_review`, `max_ai_temperature`, `card_distribution`, `required_minimum_tier`, `recency_penalty_rate`, `domain_evidence_profile`.
- `Concept`, `ConceptRelationship`, `CourseConceptMap`, `ContentCitation`, `PromptVersion`, `GenerationAudit` exist.
- Existing catalogue (~50 seeded courses) spans: programming (Python, JS, TS, Node, React, CSS, SQL, Git, Docker, REST APIs), data & AI (data analysis, data science, ML, Excel), cybersecurity, UX/UI (Figma, UX research, brand identity, presentation design), marketing (content, email, social, video, copywriting), sales & customer success, business (e-commerce, MVP, fundraising, financial modelling, product management, Agile/Scrum, OKRs), careers & freelancing (CV/LinkedIn, pricing, clients, career pivot, networking), personal effectiveness & wellbeing (habits, resilience, mindfulness, remote work, body language, critical thinking, leadership, negotiation).
**Gap:** the scoring machinery is good, but there is no curated *content* behind it and no measurable quality bar that blocks weak output. P16 fills both, additively.

## 1. PART A — EXECUTE

### A1. Domain taxonomy for the Canon (map to existing `Domain` rows; create missing ones only via admin)
`software_dev`, `data_ai`, `cloud_devops`, `cybersecurity`, `ux_ui_design`, `marketing`, `sales_cs`, `business_finance`, `product_project`, `career_freelance`, `personal_effectiveness`, `communication_leadership`, `learning_science` (meta-domain used by every generator for pedagogy).

### A2. Canon registry file (`backend/api/knowledge/canon/kb_canon.yaml`) + idempotent command `seed_knowledge_canon`
- Upsert by `url` or `isbn_doi`; never deletes or overwrites admin edits (only fills empty fields; `--dry-run` report).
- Each entry: title/_ar, vendor/publisher, source_type, authority_tier, credibility, recency_decay_domain, domain(s), license, license_url, `allowed_use` (P15 K3), `visibility`, refresh_policy, key_topics, language.
- **Default rule:** any entry whose license is not verified by the admin starts as `metadata_only` (can be cited/linked, not ingested). Licenses below are *starting assumptions to verify in the rights review queue*, not legal advice.

Seed set (starter, extend in admin; Kiro must write the YAML with these and leave room for more):

| Domain | Source (owner) | Tier / decay | Assumed license → default `allowed_use` |
|---|---|---|---|
| learning_science | Dunlosky et al. 2013 "Improving students' learning…" (paper) · Rosenshine "Principles of Instruction" · Merrill First Principles · Sweller cognitive load papers · Chernikova 2020 simulation meta-analysis · Pelánek 2016 Elo | official / slow | copyrighted papers → metadata_only (cite, summarise in own words) |
| software_dev | Python docs (PSF) · MDN Web Docs (Mozilla) · TypeScript handbook · React docs · Node.js docs · Git Pro book (Chacon & Straub) · PostgreSQL docs | official / moderate | PSF / CC BY-SA / CC BY / MIT families → grounding_only after verify |
| software_dev | REST/HTTP RFCs (IETF RFC 9110 etc.) · OpenAPI Specification | official / slow | IETF trust / Apache → grounding_only |
| cloud_devops | AWS documentation (docs.aws.amazon.com) · AWS Well-Architected Framework · AWS certification exam guides (public PDFs → P15 Blueprints) · Docker docs · Kubernetes docs (CNCF) · Microsoft Learn docs · Google Cloud docs | official / fast | AWS docs CC BY-SA 4.0 (code MIT-0); others verify → grounding_only; **AWS Skill Builder / training courses → metadata_only** |
| cybersecurity | OWASP Top 10 / ASVS / Cheat Sheets · NIST CSF 2.0, SP 800-63, SP 800-61 · CIS Controls · MITRE ATT&CK | official / moderate | OWASP CC BY-SA; NIST US-gov works; CIS & ATT&CK have own terms → verify |
| data_ai | OpenStax *Introductory Statistics* · scikit-learn user guide · pandas docs · Google ML Crash Course · NIST AI RMF · Stanford/HAI AI Index (reports) | official / moderate→fast | OpenStax CC BY; BSD docs; others verify |
| ux_ui_design | W3C WCAG 2.2 + WAI tutorials · Material Design guidelines · Apple HIG · GOV.UK Design System & Service Manual · Nielsen Norman Group articles · ISO 9241-210 | official/professional / moderate | W3C licence; GOV.UK OGL v3; NN/g & ISO copyrighted → metadata_only |
| marketing | Google Analytics / Search Central docs · Meta Business Help · Ehrenberg-Bass "How Brands Grow" (book) · IPA effectiveness research · Egyptian Personal Data Protection Law 151/2020 | official/professional / fast | platform docs verify; books → metadata_only; law → public text |
| sales_cs | SPIN Selling (Rackham, research-based) · Gartner/Forrester public summaries · Customer Success Association glossary | professional / moderate | metadata_only |
| business_finance | OpenStax *Principles of Accounting*, *Principles of Finance*, *Entrepreneurship*, *Principles of Management* · IFRS / Egyptian Accounting Standards (public) · Central Bank of Egypt & FRA publications · CAPMAS statistics · World Bank open data | official / slow→moderate | OpenStax CC BY → grounding_only (quote_with_attribution allowed); gov data open → grounding_only |
| product_project | Scrum Guide 2020 · Kanban Guide · Atlassian Agile Coach · Measure What Matters (OKRs, book) · PMI PMBOK (book) | official/professional / moderate | Scrum Guide CC BY-SA → grounding_only; books → metadata_only |
| career_freelance | ILO / Egyptian Labour Law · LinkedIn Economic Graph reports · O*NET / ESCO occupations & skills | official / moderate | O*NET CC BY; ESCO EU reuse; verify |
| personal_effectiveness & communication_leadership | APA (American Psychological Association) public resources · Harvard Program on Negotiation public articles · peer-reviewed meta-analyses (habit formation Lally 2010, self-determination theory, growth-mindset replication studies) | official/professional / slow | metadata_only (summaries in own words) |

**Arabic & local layer (uniqueness):** Egyptian laws/regulators (labour, e-commerce, consumer protection, tax portal, FRA, CBE, ITIDA), CAPMAS data, Egyptian payment rails (InstaPay, Fawry public docs), Arabic MSA style guide (internal, written by USAM) → used to localise examples, prices in EGP, and cases; tagged `locale=EG`.

### A3. Canon content types beyond sources (what makes generation *adaptive*)
Add `KnowledgeAsset` (additive model, FK to `Concept`, optional FK to `SourceChunk` citations): `kind` ∈
- `definition` (bilingual, plain + expert register),
- `misconception` (wrong belief, why plausible, diagnostic question, fix) → used by P02 quiz distractors and P14 feedback,
- `worked_example` + `faded_example`,
- `analogy` / `representation` (visual, numeric, story) → multiple representations for different learners,
- `local_case` (Egypt/MENA context, EGP numbers),
- `expert_heuristic` (practitioner rule of thumb, with `practitioner_validation_bonus` evidence),
- `prerequisite_check` (1–3 quick items),
- `transfer_task` (apply in new context; feeds simulations).
Assets are AI-drafted from retrieved chunks, then human-reviewed; status draft/approved/retired; each carries citations.
Generators must pull, per learning objective: ≥1 definition, ≥2 misconceptions, ≥1 worked example, ≥1 local case, ≥1 transfer task. The learner model (P02 mastery, P14 Elo, preferences) picks *which* representation/example to show → high adaptation without regenerating courses.

### A4. Per-domain `QualityStandard` seed (update existing rows only where empty)
| Domain | required_minimum_tier | recency_penalty_rate | evidence profile (lit / org data / practitioner / stakeholder) | max_ai_temperature | peer review |
|---|---|---|---|---|---|
| software_dev, cloud_devops | official | 0.12 (cloud) / 0.05 | .60/.10/.25/.05 | 0.4 | yes for cloud & security |
| cybersecurity | official | 0.05 | .55/.15/.25/.05 | 0.3 | yes |
| data_ai | professional | 0.05–0.12 | .50/.20/.25/.05 | 0.5 | yes |
| ux_ui_design | professional | 0.05 | .40/.20/.25/.15 | 0.6 | sample |
| marketing, sales_cs | professional | 0.12 | .30/.25/.30/.15 | 0.7 | sample |
| business_finance | official (laws/standards) | 0.05 | .40/.25/.25/.10 | 0.4 | yes for finance/legal |
| product_project | professional | 0.05 | .35/.20/.35/.10 | 0.6 | sample |
| career_freelance | professional | 0.05 | .30/.30/.30/.10 | 0.7 | sample |
| personal_effectiveness, communication_leadership | official (peer-reviewed) | 0.02 | .50/.05/.25/.20 | 0.7 | sample; no medical/therapy claims |
Values are seeds; admin edits them in `/admin/knowledge` (P15 A4).

### A5. The USAM Quality Bar (blocking gates in the generation pipeline; reuse `GenerationAudit`)
A course/card/item/scenario can be **published** only if all pass (scores stored per object; dashboard in P09):
1. **Grounding coverage** — ≥ 90% of factual statements map to a cited chunk; 100% for numbers, laws, security and finance claims. Sources meet the domain's `required_minimum_tier`; ≥ 2 independent sources for key claims (corroboration bonus).
2. **Faithfulness** — automated check (LLM judge + RAGAS-style faithfulness) ≥ 0.9 against retrieved chunks; no unsupported claims.
3. **Originality & rights** — overlap guard passes (P15 A3); no ingestion of `metadata_only` sources; attributions present.
4. **Freshness** — authority score after decay ≥ domain threshold; fast-decay content re-verified ≤ 6 months.
5. **Pedagogy** — objectives measurable (Bloom verb), alignment objective ↔ activity ↔ assessment, card distribution within `QualityStandard`, ≥2 misconceptions addressed per objective, worked→faded→independent sequence, retrieval/spacing hooks present.
6. **Assessment quality** — items pass P14 validator; after launch: p between 0.2–0.9, discrimination > 0.2, else auto-flag.
7. **Language** — Arabic MSA parity with English (meaning check by back-translation judge), RTL render ok, readability target per level, Egyptian examples where relevant.
8. **Accessibility** — WCAG 2.2 AA for generated media (alt text, captions, contrast).
9. **Human review** — required where `require_peer_review`; otherwise random 10% sample by content manager; reviewer rubric stored.
10. **Learner outcomes (post-launch, P09)** — normalized pre/post gain, D7/D30 retention, completion, satisfaction, simulation transfer; courses under thresholds enter "repair queue".
Result: a public per-course **USAM Quality Index** (0–100) + "Grounded in N sources · reviewed <date>" badge on the course page (no vendor logos).

### A6. Benchmark loop ("be the benchmark")
- **Golden sets:** per course 30–50 expert-written questions + reference answers; the generator, tutor and practice explanations are evaluated against them on every prompt/model change (regression test in CI nightly; uses existing `PromptVersion`).
- **External calibration:** for certification-aligned tracks, compare readiness scores with learners' self-reported real exam results (opt-in) → calibrate.
- **Expert panel:** invite practitioners per domain; their validations become `practitioner_validation_bonus` modifiers and appear as "Validated by practitioners" on lessons.
- **Learner feedback → KB:** "this is wrong/outdated" reports open a KB ticket linked to chunk & card; fixes propagate to all dependent cards (dependency graph from `ContentCitation`).

### A7. Admin & ops
- `/admin/knowledge` tabs (extends P15): Canon (by domain, coverage heatmap: concepts × asset kinds), Rights queue, Quality Bar results per course, Repair queue, Golden sets, Expert panel.
- Monthly scheduled job (django-crontab): freshness scan, re-ingest changed sources, re-score, open repair tickets, email digest via existing Gmail service.

### A8. Tests
Seed command idempotent & non-destructive; metadata_only never ingested; quality gates block publish with clear reasons; golden-set regression runs; QualityStandard seeding doesn't overwrite admin values; asset retrieval chooses representation by learner profile; Arabic parity check flags mismatches.

### Gate
Canon seeded for all 13 domains; pilot courses pass the Quality Bar with stored scores; quality index visible on course pages (flag); golden-set regression in CI.

## 2. PART B — THINK & EXTEND
1. Which domain gets the first "flagship" treatment (suggest cloud/AWS-aligned track + data analysis: highest demand, clear blueprints).
2. Licence purchases worth making (e.g. O'Reilly/Packt institutional licence permitting AI grounding) vs open-only canon.
3. Publish a public "How USAM ensures quality" page (methodology, not sources dump) as a trust/marketing asset.
4. Research partnership with an Egyptian university to validate learning-gain claims (paper → credibility).
