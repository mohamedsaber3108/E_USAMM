# Migration Reconciliation Plan — eusam-backend (a825b087 → c288df0)

> READ-ONLY audit output. Nothing in this plan has been executed. No `migrate`,
> no `--fake`, no history deletion, no DB write has occurred. This document
> defines the reconciliation to perform **in the repository** BEFORE deploy, and
> the exact migrate sequence to run AFTER backup + approval.

## 0. Summary of the problem

Production DB has these `users` migrations applied that the target repo
(`c288df0`) does **not** contain as files:
- `users/0005_userprofile_has_seen_tour` (exists only as an untracked file on prod)
- `users/0007_merge_20260819_2339` (exists only as an untracked file on prod)

The target repo's `users` leaf is `0006_remove_userprofile_has_seen_tour`
(empty, state-only, depends on `0004`). Deploying `c288df0` as-is →
**`InconsistentMigrationHistory`** because the DB references `0007_merge` (and
`0005_has_seen_tour`) with no backing files in the deployed tree.

The DB `users` graph currently **loads cleanly** on prod; three older fileless
rows (`0004_userprofile`, `0005_...is_first_login...`, `0006_merge_20260720_0545`)
are harmless **replaced/dead ancestors** and are **left untouched**.

Net schema reality: `userprofile.has_seen_tour` column **does not exist** in the
DB; the target model does **not** declare it. So the desired end state (no field,
no column) already matches the DB schema — only the **migration graph/state**
must be reconciled.

## 1. Non-negotiable constraints (per directive)

- ❌ Do **not** delete any migration file or any `django_migrations` row.
- ❌ Do **not** `--fake` unless schema equivalence is **proven** for that exact op.
- ❌ Do **not** rewrite the orphan/dead-ancestor rows.
- ✅ Preserve prod's `0005_userprofile_has_seen_tour` + `0007_merge_20260819_2339`.
- ✅ Converge the repo graph so the deployed tree matches what the DB recorded.

## 2. Per-migration decision table

### users app
| Migration | In repo (c288df0)? | In prod DB? | File on prod? | Decision |
|-----------|--------------------|-------------|---------------|----------|
| 0001_initial | yes | applied | yes | keep |
| 0002_alter_user_email… | yes | applied | yes | keep |
| 0003_useraddress | yes | applied | yes | keep |
| 0004_userprofile | no | applied | **no** | **dead ancestor — leave row, do nothing** |
| 0005_userprofile_is_first_login_and_more | no | applied | **no** | **dead ancestor — leave row, do nothing** |
| 0004_add_masar_personalization_fields | yes (empty) | applied | yes | keep |
| 0006_merge_20260720_0545 | no | applied | **no** | **dead ancestor — leave row, do nothing** |
| 0005_userprofile_has_seen_tour | **no** | applied | prod-only | **ADD to repo (preserve)** |
| 0006_remove_userprofile_has_seen_tour | yes (empty) | applied | yes | keep |
| 0007_merge_20260819_2339 | **no** | applied | prod-only | **ADD to repo (preserve)** |

### payments app
| Migration | In repo | In prod DB | Decision |
|-----------|---------|------------|----------|
| 0001_initial | yes | applied | keep |
| 0002_order_amount_minor… | yes | **not applied** | apply (schema add; 0 rows → trivial) |
| 0003_backfill_order_money_and_ledger | yes | not applied | apply (RunPython; **0 orders → no-op**) |
| 0004_refund | yes | not applied | apply (create table) |
| 0005_plan_reconciliationrecord_subscription | yes | not applied | apply (create tables) |
| 0006_financepermission | yes | not applied | apply (perms meta) |

### legal app
| Migration | In repo | In prod DB | Decision |
|-----------|---------|------------|----------|
| 0001_initial | yes | app absent | apply (create tables) |
| 0002_seed_legal_baseline | yes | — | apply (seeds DRAFT placeholders only) |
| 0003_unpublish_seed_drafts | yes | — | apply (unpublish) |
| 0004_alter_policyversion_status | yes | — | apply (column widen) |

**No `--fake` is required anywhere** under the recommended repo-reconciliation
approach (Option A below), because once the two prod-only `users` files are in
the deployed tree, the DB history matches the files and Django simply sees them
as already-applied.

## 3. Reconciliation approach — Option A (RECOMMENDED): make repo match reality

Bring the two legitimate prod-only `users` migrations into the repository, then
add ONE new merge migration so the `users` graph has a single leaf that both the
old branch (`0007_merge`) and the repo branch (`0006_remove`) converge into, and
that performs the (already-true) `has_seen_tour` removal in **state only**.

### A.1 Steps (performed in the repo, reviewed, committed, THEN deployed)
1. Copy the exact prod files into the repo (verbatim, preserving content):
   - `backend/api/users/migrations/0005_userprofile_has_seen_tour.py`
   - `backend/api/users/migrations/0007_merge_20260819_2339.py`
   (These already exist on prod; retrieve them read-only and add to the repo.)
