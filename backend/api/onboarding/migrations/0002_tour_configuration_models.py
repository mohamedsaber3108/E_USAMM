"""
Migration for Tour Configuration Models (Phase 3)
"""

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("onboarding", "0001_initial"),
        ("users", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="OnboardingStep",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "tour_name",
                    models.CharField(
                        help_text="e.g., 'landing_page', 'dashboard', 'simulations'",
                        max_length=100,
                    ),
                ),
                (
                    "order",
                    models.PositiveIntegerField(
                        default=1, help_text="Step order within tour"
                    ),
                ),
                (
                    "variant",
                    models.CharField(
                        default="control",
                        help_text="A/B test variant name (e.g., 'control', 'variant_a', 'variant_b')",
                        max_length=50,
                    ),
                ),
                (
                    "is_active",
                    models.BooleanField(
                        default=True, help_text="Enable/disable this step"
                    ),
                ),
                (
                    "title",
                    models.CharField(
                        help_text="English title", max_length=200
                    ),
                ),
                (
                    "title_ar",
                    models.CharField(
                        blank=True,
                        help_text="Arabic title",
                        max_length=200,
                    ),
                ),
                (
                    "description",
                    models.TextField(help_text="English description"),
                ),
                (
                    "description_ar",
                    models.TextField(
                        blank=True, help_text="Arabic description"
                    ),
                ),
                (
                    "target_selector",
                    models.CharField(
                        blank=True,
                        help_text="CSS selector for target element (e.g., '.hero-section')",
                        max_length=200,
                    ),
                ),
                (
                    "masar_expression",
                    models.CharField(
                        choices=[
                            ("idle", "Idle"),
                            ("happy", "Happy"),
                            ("excited", "Excited"),
                            ("thinking", "Thinking"),
                            ("waving", "Waving"),
                            ("celebrating", "Celebrating"),
                            ("surprised", "Surprised"),
                            ("confused", "Confused"),
                            ("empathetic", "Empathetic"),
                            ("proud", "Proud"),
                            ("concerned", "Concerned"),
                        ],
                        default="happy",
                        help_text="Masar expression for this step",
                        max_length=50,
                    ),
                ),
                (
                    "masar_gesture",
                    models.CharField(
                        choices=[
                            ("idle", "Idle"),
                            ("waving", "Waving"),
                            ("pointing_up", "Pointing Up"),
                            ("pointing_right", "Pointing Right"),
                            ("thumbs_up", "Thumbs Up"),
                            ("peace_sign", "Peace Sign"),
                            ("clapping", "Clapping"),
                            ("thinking", "Thinking"),
                            ("presenting", "Presenting"),
                            ("high_five", "High Five"),
                        ],
                        default="idle",
                        help_text="Masar gesture for this step",
                        max_length=50,
                    ),
                ),
                (
                    "next_trigger",
                    models.CharField(
                        choices=[
                            ("manual", "Manual - User clicks Next"),
                            ("auto", "Auto - Advance after delay"),
                            ("action_complete", "Action - User performs action"),
                        ],
                        default="manual",
                        help_text="How to advance to next step",
                        max_length=20,
                    ),
                ),
                (
                    "auto_advance_delay",
                    models.PositiveIntegerField(
                        default=3000,
                        help_text="Auto-advance delay in ms (only for 'auto' trigger)",
                    ),
                ),
                (
                    "spotlight_padding",
                    models.PositiveIntegerField(
                        default=16,
                        help_text="Padding around target element in pixels",
                    ),
                ),
                (
                    "tooltip_position",
                    models.CharField(
                        choices=[
                            ("top", "Top"),
                            ("bottom", "Bottom"),
                            ("left", "Left"),
                            ("right", "Right"),
                            ("auto", "Auto-detect"),
                        ],
                        default="auto",
                        help_text="Tooltip position relative to target",
                        max_length=10,
                    ),
                ),
                (
                    "action_hint",
                    models.CharField(
                        blank=True,
                        help_text="Hint shown when waiting for user action",
                        max_length=100,
                    ),
                ),
                (
                    "media_type",
                    models.CharField(
                        blank=True,
                        choices=[("image", "Image"), ("video", "Video"), ("gif", "GIF")],
                        help_text="Optional media type",
                        max_length=10,
                    ),
                ),
                (
                    "media_url",
                    models.URLField(
                        blank=True, help_text="URL for media content"
                    ),
                ),
                (
                    "views_count",
                    models.PositiveIntegerField(
                        default=0, help_text="Number of times step was viewed"
                    ),
                ),
                (
                    "completions_count",
                    models.PositiveIntegerField(
                        default=0, help_text="Number of times step was completed"
                    ),
                ),
                (
                    "skips_count",
                    models.PositiveIntegerField(
                        default=0, help_text="Number of times step was skipped"
                    ),
                ),
                (
                    "notes",
                    models.TextField(
                        blank=True, help_text="Admin notes for this step"
                    ),
                ),
                (
                    "tags",
                    models.JSONField(
                        default=list,
                        help_text="Tags for filtering steps",
                    ),
                ),
            ],
            options={
                "verbose_name": "Onboarding Step",
                "verbose_name_plural": "Onboarding Steps",
                "ordering": ["tour_name", "order"],
                "indexes": [
                    models.Index(
                        fields=["tour_name", "order"],
                        name="onboarding__tour_na_929b99_idx",
                    ),
                    models.Index(
                        fields=["is_active", "tour_name"],
                        name="onboarding__is_acti_758425_idx",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="TourAnalytics",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "tour_name",
                    models.CharField(
                        help_text="Name of the tour", max_length=100
                    ),
                ),
                (
                    "variant",
                    models.CharField(
                        default="control",
                        help_text="A/B test variant",
                        max_length=50,
                    ),
                ),
                (
                    "session_id",
                    models.CharField(blank=True, max_length=100),
                ),
                (
                    "last_step_index",
                    models.PositiveIntegerField(default=0),
                ),
                (
                    "total_steps",
                    models.PositiveIntegerField(default=0),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("completed", "Completed"),
                            ("skipped", "Skipped"),
                            ("dropped", "Dropped"),
                            ("incomplete", "Incomplete"),
                        ],
                        default="incomplete",
                        max_length=20,
                    ),
                ),
                (
                    "total_duration_seconds",
                    models.PositiveIntegerField(default=0),
                ),
                (
                    "avg_time_per_step",
                    models.FloatField(default=0),
                ),
                (
                    "step_progress",
                    models.JSONField(
                        default=dict,
                        help_text="Step index -> {viewed_at, completed_at, duration}",
                    ),
                ),
                (
                    "device_type",
                    models.CharField(blank=True, max_length=20),
                ),
                (
                    "platform",
                    models.CharField(blank=True, max_length=20),
                ),
                (
                    "language",
                    models.CharField(
                        default="en", max_length=10
                    ),
                ),
                (
                    "completed_at",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        to="users.user",
                        help_text="User who took the tour (optional)",
                    ),
                ),
            ],
            options={
                "verbose_name": "Tour Analytics",
                "verbose_name_plural": "Tour Analytics",
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(
                        fields=["tour_name", "-created_at"],
                        name="onboarding__tour_na_5a1b23_idx",
                    ),
                    models.Index(
                        fields=["variant", "-created_at"],
                        name="onboarding__variant_5d3e45_idx",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="TourConfig",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "tours_enabled",
                    models.BooleanField(
                        default=True, help_text="Enable/disable all tours"
                    ),
                ),
                (
                    "first_login_tour_enabled",
                    models.BooleanField(
                        default=True, help_text="Show tour on first login"
                    ),
                ),
                (
                    "periodic_tour_enabled",
                    models.BooleanField(
                        default=False, help_text="Show tours periodically"
                    ),
                ),
                (
                    "days_between_tours",
                    models.PositiveIntegerField(
                        default=30,
                        help_text="Days between showing tours again",
                    ),
                ),
                (
                    "ab_test_enabled",
                    models.BooleanField(
                        default=False, help_text="Enable A/B testing for tours"
                    ),
                ),
                (
                    "ab_test_variant",
                    models.CharField(
                        default="control",
                        help_text="Current A/B test variant",
                        max_length=50,
                    ),
                ),
                (
                    "default_auto_advance_delay",
                    models.PositiveIntegerField(
                        default=3000,
                        help_text="Default auto-advance delay in ms",
                    ),
                ),
                (
                    "default_spotlight_padding",
                    models.PositiveIntegerField(
                        default=16,
                        help_text="Default spotlight padding in pixels",
                    ),
                ),
                (
                    "track_tour_analytics",
                    models.BooleanField(
                        default=True, help_text="Track tour analytics"
                    ),
                ),
                (
                    "track_step_interactions",
                    models.BooleanField(
                        default=True, help_text="Track step views/completions"
                    ),
                ),
                (
                    "notes",
                    models.TextField(blank=True),
                ),
            ],
            options={
                "verbose_name": "Tour Config",
                "verbose_name_plural": "Tour Configs",
            },
        ),
    ]