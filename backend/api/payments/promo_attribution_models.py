"""
D5 / P24-A4-T5: partner attribution tables. Additive only: nothing here changes Order,
PromoCode or PromoRedemption. Imported at the bottom of payments/models.py.
"""
from django.db import models

from api.core.models import TimeStampedModel


class PromoPartner(TimeStampedModel):
    """A partner or affiliate (sponsor, school, influencer) that codes and links are credited to."""

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=60, unique=True, help_text="Used in attribution links (?partner=slug).")
    is_active = models.BooleanField(default=True)
    notes = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class PartnerPromoLink(TimeStampedModel):
    """Credits one promo code to one partner. A code has at most one partner."""

    partner = models.ForeignKey(PromoPartner, on_delete=models.PROTECT, related_name="promo_links")
    promo = models.OneToOneField("payments.PromoCode", on_delete=models.CASCADE, related_name="partner_link")


class OrderAttribution(TimeStampedModel):
    """Which partner an order is credited to. Written once, at order creation; never edited."""

    SOURCES = [("promo", "Promo code"), ("link", "Partner link")]

    order = models.OneToOneField("payments.Order", on_delete=models.CASCADE, related_name="partner_attribution")
    partner = models.ForeignKey(PromoPartner, on_delete=models.PROTECT, related_name="attributions")
    promo = models.ForeignKey(
        "payments.PromoCode", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    source = models.CharField(max_length=8, choices=SOURCES)

    class Meta:
        indexes = [models.Index(fields=["partner", "created_at"])]
