"""T-11c module registry and feature flags.

MODULES is the one list of switchable modules. A key not listed here cannot be set.
A module with no FeatureFlag row uses its default. The list is written by hand;
add a row when a module gets a switch.

Not enforced yet: no feature reads is_enabled() in this PR, so a switch is only
recorded. Wiring each module to its switch is a follow-up.
"""

import hashlib
import os

from django.conf import settings
from django.utils import timezone

from .models import FeatureFlag

# (key, group, default_enabled)
MODULES = (
    ("courses", "learn", True),
    ("learning_paths", "learn", True),
    ("bundles", "learn", True),
    ("practice", "practice", True),
    ("simulations", "practice", True),
    ("ai_coach", "guidance", True),
    ("roadmaps", "guidance", True),
    ("gamification", "progress", True),
    ("certificates", "progress", True),
    ("analytics", "progress", True),
    ("knowledge_library", "discover", True),
    # P15 T9 and P15-S2-T01: staff-run jobs only, nothing learner-visible. Off: the embedding job
    # makes no model call and the URL job makes no network call.
    ("kb.embeddings", "ai", False),
    ("kb.url_fetch", "ai", False),
    ("entitlements.enforce", "billing", False),
    # P13B T5-T7, S2-T07/T08: enrol and course reads ask can_access_course. Off = today's rules.
    ("entitlements.course_access", "billing", False),
    # P08 T3: kill switch for the admin AI agent chat. On with no row (the owner rule: on after
    # verification, so no row is seeded). A row with enabled off, or kill_switch on, turns it off.
    ("ai.agent", "ai", True),
    ("learning_events", "progress", False),
    ("pricing.packages_public", "billing", False),
    ("reminder_policy", "progress", False),
    ("achievement_rules", "progress", False),
    ("learner_insights", "progress", False),
    # P20-A7 Learner Ops: each key shows one admin sidebar entry (frontend navConfig.ts, compared
    # without case). All off; the entry also needs its page route. Not read by any backend code yet.
    ("ops_live_tracking_enabled", "ops", False),
    ("ops_learner_360_enabled", "ops", False),
    ("ops_segments_enabled", "ops", False),
    ("ops_mailboxes_enabled", "ops", False),
    ("ops_automations_enabled", "ops", False),
    ("ops_inbox_enabled", "ops", False),
    ("ops_approvals_enabled", "ops", False),
    ("people_import_enabled", "ops", False),
    ("users_bulk_enabled", "ops", False),
    # P06-S2-T02, T06: role builder and masked user directory. Off. Read from settings.ADMIN_ACCESS_ENABLED.
    ("admin_access_enabled", "ops", False),
    # P06-S2-T12/T13: admin security pages. Off. Read by api/users/staff_sessions.py and
    # api/admin_ai/integrations.py. The sidebar entry needs the flag (compared without case).
    ("admin_session_list", "security", False),
    ("integrations_rotation", "security", False),
    # P22-A4: per-cohort Masar settings. Off: Masar answers as today. A kill switch turns enforcement off.
    ("masar.programs", "ai", False),
    # Staff assistant for cohorts (P22-A2-T4, not built). Off. Read by masar_settings.staff_assistant_allowed.
    ("masar.staff_assistant", "ai", False),
    # REG-1 (pack wave W1): admin kill switches for the W1 items. All off, none read by code yet (not in WIRED).
    # Each also needs its env flag (services/pack_flags.py). Append only: keep new keys below this line.
    ("programs_builder_enabled", "programs", False),  # B1a
    ("live_decks_enabled", "programs", False),  # E1, E2
    ("ops_campaigns_enabled", "ops", False),  # C4a to C4c; sidebar entry
    ("ops_funnels_enabled", "ops", False),  # C2 funnels and heatmap; sidebar entry
    ("promo_partner_attribution_enabled", "billing", False),  # D5
    ("admin_language_enabled", "security", False),  # AR3
    # REG-2 (pack wave W2): same rule, all off, none read by code yet. Append only.
    ("admin_copilot_write_enabled", "ai", False),  # I1a to I1c, I6
    ("wt_sw_enabled", "ui", False),  # WT-11
    ("wt_error_boundary_enabled", "ui", False),  # WT-15
    ("wt_query_retry_enabled", "ui", False),  # WT-16
    ("wt_lazy_widgets_enabled", "ui", False),  # WT-18a
    ("wt_fast_transitions_enabled", "ui", False),  # WT-18c
    # REG-1b (W1 website-transformation flags), appended after REG-2 so merges stay clean.
    ("wt_seo_shell_enabled", "ui", False),  # WT-02a, WT-02b
    ("wt_type_scale_enabled", "ui", False),  # WT-05a
    ("wt_font_preload_enabled", "ui", False),  # WT-05b (real switch: build variable VITE_WT_FONT_PRELOAD)
    ("wt_share_assets_enabled", "ui", False),  # WT-08
    ("wt_button_cursor_enabled", "ui", False),  # WT-17
    # REG-3 (pack wave W3): same rule, all off, none read by code yet. Append only.
    ("wt_page_titles_enabled", "ui", False),  # WT-10
    ("wt_nesting_fix_enabled", "ui", False),  # WT-13
    ("wt_live_regions_enabled", "ui", False),  # WT-14
    ("wt_motion_data_enabled", "ui", False),  # WT-22, WT-40
    ("wt_search_v2_enabled", "ui", False),  # WT-27b
    ("wt_target_size_enabled", "ui", False),  # WT-33
    ("wt_auth_flow_enabled", "ui", False),  # WT-51
    # P27-09 (C2): the admin sidebar entry for ink stories. Off. The server routes read the env flag INK_STORY_ENABLED.
    ("ink_story_enabled", "ui", False),
)

