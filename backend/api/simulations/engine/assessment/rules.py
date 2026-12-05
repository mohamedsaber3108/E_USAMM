"""The 4 evidence rules (P04 T7). Pure functions of the session event log.

Inputs:
  decisions: [{'id', 'tick', 'action', 'value'}]  the decision log
  events:    [{'id', 'tick', 'message'}]           world.event_log
  states:    [state dict]   states[t] is the state after t ticks (states[0] is the start)
  initial:   {action: value}  value each lever has before the learner touches it
Each rule returns evidence: [{'competency', 'rule', 'tick', 'positive', 'weight', 'detail'}].
A rule that sees nothing to judge returns [].
"""
from . import competencies as C


def _ev(competency, rule, tick, positive, detail, weight=1.0):
    return {'competency': competency, 'rule': rule, 'tick': tick,
            'positive': positive, 'weight': weight, 'detail': detail}


def _shifts(decisions, initial):
    """Decisions that changed their lever, in log order: [(tick, decision)]."""
    last = dict(initial)
    out = []
    for d in sorted(decisions, key=lambda d: d['tick']):
        if last.get(d['action']) != d['value']:
            out.append((d['tick'], d))
        last[d['action']] = d['value']
    return out


def _shocks(events):
    return [e for e in events if e['id'] in C.SHOCK_EVENTS]


def used_data_before_decision(decisions, events, states, initial):
    """A decision made after at least one tick of results was seen is evidence for."""
    out = []
    for d in sorted(decisions, key=lambda d: d['tick']):
        if d['tick'] >= C.OBSERVE_TICKS and d['tick'] <= len(states) - 1:
            out.append(_ev(C.DATA_DRIVEN, 'used_data_before_decision', d['tick'], True,
                           f"decision {d['id']} made at tick {d['tick']} after seeing results"))
    # shortcut: no data-view events exist yet, so "seen results" means "ticks passed".
    # Upgrade to real view events when the UI logs them.
    return out[:C.MAX_EVIDENCE_PER_RULE]


def strategy_shift_after_shock(decisions, events, states, initial):
    """After a shock, a lever change within SHIFT_WINDOW ticks is for; none is against.

    No verdict while the window is still open (the session has not run that far).
    """
    out = []
    shifts = _shifts(decisions, initial)
    last_tick = len(states) - 1
    for ev in _shocks(events):
        t0 = ev['tick']
        hit = next((t for t, _ in shifts if t0 <= t <= t0 + C.SHIFT_WINDOW), None)
        if hit is not None:
            out.append(_ev(C.ADAPTABILITY, 'strategy_shift_after_shock', hit, True,
                           f"changed strategy at tick {hit} after {ev['id']} at tick {t0}"))
        elif last_tick >= t0 + C.SHIFT_WINDOW:
            out.append(_ev(C.ADAPTABILITY, 'strategy_shift_after_shock', t0, False,
                           f"no change within {C.SHIFT_WINDOW} ticks of {ev['id']} at tick {t0}"))
    return out[:C.MAX_EVIDENCE_PER_RULE]


def budget_burn_health(decisions, events, states, initial):
    """Cash falling under LOW_CASH is against (first tick only); staying above it is for."""
    cash = [s.get(C.CASH_VAR) for s in states]
    if not cash or any(not isinstance(c, (int, float)) for c in cash):
        return []
    for t, c in enumerate(cash):
        if c < C.LOW_CASH:
            return [_ev(C.FINANCIAL, 'budget_burn_health', t, False,
                        f'cash {c:.0f} fell under {C.LOW_CASH} at tick {t}')]
    if len(cash) - 1 >= C.MIN_TICKS_FOR_BURN:
        t = len(cash) - 1
        return [_ev(C.FINANCIAL, 'budget_burn_health', t, True,
                    f'cash stayed at or above {C.LOW_CASH} through tick {t}')]
    return []


def early_detection(decisions, events, states, initial):
    """A lever change within EARLY_WINDOW ticks of a shock is for. Slow is judged elsewhere."""
    out = []
    shifts = _shifts(decisions, initial)
    for ev in _shocks(events):
        t0 = ev['tick']
        hit = next((t for t, _ in shifts if t0 <= t <= t0 + C.EARLY_WINDOW), None)
        if hit is not None:
            out.append(_ev(C.RISK_AWARENESS, 'early_detection', hit, True,
                           f"reacted at tick {hit}, {hit - t0} tick(s) after {ev['id']}"))
    return out[:C.MAX_EVIDENCE_PER_RULE]


RULES = (used_data_before_decision, strategy_shift_after_shock, budget_burn_health, early_detection)
