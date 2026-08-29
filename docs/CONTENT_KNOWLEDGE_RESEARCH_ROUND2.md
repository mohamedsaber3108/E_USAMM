# E-USAM Content, Knowledge & Arabic Language — Deep Research & Architecture Report (Round 2)
**Status:** RESEARCH COMPLETE — awaiting review. No implementation has occurred.
**Supersedes/extends:** `docs/CONTENT_KNOWLEDGE_ARABIC_ARCHITECTURE.md` (Round 1) — that document's findings are accepted as correct per the user's explicit instruction; this document goes deeper per the 35-point deliverable requirement and does not re-litigate settled Round 1 conclusions.
**Method:** 7 parallel deep-research/audit workstreams, each independently sourced (real citations, real file:line evidence, explicit license verification). One dispatch was orphaned mid-run by a tool interruption and was cleanly re-dispatched from scratch rather than trusted partially — nothing below is built on an unconfirmed result.

---

## 1-6: Verified current-state findings, preserve/extend/weakness lists
*(Carried forward from Round 1, accepted as correct per user instruction — see `docs/CONTENT_KNOWLEDGE_ARABIC_ARCHITECTURE.md` Parts 1 and 5 for the full detail. Not repeated here in full; new findings below extend it.)*

**One important NEW finding this round that changes a Round 1 number:** Round 1 assumed the "35 cards" rule was aspirational/not yet coded. Round 2's fresh codebase re-check found it's worse than "not yet implemented" — there IS existing card-count logic, and it does the exact opposite of what the new directive demands:

- `services/enhanced_course_generator.py:48` — `MINIMUM_CARDS = 30` (hardcoded, not 35, and not scope-derived)
- `generate_course()` (line 71) takes `target_card_count: int = 30` as a fixed caller parameter, clamped at line 89 to `max(target_card_count, MINIMUM_CARDS)` — a floor on the *parameter*, never derived from actual course scope/objectives/complexity anywhere in the code
- **Truncation on excess** (lines 499-504): if the model generates *more* cards than the target, they are sliced off and discarded — the literal opposite of a floor
- **Template padding on shortfall** (`_pad_cards()`, lines 552-569): fabricates filler cards with text like `"Additional educational content about {title}."` purely to hit the exact count — this is precisely the anti-pattern the new directive prohibits, confirmed still live in the codebase today
- `services/admin_settings_service.py:29-30, 110-111` has scattered `min_cards_per_course: 30` config values, disconnected from the generator's own hardcoded constant — two sources of truth that can drift

This is a concrete, well-scoped, high-priority fix candidate (see Part 7, Phase 1).

---

## 7. Deeper research findings — Learning science evidence base

Full methodology-by-methodology evidence review completed for all 14 items the directive named. Key findings, with real citations:

