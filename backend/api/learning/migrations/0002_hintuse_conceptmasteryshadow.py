import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """P27-04a: two new learner tables. Additive only (no change to existing tables)."""

    dependencies = [
        ('courses', '0128_certificatetemplate_layout_kind'),
        ('knowledge', '0006_knowledgesource_license'),
        ('learning', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='HintUse',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('level', models.PositiveSmallIntegerField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('card', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='hint_uses', to='courses.card')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='hint_uses', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'indexes': [models.Index(fields=['user', 'card', 'created_at'], name='hintuse_user_card_created')],
            },
        ),
        migrations.CreateModel(
            name='ConceptMasteryShadow',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('p_mastery_old', models.FloatField(default=0.0)),
                ('p_mastery_weighted', models.FloatField(default=0.0)),
                ('n', models.PositiveIntegerField(default=0)),
                ('weights', models.JSONField(blank=True, default=dict)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('concept', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='mastery_shadow_rows', to='knowledge.concept')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='concept_mastery_shadow', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'constraints': [models.UniqueConstraint(fields=('user', 'concept'), name='uniq_masteryshadow_user_concept')],
            },
        ),
    ]
