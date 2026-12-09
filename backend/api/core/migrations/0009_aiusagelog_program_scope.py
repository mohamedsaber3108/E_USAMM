from django.db import migrations, models

COST_HELP = (
    "ESTIMATE from list prices per 1k tokens, not the AWS bill. Empty when the model has no price. "
    "تقدير من أسعار القائمة لكل ألف رمز، وليس فاتورة AWS. فارغ إذا لم يكن للنموذج سعر."
)


class Migration(migrations.Migration):
    """P19-A3-T6: additive nullable columns. No existing row is rewritten."""

    dependencies = [
        ("core", "0008_cspreport"),
    ]

    operations = [
        migrations.AddField(
            model_name="aiusagelog",
            name="program_id",
            field=models.PositiveIntegerField(blank=True, db_index=True, null=True),
        ),
        migrations.AddField(
            model_name="aiusagelog",
            name="cohort_id",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="aiusagelog",
            name="cost_usd",
            field=models.DecimalField(blank=True, decimal_places=6, max_digits=12, null=True, verbose_name="Estimated cost (USD)", help_text=COST_HELP),
        ),
    ]
