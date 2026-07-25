import django.core.validators
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('courses', '0104_certificatetemplate_card_content_ar_card_details_ar_and_more'),
    ]

    operations = [
        # Add assessment control fields to Course
        migrations.AddField(
            model_name='course',
            name='require_assessment',
            field=models.BooleanField(default=False, help_text='Require passing a final assessment before certificate is issued'),
        ),
        migrations.AddField(
            model_name='course',
            name='require_card_completion',
            field=models.BooleanField(default=True, help_text='Require interactive card completion (not just reveal)'),
        ),

        # CourseAssessment
        migrations.CreateModel(
            name='CourseAssessment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(default='Final Assessment', max_length=200)),
                ('title_ar', models.CharField(blank=True, default='الاختبار النهائي', max_length=200)),
                ('description', models.TextField(blank=True)),
                ('description_ar', models.TextField(blank=True)),
                ('passing_score', models.PositiveIntegerField(default=70, help_text='Minimum percentage to pass', validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(100)])),
                ('max_attempts', models.PositiveIntegerField(default=3, help_text='0 = unlimited')),
                ('time_limit_minutes', models.PositiveIntegerField(default=0, help_text='0 = no time limit')),
                ('question_count', models.PositiveIntegerField(default=20, help_text='Number of questions presented per attempt')),
                ('shuffle_questions', models.BooleanField(default=True)),
                ('shuffle_options', models.BooleanField(default=True)),
                ('show_correct_answers', models.BooleanField(default=True, help_text='Show correct answers after submission')),
                ('is_active', models.BooleanField(default=True)),
                ('generated_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('course', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='assessment', to='courses.course')),
            ],
            options={
                'verbose_name': 'Course Assessment',
                'verbose_name_plural': 'Course Assessments',
            },
        ),

        # AssessmentQuestion
        migrations.CreateModel(
            name='AssessmentQuestion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('question_type', models.CharField(choices=[('mcq', 'Multiple Choice'), ('true_false', 'True/False'), ('multi_select', 'Multi-Select')], default='mcq', max_length=20)),
                ('difficulty', models.CharField(choices=[('easy', 'Easy'), ('medium', 'Medium'), ('hard', 'Hard')], default='medium', max_length=10)),
                ('question_text', models.TextField()),
                ('question_text_ar', models.TextField(blank=True)),
                ('options', models.JSONField(default=list)),
                ('explanation', models.TextField(blank=True)),
                ('explanation_ar', models.TextField(blank=True)),
                ('topic', models.CharField(blank=True, help_text='Topic/concept being tested', max_length=200)),
                ('points', models.PositiveIntegerField(default=1)),
                ('order', models.PositiveIntegerField(default=0)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('assessment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='questions', to='courses.courseassessment')),
                ('source_card', models.ForeignKey(blank=True, help_text='Card this question was derived from', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='assessment_questions', to='courses.card')),
            ],
            options={
                'ordering': ['order'],
                'verbose_name': 'Assessment Question',
                'verbose_name_plural': 'Assessment Questions',
            },
        ),

        # AssessmentAttempt
        migrations.CreateModel(
            name='AssessmentAttempt',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('attempt_number', models.PositiveIntegerField(default=1)),
                ('status', models.CharField(choices=[('in_progress', 'In Progress'), ('submitted', 'Submitted'), ('passed', 'Passed'), ('failed', 'Failed'), ('expired', 'Expired')], default='in_progress', max_length=20)),
                ('questions_presented', models.JSONField(default=list, help_text='Ordered list of question IDs for this attempt')),
                ('answers', models.JSONField(blank=True, default=dict)),
                ('score', models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True)),
                ('passed', models.BooleanField(blank=True, null=True)),
                ('total_questions', models.PositiveIntegerField(default=0)),
                ('correct_answers', models.PositiveIntegerField(default=0)),
                ('started_at', models.DateTimeField(auto_now_add=True)),
                ('submitted_at', models.DateTimeField(blank=True, null=True)),
                ('time_spent_seconds', models.PositiveIntegerField(default=0)),
                ('feedback', models.TextField(blank=True, help_text='AI-generated feedback on performance')),
                ('feedback_ar', models.TextField(blank=True)),
                ('assessment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attempts', to='courses.courseassessment')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='assessment_attempts', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-started_at'],
                'verbose_name': 'Assessment Attempt',
                'verbose_name_plural': 'Assessment Attempts',
                'unique_together': {('user', 'assessment', 'attempt_number')},
            },
        ),
    ]
