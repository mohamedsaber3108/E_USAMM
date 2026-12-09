"""Automated playtest of a scenario (P25-A5): run bot policies over many seeds and report problems.

playtest(spec, runs, max_steps, seed, policies) runs every bot on the same seeds
(seed, seed+1, ...). Nothing here calls an LLM or touches the database.

Report keys:
  policies   per bot: mean, std, min, p10, p90, max score
  spread     highest bot mean minus lowest bot mean (a scenario where every bot scores the same teaches nothing)
  top        the bot with the highest mean score
  dominant   a bot that beat every other bot on at least 90% of the seeds, or None
  issues     plain-text problems: expert not on top, a non-expert bot dominant, NaN or overflow,
             dead ends (a run that raised an error, or ran past max_steps without ending), flat scores
"""
import math
import random
import statistics

from ..core.world import WorldConfigError
from .policies import POLICY_NAMES, get_policy
from .registry import get_kind

MAX_RUNS = 5000
MAX_STEPS_LIMIT = 1000
_OVERFLOW = 1e12
_DOMINANT_SHARE = 0.9
_FLAT = 1.0  # a spread under this many points is flat
_TIE = 1.0  # a bot within this many points of the expert counts as a tie, not a win
_CEILING = 95.0  # a non-expert bot at this mean score means the scenario is too easy


def _bad_numbers(value, depth=0):
    """True if a JSON-like value holds NaN, infinity or a number past the overflow guard."""
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return not math.isfinite(value) or abs(value) > _OVERFLOW
    if depth > 6:
        return False
    if isinstance(value, dict):
        return any(_bad_numbers(v, depth + 1) for v in value.values())
    if isinstance(value, (list, tuple)):
        return any(_bad_numbers(v, depth + 1) for v in value)
    return False


def run_once(cls, spec, policy, seed, rnd_seed, max_steps):
    """One run. Returns (score, problems) where problems is a list of 'nan', 'dead_end', 'error'."""
    world = cls.from_spec(spec, seed)
    rnd = random.Random(rnd_seed)
    problems = []
    steps = 0
    while not world.done and steps < max_steps:
        try:
            snap = world.step(policy(world, rnd))
        except WorldConfigError:
            problems.append('error')  # the policy sent a legal action and the model refused it
            break
        steps += 1
        if _bad_numbers(snap):
            problems.append('nan')
            break
    if not world.done and not problems:
        problems.append('dead_end')
    score = world.score()
    if _bad_numbers(score):
        problems.append('nan')
    return score, problems


def _stats(scores):
    s = sorted(scores)
    n = len(s)
    return {'mean': round(statistics.fmean(s), 4), 'std': round(statistics.pstdev(s), 4), 'min': s[0],
            'p10': s[int(0.1 * (n - 1))], 'p90': s[int(0.9 * (n - 1))], 'max': s[-1]}


def playtest(spec, runs=200, max_steps=500, seed=0, policies=POLICY_NAMES):
    """Play one scenario spec. The kind comes from spec['kind']; the v3 flag is not needed offline."""
    if not isinstance(runs, int) or isinstance(runs, bool) or not 1 <= runs <= MAX_RUNS:
        raise WorldConfigError(f'runs must be a whole number from 1 to {MAX_RUNS}')
    if not isinstance(max_steps, int) or isinstance(max_steps, bool) or not 1 <= max_steps <= MAX_STEPS_LIMIT:
        raise WorldConfigError(f'max_steps must be a whole number from 1 to {MAX_STEPS_LIMIT}')
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise WorldConfigError('seed must be a whole number')
    if not isinstance(spec, dict):
        raise WorldConfigError('spec must be an object')
    names = list(policies)
    if not names or any(n not in POLICY_NAMES for n in names):
        raise WorldConfigError('policies must be names from ' + ', '.join(POLICY_NAMES))
    kind = spec.get('kind')
    cls = get_kind(kind, ignore_flag=True)
    scores = {n: [] for n in names}
    counts = {'nan': 0, 'dead_end': 0, 'error': 0}
    for i in range(runs):
        for n in names:
            sc, problems = run_once(cls, spec, get_policy(kind, n), seed + i, f'{n}:{seed}:{i}', max_steps)
            scores[n].append(sc)
            for p in problems:
                counts[p] += 1
    per = {n: _stats(scores[n]) for n in names}
    means = {n: per[n]['mean'] for n in names}
    top = max(sorted(names), key=lambda n: means[n])
    spread = round(max(means.values()) - min(means.values()), 4)
    dominant = None
    for n in names:
        others = [m for m in names if m != n]
        if others and sum(all(scores[n][i] > scores[m][i] for m in others) for i in range(runs)) >= _DOMINANT_SHARE * runs:
            dominant = n
    issues = []
    if 'expert' in names and top != 'expert' and means[top] > means['expert'] + _TIE:
        issues.append(f'expert is not on top: {top} scores {means[top]} and expert {means["expert"]}')
    easy = sorted(n for n in names if n != 'expert' and means[n] >= _CEILING)
    if easy:
        issues.append(f'too easy: {", ".join(easy)} already score {_CEILING} or more on average')
    if dominant and dominant != 'expert':
        issues.append(f'{dominant} is a dominant strategy (beats all others on at least 90% of seeds)')
    if len(names) > 1 and spread < _FLAT:
        issues.append(f'scores are flat: bot means differ by only {spread} points')
    if counts['nan']:
        issues.append(f'NaN or overflow in {counts["nan"]} runs')
    if counts['dead_end']:
        issues.append(f'dead end (run did not finish in {max_steps} steps) in {counts["dead_end"]} runs')
    if counts['error']:
        issues.append(f'the model refused a bot action in {counts["error"]} runs')
    return {'kind': kind, 'runs': runs, 'max_steps': max_steps, 'seed': seed, 'policies': per, 'spread': spread,
            'top': top, 'dominant': dominant, 'issues': issues, 'ok': not issues}
