from django.db import migrations, models


class Migration(migrations.Migration):
    """Additive only (P24-A4-T2, T3): new columns with defaults on payments_promocode."""

    dependencies = [
        ('payments', '0016_promo_field_and_price_change'),
    ]

    operations = [
        migrations.AddField(
            model_name='promocode',
            name='hidden',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='promocode',
            name='deleted_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='promocode',
            name='scope_item_type',
            field=models.CharField(blank=True, choices=[('course', 'Course'), ('bundle', 'Bundle'), ('bundle_v2', 'Bundle v2')], default='', max_length=16),
        ),
        migrations.AddField(
            model_name='promocode',
            name='scope_item_ids',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name='promocode',
            name='first_purchase_only',
            field=models.BooleanField(default=False),
        ),
    ]
