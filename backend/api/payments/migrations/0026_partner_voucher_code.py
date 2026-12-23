from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0025_partner_rewards"),
    ]

    operations = [
        migrations.CreateModel(
            name="PartnerVoucherCode",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("partner", models.CharField(choices=[("cilantro", "Cilantro")], max_length=50)),
                ("code", models.CharField(max_length=100)),
                ("reward", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="pool_code", to="payments.partnerreward")),
            ],
            options={
                "ordering": ["id"],
            },
        ),
        migrations.AddConstraint(
            model_name="partnervouchercode",
            constraint=models.UniqueConstraint(fields=("partner", "code"), name="payments_pvc_partner_code_uniq"),
        ),
    ]
