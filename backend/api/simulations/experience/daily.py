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


def today_challenge():
    return pick(timezone.now().date())


def public(challenge, user):
    best = SimulationRunRank.objects.filter(
        user=user, scenario=challenge.scenario, seed=challenge.seed, difficulty=challenge.difficulty
    ).order_by('-definition_version').values_list('composite', flat=True).first()
    return {'date': challenge.date, 'scenario': challenge.scenario, 'seed': challenge.seed,
            'difficulty': challenge.difficulty, 'best': best}
