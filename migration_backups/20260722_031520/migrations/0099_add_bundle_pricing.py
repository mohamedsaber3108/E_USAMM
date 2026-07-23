# Generated migration for adding pricing fields to CourseBundle

from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0008_bundle_official_fields'),
    ]

    operations = [
        migrations.AddField(
            model_name='coursebundle',
            name='pricing_type',
            field=models.CharField(
                choices=[('free', 'Free'), ('paid', 'Paid')],
                default='free',
                max_length=20,
                verbose_name='Pricing Type'
            ),
        ),
        migrations.AddField(
            model_name='coursebundle',
            name='price',
            field=models.DecimalField(
                decimal_places=2,
                default=0.0,
                help_text='Bundle price (0 for free)',
                max_digits=10,
                validators=[django.core.validators.MinValueValidator(0)],
                verbose_name='Price'
            ),
        ),
        migrations.AddField(
            model_name='coursebundle',
            name='currency',
            field=models.CharField(
                choices=[('EGP', 'Egyptian Pound'), ('USD', 'US Dollar')],
                default='EGP',
                max_length=3,
                verbose_name='Currency'
            ),
        ),
        migrations.AddField(
            model_name='course',
            name='currency',
            field=models.CharField(
                choices=[('EGP', 'Egyptian Pound'), ('USD', 'US Dollar')],
                default='EGP',
                max_length=3,
                verbose_name='Currency'
            ),
        ),
    ]
