def staff_only_enabled(raw):
    """Fail closed: only an explicit off value turns the gate off."""
    if raw is None:
        return True
    return raw.strip().lower() not in ("0", "false", "no", "off")
