# Generated migration for CourseRequest model

import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0003_add_default_certificate_template'),
        ('courses', '0003_course_quality_fields'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='CourseRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('title', models.CharField(help_text='Title of the requested course', max_length=200, verbose_name='Requested Course Title')),
                ('title_ar', models.CharField(blank=True, max_length=200, verbose_name='Title (Arabic)')),
                ('industry', models.CharField(blank=True, help_text="e.g., 'Technology', 'Business', 'Design'", max_length=100, verbose_name='Industry/Field')),
                ('difficulty', models.CharField(blank=True, choices=[('beginner', 'Beginner'), ('intermediate', 'Intermediate'), ('advanced', 'Advanced')], max_length=20, verbose_name='Suggested Difficulty')),
                ('learning_objectives', models.JSONField(default=list, help_text='List of learning outcomes the user wants to achieve', verbose_name='Learning Objectives')),
                ('target_audience', models.TextField(blank=True, help_text='Who this course would be for', verbose_name='Target Audience')),
                ('required_skills', models.JSONField(default=list, help_text='Prerequisites or skills needed', verbose_name='Required Skills')),
                ('reason', models.TextField(help_text='Why current catalog is insufficient', verbose_name='Reason for Request')),
                ('conversation_context', models.JSONField(default=dict, help_text='Extracted from Masar conversation for context', verbose_name='Conversation Context')),
                ('status', models.CharField(choices=[('pending', 'Pending Review'), ('approved', 'Approved'), ('generating', 'Generating'), ('generated', 'Generated'), ('published', 'Published'), ('rejected', 'Rejected')], default='pending', max_length=20, verbose_name='Status')),
                ('priority', models.CharField(choices=[('low', 'Low'), ('medium', 'Medium'), ('high', 'High'), ('critical', 'Critical')], default='medium', max_length=20, verbose_name='Priority')),
                ('demand_count', models.PositiveIntegerField(default=1, help_text='Number of users who requested similar course', verbose_name='Demand Count')),
                ('admin_notes', models.TextField(blank=True, help_text='Internal notes for admins', verbose_name='Admin Notes')),
                ('auto_approved', models.BooleanField(default=False, help_text='Was this automatically approved based on demand?', verbose_name='Auto Approved')),
                ('approved_at', models.DateTimeField(blank=True, null=True, verbose_name='Approved At')),
                ('generated_at', models.DateTimeField(blank=True, null=True, verbose_name='Generated At')),
                ('category', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='course_requests', to='courses.coursecategory', verbose_name='Suggested Category')),
                ('generated_course', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='requests', to='courses.course', verbose_name='Generated Course')),
                ('requested_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='course_requests', to=settings.AUTH_USER_MODEL, verbose_name='Requested By')),
            ],
            options={
                'verbose_name': 'Course Request',
                'verbose_name_plural': 'Course Requests',
                'ordering': ['-priority', '-demand_count', '-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='courserequest',
            index=models.Index(fields=['status', 'priority'], name='courses_cou_status_8a3b91_idx'),
        ),
        migrations.AddIndex(
            model_name='courserequest',
            index=models.Index(fields=['-demand_count'], name='courses_cou_demand__2c4f8d_idx'),
        ),
        migrations.AddIndex(
            model_name='courserequest',
            index=models.Index(fields=['category', 'difficulty'], name='courses_cou_categor_5d7e2f_idx'),
        ),
    ]