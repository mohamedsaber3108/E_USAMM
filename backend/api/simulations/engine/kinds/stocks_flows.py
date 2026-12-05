"""Kind `stocks_flows` (P04 T4): stocks, flows, delay1, lookup tables, clamps, events.

A spec is {'kind': 'stocks_flows', 'definition': <v2 definition>, 'sections': {...}}.
`definition` is checked by the v2 validator as it is (vars, equations, noise,
actions). `sections` holds what this kind adds (all optional):
  flows   {id: {'from': var, 'to': var, 'rate': expr}}  moves max(0, rate) per tick
  delays  {var: {'input': expr, 'tau': >=1}}            first-order delay (delay1)
  lookups {var: {'input': expr, 'points': [[x, y]..]}}  linear table, ends held flat
  clamps  {var: {'min': n, 'max': n}}                   applied every tick
  events  see events/engine.py

One tick (dt = 1), every expression reads the state at the start of the tick:
  1. lookups run first and their results join that state, so equations, delays
     and flows see this tick's table values;
  2. equations, delays, flows compute the next values;
  3. noise is added, then clamps, then the global bound;
  4. events fire on the new state and add their effects; clamps run again.
Error policy is ADR-P04-009: a failing expression leaves its variable unchanged.

shortcut: the sections are validated here, not in schema/definition_v2.py, so
that file stays untouched in this PR; fold them into the v2 schema later.
"""
import logging
import math
import re

from ..core.expr import ExprError, compile_expr, evaluate
from ..core.world import World, WorldConfigError, _clamp
from ..events.engine import EventEngine
from ..schema.definition_v2 import MAX_TICKS, validate_definition

logger = logging.getLogger(__name__)

KIND = 'stocks_flows'
SECTION_KEYS = {'flows', 'delays', 'lookups', 'clamps', 'events'}
MAX_ITEMS = 100
MAX_POINTS = 50
MAX_EFFECTS = 20
MAX_MESSAGE = 200
MAX_VALUE = 1e12
_NAME = re.compile(r'^[A-Za-z_][A-Za-z0-9_]{0,63}$')
_EVENT_KEYS = {'when', 'at_tick', 'probability', 'once', 'effects', 'message'}


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and abs(x) <= MAX_VALUE


def _expr_ok(text, names, label, errors):
    if not isinstance(text, str):
        errors.append(f'{label}: must be text')
        return
    try:
        compile_expr(text, names)
    except ExprError as exc:
        errors.append(f'{label}: {exc}')


def _section(sections, key, errors):
    sec = sections.get(key, {})
    if not isinstance(sec, dict) or len(sec) > MAX_ITEMS:
        errors.append(f'{key} must be an object with at most {MAX_ITEMS} entries')
        return {}
    return sec


