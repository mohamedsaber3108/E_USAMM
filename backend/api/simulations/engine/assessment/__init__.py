"""Competency assessment (P04 T7, ADR-P04-007).

Reads the session log (decisions, events, per-tick states) and returns evidence
plus a Beta estimate per competency. It never touches the learning or
ConceptMastery models: a later, one-way, capped feed owns that (ADR-P04-007).
"""
import copy

from ..actions import decisions as dec
from ..kinds.stocks_flows import StocksFlowsWorld
from .rules import RULES
from .scoring import beta_update


def initial_levers(definition):
    levers = definition.get('actions') or {}
    start = definition.get('vars') or {}
    return {a: float(start[s['var']]) for a, s in levers.items() if s['var'] in start}


def replay(spec, seed, session_id, log, tick):
    """Replay from the seed. Return (world, states) with states[t] = state after t ticks."""
    world = StocksFlowsWorld.from_spec(spec, seed, session_id=session_id)
    states = [copy.deepcopy(world.state)]
    for t in range(tick):
        world.step(dec.pending_for_tick(log, spec['definition'], t))
        states.append(copy.deepcopy(world.state))
    return world, states


def assess(spec, seed, session_id, log, tick):
    """Return {'evidence': [...], 'competencies': {...}} for a session at `tick`."""
    world, states = replay(spec, seed, session_id, log, tick)
    initial = initial_levers(spec['definition'])
    evidence = []
    for rule in RULES:
        evidence.extend(rule(log, world.event_log, states, initial))
    evidence.sort(key=lambda e: (e['tick'], e['rule']))
    return {'evidence': evidence, 'competencies': beta_update(evidence)}
