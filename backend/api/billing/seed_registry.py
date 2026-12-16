"""P13B slice 1 T2: seed the feature registry and the free package.

Source: docs/kiro-pack/P13B_ENTITLEMENT_ENGINE.md, table A3 and the P14/P15
addendum. Defaults equal what a learner can do today (default taken, owner
may change). Integer limits use UNLIMITED (-1) because the default_value
column cannot hold JSON null. No prices here. Nothing reads these rows yet.

Re-running is safe: rows are matched by key and never deleted. Structural
fields (type, period, combine) are refreshed. name, description and
default_value are set only on create, so an admin edit survives.
"""

from django.db import transaction

from .models import FeatureDefinition, Package, PackageFeature

UNLIMITED = -1
FREE_PACKAGE_CODE = "free"

# (key, name, value_type, period, combine, default_value, enforcement point)
REGISTRY = [
    # A3 Courses
    ("courses.free", "Free courses", "bool", "none", "or", True, "courses content/journey API (P01), enrollments"),
    ("courses.preview", "Course preview", "bool", "none", "or", True, "courses content/journey API (P01), card reveal endpoints"),
    ("courses.paid_access", "Paid course access", "bool", "none", "or", False, "can_access_course, runs before the unlock policy"),
    ("courses.offline_review", "Offline review", "bool", "none", "or", False, "courses content/journey API (P01)"),
    # AI companion
    ("ai.masar.messages_per_day", "Masar messages per day", "int", "day", "max", 50, "api/v1/workspace/<card>/chat|hint|evaluate, api/v1/ai-coach/chat"),
    ("ai.masar.role", "Masar role", "enum", "none", "override", "guide", "Masar personalization service, api/v1/ai-coach/tutor"),
    ("ai.model_tier", "AI model tier", "enum", "none", "override", "fast", "AI model router (Masar and workspace calls)"),
    ("ai.hints", "AI hints", "bool", "none", "or", True, "api/v1/workspace/<card>/hint"),
    # AI grading
    ("ai.grading_per_month", "AI grading per month", "int", "month", "max", UNLIMITED, "workspace/<card>/evaluate, P02 short-answer grading, P05 rubric grading"),
    # Practice and labs
    ("labs.code", "Code labs", "bool", "none", "or", True, "api/v1/sandbox/*, P02 code_challenge"),
    ("labs.data_advanced", "Advanced data labs", "bool", "none", "or", True, "api/v1/sandbox/*"),
    ("practice.problems_per_day", "Practice problems per day (alias)", "int", "day", "max", UNLIMITED, "api/v1/practice/problems/<id>/submit (alias of practice.items_per_day)"),
    # Simulations
    ("sim.access", "Simulation levels", "enum", "none", "override", "all", "legacy api/v1/simulations/sessions|dynamic, v2 /api/v1/sim/v2/*"),
    ("sim.difficulty_max", "Highest simulation difficulty", "int", "none", "max", UNLIMITED, "simulation start (legacy and v2)"),
    ("sim.runs_per_day", "Simulation runs per day", "int", "day", "max", UNLIMITED, "simulation start (legacy and v2)"),
    ("sim.forecast_credits_per_run", "Forecast credits per run", "int", "none", "max", UNLIMITED, "simulation forecast step"),
    ("sim.advisor_consults_per_run", "Advisor consults per run", "int", "none", "max", UNLIMITED, "simulation advisor step"),
    ("sim.rewind", "Simulation rewind", "bool", "none", "or", True, "simulation advance (legacy and v2)"),
    ("sim.debrief_chat", "Simulation debrief chat", "bool", "none", "or", True, "simulation debrief endpoint"),
    ("sim.tournaments", "Simulation tournaments", "bool", "none", "or", True, "P04 simulation tournaments"),
    ("sim.cross_domain", "Cross-domain simulations", "bool", "none", "or", True, "simulation start (v2)"),
    # Certificates
    ("cert.completion", "Completion certificate", "bool", "none", "or", True, "certificate issuance service"),
    ("cert.sim_verified", "Verified simulation certificates per month", "int", "month", "max", 0, "P04 A5 certification"),
    ("cert.sim_verified_fee_tier", "Verified certificate fee tier", "enum", "none", "override", "standard", "P04 A5 certification"),
    # Gamification
    ("gam.leagues", "Leagues", "bool", "none", "or", True, "gamification endpoints (P03/P05)"),
    ("gam.boss_challenges", "Boss challenges", "bool", "none", "or", True, "gamification endpoints (P03/P05)"),
    ("gam.career_ladder", "Career ladder", "bool", "none", "or", True, "gamification endpoints (P03/P05)"),
    ("gam.tournaments", "Tournaments", "bool", "none", "or", True, "gamification endpoints (P03/P05)"),
    # Community
    ("community.discussions.post", "Post in discussions", "bool", "none", "or", True, "P03 discussions"),
    ("community.expert_queue", "Expert queue", "bool", "none", "or", False, "P03 discussions"),
    # Analytics
    ("analytics.learner_level", "Learner analytics level", "enum", "none", "override", "basic", "learner analytics API"),
    ("analytics.portfolio_export", "Portfolio export", "bool", "none", "or", False, "learner analytics API"),
    # Paths and careers
    ("paths.custom", "Custom learning paths", "bool", "none", "or", True, "api/v1/onboarding/my-path"),
    ("careers.roadmap_ai", "AI career roadmap", "bool", "none", "or", True, "api/v1/careers/*"),
    # Review, support
    ("review.daily_items", "Review items per day", "int", "day", "max", UNLIMITED, "P03 review API"),
    ("support.level", "Support level", "enum", "none", "override", "standard", "support/contact routing"),
    # Programs
    ("programs.diploma_discount", "Diploma discount", "bool", "none", "or", False, "P10 programs"),
    ("programs.training_access", "Training access", "bool", "none", "or", False, "P10 programs"),
    # Org
    ("org.team_dashboard", "Team dashboard", "bool", "none", "or", False, "org admin views"),
    ("org.reports", "Org reports", "bool", "none", "or", False, "org admin views"),
    # P14/P15 addendum
    ("practice.items_per_day", "Practice items per day", "int", "day", "max", UNLIMITED, "POST /api/v1/practice/v2/attempts"),
    ("practice.families", "Practice families", "enum", "none", "override", "all", "item selection and template access"),
    ("practice.server_grading", "Server grading", "bool", "none", "or", True, "scored code runs (runner queue)"),
    ("practice.exam_prep", "Exam prep mode", "bool", "none", "or", True, "exam-prep mode, blueprint mocks"),
    ("practice.interview_prep", "Interview prep mode", "bool", "none", "or", True, "interview mode"),
    ("practice.ai_review", "AI review of open text", "bool", "none", "or", True, "open-text rubric grading (uses ai.grading_per_month)"),
    ("practice.solution_gallery", "Solution gallery", "bool", "none", "or", True, "gallery endpoint"),
    ("exam_prep.blueprint_pack", "Exam-prep blueprint pack", "bool", "none", "or", False, "purchased exam-prep pack per blueprint (per-product grant)"),
    ("kb.public_library", "Public knowledge library", "bool", "none", "or", False, "/knowledge route (system flag, not sold, default off)"),
    ("cards.narration", "Card narration", "bool", "none", "or", True, "TTS audio per beat"),
    ("cards.explore_mode", "Card explore mode", "enum", "none", "override", "full", "course map access (guided_only, module, full)"),
    ("cards.bilingual_side_by_side", "Side-by-side EN/AR", "bool", "none", "or", True, "side-by-side EN/AR view"),
    # P20-A2-T7: how many mailboxes the owner may connect (default taken, owner may change)
    ("ops.mailboxes_max", "Mailboxes allowed", "int", "none", "max", 5, "admin mailboxes page (api/v1/admin/mailboxes/ list shows the limit)"),
    # P27-01: not in the P13B pack tables. Paid packages get the paid values later (owner confirms, TODO).
    # Rows reach the database only when `manage.py seed_entitlement_registry` runs (no data migration).
    ("review.items_per_day", "Review queue items per day", "int", "day", "max", 10, "GET /api/v1/learning/review/today/ and rate (P27-02); free 10, paid 30 TODO owner"),
    ("cards.h5p", "H5P embed cards", "bool", "none", "or", False, "signed H5P content URL mint (P27-08a), h5p_embed block (P27-08c)"),
    ("cards.ink_story", "Ink story cards", "bool", "none", "or", False, "ink_story block (P27-09)"),
    # REG-1 (pack wave W1): not in the P13B tables, named in the P19, P20 and P21 packs (A12, A7, A8).
    # Admin and organisation capabilities, so off for every package until the owner sets a value.
    ("programs.ai_builder", "AI program builder", "bool", "none", "or", False, "program builder brief and outline (B1a); consumes AI credits"),
    ("programs.live_decks", "Live lecture decks", "bool", "none", "or", False, "program deck settings (E1)"),
    ("ops.campaigns", "Email campaigns", "bool", "none", "or", False, "campaign models, engine and send path (C4a to C4c)"),
    # REG-2 (pack wave W2): named in the P20 (A7) and P21 (A8) packs; admin and organisation capabilities, off for every package.
    ("ops.inbox_ai", "AI inbox", "bool", "none", "or", False, "inbox fetch, link and reply parsing (C5a)"),
    ("programs.deck_ai_builder", "AI deck builder", "bool", "none", "or", False, "per-session lecture decks in the program builder (B1b); consumes AI credits"),
]

