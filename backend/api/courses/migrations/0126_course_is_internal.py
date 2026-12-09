from django.db import migrations, models


class Migration(migrations.Migration):
    """Additive: Course.is_internal, default False (RQ-040 / P21-A1-T2)."""

    dependencies = [
        ("courses", "0125_module_mastery_check"),
    ]

    operations = [
        migrations.AddField(
            model_name="course",
            name="is_internal",
            field=models.BooleanField(
                db_index=True,
                default=False,
                help_text="Hidden from catalog, search and sitemap. Used for decks and other internal content.",
                verbose_name="Internal",
            ),
        ),
    ]
