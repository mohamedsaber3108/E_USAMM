"""
Signals for the payments app.

When an ExchangeRate changes (Django admin, the pricing dashboard, shell, a
future live provider) every cached/derived price must be refreshed, otherwise
users would keep seeing equivalent prices computed from the OLD rate for up to
the cache TTL. EGP base prices are untouched — only derived quotes are refreshed.
"""

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import ExchangeRate
from .pricing import invalidate_price_caches


@receiver([post_save, post_delete], sender=ExchangeRate)
def refresh_prices_on_rate_change(sender, **kwargs):
    invalidate_price_caches()
