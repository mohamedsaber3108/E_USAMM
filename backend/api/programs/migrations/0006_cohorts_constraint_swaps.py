"""P19-A1-T1: cohorts, and ALL THREE unique-constraint swaps in this one migration.

Swapped (old, plain -> new, two conditional constraints each):
  programs_enrollment_user_program_uniq   (user, program)
    -> programs_enrollment_user_program_legacy_uniq  (user, program) where cohort IS NULL
       programs_enrollment_user_program_cohort_uniq  (user, program, cohort) where cohort IS NOT NULL
  programs_session_order_uniq             (program, order)
    -> programs_session_order_legacy_uniq            (program, order) where cohort IS NULL
       programs_session_order_cohort_uniq            (program, cohort, order) where cohort IS NOT NULL
  programs_certificate_user_program_uniq  (user, program)
    -> programs_certificate_user_program_legacy_uniq (user, program) where cohort IS NULL
       programs_certificate_user_program_cohort_uniq (user, program, cohort) where cohort IS NOT NULL

Everything else is additive: two new tables and three nullable cohort FKs.

DOWN MIGRATION WORKS ONLY BEFORE THE FIRST COHORT ROW EXISTS. Once one learner
has two enrollments or certificates for a program, or two sessions share an
order, restoring the old plain constraints fails. Reversing also drops the
cohort columns and tables. Hard stop 1: take a backup before deploy, and do not
reverse after a cohort has been created; restore the backup instead.
"""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def _noop(apps, schema_editor):
    pass


def refuse_reverse_with_cohorts(apps, schema_editor):
    """Reverse guard: dropping the cohort tables would lose data, so refuse."""
    if apps.get_model('programs', 'Cohort').objects.exists():
        raise RuntimeError(
            "Cannot reverse programs 0006: Cohort rows exist and reversing would delete them. "
            "Restore the pre-deploy backup instead."
        )


class Migration(migrations.Migration):

    dependencies = [
        ('programs', '0005_programsession'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Cohort',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200)),
                ('starts_on', models.DateField(blank=True, null=True)),
                ('ends_on', models.DateField(blank=True, null=True)),
                ('capacity', models.PositiveIntegerField(blank=True, null=True)),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('open', 'Open for signup'), ('running', 'Running'), ('completed', 'Completed'), ('archived', 'Archived')], db_index=True, default='draft', max_length=16)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'ordering': ['program_id', 'starts_on', 'id'],
            },
        ),
        migrations.CreateModel(
            name='CohortMember',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('role', models.CharField(choices=[('learner', 'Learner'), ('instructor', 'Instructor'), ('assistant', 'Assistant')], default='learner', max_length=16)),
                ('added_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['cohort_id', 'role', 'id'],
            },
        ),
        migrations.RemoveConstraint(
            model_name='programcertificate',
            name='programs_certificate_user_program_uniq',
        ),
        migrations.RemoveConstraint(
            model_name='programenrollment',
            name='programs_enrollment_user_program_uniq',
        ),
        migrations.RemoveConstraint(
            model_name='programsession',
            name='programs_session_order_uniq',
        ),
        migrations.AddField(
            model_name='cohort',
            name='program',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='cohorts', to='programs.program'),
        ),
        migrations.AddField(
            model_name='programcertificate',
            name='cohort',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='certificates', to='programs.cohort'),
        ),
        migrations.AddField(
            model_name='programenrollment',
            name='cohort',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='enrollments', to='programs.cohort'),
        ),
        migrations.AddField(
            model_name='programsession',
            name='cohort',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='sessions', to='programs.cohort'),
        ),
        migrations.AddConstraint(
            model_name='programcertificate',
            constraint=models.UniqueConstraint(condition=models.Q(('cohort__isnull', True)), fields=('user', 'program'), name='programs_certificate_user_program_legacy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='programcertificate',
            constraint=models.UniqueConstraint(condition=models.Q(('cohort__isnull', False)), fields=('user', 'program', 'cohort'), name='programs_certificate_user_program_cohort_uniq'),
        ),
        migrations.AddConstraint(
            model_name='programenrollment',
            constraint=models.UniqueConstraint(condition=models.Q(('cohort__isnull', True)), fields=('user', 'program'), name='programs_enrollment_user_program_legacy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='programenrollment',
            constraint=models.UniqueConstraint(condition=models.Q(('cohort__isnull', False)), fields=('user', 'program', 'cohort'), name='programs_enrollment_user_program_cohort_uniq'),
        ),
        migrations.AddConstraint(
            model_name='programsession',
            constraint=models.UniqueConstraint(condition=models.Q(('cohort__isnull', True)), fields=('program', 'order'), name='programs_session_order_legacy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='programsession',
            constraint=models.UniqueConstraint(condition=models.Q(('cohort__isnull', False)), fields=('program', 'cohort', 'order'), name='programs_session_order_cohort_uniq'),
        ),
        migrations.AddField(
            model_name='cohortmember',
            name='cohort',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='members', to='programs.cohort'),
        ),
        migrations.AddField(
            model_name='cohortmember',
            name='user',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cohort_memberships', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddConstraint(
            model_name='cohort',
            constraint=models.UniqueConstraint(fields=('program', 'name'), name='programs_cohort_name_uniq'),
        ),
        migrations.AddConstraint(
            model_name='cohort',
            constraint=models.CheckConstraint(condition=models.Q(('starts_on__isnull', True), ('ends_on__isnull', True), ('ends_on__gte', models.F('starts_on')), _connector='OR'), name='programs_cohort_dates_ordered'),
        ),
        migrations.AddConstraint(
            model_name='cohortmember',
            constraint=models.UniqueConstraint(fields=('cohort', 'user', 'role'), name='programs_cohortmember_uniq'),
        ),
        # Last in the list, so it runs FIRST when reversing, before anything is dropped.
        migrations.RunPython(_noop, refuse_reverse_with_cohorts),
    ]
