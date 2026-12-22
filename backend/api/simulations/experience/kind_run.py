"""P25-F: learner runs of the kinds decision_tree, negotiation and resource_allocation.

A run is a SimulationSession (engine_version 2) whose `environment_state['actions']` holds the
actions [{'id', 'action'}]. (`decision_history` is left empty: other v2 code reads it as ticks.) The world is never stored: it is rebuilt from the spec, the seed and the
actions, so hidden values (points, the counterparty's priorities and limits) never sit in a row.

Rules this module keeps:
- Numbers come only from the deterministic kind worlds (engine/kinds). The learner sees
  `public_state()` of the world plus the words of the scenario. Hidden values appear in the
  debrief only, after the run is over.
- The scenario files are an allow-list; a request never names a path.
- Words (titles, node texts, labels) live in the scenario file under `presentation` (en, ar).
"""
import json
import random
import re
from pathlib import Path

from ..engine.actions.levers import ActionError
from ..engine.kinds._common import public_state
from ..engine.kinds.policies import get_policy
from ..engine.kinds.registry import build_world

FIXTURES = Path(__file__).resolve().parent.parent / 'engine' / 'fixtures'
SCENARIOS = {
    'customer_data_leak': 'decision_tree_v3.json',
    'job_offer': 'negotiation_v3.json',
    'yearly_budget': 'resource_allocation_v3.json',
}  # allow-list: no request names a path
SLUG_PREFIX = 'v3-kind-'
MAX_OPEN_RUNS = 10
MAX_ACTIONS = 100
ACTION_ID = re.compile(r'^[A-Za-z0-9_-]{1,64}$')
_cache = {}


def load_scenario(name):
    if not isinstance(name, str) or name not in SCENARIOS:
        raise ActionError('unknown scenario')
    if name not in _cache:
        _cache[name] = json.loads((FIXTURES / SCENARIOS[name]).read_text(encoding='utf-8'))
    return _cache[name]


def scenario_list(lang):
    out = []
    for sid in sorted(SCENARIOS):
        data = load_scenario(sid)
        out.append({'id': sid, 'kind': data['spec']['kind'], 'title': data['presentation'][lang]['title']})
    return out


def actions_of(session):
    return session.environment_state.get('actions', [])


def world_of(data, session):
    return build_world(data['spec'], session.seed, session_id=session.pk)


def replay(data, session):
    """Rebuild the world from the saved actions."""
    world = world_of(data, session)
    for entry in actions_of(session):
        world.step(entry['action'])
    return world


# ---- what the learner sees ---------------------------------------------------------------

def _tree_view(data, lang, world, snap):
    pres = data['presentation'][lang]['nodes']
    node = pres[world.node]
    return {
        'node': world.node, 'text': node['text'],
        'choices': [{'id': c, 'label': node['choices'][c]} for c in snap['choices']],
        'path': [{'node': p['node'], 'text': pres[p['node']]['text'], 'choice': p['choice'],
                  'label': pres[p['node']]['choices'][p['choice']]} for p in snap['path']],
    }


def _negotiation_view(data, lang, world, snap):
    pres = data['presentation'][lang]
    return {
        'role': pres['role'], 'counterparty': pres['counterparty'],
        'issues': [{'id': k, 'name': pres['issues'][k]['name'], 'unit': pres['issues'][k]['unit'],
                    'min': i['min'], 'max': i['max'], 'importance': i['mine']}
                   for k, i in world.issues.items()],
    }


def _resource_view(data, lang, world, snap):
    pres = data['presentation'][lang]['categories']
    return {'categories': [{'id': k, 'name': pres[k], 'min': c['min'], 'max': c['max'], 'weight': c['weight']}
                           for k, c in world.cats.items()]}


_VIEWS = {'decision_tree': _tree_view, 'negotiation': _negotiation_view, 'resource_allocation': _resource_view}


def run_view(session, data, lang, world):
    kind = data['spec']['kind']
    snap = public_state(world.snapshot_state())
    return {
        'session_id': session.pk, 'scenario': session.environment_state['scenario'], 'kind': kind,
        'title': data['presentation'][lang]['title'], 'intro': data['presentation'][lang]['intro'],
        'status': session.status, 'state': snap, 'view': _VIEWS[kind](data, lang, world, snap),
    }


# ---- acting ------------------------------------------------------------------------------

