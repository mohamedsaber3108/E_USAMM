import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """Additive: one new table, no change to existing ones (P07-S2-T14)."""

    dependencies = [
        ("payments", "0013_order_price_locked_until"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="PaymentFunnelEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("stage", models.CharField(choices=[
                    ("pricing_viewed", "Pricing viewed"), ("checkout_started", "Checkout started"),
                    ("promo_applied", "Promo applied"), ("order_paid", "Order paid"),
                    ("receipt_issued", "Receipt issued")], max_length=20)),
                ("item_type", models.CharField(blank=True, max_length=10)),
                ("item_id", models.CharField(blank=True, max_length=20)),
                ("amount_minor", models.BigIntegerField(default=0)),
                ("currency", models.CharField(default="EGP", max_length=3)),
                ("created_at", models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                ("order", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                            related_name="funnel_events", to="payments.order")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,
                                           related_name="payment_funnel_events", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="paymentfunnelevent",
            index=models.Index(fields=["stage", "created_at"], name="pfe_stage_created_idx"),
        ),
        migrations.AddConstraint(
            model_name="paymentfunnelevent",
            constraint=models.UniqueConstraint(
                condition=models.Q(("order__isnull", False)), fields=("order", "stage"),
                name="payments_funnel_one_stage_per_order"),
        ),
    ]
