# Django Migrations Policy - E-USAM

## Golden Rules

1. **NEVER delete or edit a migration file that has been applied to production.**
   Once `migrate` has run it on any shared environment, that file is permanent history.

2. **Every model change = a new migration in the same commit.**
   Run `makemigrations` before pushing. Never accumulate drift.

3. **Schema changes are always additive.**
   Use `AddField`, `AlterField`, `RenameField`, data migrations.
   Never rewrite history by deleting old migrations and regenerating.

4. **Migrations are tracked in git.**
   Only `__pycache__/` is ignored. Every `.py` migration file is versioned.

5. **Before deploying, verify consistency:**
   ```bash
   python manage.py showmigrations | grep "\[ \]"  # Check pending
   python manage.py makemigrations --check          # Check drift
   ```

## What Went Wrong (July 2026)

- Courses migrations 0002-0011 were deleted from git while the production DB
  still recorded them as applied.
- Other apps (ai_coach) referenced those deleted migrations in their dependency lists.
- Django's migration graph became inconsistent and all commands failed.
- Fix: Created empty stub migration files to restore graph consistency,
  then fake-applied generated migrations to reconcile model drift.

## Workflow for New Features

1. Write your models
2. `python manage.py makemigrations` - generates new migration file
3. `python manage.py migrate` - apply locally
4. Test
5. `git add` the new migration file
6. `git commit` and `git push`
7. Deploy: `git pull && python manage.py migrate`

## Workflow for Renaming/Restructuring Models

1. NEVER delete old migrations
2. Create a new migration with `RenameField`, `AlterField`, etc.
3. For complex restructures, use a data migration to move data
4. Test on a copy of the production database first

## Emergency Recovery

If migrations break again:
1. Check what DB thinks is applied: `SELECT app, name FROM django_migrations`
2. Check what files exist on disk
3. Create stub files for any applied-but-missing migrations
4. Use `--fake` for migrations whose effects already exist in the DB
5. NEVER use `--fake-initial` or delete the django_migrations table

## SQLite Test Compatibility (August 2026)

The test suite runs on **SQLite** by default (`manage.py test` without `POSTGRES_DB` set).
Several migrations contain Postgres-only syntax but are guarded so they don't break SQLite:

| Migration | Issue | Guard |
|-----------|-------|-------|
| `onboarding/0003` | Raw SQL (`DROP COLUMN IF EXISTS`, `ArrayField` syntax) | `if connection.vendor == 'postgresql'` — skipped on SQLite |
| `onboarding/0004` | State-only fix for `tags` ArrayField | `SeparateDatabaseAndState` with `database_operations=[]` |
| `users/0003` | Duplicate `UserAddress` CreateModel | `operations = []` (no-op) |
| `users/0004` | Duplicate personalization fields | `operations = []` (no-op) |
| `gamification/0005` | Duplicate `rarity` AddField | `operations = []` (no-op) |

**Known latent risk:** `OnboardingStep.tags` is declared as `ArrayField` (Postgres-only).
No tests currently write to that field on SQLite, but adding onboarding tests that
set `tags` to a list will fail on SQLite. If you need to test onboarding models, set
`POSTGRES_DB=eusam_test` to use a real Postgres instance.

**CI note:** The GitHub Actions CI config defines a Postgres 15 service container but
only sets `DATABASE_URL` (unused by settings) — not `POSTGRES_DB`. CI tests actually
run on SQLite. To switch CI to Postgres, add `POSTGRES_DB: eusam_test` to the
**job-level** `env:` block (not the service container's env).

## Pre-Deploy Checklist

```bash
# On local machine before pushing:
python manage.py makemigrations --check  # Must say "No changes detected"
python manage.py showmigrations | grep "\[ \]"  # Shows what will be applied

# On server after pulling:
python manage.py showmigrations | grep "\[ \]"  # Verify pending
python manage.py migrate --plan  # Preview what will run
python manage.py migrate  # Apply
```
