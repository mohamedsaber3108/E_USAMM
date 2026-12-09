import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

# Frozen copy of the system rows. Reverse removes only these names.
SYSTEM = [
    ("Never activated", {"kind": "never_activated"}),
    ("Inactive 3 days", {"kind": "inactive", "days": 3}),
    ("Inactive 7 days", {"kind": "inactive", "days": 7}),
    ("Inactive 14 days", {"kind": "inactive", "days": 14}),
    ("Inactive 30 days", {"kind": "inactive", "days": 30}),
    ("Near completion", {"kind": "near_completion", "min_progress": 80}),
    ("Completed, no certificate", {"kind": "completed_no_certificate"}),
]


def seed(apps, schema_editor):
    Segment = apps.get_model("analytics", "Segment")
    for name, definition in SYSTEM:
        Segment.objects.get_or_create(name=name, defaults={"definition": definition, "is_system": True})


def unseed(apps, schema_editor):
    Segment = apps.get_model("analytics", "Segment")
    Segment.objects.filter(is_system=True, name__in=[n for n, _ in SYSTEM]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("analytics", "0003_learner_daily_presence"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Segment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120, unique=True)),
                ("definition", models.JSONField(default=dict)),
                ("is_system", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "owner",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.RunPython(seed, unseed),
    ]
