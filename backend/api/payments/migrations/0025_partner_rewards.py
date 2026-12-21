# Generated migration for PartnerReward model

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import api.core.models


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0018_partner_attribution"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="PartnerReward",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("partner", models.CharField(help_text="Partner providing the reward", max_length=50)),
                ("voucher_code", models.CharField(blank=True, help_text="Partner voucher code (filled on claim)", max_length=100)),
                ("status", models.CharField(choices=[("pending", "Pending"), ("claimed", "Claimed"), ("expired", "Expired"), ("cancelled", "Cancelled")], default="pending", max_length=20)),
                ("qualifier_type", models.CharField(blank=True, help_text="How the user qualified (e.g., 'first_purchase')", max_length=50)),
                ("qualifier_id", models.PositiveIntegerField(blank=True, help_text="ID of the qualifying object (e.g., order_id)", null=True)),
                ("expires_at", models.DateTimeField(blank=True, help_text="When the voucher expires", null=True)),
                ("claimed_at", models.DateTimeField(blank=True, help_text="When the user claimed the voucher", null=True)),
                ("ip_address", models.GenericIPAddressField(blank=True, help_text="IP address at claim time (abuse prevention)", null=True)),
                ("notes", models.TextField(blank=True, help_text="Admin notes")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="partner_rewards", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-created_at"],
            },
            bases=(models.Model, api.core.models.TimeStampedModel),
        ),
        migrations.CreateModel(
            name="PartnerRewardAudit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("action", models.CharField(choices=[("created", "Created"), ("claimed", "Claimed"), ("cancelled", "Cancelled"), ("expired", "Expired"), ("admin_updated", "Admin Updated")], max_length=20)),
                ("details", models.JSONField(blank=True, default=dict, help_text="Additional details about the action")),
                ("actor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="partner_reward_audit_actions", to=settings.AUTH_USER_MODEL)),
                ("reward", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="audit_logs", to="payments.partnerreward")),
            ],
            options={
                "ordering": ["-created_at"],
            },
            bases=(models.Model, api.core.models.TimeStampedModel),
        ),
        migrations.AddIndex(
            model_name="partnerreward",
            index=models.Index(fields=["user", "partner"], name="payments_par_user_partner_idx"),
        ),
        migrations.AddIndex(
            model_name="partnerreward",
            index=models.Index(fields=["status"], name="payments_par_status_idx"),
        ),
        migrations.AddIndex(
            model_name="partnerreward",
            index=models.Index(fields=["expires_at"], name="payments_par_expires_idx"),
        ),
    ]