# Keys from this registry that are not in docs/kiro-pack/P13B_ENTITLEMENT_ENGINE.md (see tests_registry.py).
P27_KEYS = ("review.items_per_day", "cards.h5p", "cards.ink_story")
# Pack wave W1 keys (REG-1), same reason.
W1_KEYS = ("programs.ai_builder", "programs.live_decks", "ops.campaigns")
# Pack wave W2 keys (REG-2), same reason.
W2_KEYS = ("ops.inbox_ai", "programs.deck_ai_builder")

ALIASES = {"practice.problems_per_day": "practice.items_per_day"}


@transaction.atomic
def seed_registry():
    """Create or refresh every feature and the free package. Returns counts."""
    created = 0
    for key, name, vtype, period, combine, default, _point in REGISTRY:
        _obj, was_created = FeatureDefinition.objects.update_or_create(
            key=key,
            defaults={"value_type": vtype, "period": period, "combine": combine},
            create_defaults={
                "name": name,
                "description": "Default taken, owner may change.",
                "value_type": vtype,
                "period": period,
                "combine": combine,
                "default_value": default,
            },
        )
        created += was_created

    package, package_created = Package.objects.get_or_create(
        code=FREE_PACKAGE_CODE,
        version=1,
        defaults={"name": "Free", "status": "draft"},
    )
    added = 0
    # An active package is frozen, so only a draft gets new rows.
    if package.status == "draft":
        for feature in FeatureDefinition.objects.filter(key__in=[r[0] for r in REGISTRY]):
            _pf, was_created = PackageFeature.objects.get_or_create(
                package=package,
                feature=feature,
                defaults={"value": feature.default_value},
            )
            added += was_created
    return {"features_created": created, "package_created": package_created, "package_features_added": added}
