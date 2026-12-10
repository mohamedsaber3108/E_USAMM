import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    """RQ-139 fix r1: additive. Fetch state columns on KnowledgeSource and one new table."""

    dependencies = [
        ("knowledge", "0013_sourcechunk_embedding"),
    ]

    operations = [
        migrations.AddField(
            model_name="knowledgesource",
            name="last_fetched_at",
            field=models.DateTimeField(
                blank=True, null=True, verbose_name="Last fetched at / آخر جلب",
                help_text="Last time the page was fetched or confirmed unchanged. Sets the re-fetch interval.",
            ),
        ),
        migrations.AddField(
            model_name="knowledgesource",
            name="fetch_etag",
            field=models.CharField(blank=True, default="", max_length=300),
        ),
        migrations.AddField(
            model_name="knowledgesource",
            name="fetch_last_modified",
            field=models.CharField(blank=True, default="", max_length=100),
        ),
        migrations.AddField(
            model_name="knowledgesource",
            name="last_fetch_error",
            field=models.CharField(
                blank=True, default="", max_length=100,
                verbose_name="Last fetch error / آخر خطأ في الجلب",
                help_text="Short code of the last refused or failed fetch. Empty after a good fetch.",
            ),
        ),
        migrations.AddField(
            model_name="knowledgesource",
            name="last_fetch_error_at",
            field=models.DateTimeField(
                blank=True, null=True, verbose_name="Last fetch error at / وقت آخر خطأ",
            ),
        ),
        migrations.CreateModel(
            name="ChunkDuplicate",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("order", models.PositiveIntegerField(help_text="Position of the left-out chunk in its document.")),
                ("checksum", models.CharField(max_length=64)),
                ("kind", models.CharField(choices=[("exact", "Exact"), ("near", "Near duplicate")], max_length=10)),
                ("similarity", models.FloatField(default=1.0)),
                (
                    "document",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="hidden_duplicates",
                        to="knowledge.sourcedocument",
                        verbose_name="Document / المستند",
                    ),
                ),
                (
                    "matched_chunk",
                    models.ForeignKey(
                        blank=True, null=True,
                        help_text="Empty when it matched another chunk of the same new document.",
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+",
                        to="knowledge.sourcechunk",
                        verbose_name="Kept chunk it matched / الجزء المطابق",
                    ),
                ),
            ],
            options={
                "verbose_name": "Hidden duplicate chunk / جزء مكرر مخفي",
                "verbose_name_plural": "Hidden duplicate chunks / أجزاء مكررة مخفية",
                "ordering": ["-created_at", "-id"],
            },
        ),
    ]
