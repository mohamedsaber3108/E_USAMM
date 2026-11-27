"""Shared helpers for AdminAuditLog rows."""

import ipaddress


def audit_client_ip(request):
    """Client address for an audit row.

    nginx overwrites X-Real-IP, so a client cannot choose it. We never read
    X-Forwarded-For: its first part is whatever the client sent. A value that
    is not a valid address is ignored, because the column only accepts
    addresses and a strict audit write would fail on it.
    """
    if request is None:
        return None
    for key in ("HTTP_X_REAL_IP", "REMOTE_ADDR"):
        value = (request.META.get(key) or "").strip()
        if value:
            try:
                return str(ipaddress.ip_address(value))
            except ValueError:
                continue
    return None
