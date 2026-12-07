"""P05 T11: debrief v1 read model for a finished engine v2 session (ADR-P05-003).

Built only from what is stored: the decision log, the consult log, the event log,
KPI values at the first and last tick, and the P04 assessment. Nothing is invented.
Parts that do not exist yet are returned as {'available': False}.
"""
from ..engine.assessment import replay

MAX_ATTEMPTS = 10
MAX_REFLECTION = 2000
RADAR_MIN_COMPETENCIES = 4


def _means(competencies):
    return {name: round(c.get('mean', 0.0), 4) for name, c in (competencies or {}).items()}


def reflection_of(session):
    r = (session.resources_state or {}).get('reflection')
    return r if isinstance(r, dict) else None


def save_reflection(session, text, now):
    state = dict(session.resources_state or {})
    state['reflection'] = {'text': text, 'saved_at': now.isoformat()}
    session.resources_state = state
    return state['reflection']


def _timeline(session):
    rows = [{'kind': 'decision', 'id': d['id'], 'tick': d['tick'], 'action': d['action'], 'value': d['value']}
            for d in session.decision_history]
    rows += [{'kind': 'consult', 'id': e['id'], 'tick': e['tick'], 'advisor': e['advisor'],
              'cost': e.get('cost'), 'source': e.get('source'), 'text': e.get('text')}
             for e in session.active_events if e.get('kind') == 'consult']
    rows.sort(key=lambda r: (r['tick'], r['kind'], r['id']))
    return rows


def _attempts(session, assessment):
    """Other finished runs of the same scenario by the same user, newest first, plus this one."""
    from ..models import SimulationSession
    rows = (SimulationSession.objects
            .filter(user=session.user, template=session.template, engine_version=2,
                    status='completed', assessment__isnull=False)
            .select_related('assessment').order_by('-completed_at', '-pk')[:MAX_ATTEMPTS])
    return [{'session_id': s.pk, 'completed_at': s.completed_at, 'current': s.pk == session.pk,
             'competencies': _means(s.assessment.competencies)} for s in rows]


def build_debrief(session, spec, assessment):
    """Return the debrief dict. `assessment` is the session's SimulationAssessment."""
    tick = session.environment_state.get('tick', 0)
    world, states = replay(spec, session.seed, session.pk, session.decision_history, tick)
    evidence = [{'competency': e.competency, 'rule': e.rule, 'tick': e.tick, 'positive': e.positive,
                 'weight': e.weight, 'detail': e.detail} for e in assessment.evidence.all()]
    competencies = _means(assessment.competencies)
    with_evidence = {e['competency'] for e in evidence}
    return {
        'session_id': session.pk,
        'scenario': session.template.slug.removeprefix('v2-').replace('-', '_'),
        'ticks_played': tick,
        'timeline': _timeline(session),
        'events': [{'tick': e['tick'], 'id': e['id'], 'message': e['message']} for e in world.event_log],
        'kpis': {'start': states[0], 'end': states[-1]},
        'evidence': evidence,
        'competencies': competencies,
        'radar': {'available': len(with_evidence) >= RADAR_MIN_COMPETENCIES},
        'expert': {'available': False},
        'attempts': _attempts(session, assessment),
        'reflection': reflection_of(session),
    }
