"""P05 T14: Daily Challenge. One scenario and one seed for everyone on a date (UTC).

The pick is deterministic from the date, so two servers agree. It is stored in
DailyChallenge so a later change of the scenario pool does not change a past day.
Pool: published tutorial scenarios when there are any, else every v2 scenario.
"""
import hashlib

from django.utils import timezone

from ..models_experience import DailyChallenge, ScenarioPresentation, SimulationRunRank
from . import ranking


def pool():
    known = ranking.known_scenarios()
    tutorial = sorted(set(ScenarioPresentation.objects.published().filter(is_tutorial=True)
                          .values_list('scenario', flat=True)) & set(known))
    return tutorial or sorted(known)


def _digest(day):
    return int(hashlib.sha256(f'daily:{day.isoformat()}'.encode()).hexdigest()[:16], 16)


def pick(day):
    """The challenge for `day`, created on first use. Idempotent."""
    scenarios = pool()
    obj, _ = DailyChallenge.objects.get_or_create(
        date=day, defaults={'scenario': scenarios[_digest(day) % len(scenarios)],
                            'seed': _digest(day) % 2 ** 31, 'difficulty': ranking.DEFAULT_DIFFICULTY})
    return obj


def preview(day):
    """What `day` shows, without creating a row: the stored pick, else the computed one."""
    obj = DailyChallenge.objects.filter(date=day).first()
    if obj is not None:
        return {'date': day, 'scenario': obj.scenario, 'seed': obj.seed,
                'difficulty': obj.difficulty, 'stored': True}
    scenarios = pool()
    return {'date': day, 'scenario': scenarios[_digest(day) % len(scenarios)],
            'seed': _digest(day) % 2 ** 31, 'difficulty': ranking.DEFAULT_DIFFICULTY, 'stored': False}


def override(day, scenario, difficulty, seed=None):
    """P05 T15: set the pick for `day`. Returns (new row, previous values or None). Seed is kept
    when not given. Boards are keyed by seed, so older boards are untouched."""
    old = DailyChallenge.objects.select_for_update().filter(date=day).first()
    before = None if old is None else {'scenario': old.scenario, 'seed': old.seed,
                                       'difficulty': old.difficulty}
    if seed is None:
        seed = old.seed if old is not None else _digest(day) % 2 ** 31
    obj, _ = DailyChallenge.objects.update_or_create(
        date=day, defaults={'scenario': scenario, 'seed': seed, 'difficulty': difficulty})
    return obj, before


def today_challenge():
    return pick(timezone.now().date())


def public(challenge, user):
    best = SimulationRunRank.objects.filter(
        user=user, scenario=challenge.scenario, seed=challenge.seed, difficulty=challenge.difficulty
    ).order_by('-definition_version').values_list('composite', flat=True).first()
    return {'date': challenge.date, 'scenario': challenge.scenario, 'seed': challenge.seed,
            'difficulty': challenge.difficulty, 'best': best}
