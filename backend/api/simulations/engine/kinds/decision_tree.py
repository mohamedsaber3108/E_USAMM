"""Kind `decision_tree` (P25-F1): a branching scenario where each choice adds or removes points.

The story text lives outside the model (see the fixture `decision_tree_v3.json`). This model
holds only ids and numbers, like `crisis_timeline`.

spec = {'kind': 'decision_tree',
        'params': {},                                                           (no params yet)
        'start': node id,
        'nodes': {id: {'choices': {choice id: {'points': -100..100, 'next': node id or null}}}}}
                                                                                1 to 40 nodes

Action: {'choice': choice id} in the current node. The run ends when a choice leads nowhere
(`next` is null) or the node has no choices. The graph must have no cycles, so every run ends.
Score 0..100: the points of the path, placed between the worst and the best possible path.
The points of a choice are hidden while the run is open; the learner sees them in the debrief.
"""
from ..core.world import WorldConfigError
from ._common import check_params, clean_actions, num, public_state

KIND = 'decision_tree'
_MAX_NODES, _MAX_CHOICES = 40, 6


def _cycle(nodes):
    """True when the graph has a cycle (depth-first search with a stack of ids)."""
    state = {}

    def visit(nid):
        state[nid] = 1
        for c in nodes[nid]['choices'].values():
            nxt = c['next']
            if nxt is None:
                continue
            if state.get(nxt) == 1 or (nxt not in state and visit(nxt)):
                return True
        state[nid] = 2
        return False

    return any(nid not in state and visit(nid) for nid in nodes)


def validate_spec(spec):
    errors = check_params(spec.get('params', {}), {}, {})
    nodes = spec.get('nodes')
    if not isinstance(nodes, dict) or not 1 <= len(nodes) <= _MAX_NODES:
        return errors + [f'nodes must be an object with 1 to {_MAX_NODES} entries']
    if not isinstance(spec.get('start'), str) or spec['start'] not in nodes:
        errors.append('start must be one of the nodes')
    for nid, node in nodes.items():
        label = f'nodes.{str(nid)[:50]}'
        ch = node.get('choices') if isinstance(node, dict) else None
        if not isinstance(nid, str) or not isinstance(ch, dict) or len(ch) > _MAX_CHOICES or set(node) != {'choices'}:
            errors.append(f'{label} needs a text id and only choices (an object with up to {_MAX_CHOICES} entries)')
            continue
        for cid, c in ch.items():
            cl = f'{label}.choices.{str(cid)[:50]}'
            if not isinstance(cid, str) or not isinstance(c, dict) or set(c) != {'points', 'next'}:
                errors.append(f'{cl} needs keys points, next')
                continue
            if not (num(c['points']) and -100 <= c['points'] <= 100):
                errors.append(f'{cl}.points must be a number from -100 to 100')
            if c['next'] is not None and (not isinstance(c['next'], str) or c['next'] not in nodes):
                errors.append(f'{cl}.next must be a node or null')
    if not errors and _cycle(nodes):
        errors.append('the choices must not loop back to an earlier node')
    return errors


class DecisionTreeWorld:
    KIND = KIND

    def __init__(self, spec, seed, session_id=None):
        errors = validate_spec(spec)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        self.nodes = spec['nodes']
        self.start = spec['start']
        self.seed, self.session_id = seed, session_id  # the model is deterministic; the seed is kept for the record
        self._best, self._worst = {}, {}
        lo, hi = self.worst(self.start), self.best(self.start)
        if hi <= lo:
            raise WorldConfigError('every path gives the same points; the scenario teaches nothing')
        self.lo, self.hi = lo, hi
        self.node = self.start
        self.total = 0.0
        self.path = []  # [{'node', 'choice'}]
        self.tick = 0
        self.finished = not self.nodes[self.node]['choices']

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec, seed, session_id=session_id)

    # best and worst total points that can still be won from a node (memoised: the graph is a DAG)
    def best(self, nid):
        if nid not in self._best:
            ch = self.nodes[nid]['choices']
            self._best[nid] = max((c['points'] + (self.best(c['next']) if c['next'] else 0) for c in ch.values()),
                                  default=0.0)
        return self._best[nid]

    def worst(self, nid):
        if nid not in self._worst:
            ch = self.nodes[nid]['choices']
            self._worst[nid] = min((c['points'] + (self.worst(c['next']) if c['next'] else 0) for c in ch.values()),
                                   default=0.0)
        return self._worst[nid]

    def choice_value(self, cid):
        """Best total points still possible after taking choice `cid` in the current node."""
        c = self.nodes[self.node]['choices'][cid]
        return c['points'] + (self.best(c['next']) if c['next'] else 0)

    @property
    def done(self):
        return self.finished

    def available_choices(self):
        return [] if self.done else sorted(self.nodes[self.node]['choices'])

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        cid = clean_actions(actions).get('choice')
        choices = self.nodes[self.node]['choices']
        if not isinstance(cid, str) or cid not in choices:
            raise WorldConfigError('choice must be one of the current choices')
        c = choices[cid]
        self.tick += 1
        self.total += c['points']
        self.path.append({'node': self.node, 'choice': cid})
        if c['next'] is None:
            self.finished = True
        else:
            self.node = c['next']
            self.finished = not self.nodes[self.node]['choices']
        return public_state(self.snapshot_state())

    def score(self):
        return round(max(0.0, min(100.0, 100.0 * (self.total - self.lo) / (self.hi - self.lo))), 4)

    def snapshot_state(self):
        """Plain JSON. Points are in '_engine' (hidden) until the run is over, then `score` is public too."""
        snap = {'tick': self.tick, 'node': self.node, 'path': list(self.path), 'finished': self.finished,
                'choices': self.available_choices(),
                '_engine': {'total': self.total}}
        if self.finished:
            snap['score'] = self.score()
        return snap

    def restore_state(self, snap):
        self.tick, self.node = snap['tick'], snap['node']
        self.path, self.finished = list(snap['path']), snap['finished']
        self.total = float(snap['_engine']['total'])
