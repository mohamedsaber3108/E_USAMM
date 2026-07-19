# Generated manually for CourseBundle model

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('courses', '0006_add_performance_indexes'),
    ]

    operations = [
        migrations.CreateModel(
            name='CourseBundle',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created At')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated At')),
                ('title', models.CharField(help_text='Auto-generated or custom bundle title', max_length=200, verbose_name='Bundle Title')),
                ('title_ar', models.CharField(blank=True, max_length=200, verbose_name='Title (Arabic)')),
                ('description', models.TextField(blank=True, help_text='Why these courses are grouped together', verbose_name='Description')),
                ('description_ar', models.TextField(blank=True, verbose_name='Description (Arabic)')),
                ('skill_level', models.CharField(blank=True, help_text='Target skill level for this bundle', max_length=20)),
                ('learning_goal', models.TextField(blank=True, help_text="User's stated learning goal when bundle was created")),
                ('ai_conversation_context', models.JSONField(blank=True, default=dict, help_text='Chat history that led to this bundle recommendation')),
                ('is_active', models.BooleanField(default=True, help_text='Whether this bundle is still relevant to the user')),
                ('enrolled_at', models.DateTimeField(auto_now_add=True, help_text="When the bundle was added to user's learning")),
                ('courses', models.ManyToManyField(help_text='Courses included in this bundle', related_name='bundles', to='courses.course', verbose_name='Courses')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='course_bundles', to=settings.AUTH_USER_MODEL, verbose_name='User')),
            ],
            options={
                'verbose_name': 'Course Bundle',
                'verbose_name_plural': 'Course Bundles',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='coursebundle',
            index=models.Index(fields=['user', '-created_at'], name='courses_cou_user_id_88e9b5_idx'),
        ),
        migrations.AddIndex(
            model_name='coursebundle',
            index=models.Index(fields=['is_active'], name='courses_cou_is_acti_7a2c8f_idx'),
        ),
    ]
