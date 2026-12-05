# EXECUTE NOW — final execution order from the owner (strict)

**Owner authorization:** I, the owner of USAM, have reviewed and **approved everything** in `docs/kiro-pack/`. All decisions are final. You have my **standing "go"** to execute the whole pack end to end, phase by phase, including merging and deploying, **without waiting for my approval between steps** — except for the HARD STOPS in §6. Report to me in **Arabic**.

## 1. Mission
Build, verify and deploy the complete final USAM product exactly as specified in `docs/kiro-pack/` (P00 → P18 → P12), on the existing codebase, with zero conflicts and zero deletions. Nothing is "later". Every feature ends **activated, wired to packages, controllable from the Super Admin dashboard, tested and live** (P18 rules). The AI Keys & Model Control partition (`/admin/ai-control`, P18 §3) is mandatory.

## 2. Access & secrets — use what you already have
1. You were already given access by the owner: a **GitHub access key**, **server access** under your own name, and the **existing USAM bots / automations** that already run for this project. Find them yourself, in this order: your memory / steering files (`.kiro/steering/`, memory), workspace and MCP settings, existing CI/CD (`.github/workflows/`), existing deploy scripts and bot configs in the repo, server-side env/secret store.
2. Report what you found **by name/location only** (e.g. "GitHub token: found in X", "server SSH: found", "deploy workflow: `.github/workflows/deploy.yml`"). **Never print, echo, log, paste, commit or send any secret value.** Not in chat, not in files, not in commit messages, not in PRs.
3. Reuse the existing deployment path and bots. Do not invent new infrastructure, new servers or new credentials.
4. If a credential needed for one item is missing or invalid: mark that item **BLOCKED – owner input** in the checklist, and **continue with everything else**. Never stop the whole program for one missing input.
5. Secrets live only in the server env / secret store and, for AI providers, in the P18 encrypted vault. Mastercard credentials stay in the server env / secret store (06). Flag in the checklist every credential that was ever shared in chats or documents as **"must rotate before public launch"**.

## 3. Master checklist (create first, keep updated after every task)
Create `docs/EXECUTION_CHECKLIST.md` and update it after **every** task. Columns:
`Phase | Task | Status (todo / doing / done / blocked) | Branch | PR | Commit | Tests (evidence) | Staging deployed | Prod deployed | Rollback point | Date | Notes`
- One row per task from each phase's PART A, plus rows for every PART B ADR.
- Top of the file: an overall progress bar per phase and a "BLOCKED – owner input" list.
- The checklist is the single source of truth. Never mark **done** without evidence: test output, CI link, screenshot, or health-check result.

## 4. Order of work (do not reorder)
0. Merge the pack PR (`eusam/docs-kiro-pack`) into the main branch after CI is green.
1. **P00 audit** (code-only profile now; standard profile on staging). Fix all P0/P1 findings first.
2. Then strictly follow `07_CONSISTENCY_AND_OWNERSHIP.md` §4:
   P06 ∥ P01 → **P18 §3 (AI Control) right after P06** → P02 → P07 → P13B → P13A → P13C → P15 → P16 → P17 → P03 → P04 → P14 → P05 → P08 → P09 → P10 → P11 (continuous) → **P18 full activation** → **P12 final**.
3. Inside each phase: PART A fully. For PART B: write the ADR in `docs/decisions/`, and implement it when the ADR concludes it is in scope for launch.

## 5. Delivery & deployment cadence — deploy part by part
For **every phase** (or for a coherent slice of a large phase):
1. Branch `feat/pXX-<name>` from the latest main.
2. Work in small tasks, each with tests first (`09_DEV_QUALITY_KIT.md`). After each task, report in 3 lines: what changed, how it was verified, what's next.
3. Quality bar must be green: `manage.py check`, `makemigrations --check`, backend tests, `tsc --noEmit`, `npm run build`, Playwright EN/AR, no secrets in diff, no `TODO`/mock/"coming soon" in shipped paths.
4. Open a PR with a summary, the migration list (additive only), the feature keys added, and test evidence. Merge when CI is green.
5. **Deploy to staging** with the existing pipeline. Run smoke tests + E2E role matrix (Free / Plus / Pro / Org / Super Admin).
6. **Before production:** take a database backup / snapshot and record its ID as the rollback point.
7. **Deploy to production** with the existing pipeline. New behaviour stays behind feature switches until verified, then switch it ON (P18).
8. **Post-deploy verification (P12):** health checks, key flows, error rates, AI calls, payments (sandbox until live is approved), EN/AR pages. If anything fails: **roll back immediately** to the recorded point, then fix forward on the branch.
9. Update the checklist row: staging ✓, prod ✓, rollback point, evidence.
10. Send me a **phase report in Arabic**: checklist table for the phase, what is live now, the deploy commands that were run (with no secrets), verification evidence, blocked items.

## 6. HARD STOPS — the only reasons to pause and ask me
1. A migration that would drop, rename or rewrite existing production data in a non-reversible way. Find an additive alternative first; only ask if none exists.
2. Production verification fails **and** rollback fails.
3. Switching payments to **live** mode before sandbox E2E passes, or before the Mastercard inputs from `06` are present.
4. Any legal or policy text that must be written for the first time (privacy, terms, refunds): draft it, then ask me to approve.
5. Any action that would cost money outside the existing accounts (new paid services or licences).
Everything else: decide using the pack, record an ADR, and continue.

## 7. Absolute rules
- **Extend, never delete.** Additive migrations only. Legacy routes keep working or redirect. No duplicated systems; extend the existing ones (see the kickoff list).
- Never force-push the main branch. Never delete branches with unmerged work, production data or backups. Never disable or skip tests to get CI green.
- Never use production as a test environment. Production audits are read-only.
- Never invent prices, credentials, gateway endpoints or legal text. Use the pack's seeds; anything missing goes to BLOCKED.
- Brand is **USAM** everywhere. EN/AR parity is a release gate.
- Keep your context small: read only the phase file you are executing, plus `01`, `02` and `07` when needed.

## 8. Definition of DONE for the whole program
All checklist rows are **done** or **BLOCKED – owner input** with a clear ask. `audit_feature_wiring --strict` is green. The Playwright role matrix is green in EN and AR. The `/admin/ai-control` partition is live (encrypted vault, MFA step-up, routing, budgets, kill switch, hot rotation). `docs/LAUNCH_STATE.md` is complete. The P12 final production verification has passed. The final report to me, in Arabic, lists what is live, what is blocked, and the exact rotation and launch actions left for me.

## 9. Start now
1. Locate access, bots and pipeline (§2). Report names and locations only.
2. Create `docs/EXECUTION_CHECKLIST.md` with every phase and task.
3. Merge the pack PR, then run P00 code-only, fix P0/P1, and deploy those fixes (§5).
4. Continue phase by phase without waiting, reporting after each phase.
