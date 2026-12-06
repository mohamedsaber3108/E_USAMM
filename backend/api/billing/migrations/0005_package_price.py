import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('billing', '0004_catalog_display_fields'),
    ]

    operations = [
        migrations.CreateModel(
            name='PackagePrice',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('interval', models.CharField(choices=[('monthly', 'Monthly'), ('quarterly', 'Quarterly'), ('annual', 'Annual'), ('one_time', 'One time')], max_length=10)),
                ('amount_minor', models.PositiveIntegerField()),
                ('student_amount_minor', models.PositiveIntegerField(blank=True, null=True)),
                ('valid_from', models.DateTimeField(default=django.utils.timezone.now)),
                ('package', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='prices', to='billing.package')),
            ],
            options={
                'ordering': ['package_id', 'interval', '-valid_from'],
                'constraints': [
                    models.UniqueConstraint(fields=('package', 'interval', 'valid_from'), name='billing_packageprice_uniq'),
                    models.CheckConstraint(condition=models.Q(('student_amount_minor__isnull', True), ('student_amount_minor__lte', models.F('amount_minor')), _connector='OR'), name='billing_packageprice_student_lte_amount'),
                ],
            },
        ),
    ]
