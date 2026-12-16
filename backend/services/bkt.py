"""Bayesian Knowledge Tracing core (P27-03). Pure Python: no Django, no DB, no numpy.

Four parameters: p_init, p_learn, p_guess, p_slip. Nothing here reads settings,
flags or hint weights. The caller passes the evidence weight as a float
(1.0 = full evidence; a hinted correct answer gets a smaller value that
P27-04's hint_weights.py owns).

shortcut: fit() is a coarse grid search over the observations, not EM. Upgrade
only if the nightly fit job (P27-12) shows the grid is too coarse.
"""
import math
from itertools import product
from typing import Iterable, List, NamedTuple, Sequence

# Parameter bounds (inclusive). guess + slip must also stay below 1.
BOUNDS = {
    "p_init": (0.01, 0.99),
    "p_learn": (0.01, 0.60),
    "p_guess": (0.0, 0.30),
    "p_slip": (0.0, 0.30),
}

# Default fit grid. Size = 9 * 6 * 6 * 6 = 1944 evaluations.
GRID_INIT = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
GRID_LEARN = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5)
GRID_GUESS = (0.05, 0.1, 0.15, 0.2, 0.25, 0.3)
GRID_SLIP = (0.05, 0.1, 0.15, 0.2, 0.25, 0.3)

# Cost caps for fit().
MAX_EVALUATIONS = 10_000  # grid points tried
MAX_OBSERVATIONS = 5_000  # newest answers used

_EPS = 1e-12


class BktParams(NamedTuple):
    p_init: float
    p_learn: float
    p_guess: float
    p_slip: float


class FitResult(NamedTuple):
    params: BktParams
    log_likelihood: float
    n_obs: int
    evaluations: int


DEFAULT_PARAMS = BktParams(p_init=0.3, p_learn=0.1, p_guess=0.2, p_slip=0.1)


def validate_params(params: BktParams) -> BktParams:
    """Return params unchanged, or raise ValueError when out of bounds."""
    for name in BktParams._fields:
        value = getattr(params, name)
        low, high = BOUNDS[name]
        if not (low <= value <= high):
            raise ValueError("%s=%r outside [%s, %s]" % (name, value, low, high))
    if params.p_guess + params.p_slip >= 1:
        raise ValueError("p_guess + p_slip must be below 1")
    return params


def _check_weight(evidence_weight: float) -> float:
    if not (0.0 <= evidence_weight <= 1.0):
        raise ValueError("evidence_weight must be in [0, 1]")
    return evidence_weight


def predict_correct(p_known: float, params: BktParams) -> float:
    """Chance the next answer is correct."""
    return p_known * (1 - params.p_slip) + (1 - p_known) * params.p_guess


def update(p_known: float, correct: bool, params: BktParams, evidence_weight: float = 1.0) -> float:
    """One forward step: Bayes update on the answer, then the learning step.

    evidence_weight 1.0 is the textbook update. Below 1 the posterior moves only
    that fraction of the way from the prior (0 = answer ignored). The learning
    step is not weakened.
    """
    w = _check_weight(evidence_weight)
    if correct:
        like_known = 1 - params.p_slip
        like_unknown = params.p_guess
    else:
        like_known = params.p_slip
        like_unknown = 1 - params.p_guess
    denom = p_known * like_known + (1 - p_known) * like_unknown
    posterior = p_known if denom <= 0 else p_known * like_known / denom
    if w != 1.0:
        posterior = p_known + w * (posterior - p_known)
    return posterior + (1 - posterior) * params.p_learn


def trace(answers: Iterable[bool], params: BktParams, weights: Sequence[float] = None) -> List[float]:
    """p_known after each answer, starting from p_init. weights is optional, one per answer."""
    answers = list(answers)
    if weights is not None and len(weights) != len(answers):
        raise ValueError("weights must match answers")
    p = params.p_init
    out = []
    for i, ok in enumerate(answers):
        p = update(p, bool(ok), params, 1.0 if weights is None else weights[i])
        out.append(p)
    return out


def log_likelihood(sequences: Iterable[Sequence[bool]], params: BktParams) -> float:
    """Log probability of the answer sequences (one sequence per learner)."""
    total = 0.0
    for seq in sequences:
        p = params.p_init
        for ok in seq:
            pc = predict_correct(p, params)
            total += math.log(max(pc if ok else 1 - pc, _EPS))
            p = update(p, bool(ok), params)
    return total


def _newest(sequences: Sequence[Sequence[bool]], limit: int) -> List[Sequence[bool]]:
    kept: List[Sequence[bool]] = []
    left = limit
    for seq in reversed(sequences):
        if left <= 0:
            break
        seq = list(seq)
        if len(seq) > left:
            seq = seq[-left:]
        if seq:
            kept.append(seq)
            left -= len(seq)
    kept.reverse()
    return kept


def fit(
    observations: Sequence[Sequence[bool]],
    grid_init: Sequence[float] = GRID_INIT,
    grid_learn: Sequence[float] = GRID_LEARN,
    grid_guess: Sequence[float] = GRID_GUESS,
    grid_slip: Sequence[float] = GRID_SLIP,
    max_evaluations: int = MAX_EVALUATIONS,
    max_observations: int = MAX_OBSERVATIONS,
) -> FitResult:
    """Best params on the grid by log-likelihood.

    observations: a list of answer sequences (True/False), oldest first, one per
    learner. Only the newest max_observations answers are used. Raises
    ValueError if the grid is larger than max_evaluations (no silent shrinking).
    Points outside BOUNDS or with guess + slip >= 1 are skipped. Ties go to the
    first grid point, so the result is deterministic.
    """
    size = len(grid_init) * len(grid_learn) * len(grid_guess) * len(grid_slip)
    if size > max_evaluations:
        raise ValueError("grid has %d points, cap is %d" % (size, max_evaluations))
    data = _newest(list(observations), max_observations)
    n_obs = sum(len(s) for s in data)
    if n_obs == 0:
        raise ValueError("no observations")
    best = None
    best_ll = -math.inf
    evaluations = 0
    for pi, pl, pg, ps in product(grid_init, grid_learn, grid_guess, grid_slip):
        cand = BktParams(pi, pl, pg, ps)
        try:
            validate_params(cand)
        except ValueError:
            continue
        evaluations += 1
        ll = log_likelihood(data, cand)
        if ll > best_ll:
            best, best_ll = cand, ll
    if best is None:
        raise ValueError("no valid grid point")
    return FitResult(best, best_ll, n_obs, evaluations)
