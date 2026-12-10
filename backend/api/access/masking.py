"""Masked contact data for the staff user directory (P06-S2-T06). Staff see this by default."""


def mask_email(email):
    """'jane.doe@example.com' -> 'j***@example.com'. No at sign: first letter and stars."""
    email = email or ""
    if not email:
        return ""
    local, at, domain = email.partition("@")
    head = local[:1]
    return f"{head}***{at}{domain}"


def mask_name(first, last):
    """'Jane', 'Doe' -> 'J*** D***'. An empty name gives an empty string."""
    parts = [p.strip() for p in (first or "", last or "") if p and p.strip()]
    return " ".join(f"{p[:1]}***" for p in parts)
