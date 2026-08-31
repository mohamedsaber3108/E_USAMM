# Generated migration for Part 6: Risk Mitigation
# This migration adds:
# 1. Progressive Unlocking (difficulty-based)
# 2. Smart Recommendations (UserRecommendation model)
# 3. Version Tracking (SimulationVersion model)
# 4. User Feedback (SimulationFeedback model)
# 5. Domain Update Cycles (DomainUpdateCycle model)

import django.core.validators
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('simulations', '0005_add_simulation_sequence'),
        ('courses', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # ============================================================================
        # RISK 3: User Overwhelm - Progressive Unlocking
        # ============================================================================
        
        migrations.AddField(
            model_name='simulationtemplate',
            name='requires_completion',
            field=models.ForeignKey(
                null=True,
                blank=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='unlocking_simulations',
                to='simulations.simulationtemplate',
                help_text='Simulation that must be completed before this one is unlocked'
            ),
        ),
        
        migrations.AddField(
            model_name='simulationtemplate',
            name='min_score_to_unlock',
            field=models.IntegerField(
                default=0,
                validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(100)],
                help_text='Minimum score required to unlock this simulation (0 = no requirement)'
            ),
        ),
        
        migrations.AddField(
            model_name='simulationtemplate',
            name='is_locked',
            field=models.BooleanField(
                default=False,
                db_index=True,
                help_text='If true, requires completion of prerequisite or minimum score'
            ),
        ),
        
        migrations.AddField(
            model_name='simulationtemplate',
            name='unlock_message',
            field=models.TextField(
                blank=True,
                help_text='Message shown when simulation is locked'
            ),
        ),
        
        # ============================================================================
        # RISK 3: User Overwhelm - Smart Recommendations
        # ============================================================================
        
        migrations.CreateModel(
            name='UserRecommendation',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('recommended_at', models.DateTimeField(auto_now_add=True)),
                ('reason', models.CharField(
                    max_length=200,
                    help_text='Why this simulation was recommended'
                )),
                ('priority', models.IntegerField(
                    default=5,
                    validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(10)],
                    help_text='Priority level (1=lowest, 10=highest)'
                )),
                ('is_viewed', models.BooleanField(default=False)),
                ('is_clicked', models.BooleanField(default=False)),
                ('is_completed', models.BooleanField(default=False)),
                ('session_data', models.JSONField(
                    default=dict,
                    help_text='Additional context for the recommendation'
                )),
                ('simulation', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='recommendations',
                    to='simulations.simulationtemplate'
                )),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='recommendations',
                    to=settings.AUTH_USER_MODEL
                )),
            ],
            options={
                'ordering': ['-recommended_at'],
                'indexes': [
                    models.Index(fields=['user', 'is_viewed'], name='user_rec_viewed_idx'),
                    models.Index(fields=['user', 'is_completed'], name='user_rec_completed_idx'),
                ],
            },
        ),
        
        migrations.CreateModel(
            name='RecommendationReason',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=50, unique=True)),
                ('description', models.TextField(blank=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'verbose_name': 'Recommendation Reason',
                'verbose_name_plural': 'Recommendation Reasons',
            },
        ),
        
        # ============================================================================
        # RISK 4: Maintenance Burden - Version Tracking
        # ============================================================================
        
        migrations.CreateModel(
            name='SimulationVersion',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('version_number', models.CharField(max_length=20)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('is_active', models.BooleanField(default=True)),
                ('changelog', models.TextField(
                    blank=True,
                    help_text='What changed in this version'
                )),
                ('reviewed_by', models.ForeignKey(
                    null=True,
                    blank=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='simulation_versions_reviewed',
                    to=settings.AUTH_USER_MODEL
                )),
                ('simulation', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='versions',
                    to='simulations.simulationtemplate'
                )),
            ],
            options={
                'ordering': ['-version_number'],
                'indexes': [
                    models.Index(fields=['simulation', 'is_active'], name='sim_ver_active_idx'),
                ],
            },
        ),
        
        migrations.CreateModel(
            name='DomainUpdateCycle',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('review_cycle', models.CharField(
                    max_length=20,
                    choices=[
                        ('monthly', 'Monthly'),
                        ('quarterly', 'Quarterly'),
                        ('biannual', 'Bi-Annual'),
                        ('annual', 'Annual')
                    ],
                    default='quarterly',
                    help_text='How often this domain should be reviewed'
                )),
                ('last_reviewed_at', models.DateTimeField(null=True, blank=True)),
                ('next_review_due', models.DateTimeField(null=True, blank=True)),
                ('review_notes', models.TextField(
                    blank=True,
                    help_text='Notes from last review'
                )),
                ('is_reviewed', models.BooleanField(default=False)),
                ('domain', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='update_cycle',
                    to='courses.domain'
                )),
                ('reviewed_by', models.ForeignKey(
                    null=True,
                    blank=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='domains_reviewed',
                    to=settings.AUTH_USER_MODEL
                )),
            ],
            options={
                'verbose_name': 'Domain Update Cycle',
                'verbose_name_plural': 'Domain Update Cycles',
                'ordering': ['next_review_due'],
            },
        ),
        
        # ============================================================================
        # RISK 4: Maintenance Burden - User Feedback for Outdated Content
        # ============================================================================
        
        migrations.CreateModel(
            name='SimulationFeedback',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('feedback_type', models.CharField(
                    max_length=20,
                    choices=[
                        ('outdated', 'Outdated Content'),
                        ('inaccurate', 'Inaccurate Information'),
                        ('confusing', 'Confusing Instructions'),
                        ('broken', 'Broken Simulation'),
                        ('other', 'Other')
                    ]
                )),
                ('description', models.TextField()),
                ('is_resolved', models.BooleanField(default=False)),
                ('resolution_notes', models.TextField(
                    blank=True,
                    help_text='Notes from admin resolution'
                )),
                ('resolved_at', models.DateTimeField(null=True, blank=True)),
                ('resolved_by', models.ForeignKey(
                    null=True,
                    blank=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='feedback_resolved',
                    to=settings.AUTH_USER_MODEL
                )),
                ('simulation', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='feedback',
                    to='simulations.simulationtemplate'
                )),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='simulation_feedback',
                    to=settings.AUTH_USER_MODEL
                )),
            ],
            options={
                'verbose_name': 'Simulation Feedback',
                'verbose_name_plural': 'Simulation Feedback',
                'ordering': ['-created_at'],
                'indexes': [
                    models.Index(fields=['simulation', 'is_resolved'], name='sim_feed_resolved_idx'),
                    models.Index(fields=['user', 'created_at'], name='user_feed_created_idx'),
                ],
            },
        ),
        
        # ============================================================================
        # Add relationship between SimulationVersion and SimulationSession
        # ============================================================================
        
        migrations.AddField(
            model_name='simulationsession',
            name='version_number',
            field=models.CharField(
                max_length=20,
                blank=True,
                help_text='Version of the template when session started'
            ),
        ),
    ]