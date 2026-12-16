import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """I1a: autonomy, expiry and approval fields on AgentPlan, and AgentStepApproval. Additive only."""

    dependencies = [
        ("admin_ai", "0018_coursehealth_doer"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="agentplan",
            name="autonomy",
            field=models.CharField(
                choices=[
                    ("suggest_only", "Suggest only"),
                    ("plan_approval", "Plan approval"),
                    ("step_approval", "Step approval"),
                    ("auto_drafts", "Auto drafts"),
                ],
                default="suggest_only",
                db_default="suggest_only",
                max_length=14,
            ),
        ),
        migrations.AddField(
            model_name="agentplan",
            name="tool_autonomy",
            field=models.JSONField(blank=True, default=dict, db_default={}),
        ),
        migrations.AddField(
            model_name="agentplan",
            name="expires_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="agentplan",
            name="plan_hash",
            field=models.CharField(blank=True, max_length=64, db_default=""),
        ),
        migrations.AddField(
            model_name="agentplan",
            name="approved_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="agentplan",
            name="approved_hash",
            field=models.CharField(blank=True, max_length=64, db_default=""),
        ),
        migrations.CreateModel(
            name="AgentStepApproval",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("step_index", models.PositiveIntegerField()),
                ("plan_hash", models.CharField(max_length=64)),
                ("high_risk", models.BooleanField(default=False)),
                ("step_up_verified_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("voided_at", models.DateTimeField(blank=True, null=True)),
                (
                    "approver",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="agent_step_approvals",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "plan",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="step_approvals",
                        to="admin_ai.agentplan",
                    ),
                ),
            ],
            options={"ordering": ["plan_id", "step_index", "id"]},
        ),
        migrations.AddIndex(
            model_name="agentstepapproval",
            index=models.Index(fields=["plan", "step_index"], name="admin_ai_stepappr_plan_step"),
        ),
    ]