| Methodology | Evidence strength | Key citation | Verdict |
|---|---|---|---|
| Bloom's Taxonomy | **Weak/contested** as causal theory; moderate as a tagging vocabulary | Anderson & Krathwohl 2001 revision | STRUCTURAL DEFAULT — use as an internal tagging schema for question variety, never as a scored/enforced rule |
| Backward Design | Moderate (theory-sound, rarely isolated experimentally) | Wiggins & McTighe 1998; Cohen 1987 on alignment | MANDATORY as a **process rule**: always generate objectives + assessments together, checked for mapping — not mandatory as a content-quality claim |
| Retrieval Practice | **Strong** | Roediger & Karpicke 2006; Dunlosky et al. 2013 rates it "high utility" | Strong candidate for MANDATORY — see synthesis below |
| Spaced Practice | **Strong**, but interval is domain-dependent | Dunlosky et al. 2013 ("high utility") | MANDATORY for spacing existence; interval itself stays a tunable default, not hardcoded |
| Cognitive Load Theory | Strong for the core construct; contested on some derived techniques (e.g. "expertise reversal effect" complicates blanket worked-example advice) | Sweller 1988; Sweller/van Merriënboer/Paas reviews | STRUCTURAL DEFAULT — apply chunking/complexity pacing rules, but don't hardcode without accounting for learner-level variation |
| Active Learning | Strong at aggregate (STEM), heterogeneous effect sizes | Freeman et al. 2014 PNAS meta-analysis | STRUCTURAL DEFAULT |
| Worked Examples | Strong for novices, reverses for advanced learners ("expertise reversal effect") | Sweller & Cooper 1985; Kalyuga et al. 2003 | STRUCTURAL DEFAULT, difficulty-gated (novice courses get more worked examples than advanced) |
| Formative Assessment | Historically cited effect size (Black & Wiliam 1998) now considered **overstated on reanalysis** — real, but weaker than the famous "d=0.4-0.7" figure | Black & Wiliam 1998; subsequent meta-analytic reanalysis flags publication-bias/overstatement concerns | STRUCTURAL DEFAULT, not MANDATORY at the strength once assumed |
| Feedback (task-focused vs. person-focused) | Strong for the *type* distinction | Kluger & DeNisi 1996 meta-analysis: person/ego-focused feedback often *reduces* performance | **MANDATORY guardrail**: disallow purely person-directed praise/criticism strings in generated feedback; timing/immediacy itself stays optional |
| Mastery Learning | Strong in aggregate meta-analysis, but the famous "two-sigma" claim is a contested outlier finding, not the typical effect | Kulik, Kulik & Bangert-Drowns 1990 (~100 studies, d≈0.5) vs. Bloom's original two-sigma paper | STRUCTURAL DEFAULT at the realistic (~0.5) effect size, not the inflated popular claim |
| Deliberate Practice | **Contested** — "10,000 hours" popularization substantially overstates the real meta-analytic effect; strong in music/games, weak in professions/academic learning | Ericsson et al. original studies vs. Macnamara et al. 2014 meta-analysis (much smaller effect outside music/games/individual sports) | OPTIONAL STRATEGY — reserve for explicitly skill-based courses (coding, language), not conceptual/knowledge courses |
| Transfer of Learning | Strong finding that *far* transfer is rare/hard; weak evidence any single technique reliably produces it | Barnett & Ceci 2002; Perkins & Salomon 1992; Willingham 2007 on "critical thinking" transferability being largely domain-bound | OPTIONAL STRATEGY — varied-context practice items as an available enhancement, never a content gate |
| Universal Design for Learning | Strong normative/accessibility rationale; thinner, heterogeneous empirical achievement-gain evidence | CAST/Rose & Meyer 2002; Capp 2017 systematic review (mostly qualitative/small-sample) | **MANDATORY for the accessibility layer only** (alt text, captions, multiple format options — an ethical/legal floor); OPTIONAL for "engagement choice" as a pedagogical lever, since that echoes the debunked learning-styles claim |
| Learning Styles (explicitly checked per directive's ask) | **Debunked** — no evidence matching instruction to a claimed style improves outcomes | Pashler et al. 2008 | Explicitly REJECTED — do not implement, and flag as a myth if it surfaces in any future feature request |

**Synthesis — which deserve genuinely MANDATORY enforcement:** Retrieval practice (include knowledge-check/quiz cards reinforcing prior concepts, not just new-concept cards), spaced practice (existence of spacing, not a fixed interval), the feedback task-focus guardrail (reject person-directed praise/criticism text), and backward design as a process rule (objectives+assessments generated together, checked for alignment). Everything else — cognitive load pacing, active learning, worked examples, UDL's engagement dimension, mastery learning's exact threshold, deliberate practice, transfer — should remain structural defaults or optional strategies, because the underlying evidence is real but context-dependent, domain-limited, or (in mastery learning's and formative assessment's case) historically overstated on reanalysis. Hard-blocking publish on the softer findings would encode contested pop-education certainty the evidence doesn't actually support — exactly the trap the directive warned against.

**Card-based micro-learning implication (directly answering the directive's specific question):** worked examples and scaffolding need to be compressed, not omitted, in short-form cards — e.g. a "knowledge" card pairs one compact worked example with the concept rather than a long derivation; "action" cards ARE the scaffolded practice step; sequencing across a lesson's cards (not within a single card) is where progressive scaffolding actually lives.

---

## 8. Content Quality Assurance systems — reusable frameworks found

- **RAGAS-style faithfulness scoring** (originally for RAG systems, directly portable): decompose each card into atomic factual claims, verify each against the source corpus already retrieved for that topic, score faithfulness as (supported claims / total claims). This is the most concrete, implementable "factual accuracy" sub-score available and maps directly onto the existing `knowledge_service.get_sources_for_topic()` retrieval step already in the codebase.
- **G-Eval / LLM-as-a-judge with explicit rubrics** (Liu et al. 2023): define criteria (coherence, accuracy, pedagogical clarity, difficulty-appropriateness) and require a chain-of-thought explanation *before* a numeric score — this materially improves judge-model reliability over a bare "rate 1-5" prompt, and should be the pattern used for any LLM-based quality-gate stage (§3.4/3.1 of Round 1's proposal).
- **CRAAP test** (Currency, Relevance, Authority, Accuracy, Purpose) — library-science standard for source evaluation, directly reusable as the underlying rubric for the Source Authority framework (see §9 below — it maps cleanly onto the 2-axis model recommended there).
- **Quality Matters Higher Ed Rubric / iNACOL National Standards for Quality Online Courses** — established, field-tested course-quality rubrics (structure, alignment, assessment, accessibility) worth mining for the Educational Validation pipeline stage's specific checklist items, rather than inventing criteria from scratch.
- **CAST UDL Guidelines / WCAG 2.1-2.2** — the concrete, checkable standard behind the "UDL mandatory for accessibility" verdict above.
- **Real-world precedent**: Duolingo's own published engineering writeups on GPT-4-assisted content generation and review workflows are a useful existence-proof reference for how a production EdTech company actually gates AI-generated content before publish — worth reading as a design reference, not licensing.

---

## 9. Source Authority — a stronger model than flat Tier 1-4

**Direct answer to the directive's explicit instruction ("do not force Tier 1-4 if something better exists"): something better exists, and it should replace the flat-tier default from Round 1.**

A single ordinal tier collapses two independent signals that need separate scoring: (a) how authoritative the source *type* is, and (b) how perishable/current the specific claim is. A 2023 CS-fundamentals textbook and a 2019 social-media-ad-platform claim cannot be scored on the same "how old is too old" scale, but a flat tier tries to.

**Recommended model — adapted from GRADE (medicine) + CRAAP (library science) + information-quality dimensions (Wang & Strong 1996):**
1. **Base score from source type** (this replaces "Tier" as a single input, not the whole system) — official/peer-reviewed/institutional vs. professional-organization vs. established-secondary vs. community/unverified.
2. **Explicit modifiers**, applied on top, each independently auditable per claim: recency penalty (domain-specific decay rate — fast for marketing/tech-tools, slow for CS/math fundamentals), corroboration bonus (multiple independent sources agree), conflict-of-interest penalty (vendor self-published content about their own product), practitioner-validation bonus (peer-reviewed or professionally endorsed).
3. This directly answers "why did this claim pass/fail" (directive §15's explicit requirement) in a way a single tier number cannot — every score is a traceable sum of a base + explicit modifiers, not an opaque 1-4 label.

**Business/management-specific precedent found:** the CEBMa "Four Sources of Evidence" framework (Barends, Rousseau, Briner — peer-reviewed, CIPD-endorsed) is the single most directly relevant existing precedent for E-USAM's non-technical domains, since it was built specifically for business/management decisions where RCTs are often unavailable — it defines evidence-based decision-making as a conscientious combination of four independently-evaluated evidence sources (scientific literature, organizational data, practitioner judgment, stakeholder values) rather than a single ranked list. This maps well onto how Business/Marketing/Entrepreneurship domain evidence should be scored differently from CS/Engineering's citation-heavy model.

**Non-technical domain sources researched (filling Round 1's technical-heavy gap), with license status:**
- Harvard Business Review / MIT Sloan Management Review articles: **not freely reusable** — paywalled/licensed, cite-and-link only, do not ingest full text
- SSRN working papers: license varies **per paper** — verify individually, do not assume a blanket policy
- Government economic/labor data (BLS, World Bank, IMF): generally public domain or open-data licensed for the *data* itself, but individual working-paper commentary may carry separate terms — verify per document
- Smashing Magazine (design), CIPD (HR/management), CEBMa (evidence-based management): mix of free-to-read and explicit CC terms — verify per-article
- **Explicit caveat the research surfaced and this document is passing forward honestly**: several licensing statements above (SSRN, Smashing Magazine, government publication terms, IMF working papers) vary at the *individual document* level rather than being fixed platform-wide — this must be spot-verified per document before being hard-coded into any automated source-authority policy, not assumed from the publisher's general reputation.

---

## 10. Deeper Arabic NLP research

New findings beyond Round 1's settled conclusions (ARBML/Masader/Alkhalil/CAMeL Tools/ASCAT/Egyptian dialect resources — all unchanged, not re-litigated):

- **Arabic readability/complexity scoring is genuinely immature.** Arability (2010) is an academic prototype with no maintained public repo. ARSA (built on CAMeL's parser) is a small, unproven academic repo worth a license check but has no published benchmark numbers. Bayyin explicitly self-describes as "an archive of notebooks and experiment outputs," not a packaged tool — MIT-licensed but not production-ready. Lahjty is a commercial SaaS, not integrable infrastructure. **Honest verdict: there is no mature, ready-to-integrate Arabic readability scorer today** — this is a genuine build-it-yourself gap, likely starting from CAMeL Tools' morphological output as a feature source for a custom readability heuristic, not an off-the-shelf import.
- **Arabic-capable LLMs beyond Karnak** were compared on the 2026 Open Arabic LLM Leaderboard (OALL) and vendor materials: Jais 2 (Inception/MBZUAI/Cerebras) and ALLaM (Saudi, ICLR 2025 paper) both publish real benchmark methodology, training-data categories, and safety evaluation — the transparency Karnak lacks. Frontier general models (Claude, GPT-class) now score competitively on MSA fluency per multiple 2026 comparisons, with Claude specifically rated well on Arabic dialect/cultural nuance among frontier models. **Caveat surfaced by the research itself, passed forward honestly:** OALL evaluation dates/versions must be confirmed before treating Karnak vs. Falcon-H1 vs. Jais-2 scores as directly comparable, since different sources ran different snapshot versions of the leaderboard.
- **Embeddings**: no single obviously-best Arabic embeddings model was found; the research flags 2-3 candidates (GATE-AraBert-v1, Arabic-Triplet-Matryoshka-V2, AraEuroBert) but explicitly recommends benchmarking them directly on a small in-house Arabic similarity sample rather than trusting HuggingFace download/like counts as a quality proxy — a good discipline to carry into the actual implementation phase.

---

## 11. Open-source infrastructure candidates — COMPLETE (gap closed via targeted follow-up)

### Knowledge Graph frameworks

| Candidate | Maintenance | License | Python/Django fit | Verdict |
|---|---|---|---|---|
| **Neo4j Community Edition** + `neo4j-python-driver` | Server: ~16.9k stars, active (Enterprise Edition went closed-source Dec 2025, CE still maintained). Driver: ~1,050 stars, active releases through 2026, requires Python ≥3.10 | Server = **GPL-3.0-only** (CE); Driver = **Apache-2.0** | NOT pure-Python — server is a separate JVM service (Docker/standalone); driver is `pip install neo4j`, talks Bolt over network. No first-class Django ORM backend, but `neomodel` OGM package exists. No native Bedrock integration — would be a self-hosted GraphRAG backend feeding retrieved context into Bedrock prompts. **`py2neo` is confirmed DEAD — declared EOL Nov 2023 by its own maintainer; do not adopt for new work.** | Most powerful/standard option, but real infra weight (GPLv3 service, JVM ops) — overkill unless heavy Cypher-scale graph traversal is genuinely needed |
| **RDFLib** | ~2,500 stars, 603 forks, 5,186 commits, actively released (7.6.0 line, releases through 2026), broad sibling-package ecosystem (SPARQLWrapper, pySHACL, OWL-RL) | **BSD-3-Clause** | Pure Python, `pip install rdflib` — no separate service needed | Strong fit if the concept graph should be RDF/SPARQL-based (also directly pairs with the UNESCO Thesaurus SKOS/RDF integration already planned in §1.1/§9) |
| **NetworkX** | Extremely mature, huge adoption, actively maintained | **BSD-3-Clause** | Pure Python, in-memory graph — no separate service, trivial Django integration | Lightweight option; fine for a moderate-size concept graph, but lacks RDFLib's semantic-web/SPARQL alignment with the terminology work |
| **Purpose-built "education concept graph" tools** | Searched explicitly — nothing cleared the maintenance/packaging bar. Candidates found (a Supabase+Cloudflare-Workers "learning-graph" side project, `IreneZihuiLi/CGPrompt` academic research code) are either not real libraries, not maintained, or have unclear licensing | — | — | **Confirmed: no mature purpose-built option exists.** Build E-USAM's `Concept`/`ConceptRelationship` models (§1.3) on RDFLib or NetworkX directly — this is genuinely the build-it-yourself case the research anticipated, now confirmed rather than assumed |

**Ranked pick for E-USAM: RDFLib** — pure Python (no new infra service, unlike Neo4j), permissive BSD-3 license, and it directly complements the UNESCO Thesaurus SKOS/RDF work already planned for the Terminology Engine (§1.1) — one consistent RDF-based approach across both systems rather than two unrelated graph technologies.

### Citation/Provenance tracking

| Candidate | Maintenance | License | Python/Django fit | Verdict |
|---|---|---|---|---|
| **`prov` (W3C PROV, trungdong/prov)** | ~138 stars (small but stable/focused), Python 3 only, MIT-licensed, documented at prov.readthedocs.io | **MIT** | Pure Python, `pip install prov` | Solid, standards-compliant way to formally model "which model, which prompt, which sources, when" as a storable audit trail — a good fit for the Generation Audit stage (Phase 2.8 of the implementation prompt) |
| **Zotero API / `pyzotero`** | Zotero itself: ~14,966 stars, actively maintained. `pyzotero`: ~1,359 stars, active | Zotero core: **"Other"/custom license** (not simple permissive — verify before any deep integration); `pyzotero` client: separately licensed, generally permissive | `pip install pyzotero` for the client | Best treated as an **optional personal-import feature** (a user linking their own Zotero library), not core platform infrastructure — the core Zotero license needs individual verification if ever embedded more deeply |
| **LlamaIndex's built-in source-tracking** (citing which retrieved nodes fed a generated answer) | Extremely active (~46k stars per Round 2), MIT | **MIT** | Pure Python, native `llama-index-llms-bedrock` integration — matches E-USAM's AWS Bedrock stack directly | **Best fit for E-USAM's actual use case** (tracing which retrieved passages a Bedrock-generated answer relied on) — adopt this over rolling a fully custom citation layer. Haystack has an analogous but more manually-wired `meta`-field pattern, not a dedicated provenance API — not a stronger alternative here. |
| **`citeproc-py`** | Active, CSL 1.0.1 spec implementation | Permissive (verify exact SPDX before use, generally BSD/MIT-family per PyPI listing) | Pure Python | Only needed if/when user-facing *formatted bibliographies* (APA/MLA-style citations) are required — not core infrastructure, a nice-to-have for the Knowledge Library UI later |

**Ranked pick for E-USAM: LlamaIndex's native provenance/source-tracking** (since it's the RAG framework already recommended in §11's original RAG-framework research, and ships a native Bedrock path) **layered with `prov` (W3C PROV)** underneath for formally modeling the full generation-audit trail in a standards-compliant, storable format. Treat Zotero/`pyzotero` as an optional future personal-library-import feature, not core infrastructure — and re-verify Zotero core's actual license terms individually before any deeper integration, since it is not a simple permissive license.

---

## 11b. Arabic NLP tool licensing — COMPLETE (gap closed via targeted follow-up)

### CAMeL Tools — full component-by-component license map (this is NOT single-licensed; the license depends entirely on which data package you install, not just the code)

**The code itself:** `camel_tools` (the Python library), `camel-tools-data` (packaging infra), and `camel_parser` (companion dependency parser) are all **MIT licensed** — freely usable, modifiable, redistributable, including commercially, with attribution. No issue for E-USAM on the code layer.

**The data packages** (installed separately via `camel_data -i <package>`) — this is where it actually varies, confirmed itemized:

| Data package | License | Commercial-use implication |
|---|---|---|
| `dialectid-default` (dialect ID model) | **MIT** | Clean, safe |
| `morphology-db-msa-r13`, `morphology-db-egy-r13` (MSA/Egyptian morphology DBs) | **GPL-2.0** (confirmed, itemized) | ⚠️ **Copyleft.** GPL-2.0 has real implications if this component is linked into a proprietary/closed-source product rather than used as an isolated, arms-length service — see the explicit legal-risk flag below |
| `disambig-mle-calima-msa-r13`, `disambig-mle-calima-egy-r13` (disambiguation models) | **GPL-2.0** | Same copyleft caveat as above |
| Gulf Arabic DB (`calima-glf-*`) | **CC BY 4.0** (found outside the main license table — treat as pending direct re-confirmation from the catalogue JSON if this becomes load-bearing for a legal decision) | Permits commercial use with attribution, if confirmed |
| `calima-msa-s31` (enhanced MSA morphology, the "paid-LDC option" flagged in Round 1) | Confirmed: **a modified version of the LDC Standard Arabic Morphological Analyzer (SAMA) v3.1** — **requires a separately licensed copy of SAMA 3.1 from LDC directly**, not obtainable through CAMeL Tools alone | Must contact LDC directly for commercial SaaS redistribution terms — not resolvable from public documentation alone |
| Bundled `ner-arabert` / `sentiment-analysis-arabert` packages | **Custom AraBERT license — status UNRESOLVED**, could not be definitively confirmed as permissive | **Do not use these bundled packages.** Instead, source CAMeLBERT-family NER/sentiment checkpoints directly from Hugging Face under `CAMeL-Lab/*`, which are confirmed **Apache-2.0/MIT** — same underlying capability, clean license, avoids the ambiguous bundled version entirely |

**⚠️ Explicit legal-risk flag, surfaced honestly rather than smoothed over (this is a genuine, actionable finding, not hedging):** if E-USAM's core product is closed-source (it is), using the GPL-2.0 morphology/disambiguation databases directly inside the main application creates real GPL copyleft exposure. The research's suggested mitigation — isolating GPL-2.0 components behind a separate service boundary (e.g. a standalone Arabic-NLP microservice called via API, not linked into the main codebase) — is a common pattern but **is not itself legal clearance**; this specific architecture decision should go through actual legal/counsel review before implementation, not be resolved by this research document alone. Flag this explicitly to whoever signs off on Phase 1.1/2.4 of the implementation plan.

**Consolidated recommendation for E-USAM:** use MIT-licensed `dialectid-default` freely; use Hugging Face's `CAMeL-Lab/*` Apache-2.0/MIT checkpoints for NER/sentiment instead of the ambiguous bundled AraBERT packages; if MSA/Egyptian morphological analysis (GPL-2.0) is genuinely needed, isolate it behind a service boundary AND get real legal review before shipping — do not embed it directly into the core proprietary codebase without that review.

### ARSA and Bayyin — disambiguated and resolved

- **ARSA** (`AlaaAlzahrani/ARSA`, the Arabic Syntactic Analyzer tool referenced in Round 2): confirmed **MIT licensed** (resolves the prior round's "not confirmed in search" gap). Built on `camel_parser` (also MIT). **Important disambiguation found**: "ARSA" is also used elsewhere in Arabic NLP literature as shorthand for unrelated Arabic sentiment-analysis *datasets* (e.g. "ArSA-data," a UCI ML Repository dataset under CC BY 4.0) — these are a completely different artifact from the ARSA *tool* evaluated here. If any future work references "ARSA," explicitly confirm which one is meant before assuming license terms transfer.
- **Bayyin** (`raya-y/Bayyin`): confirmed **MIT licensed**, but — as already flagged in Round 2 — this remains an experiment/notebook archive, not a packaged tool, regardless of its clean license. The license gap is closed; the maturity gap (not production-ready) stands as originally assessed.

---

## 12. AI Model Orchestration — the concrete routing strategy

**Executive verdict, directly addressing the directive's explicit instruction not to default to Karnak just because it's Arabic-focused:** the evidence does not support a single "best model" decision, and does not support making Karnak the default anywhere.

**Recommended strategy** (extends the existing, underused `ModelRouter`/`TaskType` abstraction in `backend/services/ai_service.py` rather than replacing it):
- **Reasoning-heavy stages** (planning, research synthesis, generation, general critique, factual-verification triage) → AWS Bedrock frontier models (Claude family, Amazon Nova Pro), because they carry publicly disclosed safety testing, mature multilingual capability including Arabic, and native Bedrock integration (Guardrails, Knowledge Bases, Agents) that Karnak lacks entirely.
- **High-volume, low-reasoning stages** (classification, structured extraction, first-pass filtering) → cheap/fast Bedrock models (Nova Micro/Lite, Claude Haiku) for cost and latency — this is exactly the kind of task/cost-aware routing the existing `ModelRouter` was designed for but is currently bypassed by 3+ files hardcoding Nova Lite directly (a gap already flagged in this session's earlier audits).
- **Embeddings/reranking** → purpose-built retrieval models (Cohere Embed, Amazon Titan Embeddings, Cohere Rerank) — not an LLM-choice question at all, a different model class entirely.
- **Karnak-40B-v1.0's actual role**: remains an active, gated candidate specifically for the **Arabic-fluency reviewer slot** — run in shadow/ensemble mode against Claude Sonnet (and Jais, if a licensing conversation makes it available) on real E-USAM Arabic content, promoted only if it wins a blind, native-speaker-rated evaluation. Not a policy statement — this requires the `ModelRouter` to actually support shadow-model comparison and per-stage budgets, which it does not do today. Building that routing capability is a prerequisite for the Karnak pilot being anything more than words.

---

## 13-17: Architecture proposals for Content/Quality/Knowledge/Terminology/Language systems
*(Carried forward from Round 1 §3, refined by this round's research — see the separate implementation prompt document for the final, actionable version of each. Not duplicated here to avoid drift between two documents describing the same target state.)*

---

## 18. Risks, trade-offs, and what this research explicitly does NOT resolve

- **Licensing verification for several sources requires per-document spot-checks**, not platform-wide policy (SSRN, government publications, IMF papers, Smashing Magazine) — this document flags the need honestly rather than assuming permissiveness, per the directive's explicit instruction.
- **Arabic readability scoring has no mature off-the-shelf solution** — this is a real, acknowledged gap requiring original build work (likely atop CAMeL Tools' morphological output), not a research failure to find something that doesn't yet exist at production quality.
- **Karnak-40B evaluation remains gated on infrastructure that doesn't exist yet** (shadow-model comparison, per-stage budget routing) — the pilot cannot start until that routing capability is built, which should be sequenced accordingly in the implementation plan.
- **⚠️ NEW — real legal-risk flag, not a research gap:** CAMeL Tools' MSA/Egyptian-Arabic morphology and disambiguation data packages are GPL-2.0, confirmed and itemized (§11b). If used directly inside E-USAM's closed-source core product, this creates genuine copyleft exposure. A service-boundary isolation pattern is the common industry mitigation but is **not itself legal clearance** — this must go through actual legal/counsel review before any implementation touches these specific components (Phase 1.1/2.4 of the implementation prompt). This is the single most consequential unresolved item in this entire research effort and should be treated as a hard gate, not a footnote.
- **Two previously-flagged research gaps are now CLOSED** (via a targeted follow-up round, not broad re-research): the open-source Knowledge Graph/Citation-Provenance tooling candidate list (§11) and CAMeL Tools' per-component Arabic NLP licensing breakdown (§11b) are both now complete, with real repo names, maintenance data, and itemized licenses — no further research needed in these two areas before implementation.

---

*See `docs/CONTENT_KNOWLEDGE_IMPLEMENTATION_PROMPT.md` for the final, implementation-ready directive — this document is research and architecture only, per the user's explicit instruction that no implementation begin until this stage is reviewed.*
