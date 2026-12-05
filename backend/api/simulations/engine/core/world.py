"""Minimal deterministic world: numeric variables updated each tick by equations.

definition = {'vars': {name: start}, 'equations': {name: expr}, 'noise': {name: amplitude}}
Equations are evaluated against the state at the start of the tick (no order effects).

Policy (ADR-P04-001):
- Build time: an equation for an unknown variable raises WorldConfigError.
  Noise for an unknown variable is ignored with one warning.
- step(): an ExprError in one equation logs one warning, leaves that variable
  unchanged for the tick and the other equations still run. The session goes on.
- Actions: non-numeric or non-finite values are ignored with a warning; the rest
  are clamped to +-LIMIT. Noise is added, then every value is clamped again.
"""
import logging
import math

from .expr import LIMIT, ExprError, compile_expr, evaluate
from .rng import RngStreams

logger = logging.getLogger(__name__)


class WorldConfigError(ValueError):
    pass


def _clamp(x):
    return max(-LIMIT, min(LIMIT, x))


class World:
    def __init__(self, definition, seed, session_id=None):
        self.state = {k: _clamp(float(v)) for k, v in definition['vars'].items()}
        names = set(self.state)
        equations = definition.get('equations', {})
        unknown = sorted(k for k in equations if k not in names)
        if unknown:
            raise WorldConfigError(f'equation for unknown variable: {", ".join(map(str, unknown))}')
        self.equations = {k: compile_expr(e, names) for k, e in equations.items()}
        self.noise = {}
        for k, amp in definition.get('noise', {}).items():
            if k in names:
                self.noise[k] = float(amp)
            else:
                logger.warning('noise ignored for unknown variable %s', k)
        self.rng = RngStreams(seed, session_id=session_id)
        self.tick = 0

    def _clean_actions(self, actions):
        out = {}
        for k, v in (actions or {}).items():
            if k not in self.state:
                continue
            try:
                f = float(v)
            except (TypeError, ValueError, OverflowError):
                f = math.nan
            if not math.isfinite(f):
                logger.warning('action ignored for %s: not a finite number', k)
                continue
            out[k] = _clamp(f)
        return out

    def step(self, actions=None):
        env = dict(self.state)
        env.update(self._clean_actions(actions))
        nxt = dict(env)
        for name, tree in self.equations.items():
            try:
                nxt[name] = float(evaluate(tree, env))
            except ExprError as exc:
                logger.warning('equation for %s failed (%s); value kept', name, exc)
        noise_rng = self.rng.stream('noise')
        for name in sorted(self.noise):  # sorted: draw order is fixed
            nxt[name] += noise_rng.uniform(-1, 1) * self.noise[name]
        self.state = {k: _clamp(v) for k, v in nxt.items()}
        self.tick += 1
        return dict(self.state)
