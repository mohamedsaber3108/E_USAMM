# 03 — Repositories & Libraries Catalog

Status legend: **ADOPT** = add in the named phase · **EVALUATE** = write ADR first, adopt only if it wins · **REFERENCE** = study ideas, do not install · **REJECT** = do not use (reason given).
Before adding anything: pin version, confirm license in the repo's LICENSE file (licenses below must be re-verified at install time), record in `docs/decisions/DEPENDENCIES.md`.

## Learning experience
| Repo | Use | License | Status | Phase |
|---|---|---|---|---|
| open-spaced-repetition/py-fsrs (`pip install fsrs`) | Review scheduler of record | MIT | ADOPT | P03 |
| open-spaced-repetition/ts-fsrs | Client-side preview of intervals | MIT | ADOPT | P03 |
| codesandbox/sandpack (`@codesandbox/sandpack-react`) | JS/React/HTML code challenges | Apache-2.0 | ADOPT | P02 |
| pyodide/pyodide | Python/pandas in browser (Web Worker) | MPL-2.0 | ADOPT | P02, P05 |
| excalidraw/excalidraw | Sketch/wireframe cards, design artifacts | MIT | ADOPT (lazy) | P02 |
| xyflow (React Flow) | Concept maps, skill trees, causal loop diagrams | MIT | already installed | P02–P05 |
| CAHLR/pyBKT | Bayesian knowledge tracing | verify LICENSE | EVALUATE after ≥10k attempts | later |
| mermaid-js/mermaid | AI-generated diagrams from text | MIT | EVALUATE | P02 |
| jupyterlite/jupyterlite | Full notebooks in browser | BSD-3 | EVALUATE (advanced data courses) | P05 B |
| h5p | Interactive content types | MIT core / GPL libs, needs Drupal/WP/Moodle host | REFERENCE only | — |
| PhET simulations | Science sims | CC BY 4.0 historical; commercial use needs license; source GPLv3 | REJECT for embedding (commercial platform) unless licensed | — |

## Simulation engine
| Repo | Use | License | Status | Phase |
|---|---|---|---|---|
| SDXorg/pysd | Import/run Vensim/XMILE system-dynamics models into `stocks_flows` | MIT | EVALUATE (ADR in P04 B1) | P04 |
| simpy | Discrete-event core for `queue_ops` | MIT | EVALUATE (P04 B2) | P04 |
| projectmesa/mesa | Agent-based `population` kind | Apache-2.0 | EVALUATE (P04 B3) | P04/P05 |
| inkle/inkjs (ink) | Authored narrative branches | MIT | EVALUATE (P05 B2) | P05 |
| joonspk-research/generative_agents | Memory/reflection/planning pattern for NPCs | verify LICENSE | REFERENCE (pattern only; we keep numeric state deterministic) | P04 |
| Insight Maker | Web system-dynamics modeling reference | verify | REFERENCE | P05 Studio |
| Gymnasium / PettingZoo | RL environments | MIT | REJECT for now (no RL training) | — |
| OASIS | LLM social-media simulation | — | REJECT (cost, nondeterminism) | — |
| Three.js | 3D | MIT | REJECT for now | — |

## Admin, analytics, security, testing
| Repo | Use | License | Status | Phase |
|---|---|---|---|---|
| django-otp | Staff TOTP MFA | BSD | ADOPT | P06 |
| casbin / pycasbin | Policy engine (if our permission class grows complex) | Apache-2.0 | EVALUATE | P06 B |
| Unleash | Feature flags | check edition | EVALUATE (simple DB flags may suffice) | P06 B |
| microsoft/playwright | E2E + synthetic monitoring | Apache-2.0 | ADOPT | P09 |
| aquasecurity/trivy | Dependency/secret/container scans | Apache-2.0 | ADOPT (CI) | P09 |
| semgrep | Static analysis | check rules/edition | ADOPT (CI, OSS rules) | P09 |
| zaproxy | DAST on staging | Apache-2.0 | EVALUATE | P09 B |
| glitchtip | Self-hosted error tracking | verify | EVALUATE | P09 |
| prometheus / grafana | Metrics/dashboards | Apache-2.0 / AGPL | EVALUATE (separate service) | P09 B |
| metabase | Internal BI | AGPL (separate service only) | EVALUATE | P07 B |
| listmonk | Campaigns | AGPL (separate service only) | EVALUATE | P07 B |
| BerriAI/litellm | AI gateway/cost tracking | check edition | EVALUATE | P08 B |
| umami | Privacy-friendly web analytics | MIT | EVALUATE (marketing pages only) | P07 |
| Keycloak / OpenFGA / Temporal / n8n | Ecosystem-level IAM/workflows | various | REJECT here (ecosystem decision, not this repo) | — |
| openedx-platform | LMS reference | AGPL | REFERENCE only | — |

