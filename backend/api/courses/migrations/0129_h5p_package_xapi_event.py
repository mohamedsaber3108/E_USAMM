import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """P27-08a: two new tables, additive. Reverse removes only these two tables."""

    dependencies = [
        ('courses', '0128_certificatetemplate_layout_kind'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='H5PPackage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(blank=True, max_length=200)),
                ('sha256', models.CharField(db_index=True, max_length=64)),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('approved', 'Approved'), ('rejected', 'Rejected')], db_index=True, default='draft', max_length=10)),
                ('main_library', models.CharField(blank=True, max_length=100)),
                ('library_list', models.JSONField(blank=True, default=list)),
                ('licence', models.CharField(blank=True, max_length=200)),
                ('source_url', models.CharField(blank=True, max_length=500)),
                ('package_licence', models.CharField(blank=True, max_length=100)),
                ('author', models.CharField(blank=True, max_length=300)),
                ('attribution_source', models.CharField(blank=True, max_length=500)),
                ('licence_url', models.CharField(blank=True, max_length=500)),
                ('reject_reasons', models.JSONField(blank=True, default=list)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('attested_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('course', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='h5p_packages', to='courses.course')),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-id'],
            },
        ),
        migrations.CreateModel(
            name='H5PXapiEvent',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('verb_id', models.CharField(max_length=40)),
                ('score_scaled', models.FloatField(blank=True, null=True)),
                ('self_reported', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('package', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='xapi_events', to='courses.h5ppackage')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='h5p_xapi_events', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-id'],
            },
        ),
        migrations.AddConstraint(
            model_name='h5ppackage',
            constraint=models.UniqueConstraint(fields=('course', 'sha256'), name='uniq_h5p_course_sha256'),
        ),
        migrations.AddIndex(
            model_name='h5pxapievent',
            index=models.Index(fields=['user', 'package'], name='h5p_xapi_user_pkg_idx'),
        ),
    ]
