"""Pack wave W1 flag readers (REG-1). Fail closed: only an exact True counts, as in services/p27_flags.py.

Merging code never turns a flag on. The admin module switches for the same features live in
api/admin_ai/flags.py (MODULES); a feature runs only when its env flag here is on AND its module is on.
"""

from django.conf import settings

W1_FLAGS = (
    "PROGRAMS_BUILDER_ENABLED",
    "LIVE_DECKS_ENABLED",
    "DECK_GRAMMAR_ENABLED",
    "CAMPAIGNS_ENABLED",
    "CAMPAIGN_SEND_ENABLED",
    "PARTNER_ATTRIBUTION_ENABLED",
    "ADMIN_LANGUAGE_ENABLED",
)

# REG-2 (wave W2).
W2_FLAGS = (
    "ADMIN_COPILOT_WRITE_ENABLED",
    "WT_SW_ENABLED",
    "WT_ERROR_BOUNDARY_ENABLED",
    "WT_QUERY_RETRY_ENABLED",
    "WT_LAZY_WIDGETS_ENABLED",
    "WT_FAST_TRANSITIONS_ENABLED",
)


def flag_on(name):
    """True only when settings.<name> is exactly True. Unknown names are off."""
    return name in W1_FLAGS + W2_FLAGS and getattr(settings, name, False) is True


def campaign_send_effective():
    """Real sending needs the campaign flag and the send flag. Send on alone does nothing."""
    return flag_on("CAMPAIGNS_ENABLED") and flag_on("CAMPAIGN_SEND_ENABLED")