2. The repo now has two `users` leaves: `0006_remove_userprofile_has_seen_tour`
   (empty) and `0007_merge_20260819_2339` (which depends on `0005_has_seen_tour`
   + `0006_remove`). Since `0007_merge` already depends on `0006_remove`, adding
   both files makes `0007_merge` the single leaf — **graph converges, no new
   merge needed** IF `0007_merge`'s dependencies exactly match the repo's
   `0006_remove`. **VERIFY** `0007_merge` deps on the server:
   it was read earlier as depending on
   `('users','0005_userprofile_has_seen_tour')` and
   `('users','0006_remove_userprofile_has_seen_tour')` — i.e. it already merges
   both. So **just adding the two files reconciles the graph.**
3. After adding the files, run locally against a COPY/CI (not prod):
   `makemigrations --check users` → expect "No changes" OR a single clean
   `000N_remove_userprofile_has_seen_tour` state-only op. If it still wants the
   `has_seen_tour` removal, generate that migration (state op; the column is
   already absent in prod, so it is schema-equivalent and safe) and include it.
4. Commit the reconciliation to the repo on a branch; re-run full backend test
   suite + `makemigrations --check` in CI; only then deploy.

### A.2 Why Option A is correct and safe
- Preserves all history (no deletion).
- No `--fake`: the two re-added migrations are recorded as applied in the DB; once
  their files exist in the deployed tree, Django sees state == files == DB. The
  only possibly-new op is the `has_seen_tour` **state** removal, which is
  schema-equivalent because the column is already gone (verified: 0 columns).
- Deterministic: after reconciliation, prod `migrate` applies ONLY the pending
  `payments 0002–0006` + `legal 0001–0004`, plus (if generated) the one trivial
  `users` state removal.

## 4. Reconciliation approach — Option B (fallback, only if A can't converge)

If, after adding the two files, the graph still conflicts (e.g. `0007_merge`
dependencies differ from what was observed), create an explicit merge migration:
`python manage.py makemigrations --merge users` → produces
`users/000N_merge_...` with empty operations tying the leaves together. Review it,
commit it. This is Django's sanctioned mechanism and does not delete history.
Still **no `--fake`**.

## 5. What must NOT be done (explicitly rejected)

- ❌ `migrate users --fake 0006` or faking `0007_merge` away — would desync
  state from the DB.
- ❌ `DELETE FROM django_migrations WHERE ...` — forbidden (history deletion).
- ❌ Deleting prod's `0005_has_seen_tour` / `0007_merge` files — they're real.
- ❌ `migrate --fake-initial` on legal/payments — tables don't all exist; let the
  real migrations create them.

## 6. Schema-diff findings (read-only, verified)

| Area | Prod DB today | Target expects | Mismatch? |
|------|---------------|----------------|-----------|
| `users_userprofile.has_seen_tour` | absent | absent (model) | state-only drift (makemigrations wants removal) |
| `payments_order` / `payments_transaction` | exist, 0 rows | exist + new money cols | add cols (0002); 0 rows |
| payments refund/ledger/plan/subscription/reconciliation/financepermission | absent | created by 0004–0006 | clean create |
| `legal_*` tables | absent | created by 0001 | clean create |
| enrollments | present (courses app) | unchanged by this upgrade | none |

No conflicting constraints/indexes detected: the new tables don't exist yet, and
the only column drift is an absent column the migration state wants to drop.

## 7. Backup plan (DO NOT EXECUTE until approved — see UPGRADE_PLAN §A)

Target DB: **`eusam_db`** on `localhost:5432`, user `eusam_user`.

```bash
# Backup (run as a user with DB access; password via ~/.pgpass or PGPASSWORD in
# a one-shot env, NEVER echoed). Writes a timestamped custom-format dump.
TS=$(date -u +%Y%m%d_%H%M%S)
OUT=/home/ubuntu/eusam_backups
mkdir -p "$OUT"
pg_dump -h localhost -p 5432 -U eusam_user -d eusam_db -F c -f "$OUT/eusam_db_$TS.dump"
```
### Verify the backup
```bash
ls -la "$OUT/eusam_db_$TS.dump"                 # non-zero size
pg_restore --list "$OUT/eusam_db_$TS.dump" | head   # readable TOC
```
### Also snapshot (read-only copies)
```bash
cp /home/ubuntu/.openclaw/workspace-architect/E-USAM/.env.production "$OUT/.env.production.$TS.bak"   # perms 600
sudo cp /etc/systemd/system/eusam-backend.service "$OUT/eusam-backend.service.$TS.bak" 2>/dev/null || true
git -C /home/ubuntu/.openclaw/workspace-architect/E-USAM rev-parse HEAD > "$OUT/prod_git_sha_$TS.txt"
```
### Restore (rollback)
```bash
# Stops ONLY eusam-backend, restores the dump into eusam_db, restarts eusam-backend.
sudo systemctl stop eusam-backend
pg_restore -h localhost -p 5432 -U eusam_user -d eusam_db --clean --if-exists "$OUT/eusam_db_<TS>.dump"
sudo systemctl start eusam-backend
```
### Rollback trigger criteria
- `migrate` raises `InconsistentMigrationHistory` or any error.
- `/api/v1/health/` not 200 after restart.
- Any payments/legal/auth smoke test fails.
- Checkout 500s or settles through the wrong provider.

## 8. Verdict for this plan

**SAFE WITH RECONCILIATION.** The reconciliation is confined to the `users`
migration graph in the repository (add two preserved files; possibly one trivial
state-only migration). Payments + legal apply cleanly against an effectively
empty commerce schema. No `--fake`, no history deletion, no data at risk.
