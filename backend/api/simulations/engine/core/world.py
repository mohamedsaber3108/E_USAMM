"""Minimal deterministic world: numeric variables updated each tick by equations.

definition = {'vars': {name: start}, 'equations': {name: expr}, 'noise': {name: amplitude}}
Equations are evaluated against the state at the start of the tick (no order effects).
"""
from .expr import compile_expr, evaluate
from .rng import RngStreams


class World:
    def __init__(self, definition, seed):
        self.state = {k: float(v) for k, v in definition['vars'].items()}
        names = set(self.state)
        self.equations = {
            k: compile_expr(e, names) for k, e in definition.get('equations', {}).items()
            if k in names
        }
        self.noise = dict(definition.get('noise', {}))
        self.rng = RngStreams(seed)
        self.tick = 0

    def step(self, actions=None):
        env = dict(self.state)
        env.update({k: float(v) for k, v in (actions or {}).items() if k in self.state})
        nxt = dict(env)
        for name, tree in self.equations.items():
            nxt[name] = float(evaluate(tree, env))
        noise_rng = self.rng.stream('noise')
        for name in sorted(self.noise):  # sorted: draw order is fixed
            nxt[name] += noise_rng.uniform(-1, 1) * self.noise[name]
        self.state = nxt
        self.tick += 1
        return dict(self.state)
