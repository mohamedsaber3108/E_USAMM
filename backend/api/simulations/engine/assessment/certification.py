"""Simulation certification (P04 T8, ADR-P04-008). Evaluator and issuance. No PDF.

A run counts toward a certificate when it is a finished engine v2 session with an
assessment, its scenario difficulty is at or above the rule's minimum, no critical
flag is set on it, and every required competency estimate reaches the rule's minimum.
A certificate needs at least `min_scenarios` (never below 3) DISTINCT scenarios.

Critical flag (default taken, owner may change): a negative `budget_burn_health`
evidence row, i.e. cash fell under the safe level. Per run: a flagged run does not
count, other runs still can.
"""
import secrets
from dataclasses import dataclass, field

from django.db import transaction

DIFFICULTY_RANK = {'beginner': 0, 'intermediate': 1, 'advanced': 2}
CRITICAL_RULES = frozenset({'budget_burn_health'})
MIN_SCENARIOS_FLOOR = 3


def has_entitlement(user, key):
    """Deny by default.

    TODO(P13B T3): call the billing entitlement check (has(user, key)) once it is on
    main. Until then nothing can be issued by accident.
    """
    return False


@dataclass
class RunSummary:
    scenario_id: int
    difficulty: str
    estimates: dict
    critical: bool = False


@dataclass
class Evaluation:
    passed: bool
    scenarios: list = field(default_factory=list)   # distinct scenario ids that passed
    scores: dict = field(default_factory=dict)      # lowest passing estimate per competency
    difficulty: str = ''
    reasons: list = field(default_factory=list)


def run_passes(rule, run):
    if not rule.competencies:   # all([]) is True: an empty rule must never pass
        return False
    # Unknown run difficulty ranks lowest, unknown rule difficulty ranks highest: both fail closed.
    if DIFFICULTY_RANK.get(run.difficulty, -1) < DIFFICULTY_RANK.get(rule.min_difficulty, 99):
        return False
    if run.critical:
        return False
    return all(run.estimates.get(c, 0.0) >= rule.min_estimate for c in rule.competencies)


def evaluate_runs(rule, runs):
    """Pure evaluator. Same scenario many times counts once."""
    need = max(rule.min_scenarios, MIN_SCENARIOS_FLOOR)
    good = {}
    for run in runs:
        if run_passes(rule, run):
            good.setdefault(run.scenario_id, run)
    if len(good) < need:
        return Evaluation(False, sorted(good), reasons=[
            f'{len(good)} of {need} distinct scenarios passed'])
    picked = list(good.values())
    scores = {c: min(r.estimates[c] for r in picked) for c in rule.competencies}
    lowest = min(picked, key=lambda r: DIFFICULTY_RANK[r.difficulty]).difficulty
    return Evaluation(True, sorted(good), scores, lowest)


def load_runs(user):
    from api.simulations.models import SimulationAssessment
    qs = (SimulationAssessment.objects
          .filter(session__user=user, session__status='completed', session__engine_version=2)
          .select_related('session__template').prefetch_related('evidence'))
    runs = []
    for a in qs:
        est = {k: v.get('mean', 0.0) for k, v in (a.competencies or {}).items()}
        crit = any(e.rule in CRITICAL_RULES and not e.positive for e in a.evidence.all())
        runs.append(RunSummary(a.session.template_id, a.session.template.difficulty, est, crit))
    return runs


def evaluate(rule, user):
    return evaluate_runs(rule, load_runs(user))


def issue(rule, user):
    """Return (certificate or None, reason). Idempotent: never a second certificate."""
    from api.simulations.models import SimulationCertificate
    if not rule.is_active:
        return None, 'rule_inactive'
    existing = SimulationCertificate.objects.filter(user=user, rule=rule).first()
    if existing:
        return existing, 'revoked' if existing.revoked_at else 'already_issued'
    result = evaluate(rule, user)
    if not result.passed:
        return None, 'not_passed'
    if not has_entitlement(user, 'cert.sim_verified'):
        return None, 'no_entitlement'
    with transaction.atomic():
        cert, _ = SimulationCertificate.objects.get_or_create(
            user=user, rule=rule,
            defaults={'scenarios_passed': result.scenarios, 'scores': result.scores,
                      'difficulty': result.difficulty,
                      'verification_code': 'SIM-' + secrets.token_hex(8).upper()})
    return cert, 'issued'
