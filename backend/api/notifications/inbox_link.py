"""C5a (A4-T2): link a sender address to one learner.

Exact match on the address, case-insensitive. Staff accounts and inactive accounts are never linked.
The From header is easy to forge, so a link is made only when the receiving server vouched for the
sender (`verified`: dkim=pass or spf=pass for the From domain, see inbox_fetch.sender_verified).
States: address (one match, verified), unverified (one match, not verified: no learner set),
ambiguous (two or more matches: no learner set), none (no match).

shortcut: the lookup uses Lower(email) on the user table, which has no matching index. Fine at
inbox volumes (tens of mails per sync); add a functional index in the users app if it grows.
"""
from django.contrib.auth import get_user_model
from django.db.models.functions import Lower


def link_user(address, verified=False):
    """Return (user or None, state)."""
    addr = (address or "").strip().lower()
    if not addr or "@" not in addr:
        return None, "none"
    User = get_user_model()
    found = list(
        User.objects.annotate(_e=Lower("email")).filter(_e=addr, is_active=True, is_staff=False)[:2]
    )
    if not found:
        return None, "none"
    if len(found) > 1:
        return None, "ambiguous"
    if not verified:
        return None, "unverified"
    return found[0], "address"
