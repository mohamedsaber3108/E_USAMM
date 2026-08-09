# Migration Reset Guide - E-USAM Platform

## Problem Analysis

The E-USAM platform has circular dependencies between `courses` and `careers` apps:
- `courses.Course` has M2M field `career_goals` → `careers.CareerGoal`
- `careers.RoadmapMilestone` has FK `course` → `courses.Course`

This creates migration dependency issues during fresh database setup.

## App Dependency Tree

```
users (no deps)
  ↓
core (→ users)
  ↓
┌─────────────┐
│   Phase 1   │
└─────────────┘
careers (→ users) ←→ courses (→ users)  [CIRCULAR!]
  ↓                      ↓
┌─────────────────────────────┐
│         Phase 2              │
└─────────────────────────────┘
gamification, ai_coach, ai_workspace, onboarding, simulations, etc.
(all depend on users, courses, and/or careers)
```

## Solution Strategy

### Breaking the Circular Dependency

**Step 1:** Create base models WITHOUT cross-references
- `careers.0001_initial` - Creates CareerGoal, Roadmap, RoadmapStage, RoadmapMilestone, UserCareerGoal tables
- `courses.0001_initial` - Creates Course and all course-related tables

**Step 2:** Add cross-references AFTER both base tables exist
- Split into separate migrations that depend on both 0001_initial migrations

## Clean Reset Procedure

### Option A: Full Reset (Recommended for Development)

```bash
# 1. Backup current database (if needed)
cd backend
uv run python manage.py dumpdata --natural-foreign --natural-primary > backup_data.json

# 2. Delete all migrations
find api/*/migrations -name "*.py" ! -name "__init__.py" -delete

# 3. Drop and recreate database
# For SQLite (dev):
rm db.sqlite3

# For PostgreSQL (production):
docker compose --env-file .env.production down -v  # Removes volumes too

# 4. Regenerate migrations properly
uv run python manage.py makemigrations users core
uv run python manage.py makemigrations careers courses --empty
# Then manually edit to break circular deps (see below)
uv run python manage.py makemigrations  # Generate all others

# 5. Apply migrations
uv run python manage.py migrate

# 6. Load data
uv run python manage.py load_sample_courses
uv run python manage.py seed_simulations
```

### Option B: Surgical Fix (For Production with Data)

This is more complex and requires careful migration editing.

## Manual Migration Structure

### careers/migrations/0001_initial.py

```python
dependencies = [
    migrations.swappable_dependency(settings.AUTH_USER_MODEL),
]

operations = [
    # Create CareerGoal WITHOUT M2M to courses
    migrations.CreateModel(
        name='CareerGoal',
        fields=[...],  # All fields EXCEPT courses M2M
    ),
    # Create other models without courses FKs
    migrations.CreateModel(name='Roadmap', ...),
    migrations.CreateModel(name='RoadmapStage', ...),
    migrations.CreateModel(name='RoadmapMilestone', ...),  # WITHOUT course FK
    migrations.CreateModel(name='UserCareerGoal', ...),
]
```

### courses/migrations/0001_initial.py

```python
dependencies = [
    migrations.swappable_dependency(settings.AUTH_USER_MODEL),
]

operations = [
    # Create Course WITHOUT career_goals M2M
    migrations.CreateModel(
        name='Course',
        fields=[...],  # All fields EXCEPT career_goals
    ),
    # Create all other course models
    migrations.CreateModel(name='CourseCategory', ...),
    migrations.CreateModel(name='CourseModule', ...),
    # etc.
]
```

### careers/migrations/0002_add_course_relationships.py

```python
dependencies = [
    ('careers', '0001_initial'),
    ('courses', '0001_initial'),  # NOW both base tables exist
]

operations = [
    migrations.AddField(
        model_name='roadmapmilestone',
        name='course',
        field=models.ForeignKey(..., to='courses.course'),
    ),
]
```

### courses/migrations/0002_add_career_relationships.py

```python
dependencies = [
    ('courses', '0001_initial'),
    ('careers', '0001_initial'),  # NOW both base tables exist
]

operations = [
    migrations.AddField(
        model_name='course',
        name='career_goals',
        field=models.ManyToManyField(..., to='careers.careergoal'),
    ),
]
```

## Deployment Checklist

- [ ] Backup production database
- [ ] Test migration reset locally
- [ ] Verify all models are created correctly
- [ ] Test API endpoints work
- [ ] Test admin panel
- [ ] Document any data migration scripts needed
- [ ] Deploy to staging first
- [ ] Deploy to production

## Future Prevention

1. **Always check for circular dependencies** before adding cross-app relationships
2. **Use migration squashing** after major refactors
3. **Keep migrations in git** (remove from .gitignore) - OR document the exact generation procedure
4. **Use migration linting tools** like `django-migration-linter`

## Automated Reset Script

See `reset_migrations_clean.sh` for automated reset procedure.
