from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('billing', '0003_usage_counter_event'),
    ]

    operations = [
        migrations.AddField(
            model_name='featuredefinition',
            name='name_ar',
            field=models.CharField(blank=True, default='', max_length=160),
        ),
        migrations.AddField(
            model_name='featuredefinition',
            name='description_ar',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='featuredefinition',
            name='is_public',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='featuredefinition',
            name='is_active',
            field=models.BooleanField(default=True),
        ),
        migrations.AddField(
            model_name='featuredefinition',
            name='where_enforced',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name='package',
            name='name_ar',
            field=models.CharField(blank=True, default='', max_length=160),
        ),
        migrations.AddField(
            model_name='package',
            name='description',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='package',
            name='description_ar',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='package',
            name='kind',
            field=models.CharField(choices=[('plan', 'Plan'), ('addon', 'Add-on'), ('free', 'Free')], default='plan', max_length=10),
        ),
        migrations.AddField(
            model_name='package',
            name='badge',
            field=models.CharField(blank=True, default='', max_length=40),
        ),
        migrations.AddField(
            model_name='package',
            name='sort_order',
            field=models.PositiveIntegerField(default=0),
        ),
    ]