DEFAULTS = {key: default for key, _group, default in MODULES}

# Modules that code reads through is_enabled(). Every other module is only recorded.
# Add a key here in the same PR that adds the reader.
WIRED = frozenset({
    "learning_events",  # services/learning_events.py
    "reminder_policy",  # services/reminder_policy.py
    "achievement_rules",  # services/achievement_rules.py
    "learner_insights",  # api/analytics/views_insights.py
    "masar.programs",  # api/programs/masar_settings.py
    "kb.embeddings",  # services/kb_embed.py
    "kb.url_fetch",  # services/kb_fetch.py
    "admin_session_list",  # api/users/staff_sessions.py
    "integrations_rotation",  # api/admin_ai/integrations.py
    "entitlements.course_access",  # api/courses/access_gate.py
})


def _bucket(key, user):
    """Stable 0-99 bucket for (flag key, user id)."""
    digest = hashlib.sha256(f"{key}:{user.pk}".encode()).digest()
    return int.from_bytes(digest[:4], "big") % 100


def bucket_for(key, user):
    """Public wrapper over _bucket (REG-2) for J15 experiments: stable 0-99 bucket for (key, user)."""
    return _bucket(key, user)


def bucket(key, user):  # P27-15: public name for the stable bucket (experiments reuse it)
    return _bucket(key, user)


def _current_environment():
    return getattr(settings, "ENVIRONMENT", "") or os.environ.get("ENVIRONMENT", "")


def _evaluate_row(row, user):
    if row.kill_switch or not row.enabled:
        return False
    if row.expires_at is not None and row.expires_at <= timezone.now():
        return False
    if row.environment and row.environment != _current_environment():
        return False
    if row.rollout_pct >= 100:
        return True
    if row.rollout_pct <= 0:
        return False
    # Partial rollout needs a known user; anonymous callers are outside it.
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    return _bucket(row.key, user) < row.rollout_pct


def is_enabled(key, user=None):
    """True if the module is on.

    Unknown key: False (fail closed). Known key with no row: its default.
    With a row: kill_switch wins (off), then enabled, expiry, environment,
    and rollout_pct (stable hash of user id; no user = only 100 percent is on).
    A database error is raised, not swallowed. Callers that wire a feature to
    this switch must decide what to do then; the follow-up PR that enforces
    switches settles it (default proposal: treat the module as on, log it).
    """
    if key not in DEFAULTS:
        return False
    row = FeatureFlag.objects.filter(key=key).first()
    if row is None:
        return DEFAULTS[key]
    return _evaluate_row(row, user)


def evaluate_all(user=None, client_only=False):
    """{key: bool} for every known module, for one caller. One query.

    client_only=True keeps only keys whose row has client_visible=True.
    A key with no row is not visible; the browser treats a missing key as off.
    """
    rows = {r.key: r for r in FeatureFlag.objects.all()}
    return {
        key: (_evaluate_row(rows[key], user) if key in rows else default)
        for key, _group, default in MODULES
        if not client_only or (key in rows and rows[key].client_visible)
    }


def build_status():
    """List of {key, group, enabled, default, reason, updated_at, enforced}."""
    rows = {r.key: r for r in FeatureFlag.objects.all()}
    out = []
    for key, group, default in MODULES:
        row = rows.get(key)
        out.append({
            "key": key,
            "group": group,
            "enabled": row.enabled if row else default,
            "default": default,
            "reason": row.reason if row else "",
            "updated_at": row.updated_at.isoformat() if row else None,
            "enforced": False,
            "wired": key in WIRED,
            "kill_switch": row.kill_switch if row else False,
        })
    return out
