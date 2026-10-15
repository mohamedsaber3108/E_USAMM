# Reconciliation migration.
#
# Context: production applied users/0005_userprofile_has_seen_tour (AddField
# has_seen_tour) and later dropped the field at the model level, but the removal
# was never captured as a migration operation. Django's migration STATE still
# carries `has_seen_tour` while the model no longer declares it.
#
# This migration removes the field from migration STATE (so state == model
# everywhere) and performs an IDEMPOTENT, ENGINE-AGNOSTIC column drop in the
# DATABASE that is correct in BOTH environments and BOTH engines:
#   * fresh/CI DB (PostgreSQL) and local (SQLite): column exists (added by
#     0005) -> dropped here.
#   * production DB (PostgreSQL): column already absent (net add+remove) ->
#     detected as missing -> no-op, no error.
#
# The database operation introspects the actual table columns and only drops
# the column if it is present, using the connection's own schema editor. This
# avoids engine-specific SQL (PostgreSQL "DROP COLUMN IF EXISTS" is not valid on
# SQLite) while remaining idempotent and non-destructive.
#
# This does NOT fake, squash, or rewrite any applied migration history.

from django.db import migrations, models


def drop_has_seen_tour_if_present(apps, schema_editor):
    """Drop users_userprofile.has_seen_tour only if the column actually exists."""
    UserProfile = apps.get_model("users", "UserProfile")
    table = UserProfile._meta.db_table
    conn = schema_editor.connection
    existing = {c.name for c in conn.introspection.get_table_description(conn.cursor(), table)}
    if "has_seen_tour" not in existing:
        return  # already absent (e.g. production) -> no-op

    # Column is present (e.g. fresh/CI build): remove it via the schema editor
    # so the DDL is generated correctly for the active engine.
    field = models.BooleanField(default=False, help_text="Tour completed")
    field.set_attributes_from_name("has_seen_tour")
    schema_editor.remove_field(UserProfile, field)


def noop_reverse(apps, schema_editor):
    """Reverse is a no-op (state-only re-add is handled by state_operations)."""
    return


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0007_merge_20260819_2339"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.RemoveField(
                    model_name="userprofile",
                    name="has_seen_tour",
                ),
            ],
            database_operations=[
                migrations.RunPython(
                    drop_has_seen_tour_if_present,
                    noop_reverse,
                ),
            ],
        ),
    ]