def validate_sections(definition, sections):
    """Return a list of error strings (empty = valid). Never evaluates an expression."""
    if not isinstance(sections, dict):
        return ['sections must be an object']
    if not isinstance(definition, dict) or not isinstance(definition.get('vars'), dict):
        return ['definition must have vars']
    names = set(definition['vars'])
    errors = [f'unknown section: {str(k)[:50]}' for k in sorted(k for k in sections if k not in SECTION_KEYS)]
    writers = {}  # variable -> what sets it, so no variable has two writers
    if isinstance(definition.get('equations'), dict):
        writers = {k: 'equations' for k in definition['equations']}

    def claim(var, where):
        if var in writers:
            errors.append(f'{where}: variable {var} is already set by {writers[var]}')
        writers[var] = where

    flow_ends = set()
    for fid, spec in _section(sections, 'flows', errors).items():
        if not _NAME.match(str(fid)) or not isinstance(spec, dict) or set(spec) - {'from', 'to', 'rate'} or 'rate' not in spec:
            errors.append(f'flows.{str(fid)[:50]} needs a good name and keys from, to, rate')
            continue
        ends = [spec[k] for k in ('from', 'to') if k in spec]
        if not ends or any(not isinstance(e, str) or e not in names for e in ends):
            errors.append(f'flows.{fid}: from and to must be declared variables, at least one given')
        flow_ends.update(e for e in ends if isinstance(e, str))
        _expr_ok(spec['rate'], names, f'flows.{fid}.rate', errors)

    for name, spec in _section(sections, 'delays', errors).items():
        if name not in names or not isinstance(spec, dict) or set(spec) != {'input', 'tau'}:
            errors.append(f'delays.{str(name)[:50]} needs a declared variable and keys input, tau')
            continue
        claim(name, f'delays.{name}')
        if not _num(spec['tau']) or spec['tau'] < 1:
            errors.append(f'delays.{name}.tau must be a number of at least 1')
        _expr_ok(spec['input'], names, f'delays.{name}.input', errors)

    for name, spec in _section(sections, 'lookups', errors).items():
        if name not in names or not isinstance(spec, dict) or set(spec) != {'input', 'points'}:
            errors.append(f'lookups.{str(name)[:50]} needs a declared variable and keys input, points')
            continue
        claim(name, f'lookups.{name}')
        _expr_ok(spec['input'], names, f'lookups.{name}.input', errors)
        pts = spec['points']
        if not (isinstance(pts, list) and 2 <= len(pts) <= MAX_POINTS
                and all(isinstance(p, list) and len(p) == 2 and all(_num(v) for v in p) for p in pts)):
            errors.append(f'lookups.{name}.points needs 2 to {MAX_POINTS} pairs of numbers')
        elif any(a[0] >= b[0] for a, b in zip(pts, pts[1:])):
            errors.append(f'lookups.{name}.points x values must increase')

    for name in sorted(v for v in writers if v in flow_ends):
        errors.append(f'flows: variable {name} is set by {writers[name]} and by a flow')

    for name, spec in _section(sections, 'clamps', errors).items():
        if (name not in names or not isinstance(spec, dict) or not spec or set(spec) - {'min', 'max'}
                or not all(_num(v) for v in spec.values())
                or ('min' in spec and 'max' in spec and spec['min'] > spec['max'])):
            errors.append(f'clamps.{str(name)[:50]} needs a declared variable and numbers min and or max')

    for eid, spec in _section(sections, 'events', errors).items():
        label = f'events.{str(eid)[:50]}'
        if not _NAME.match(str(eid)) or not isinstance(spec, dict) or set(spec) - _EVENT_KEYS:
            errors.append(f'{label} needs a good name and known keys')
            continue
        if not ({'when', 'at_tick', 'probability'} & set(spec)):
            errors.append(f'{label} needs when, at_tick or probability')
        if 'when' in spec:
            _expr_ok(spec['when'], names, f'{label}.when', errors)
        at = spec.get('at_tick', 1)
        if isinstance(at, bool) or not isinstance(at, int) or not 1 <= at <= MAX_TICKS:
            errors.append(f'{label}.at_tick must be a whole number from 1 to {MAX_TICKS}')
        if not _num(spec.get('probability', 0.5)) or not 0 <= spec.get('probability', 0.5) <= 1:
            errors.append(f'{label}.probability must be a number from 0 to 1')
        if not isinstance(spec.get('once', True), bool):
            errors.append(f'{label}.once must be true or false')
        msg = spec.get('message', '')
        if not isinstance(msg, str) or len(msg) > MAX_MESSAGE:
            errors.append(f'{label}.message must be text up to {MAX_MESSAGE} characters')
        eff = spec.get('effects')
        if (not isinstance(eff, dict) or not eff or len(eff) > MAX_EFFECTS
                or any(k not in names or not _num(v) for k, v in eff.items())):
            errors.append(f'{label}.effects needs declared variables with number amounts (added to the value)')
    return errors


def interpolate(points, x):
    """Piecewise-linear value at x. Below the first point or above the last: that end's y."""
    if x <= points[0][0]:
        return float(points[0][1])
    if x >= points[-1][0]:
        return float(points[-1][1])
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return float(points[-1][1])  # unreachable


