from django.db import migrations, models


class Migration(migrations.Migration):
    """P15 T9: additive. Three nullable or defaulted columns on SourceChunk, no data rewrite."""

    dependencies = [
        ("knowledge", "0012_p16_knowledge_asset"),
    ]

    operations = [
        migrations.AddField(
            model_name="sourcechunk",
            name="embedding",
            field=models.JSONField(blank=True, default=None, null=True),
        ),
        migrations.AddField(
            model_name="sourcechunk",
            name="embedding_model",
            field=models.CharField(blank=True, default="", max_length=100),
        ),
        migrations.AddField(
            model_name="sourcechunk",
            name="embedded_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