## Pricing, billing, entitlements
| Repo | Use | License | Status | Phase |
|---|---|---|---|---|
| getlago/lago | Usage-based billing platform | AGPL-3.0 (separate service) | REFERENCE (concepts: billable metrics, plans, credits) | P13B |
| openmeterio/openmeter | Metering + entitlements + grants | Apache-2.0 (Go, Kafka, ClickHouse) | REFERENCE (concepts: features, meters, grants, balances) | P13B |
| killbill/killbill | Subscription billing & payments | Apache-2.0 (Java) | REFERENCE | P13B |
| py-moneyed / django-money | Money types | BSD | REJECT (project already uses integer minor units; avoid two money models) | — |
| Unleash / Flagsmith | Feature flags | check edition | REFERENCE (in-house flags in P06 A10) | P06 |

## Practice Engine & Knowledge Base (P14/P15) — evaluate, verify license at adoption
| Repo / lib | Use | Note |
|---|---|---|
| judge0/judge0 | sandboxed code-execution service (separate container) | GPL-3.0 per repo — run as an external service, don't vendor code |
| engineer-man/piston | alternative code runner | evaluate in ADR |
| PrairieLearn/PrairieLearn | reference for parameterized question generators + autograders | pattern reference only |
| pyodide/pyodide, codesandbox/sandpack, sql-js/sql.js | in-browser preview runs | client-side, non-authoritative |
| HypothesisWorks/hypothesis, dubzzz/fast-check | property-based test grading | — |
| sympy/sympy | expression/numeric equivalence | BSD |
| exercism (problem-spec repos) | inspiration for exercise structure | check each repo's license; don't copy content |
| pgvector/pgvector + pgvector-python | embeddings inside existing PostgreSQL | PostgreSQL license |
| unstructured / pypdf / trafilatura | document extraction for ingestion | verify licenses |
| ragas | RAG retrieval/faithfulness evaluation | dev-time |

## Card Experience & dev quality (P17 / 09)
| Repo / lib | Use | Licence note |
|---|---|---|
| motiondivision/motion (framer-motion) | beat animations, path motion | MIT, already installed |
| rough-stuff/rough (rough.js), steveruizok/perfect-freehand | whiteboard look, pen strokes | MIT |
| code-hike/codehike, shikijs/shiki + shiki-magic-move | code walkthrough morphs | MIT |
| stevenpetryk/mafs | interactive math | MIT |
| rive-app/rive-react, LottieFiles lottie-react / dotlottie | character & micro animations | runtimes MIT; Rive editor export needs plan |
| motion-canvas/motion-canvas | pre-rendered explainer videos | MIT |
| excalidraw/excalidraw | live whiteboard (instructor-led) | MIT |
| tldraw/tldraw | alternative whiteboard | commercial licence key required in production |
| remotion-dev/remotion | programmatic video | company licence above 3 people |
| greensock/GSAP | animation | free "standard no-charge" licence with restrictions; avoid in no-code builders |
| lucide-icons/lucide | icon set for scenes | ISC |
| obra/superpowers | agent workflow skills (adapted as Kiro steering) | MIT |
| currents-dev/playwright-best-practices-skill | Playwright guidance | MIT |
| anthropics/claude-code-security-review | PR security review action | MIT; trusted PRs only |
