# P26 — Admin AI Copilot: one chat in the admin dashboard that can actually DO things (create courses, bundles, simulations, programs, imports, promos, prices, campaigns) at full quality, with plans, approvals and audit

Send with `01`, `07`, `09`, P08 (admin AI agent), P16 (Quality Bar), P18 (AI Control), P23, P24 and P25. **Extend the existing Admin AI chat. Do not build a second assistant.**

## 0. Verified starting point (main)
- `admin_ai/views.py` `AdminAIChatView`:
  - a tool loop with a **read-only allow-list** (`is_allowed`, `is_no_tool`);
  - refused tools are audited;
  - arguments from the model are treated as untrusted (EDU-SEC-15);
  - per-admin and per-tool daily caps (P08 T6).
- Agent plans: `AgentPlan`, `AgentToolCall` (migration 0010), `agent_plans.py`, the tool registry tests, the untrusted-fence tests, Arabic intent tests.
- The admin dashboard banner "AI Course Generator — Open AI Chat" (legacy generator chat).

## 1. Owner intent
The owner writes in the admin chat (Arabic or English), e.g.:
- "Create a course on X for beginners, 6 modules";
- "make a bundle of these 3 courses at 699";
- "build a marketing simulation";
- "open a diploma with 8 lectures and import this Excel";
- "create 200 promo codes for sponsor Y";
- "send the weekly tips to the inactive learners".

The copilot **does it end to end** through the real platform services, at the platform's quality bar, with full access to the admin features.

## 2. PART A — EXECUTE

### A1. Write tools (registered in the existing tool registry, each with a JSON schema, a permission and a risk level)
| Tool | Calls | Risk |
|---|---|---|
| `create_course_draft(brief)` | P02/P15/P16/P17/P23 generation pipeline (outline → cards with patterns → practice → quality gates) | medium |
| `revise_course(course, instructions)` | same pipeline, new version | medium |
| `create_bundle(items, price, promo?)` | bundles/P07 | money → high |
| `create_simulation_draft(brief)` | P25 studio pipeline (archetype, model, events, rubrics, bot playtests) | medium |
| `migrate_simulation_to_v3(template)` | P25 migration job | medium |
| `create_program / create_cohort / generate_lecture_decks` | P19/P21 | medium |
| `import_people(source, actions)` | P24 Import Service (preview first) | high (personal data) |
| `create_promo_codes(spec)` / `set_price(item, price)` / `toggle_promo_field(scope)` | P24 A4–A5 | high (money) |
| `create_campaign / create_series / send_now` | P20 (send modes respected) | high (external comms) |
| `publish(object)` / `unpublish` | publish flows; Quality Bar must pass | high |
| `toggle_flag(key)` | feature switches | high |
| `report(query)` | read-only analytics | low |

Tools **never** available to the copilot:
- reading or changing secrets (vault, mailboxes, gateway);
- deleting user data;
- refunds;
- changing roles/permissions;
- disabling audit;
- bypassing the Quality Bar.

### A2. Plan → approve → execute (reuse `AgentPlan`/`AgentToolCall`)
1. The copilot turns the request into a **plan**:
   - steps;
   - objects created or changed;
   - estimated AI cost and time;
   - risk per step;
   - what will need approval.
2. **Autonomy levels per tool**, set by the owner in `/admin/ai-control` → Copilot:
   - `suggest_only`;
   - `plan_approval` (default for medium);
   - `step_approval` (default for high);
   - `auto_drafts` (allowed only for draft-creating tools).
   **Money, publishing, imports, external sends and flags always require approval + step-up MFA** (P18).
3. Execution runs as background jobs. The chat shows live progress per step, with links to each created object. Failures stop the plan, and the copilot explains and proposes a fix.
4. **Undo**:
   - every created draft can be discarded;
   - versions can be reverted;
   - imports use the P24 24-h undo;
   - promo codes can be disabled;
   - prices revert from history.
5. Every step is in the audit log: who asked, the plan, approvals, tool calls with sanitized args, results.

### A3. Quality: the copilot never lowers the bar
- Content the copilot generates passes the same gates as manual generation:
  - P16 Quality Bar;
  - P23 richness ≥ 75/80;
  - EN/AR parity;
  - P25 simulation playtest gates.
- If a gate fails, the copilot iterates (bounded retries) and reports the remaining issues instead of publishing.
- For pricing, it suggests using market data and P13A rules, then asks for the owner's number when unsure.

### A4. Context and knowledge
- The copilot reads (read-only tools):
  - catalogue;
  - analytics;
  - quality reports;
  - KB/Canon;
  - pricing;
  - cohorts;
  - mailboxes status (no secrets);
  - flags;
  - PROGRESS of features.
- Conversation memory per admin, with saved "recipes" (e.g. "my standard diploma setup") that the owner can re-run.
- Model routing through AI Control (P18). Costs are logged per plan and shown before execution.

### A5. UI
`/admin/ai` (replaces the legacy generator chat; keep the old route as a redirect):
- chat;
- plan cards with Approve / Edit / Reject;
- progress timeline;
- created-objects panel;
- quick actions: "Create course", "Bundle", "Simulation", "Diploma", "Import people", "Promo codes", "Campaign";
- Arabic-first support.

### A6. Security tests (blocking)
- Prompt injection through imported files, course sources and emails cannot trigger tools (untrusted fence).
- Tool arguments are validated.
- Forbidden tools are unreachable.
- Approvals and MFA are enforced.
- Per-tool caps.
- A copilot plan cannot exceed the requesting admin's own permissions.
- Audit completeness.

**Gate:** from the chat the owner:
1. creates a course draft that passes the quality gates;
2. creates a bundle with a price;
3. creates a simulation draft that passes the playtests;
4. imports 20 people into a cohort;
5. creates 50 promo codes;
6. approves each high-risk step with MFA;
7. undoes one step.
