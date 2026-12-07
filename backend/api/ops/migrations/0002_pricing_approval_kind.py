from django.db import migrations, models

KINDS = [
    ("export", "Export"),
    ("refund", "Refund"),
    ("role_escalation", "Role escalation"),
    ("other", "Other"),
    ("pricing", "Pricing"),
]


class Migration(migrations.Migration):
    """P13C T6: add the pricing approval kind. Choices only; no data change."""

    dependencies = [
        ("ops", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="approvalpolicy",
            name="kind",
            field=models.CharField(choices=KINDS, max_length=20, unique=True),
        ),
        migrations.AlterField(
            model_name="approvalrequest",
            name="kind",
            field=models.CharField(choices=KINDS, max_length=20),
        ),
    ]