class StocksFlowsWorld(World):
    def __init__(self, definition, sections, seed, session_id=None):
        errors = validate_definition(definition) + validate_sections(definition, sections)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        super().__init__(definition, seed, session_id=session_id)
        names = set(self.state)
        self.lookups = {k: (compile_expr(s['input'], names), s['points'])
                        for k, s in sorted(sections.get('lookups', {}).items())}
        self.delays = {k: (compile_expr(s['input'], names), float(s['tau']))
                       for k, s in sorted(sections.get('delays', {}).items())}
        self.flows = {k: (s.get('from'), s.get('to'), compile_expr(s['rate'], names))
                      for k, s in sorted(sections.get('flows', {}).items())}
        self.clamps = {k: (s.get('min'), s.get('max')) for k, s in sections.get('clamps', {}).items()}
        self.events = EventEngine(sections.get('events', {}), names, self.rng)
        self.event_log = []  # [{id, tick, message}] in firing order
        self._warned = set()  # labels already logged, so a failing expression logs once
        self.state = self._apply_clamps(self.state)

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec.get('definition'), spec.get('sections', {}), seed, session_id=session_id)

    def _apply_clamps(self, values):
        out = {}
        for k, v in values.items():
            lo, hi = self.clamps.get(k, (None, None))
            if lo is not None:
                v = max(lo, v)
            if hi is not None:
                v = min(hi, v)
            out[k] = _clamp(v)
        return out

    def _eval(self, label, tree, env):
        try:
            return float(evaluate(tree, env))
        except ExprError as exc:
            if label not in self._warned:
                self._warned.add(label)
                logger.warning('%s failed (%s); skipped', label, exc)
            return None

    def snapshot_state(self):
        """Variables plus what a restore needs: tick, fired events, event log, RNG positions.

        Plain JSON, ready for snapshots.pack_state. The variables stay at the top
        level; the extras sit under '_engine'.
        """
        out = dict(self.state)
        rng = {}
        for name in ('noise',):
            version, internal, gauss = self.rng.stream(name).getstate()
            rng[name] = [version, list(internal), gauss]
        out['_engine'] = {'tick': self.tick, 'events': self.events.get_state(),
                          'event_log': list(self.event_log), 'rng': rng}
        return out

    def restore_state(self, snap):
        """Put a world built from the same spec and seed back to a snapshot_state() result."""
        extra = snap['_engine']
        self.state = {k: v for k, v in snap.items() if k != '_engine'}
        self.tick = extra['tick']
        self.event_log = list(extra['event_log'])
        self.events.set_state(extra['events'])
        for name, (version, internal, gauss) in extra['rng'].items():
            self.rng.stream(name).setstate((version, tuple(internal), gauss))

    def step(self, actions=None):
        env = dict(self.state)
        env.update(self._clean_actions(actions))
        nxt = dict(env)
        for name, (tree, points) in self.lookups.items():
            x = self._eval(f'lookup {name}', tree, env)
            if x is not None:
                env[name] = nxt[name] = interpolate(points, x)
        for name, tree in self.equations.items():
            v = self._eval(f'equation {name}', tree, env)
            if v is not None:
                nxt[name] = v
        for name, (tree, tau) in self.delays.items():
            v = self._eval(f'delay {name}', tree, env)
            if v is not None:
                nxt[name] = env[name] + (v - env[name]) / tau
        for fid, (src, dst, tree) in self.flows.items():
            rate = self._eval(f'flow {fid}', tree, env)
            if rate is None:
                continue
            rate = max(0.0, rate)
            if src is not None:
                nxt[src] -= rate
            if dst is not None:
                nxt[dst] += rate
        noise_rng = self.rng.stream('noise')
        for name in sorted(self.noise):
            nxt[name] += noise_rng.uniform(-1, 1) * self.noise[name]
        state = self._apply_clamps(nxt)
        self.tick += 1
        fired = self.events.fire(self.tick, state)
        for ev in fired:
            for var, amount in ev['effects'].items():
                state[var] += amount
            self.event_log.append({'id': ev['id'], 'tick': ev['tick'], 'message': ev['message']})
        self.state = self._apply_clamps(state)
        return dict(self.state)
