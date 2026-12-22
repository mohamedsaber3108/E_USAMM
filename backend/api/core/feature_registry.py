"""One declarative list of every shipped feature and how it must be wired.

Read by `manage.py audit_feature_wiring`. A feature is wired when:
- its flag setting is known (settings attribute or env var; a flag that is unset counts as off),
- its API URL resolves,
- its learner page link is in frontend/src/components/Navbar.tsx or frontend/src/admin/design/navConfig.ts,
- its admin page link is in navConfig.ts,
- its package key is a FeatureDefinition row (seeded from api/billing/seed_registry.py).

Every field except `name` is optional. Leave a field None when the feature has no such part.
`optional=True` marks a feature whose code is on an open PR: a missing part is a WARN, not a FAIL,
until the PR is merged. Remove `optional` when it merges.

Paths in `url` are concrete sample paths (ids and slugs are placeholders). Only paths read from
the URL files are listed. A part that could not be verified is left as None with a comment.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Feature:
    name: str
    flag: Optional[str] = None  # setting or env var name, never a value
    url: Optional[str] = None  # sample API path that must resolve
    nav: Optional[str] = None  # learner page path that must appear in the nav files
    admin_page: Optional[str] = None  # admin page path that must appear in navConfig.ts
    package_key: Optional[str] = None  # billing FeatureDefinition.key
    optional: bool = False  # on an open PR: missing parts are WARN, not FAIL


SIM = "/api/v1/simulations/sim/v2"
PRACTICE = "/api/v1/practice/v2"

REGISTRY = [
    # Learning
    Feature("guided_path", "JOURNEY_V2_ENABLED", "/api/v1/courses/x/journey/outline/", "/my-learning", None, "cards.explore_mode"),
    Feature("card_experience", "EXPERIENCE_ENGINE_ENABLED", None, "/my-learning", None, "cards.narration"),  # no own API path
    Feature("mastery_check", None, None, "/my-learning", None, None, optional=True),  # PR open; API path not verified
    # Simulations v2
    Feature("sim_v2_scenarios", "SIM_ENGINE_V2_ENABLED", f"{SIM}/scenarios/", "/simulations", None, "sim.access"),
    Feature("sim_v2_advisors", "SIM_ENGINE_V2_ENABLED", f"{SIM}/sessions/1/advisors/", "/simulations", None, "sim.advisor_consults_per_run"),
    Feature("sim_v2_what_if", "SIM_ENGINE_V2_ENABLED", f"{SIM}/sessions/1/forecast/", "/simulations", None, "sim.forecast_credits_per_run"),
    Feature("sim_v2_debrief", "SIM_ENGINE_V2_ENABLED", f"{SIM}/sessions/1/debrief/", "/simulations", None, "sim.debrief_chat"),
    Feature("sim_v2_rewind", "SIM_ENGINE_V2_ENABLED", f"{SIM}/sessions/1/advance/", "/simulations", None, "sim.rewind"),
    Feature("sim_v2_daily", "SIM_ENGINE_V2_ENABLED", None, "/simulations", None, None, optional=True),  # PR open; API path not verified
    Feature("sim_v3_kinds_play", "SIM_V3_KINDS_ENABLED", f"{SIM}/kinds/scenarios/", "/simulations", None, None),  # decision tree, negotiation, budget split; no package key yet
    # Practice v2
    Feature("practice_v2_drill", "PRACTICE_V2_ENABLED", f"{PRACTICE}/daily/", "/practice", None, "practice.items_per_day"),
    Feature("practice_v2_families", "PRACTICE_V2_ENABLED", f"{PRACTICE}/templates/", "/practice", None, "practice.families"),
    Feature("practice_v2_ratings", "PRACTICE_V2_ENABLED", None, "/practice", None, None, optional=True),  # PR open; API path not verified
    Feature("practice_v2_code_trace", "PRACTICE_V2_ENABLED", None, "/practice", None, None, optional=True),  # PR open; API path not verified
    # Programs
    Feature("programs_certificates", "PROGRAMS_ENABLED", "/api/v1/programs/me/certificates/", "/programs", None, "programs.training_access"),
    Feature("programs_capstone", "PROGRAMS_ENABLED", None, "/programs", None, None, optional=True),  # PR open; API path not verified
    Feature("programs_sessions", "PROGRAMS_ENABLED", None, "/programs", None, None, optional=True),  # PR open; API path not verified
    # Gamification
    Feature("leaderboard_nearby", "LEADERBOARD_NEARBY_ENABLED", "/api/v1/gamification/leaderboard/nearby/", "/leaderboard"),
    Feature("leaderboard_optout", None, None, "/leaderboard", None, None, optional=True),  # PR open (leaderboard opt-out UI)
    Feature("leagues", None, "/api/v1/gamification/leagues/me/", "/leaderboard", None, "gam.leagues", optional=True),
    Feature("skill_tree", "SKILL_TREE_ENABLED", "/api/v1/knowledge/skill-tree/", "/skill-tree", None, None),
    Feature("discussions", None, "/api/v1/discussions/threads/1/", "/my-learning", None, "community.discussions.post", optional=True),
    # AI Control
    Feature("ai_control_switches", "AI_VAULT_ENABLED", "/api/v1/admin/ai-control/switches/", None, "/admin/ai-control"),
    Feature("ai_control_routes", "AI_VAULT_ENABLED", "/api/v1/admin/ai-control/routes/", None, "/admin/ai-control"),
    Feature("ai_control_budgets", "AI_VAULT_ENABLED", "/api/v1/admin/ai-control/budgets/", None, "/admin/ai-control"),
    # Money and rules
    Feature("packages", None, "/api/v1/pricing/admin/packages/", None, "/admin/packages"),
    Feature("pricing", None, "/api/v1/pricing/admin/features/", "/pricing", "/admin/pricing"),
    Feature("approvals", None, "/api/v1/admin/approvals/", None, "/admin/approvals"),
    Feature("xp_rules", None, "/api/v1/admin/xp-rules/", None, "/admin/xp-rules"),
    # Knowledge
    Feature("knowledge_ingestion", "KB_GROUNDING_ENABLED", "/api/v1/knowledge/kb-manager/ingest/", None, "/admin/knowledge"),
    Feature("knowledge_rights", "KB_GROUNDING_ENABLED", "/api/v1/knowledge/kb-manager/rights-queue/", None, "/admin/knowledge"),
    Feature("knowledge_terms", None, None, None, "/admin/knowledge", None, optional=True),  # PR open; API path not verified
    # Admin pages
    Feature("admin_practice_templates", None, "/api/v1/practice/admin/templates/", None, "/admin/practice-templates"),
    Feature("admin_programs", "PROGRAMS_ENABLED", None, None, "/admin/programs", None, optional=True),  # PR open
    # P22-A4: Masar settings per cohort. Module flag masar.programs (admin Feature flags) is the enforcement switch.
    Feature(
        "masar_program_settings", "PROGRAMS_COHORTS_ENABLED", "/api/v1/programs/admin/masar-settings/", None,
        "/admin/programs/masar", None,  # no package key: the switch is the module flag masar.programs (pack table A3 is fixed)
    ),
    Feature("admin_scenarios", "SIM_ENGINE_V2_ENABLED", None, None, "/admin/scenarios", None, optional=True),  # PR open; path not verified
    # P27: open source and learning science. All flags default off; API, nav and admin parts land with the P27 items.
    # Fill in url, nav and admin_page on each row when its item merges.
    # Same pattern as card_experience: not optional, no API path (the API lands with each item), flag and package key only.
    Feature("p27_review_queue", "REVIEW_QUEUE_ENABLED", None, None, None, "review.items_per_day"),  # P27-02, P27-11
    Feature("p27_bkt_shadow", "BKT_SHADOW_ENABLED"),  # P27-12
    Feature("p27_bkt_gating", "BKT_GATING_ENABLED"),  # P27-12
    Feature("p27_hint_ladders", "HINT_LADDERS_ENABLED"),  # P27-04a, P27-04b
    Feature("p27_doer_kpi", "DOER_KPI_ENABLED"),  # P27-05
    Feature("p27_masar_pedagogy", "MASAR_TUTOR_PEDAGOGY_ENABLED", None, None, None, "ai.masar.messages_per_day"),  # P27-06
    Feature("p27_h5p_embed", "H5P_EMBED_ENABLED", None, None, None, "cards.h5p"),  # P27-08a to 08c
    Feature("p27_ink_story", "INK_STORY_ENABLED", None, None, None, "cards.ink_story"),  # P27-09
    Feature("p27_lia_import", "LIA_IMPORT_ENABLED"),  # P27-13a, P27-13b
    Feature("p27_learning_gain", "LEARNING_GAIN_ENABLED"),  # P27-14
    Feature("p27_experiments", "EXPERIMENTS_ENABLED"),  # P27-15
    # REG-1 (pack wave W1). Same pattern: not optional, no API path (each item adds its own), flag and package key.
    Feature("program_builder", "PROGRAMS_BUILDER_ENABLED", None, None, None, "programs.ai_builder"),  # B1a
    Feature("program_live_decks", "LIVE_DECKS_ENABLED", None, None, None, "programs.live_decks"),  # E1
    Feature("deck_grammar", "DECK_GRAMMAR_ENABLED"),  # E2
    Feature("deck_handout", "DECK_HANDOUT_ENABLED", "/api/v1/decks/1/handout/"),  # E5; no learner page yet
    Feature("campaigns", "CAMPAIGNS_ENABLED", None, None, None, "ops.campaigns"),  # C4a, C4b, C4c
    Feature("campaign_send", "CAMPAIGN_SEND_ENABLED"),  # C4c
    Feature("partner_attribution", "PARTNER_ATTRIBUTION_ENABLED"),  # D5
    Feature("partner_rewards", "PARTNER_REWARDS_ENABLED", None, None, None, None),  # D - Cilantro voucher
    Feature("admin_language", "ADMIN_LANGUAGE_ENABLED"),  # AR3
    Feature("card_ai_judge", "CARD_AI_JUDGE_ENABLED"),  # G2, P23-A4-T2 (advisory, no API path yet)
    Feature("strategy_studio", "STRATEGY_STUDIO_ENABLED", "/api/v1/strategy-studio/studios/"),  # P28-14
    # REG-2 (pack wave W2). Same pattern. The WT flags are frontend switches with no API or package key, so they have no row.
    Feature("admin_copilot_write", "ADMIN_COPILOT_WRITE_ENABLED"),  # I1a to I1c
    Feature("program_deck_ai_builder", "PROGRAMS_BUILDER_ENABLED", None, None, None, "programs.deck_ai_builder"),  # B1b (shares the B1a flag)
    # REG-1b (pack wave W1 website-transformation flags). Frontend or deploy switches, so no API path, nav or package key.
    Feature("wt_seo_shell", "WT_SEO_SHELL_ENABLED"),  # WT-02a, WT-02b
    Feature("wt_type_scale", "WT_TYPE_SCALE_ENABLED"),  # WT-05a
    Feature("wt_font_preload", "WT_FONT_PRELOAD_ENABLED"),  # WT-05b (real switch: build variable VITE_WT_FONT_PRELOAD)
    Feature("wt_share_assets", "WT_SHARE_ASSETS_ENABLED"),  # WT-08
    Feature("wt_button_cursor", "WT_BUTTON_CURSOR_ENABLED"),  # WT-17
    Feature("inbox_ai", None, None, None, None, "ops.inbox_ai"),  # C5a (flag: existing ops_inbox_enabled module; no env flag named in the plan)
    # REG-3 (pack wave W3 website-transformation flags). Frontend switches, so no API path, nav or package key.
    Feature("wt_page_titles", "WT_PAGE_TITLES_ENABLED"),  # WT-10
    Feature("wt_nesting_fix", "WT_NESTING_FIX_ENABLED"),  # WT-13
    Feature("wt_live_regions", "WT_LIVE_REGIONS_ENABLED"),  # WT-14
    Feature("wt_motion_data", "WT_MOTION_DATA_ENABLED"),  # WT-22, WT-40
    Feature("wt_search_v2", "WT_SEARCH_V2_ENABLED"),  # WT-27b
    Feature("wt_target_size", "WT_TARGET_SIZE_ENABLED"),  # WT-33
    Feature("wt_auth_flow", "WT_AUTH_FLOW_ENABLED"),  # WT-51
]
