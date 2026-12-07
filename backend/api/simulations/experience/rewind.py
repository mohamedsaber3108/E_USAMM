"""P05 T10: rewind and branch (ADR-P05-002).

A rewind never changes the old session. It makes a new session with the same seed,
the decision log cut at the tick, and snapshots copied up to that tick. Because state
is rebuilt from seed + log, the new session at the branch tick equals the old one.
"""
from ..engine.actions.levers import ActionError
from ..models import SimulationSession, SimulationTickSnapshot

MAX_BRANCHES = 5


def parse_tick(raw, current):
    if isinstance(raw, bool) or not isinstance(raw, int) or not 0 <= raw <= current:
        raise ActionError(f'tick must be a whole number from 0 to {current}')
    return raw


def _consult_end(e):
    return e.get('tick', 0) + int((e.get('cost') or {}).get('ticks', 0))


def make_branch(source, tick):
    """Create and return the new session (caller holds the transaction and the source lock)."""
    # Decisions at tick t apply to the step t -> t+1, so only earlier ones shape the state at `tick`.
    log = [dict(e) for e in source.decision_history if e['tick'] < tick]
    consults = [dict(e) for e in source.active_events
                if e.get('kind') == 'consult' and _consult_end(e) <= tick]
    branch = SimulationSession.objects.create(
        user=source.user, template=source.template, engine_version=2, seed=source.seed,
        environment_state={'tick': tick}, decision_history=log, decisions_made=len(log),
        active_events=consults,
        resources_state={k: v for k, v in (source.resources_state or {}).items() if k == 'difficulty'},
        parent_session=source, branch_point_tick=tick)
    SimulationTickSnapshot.objects.bulk_create(
        SimulationTickSnapshot(session=branch, tick=s.tick, state=s.state, events=s.events)
        for s in SimulationTickSnapshot.objects.filter(session=source, tick__lte=tick))
    return branch


def attempts_of(session):
    """The session's parent (if any) and its direct branches, for the learner's attempts list."""
    def row(s):
        return {'session_id': s.pk, 'status': s.status, 'branch_point_tick': s.branch_point_tick,
                'tick': (s.environment_state or {}).get('tick', 0), 'started_at': s.started_at}
    parent = session.parent_session
    return {
        'session_id': session.pk,
        'parent': row(parent) if parent is not None and parent.user_id == session.user_id else None,
        'branches': [row(b) for b in session.branches.filter(user=session.user).order_by('pk')],
        'max_branches': MAX_BRANCHES,
    }