def act(data, session, action_id, action):
    """Apply one action. Returns (world, replayed). The caller holds the session row lock."""
    if not isinstance(action_id, str) or not ACTION_ID.match(action_id):
        raise ActionError('action_id must be 1 to 64 letters, digits, - or _')
    if not isinstance(action, dict):
        raise ActionError('action must be an object')
    for entry in actions_of(session):
        if entry['id'] == action_id:
            if entry['action'] != action:
                raise ActionError('action_id was already used for another action')
            return replay(data, session), True
    if len(actions_of(session)) >= MAX_ACTIONS:
        raise ActionError('too many actions')
    world = replay(data, session)
    if world.done:
        raise ActionError('the run is finished')
    world.step(action)  # validates the action; a WorldConfigError is a 400
    session.environment_state = {**session.environment_state,
                                 'actions': actions_of(session) + [{'id': action_id, 'action': action}]}
    return world, False


# ---- debrief -----------------------------------------------------------------------------

def _expert_run(data, session):
    world = world_of(data, session)
    policy = get_policy(data['spec']['kind'], 'expert')
    rnd = random.Random(0)
    while not world.done:
        world.step(policy(world, rnd))
    return world


def _tree_debrief(data, lang, session, world, expert):
    pres = data['presentation'][lang]['nodes']
    nodes = data['spec']['nodes']
    steps, tips, regret_found = [], [], False
    probe = world  # its best() tables measure each choice against the best one
    for p in world.path:
        ch = nodes[p['node']]['choices']
        best = max(sorted(ch), key=lambda c: ch[c]['points'] + (probe.best(ch[c]['next']) if ch[c]['next'] else 0))
        taken = ch[p['choice']]['points'] + (probe.best(ch[p['choice']]['next']) if ch[p['choice']]['next'] else 0)
        top = ch[best]['points'] + (probe.best(ch[best]['next']) if ch[best]['next'] else 0)
        steps.append({'text': pres[p['node']]['text'], 'label': pres[p['node']]['choices'][p['choice']],
                      'points': ch[p['choice']]['points'],
                      'better': None if taken >= top else pres[p['node']]['choices'][best]})
        if taken < top and not regret_found:
            regret_found = True
            tips.append('tree_regret')
    if not regret_found:
        tips.append('tree_best')
    return {'steps': steps, 'points': world.total, 'best_points': world.hi, 'worst_points': world.lo,
            'expert_path': [{'label': pres[p['node']]['choices'][p['choice']]} for p in expert.path]}, tips


def _negotiation_debrief(data, lang, session, world, expert):
    pres = data['presentation'][lang]
    issues = world.issues

    def row(offer):
        return [{'id': k, 'name': pres['issues'][k]['name'], 'unit': pres['issues'][k]['unit'], 'value': offer[k]}
                for k in issues] if offer else None

    tips = []
    if world.outcome == 'deal':
        if world.round == 0:
            tips.append('neg_early_accept')
        elif world.score() < world.p['batna'] * 100:
            tips.append('neg_below_batna')
    elif world.outcome == 'walk':
        tips.append('neg_walk')
    else:
        tips.append('neg_timeout')
    tips.append('neg_tradeoff')
    return {'outcome': world.outcome, 'rounds': world.round, 'agreement': row(world.agreement),
            'agreement_value': round(100 * world.my_utility(world.agreement)) if world.agreement else None,
            'batna_value': round(100 * world.p['batna']),
            'expert_outcome': expert.outcome, 'expert_agreement': row(expert.agreement),
            'expert_value': round(100 * expert.my_utility(expert.agreement)) if expert.agreement else None,
            'history': [{'by': h['by'], 'offer': row(h['offer'])} for h in world.history]}, tips


def _resource_debrief(data, lang, session, world, expert):
    pres = data['presentation'][lang]['categories']
    best = world.best_allocation()
    rows = [{'id': k, 'name': pres[k], 'yours': world.allocations[k], 'best': best[k]} for k in world.cats]
    tips = []
    if sum(world.allocations.values()) < world.budget and sum(best.values()) > sum(world.allocations.values()):
        tips.append('alloc_unspent')
    gap = max(rows, key=lambda r: (abs(r['yours'] - r['best']), r['id']))
    if gap['yours'] != gap['best']:
        tips.append('alloc_gap')
    else:
        tips.append('alloc_best')
    return {'rows': rows, 'budget': world.budget, 'spent': sum(world.allocations.values()),
            'biggest_gap': gap['id'] if gap['yours'] != gap['best'] else None}, tips


_DEBRIEFS = {'decision_tree': _tree_debrief, 'negotiation': _negotiation_debrief,
             'resource_allocation': _resource_debrief}


def build_debrief(session, data, lang):
    """what happened, how the best play compares, what to try next. Needs a finished run."""
    world = replay(data, session)
    expert = _expert_run(data, session)
    kind = data['spec']['kind']
    detail, tips = _DEBRIEFS[kind](data, lang, session, world, expert)
    return {'session_id': session.pk, 'scenario': session.environment_state['scenario'], 'kind': kind,
            'title': data['presentation'][lang]['title'], 'score': world.score(),
            'expert_score': expert.score(), 'detail': detail, 'tips': tips}
