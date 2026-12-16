"""C8 daily digest cron entry (pre-registered by REG-3, PACK-BUILD-ADR section 2).

Stub: returns at once while the admin module ops_automations_enabled is off. C8 fills the body.
"""

import logging

from api.admin_ai.flags import is_enabled

logger = logging.getLogger(__name__)

MODULE = "ops_automations_enabled"


def run_daily_digest():
    try:
        if not is_enabled(MODULE):
            return {"skipped": "module_off"}
    except Exception:  # fail closed: a flag lookup error must never start a mail job
        logger.warning("daily digest skipped: module lookup failed", exc_info=True)
        return {"skipped": "module_lookup_failed"}
    return {"skipped": "not_implemented"}  # C8 replaces this line with the digest
