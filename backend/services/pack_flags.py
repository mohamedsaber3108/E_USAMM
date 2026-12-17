"""Pack wave W1 flag readers (REG-1). Fail closed: only an exact True counts, as in services/p27_flags.py.

Merging code never turns a flag on. The admin module switches for the same features live in
api/admin_ai/flags.py (MODULES); a feature runs only when its env flag here is on AND its module is on.
"""

from django.conf import settings

W1_FLAGS = (
    "PROGRAMS_BUILDER_ENABLED",
    "LIVE_DECKS_ENABLED",
    "DECK_GRAMMAR_ENABLED",
    "DECK_HANDOUT_ENABLED",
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

# REG-1b (wave W1 website-transformation items, PACK-BUILD-ADR section 12).
W1_WT_FLAGS = (
    "WT_SEO_SHELL_ENABLED",  # WT-02a, WT-02b
    "WT_TYPE_SCALE_ENABLED",  # WT-05a
    "WT_FONT_PRELOAD_ENABLED",  # WT-05b (real switch is build variable VITE_WT_FONT_PRELOAD)
    "WT_SHARE_ASSETS_ENABLED",  # WT-08
    "WT_BUTTON_CURSOR_ENABLED",  # WT-17
)

# REG-3 (wave W3 website-transformation items, PACK-BUILD-ADR section 12).
W3_FLAGS = (
    "WT_PAGE_TITLES_ENABLED",  # WT-10
    "WT_NESTING_FIX_ENABLED",  # WT-13
    "WT_LIVE_REGIONS_ENABLED",  # WT-14
    "WT_MOTION_DATA_ENABLED",  # WT-22, WT-40
    "WT_SEARCH_V2_ENABLED",  # WT-27b
    "WT_TARGET_SIZE_ENABLED",  # WT-33
    "WT_AUTH_FLOW_ENABLED",  # WT-51
)


def flag_on(name):
    """True only when settings.<name> is exactly True. Unknown names are off."""
    return name in W1_FLAGS + W1_WT_FLAGS + W2_FLAGS + W3_FLAGS and getattr(settings, name, False) is True


def campaign_send_effective():
    """Real sending needs the campaign flag and the send flag. Send on alone does nothing."""
    return flag_on("CAMPAIGNS_ENABLED") and flag_on("CAMPAIGN_SEND_ENABLED")
