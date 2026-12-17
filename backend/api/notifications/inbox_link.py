"""C5a (A4-T2): link a sender address to one learner.

Exact match on the address, case-insensitive. Staff accounts and inactive accounts are never linked.
Two or more matches: no link, state "ambiguous" (a person decides). No match: "none".
"""
from django.contrib.auth import get_user_model
from django.db.models.functions import Lower


def link_user(address):
    """Return (user or None, state) where state is address, ambiguous or none."""
    addr = (address or "").strip().lower()
    if not addr or "@" not in addr:
        return None, "none"
    User = get_user_model()
    found = list(
        User.objects.annotate(_e=Lower("email")).filter(_e=addr, is_active=True, is_staff=False)[:2]
    )
    if len(found) == 1:
        return found[0], "address"
    return None, ("ambiguous" if found else "none")
