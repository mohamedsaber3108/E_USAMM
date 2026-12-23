"""Bot policies for the P25 kinds (P25-A1 reference expert policy, P25-A5 bot players).

policy(world, rnd) -> the action dict for the next step. `world` is a live world of the kind
(a policy only reads it) and `rnd` is a random.Random that belongs to the bot, never the
world's own RNG, so a bot cannot change the model's random streams.

random   : picks any legal action.
greedy   : the obvious short-term move, with no look-ahead.
cautious : the safe, low-effort move.
expert   : the reference policy a good learner could find by reasoning about the model.

These are plain heuristics, hand-written, not tuned. They are tools for the playtest: the
playtest report says whether the expert really beats the others.
"""
import math

POLICY_NAMES = ('random', 'greedy', 'cautious', 'expert')

_FILLER = ('alpha', 'beta', 'gamma', 'delta', 'omega', 'sigma', 'kappa', 'theta')


# --- queue_ops -------------------------------------------------------------------------------
def _queue(name, w, rnd):
    p = w.p
    if name == 'random':
        return {'servers': rnd.randint(1, int(p['max_servers']))}
    if name == 'greedy':
        return {'servers': int(p['max_servers'])}
    if name == 'cautious':
        return {'servers': int(p['start_servers'])}
    need = p['arrival_rate'] / p['service_rate'] * 1.2
    return {'servers': max(1, min(int(p['max_servers']), math.ceil(need)))}


# --- stakeholder_roleplay --------------------------------------------------------------------
_BEST = {'analytical': 'inform', 'relational': 'listen', 'dominant': 'negotiate'}


def _stakeholder(name, w, rnd):
    ids = sorted(w.trust)
    if name == 'random':
        return {'stakeholder': rnd.choice(ids), 'approach': rnd.choice(('listen', 'inform', 'negotiate', 'pressure'))}
    if name == 'greedy':  # push the weakest relationship hard
        return {'stakeholder': min(ids, key=lambda i: w.trust[i]), 'approach': 'pressure'}
    if name == 'cautious':  # listen to everyone in turn
        return {'stakeholder': ids[w.tick % len(ids)], 'approach': 'listen'}
    who = min(ids, key=lambda i: w.trust[i] * w.weights[i])
    return {'stakeholder': who, 'approach': _BEST[w.styles[who]]}


# --- investigation ---------------------------------------------------------------------------
def _open_clues(w):
    return sorted(c for c, v in w.clues.items() if c not in w.inspected and w.spent + v['cost'] <= w.budget)


def _guess(w):
    return max(sorted(w.belief), key=lambda h: w.belief[h])


def _investigation(name, w, rnd):
    open_clues = _open_clues(w)
    if name == 'random':
        if not open_clues or rnd.random() < 0.3:
            return {'conclude': rnd.choice(w.hyp)}
        return {'inspect': rnd.choice(open_clues)}
    if name == 'greedy':  # one look, then a guess
        if w.inspected or not open_clues:
            return {'conclude': _guess(w)}
        return {'inspect': min(open_clues, key=lambda c: (w.clues[c]['cost'], c))}
    if name == 'cautious':  # look at everything, then decide
        if not open_clues:
            return {'conclude': _guess(w)}
        return {'inspect': open_clues[0]}
    if not open_clues or max(w.belief.values()) >= 0.9:
        return {'conclude': _guess(w)}
    return {'inspect': max(open_clues, key=lambda c: (w.clues[c]['reliability'] / w.clues[c]['cost'], c))}


# --- agent_market ----------------------------------------------------------------------------
def _market(name, w, rnd):
    p = w.p
    if name == 'random':
        return {'price': rnd.uniform(p['unit_cost'], p['wtp_max']), 'ad_spend': rnd.uniform(0, p['ad_cap'])}
    if name == 'greedy':  # top price, no ads
        return {'price': p['wtp_max'], 'ad_spend': 0}
    if name == 'cautious':  # cheap product, no ads
        return {'price': p['unit_cost'] * 1.5 + 1, 'ad_spend': 0}
    early = w.tick < p['max_ticks'] / 3  # grow the base first: low price and full ads while word of mouth is small
    if early:
        return {'price': p['wtp_min'], 'ad_spend': p['ad_cap']}
    return {'price': p['unit_cost'] + 0.6 * (p['wtp_max'] - p['unit_cost']), 'ad_spend': 0.2 * p['ad_cap']}


# --- supply_chain ----------------------------------------------------------------------------
def _supply(name, w, rnd):
    p = w.p
    seen = w.demands[-1] if w.demands else p['demand_base']
    cap = p['max_order']
    if name == 'random':
        return {'order': rnd.randint(0, int(min(cap, 2 * (p['demand_base'] + p['demand_step']))))}
    if name == 'greedy':  # panic: order double what was just asked
        return {'order': min(cap, 2 * seen)}
    if name == 'cautious':
        return {'order': p['demand_base']}
    # base-stock rule with a small safety stock: order what is asked, plus a share of the gap to target
    # Backlog costs more than stock, so keep a buffer: order the peak demand until stock covers
    # two ticks of it, then follow the demand just seen.
    peak = p['demand_base'] + p['demand_step']
    position = w.inventory[w.player] - w.backlog[w.player] + sum(w.pipeline[w.player])
    return {'order': min(cap, peak if position < 2 * peak else seen)}


# --- competitive_rounds ----------------------------------------------------------------------
def _competitive(name, w, rnd):
    p = w.p
    if name == 'random':
        return {'price': rnd.uniform(p['unit_cost'], 2 * p['ref_price']), 'marketing': rnd.uniform(0, p['marketing_cap']),
                'quality': rnd.uniform(0, p['quality_cap'])}
    if name == 'greedy':  # undercut, spend nothing else
        return {'price': p['unit_cost'] * 1.1 + 0.01, 'marketing': 0, 'quality': 0}
    if name == 'cautious':
        return {'price': p['ref_price'], 'marketing': 0.1 * p['marketing_cap'], 'quality': 0.2 * p['quality_cap']}
    return {'price': p['ref_price'] * 1.1, 'marketing': 0.4 * p['marketing_cap'], 'quality': 0.6 * p['quality_cap']}


# --- crisis_timeline -------------------------------------------------------------------------
def _crisis(name, w, rnd):
    choices = w.nodes[w.node]['choices']
    ids = sorted(choices)

    def gain(c, only_critical=False):
        eff = choices[c]['effects']
        return sum(w.weights[m] * d for m, d in eff.items() if not only_critical or m in w.critical)

    if name == 'random':
        return {'choice': rnd.choice(ids)}
    if name == 'greedy':  # most weighted gain per time unit
        return {'choice': max(ids, key=lambda c: (gain(c) / choices[c]['time'], c))}
    if name == 'cautious':  # the quickest choice
        return {'choice': min(ids, key=lambda c: (choices[c]['time'], c))}
    return {'choice': max(ids, key=lambda c: (gain(c, True) * 2 + gain(c), c))}


# --- portfolio_project -----------------------------------------------------------------------
def _portfolio(name, w, rnd):
    left = sorted(k for k in w.projects if k not in w.finished_at)
    budget = w.p['budget_per_tick']
    if not left:
        return {'allocation': {}}
    if name == 'random':
        return {'allocation': {k: rnd.uniform(0, budget) for k in left}}
    if name == 'greedy':  # everything on the best value for the work
        best = max(left, key=lambda k: (w.projects[k]['value'] / w.projects[k]['work'], k))
        return {'allocation': {best: budget}}
    if name == 'cautious':
        return {'allocation': {k: budget / len(left) for k in left}}
    order = sorted(left, key=lambda k: (-w.projects[k]['value'] / w.projects[k]['work'], w.projects[k]['deadline'], k))
    alloc, free = {}, float(budget)
    for k in order:  # best value for the work first, each funded up to what it still needs
        need = (w.projects[k]['work'] - w.progress[k]) * 1.1
        put = min(free, need)
        if put > 0:
            alloc[k] = put
            free -= put
    return {'allocation': alloc}


# --- workspace -------------------------------------------------------------------------------
def _field_text(w, field, rnd, name):
    words, target = [], 0
    for c in w.rubric.values():
        if c['field'] != field:
            continue
        ck = c['check']
        if ck['type'] == 'keywords':
            need = ck['words'] if name == 'expert' else ck['words'][:max(1, ck['min'] // 2 + (name == 'cautious'))]
            words += need
        elif name == 'expert':
            target = max(target, (ck['min_words'] + ck['max_words']) // 2)
    if name == 'random':
        return ' '.join(rnd.choice(_FILLER) for _ in range(rnd.randint(1, 40)))
    if name == 'expert':
        while len(' '.join(words).split()) < target:
            words.append(rnd.choice(_FILLER))
    return ' '.join(words)[:w.fields[field]]


def _workspace(name, w, rnd):
    if name == 'greedy' and w.scores:
        return {'finish': True}  # one quick draft, then done
    if name == 'cautious' and len(w.scores) >= 1:
        return {'finish': True}
    if name == 'expert' and w.scores and w.scores[-1] >= 90:
        return {'finish': True}
    return {'artifact': {f: _field_text(w, f, rnd, name) for f in w.fields}}


# --- decision_tree ---------------------------------------------------------------------------
def _tree_depth(w, nid, memo):
    if nid not in memo:
        ch = w.nodes[nid]['choices']
        memo[nid] = 1 + max((_tree_depth(w, c['next'], memo) for c in ch.values() if c['next']), default=0)
    return memo[nid]


def _tree(name, w, rnd):
    choices = w.nodes[w.node]['choices']
    ids = sorted(choices)
    if name == 'random':
        return {'choice': rnd.choice(ids)}
    if name == 'greedy':  # the most points right now
        return {'choice': max(ids, key=lambda c: (choices[c]['points'], c))}
    if name == 'cautious':  # the choice whose worst outcome is the least bad
        def floor(c):
            nxt = choices[c]['next']
            return choices[c]['points'] + (w.worst(nxt) if nxt else 0)
        return {'choice': max(ids, key=lambda c: (floor(c), c))}
    return {'choice': max(ids, key=lambda c: (w.choice_value(c), c))}


# --- resource_allocation ---------------------------------------------------------------------
def _spread(w, order, caps):
    """Start every category at its min, then fill in `order` up to caps[cat]; returns the allocation."""
    alloc = {k: c['min'] for k, c in w.cats.items()}
    left = w.budget - sum(alloc.values())
    for k in order:
        put = max(0, min(left, caps[k] - alloc[k]))
        alloc[k] += put
        left -= put
    return alloc


def _resource(name, w, rnd):
    cats = w.cats
    if name == 'random':
        order = sorted(cats)
        rnd.shuffle(order)
        alloc = {k: c['min'] for k, c in cats.items()}
        left = w.budget - sum(alloc.values())
        for k in order:
            put = rnd.randint(0, min(left, cats[k]['max'] - alloc[k]))
            alloc[k] += put
            left -= put
        return {'allocations': alloc}
    if name == 'greedy':  # fill the heaviest category to its cap, then the next
        order = sorted(cats, key=lambda k: (-cats[k]['weight'], k))
        return {'allocations': _spread(w, order, {k: c['max'] for k, c in cats.items()})}
    if name == 'cautious':  # an equal share each, one unit at a time
        alloc = {k: c['min'] for k, c in cats.items()}
        left = w.budget - sum(alloc.values())
        open_ = sorted(cats)
        while left > 0 and open_:
            for k in list(open_):
                if left <= 0:
                    break
                if alloc[k] >= cats[k]['max']:
                    open_.remove(k)
                    continue
                alloc[k] += 1
                left -= 1
        return {'allocations': alloc}
    return {'allocations': w.best_allocation()}


# --- negotiation -----------------------------------------------------------------------------
def _expert_round(w):
    """The learner offer number at which waiting no longer pays, or None to walk away."""
    p = w.p
    best, pick = p['batna'] * 100, None
    for r in range(p['max_rounds']):
        target = max(p['reserve'], w.wish(r) + p['noise']) + 0.01
        offer = w.best_offer(target)
        if offer is None:
            continue
        value = 100 * w.my_utility(offer) * max(0.0, 1 - p['discount'] * r)
        if value > best:
            best, pick = value, r
    return pick


def _negotiation(name, w, rnd):
    issues = w.issues

    def at(share):
        return {k: i['min'] + share * (i['max'] - i['min']) for k, i in issues.items()}

    if name == 'random':
        roll = rnd.random()
        if roll < 0.08:
            return {'action': 'walk'}
        if roll < 0.16:
            return {'action': 'accept'}
        return {'action': 'offer', 'offer': {k: rnd.uniform(i['min'], i['max']) for k, i in issues.items()}}
    if name == 'greedy':  # ask for everything, every round
        return {'action': 'offer', 'offer': at(1.0)}
    if name == 'cautious':  # propose the middle, every round
        return {'action': 'offer', 'offer': at(0.5)}
    r = _expert_round(w)
    if r is None:
        return {'action': 'walk'}
    if w.round < r:
        return {'action': 'offer', 'offer': at(1.0)}  # wait: the counterparty's wish level is still high
    return {'action': 'offer', 'offer': w.best_offer(max(w.p['reserve'], w.wish(w.round) + w.p['noise']) + 0.01)}


_BY_KIND = {
    'decision_tree': _tree, 'resource_allocation': _resource, 'negotiation': _negotiation,
    'queue_ops': _queue, 'stakeholder_roleplay': _stakeholder, 'investigation': _investigation,
    'agent_market': _market, 'supply_chain': _supply, 'competitive_rounds': _competitive,
    'crisis_timeline': _crisis, 'portfolio_project': _portfolio, 'workspace': _workspace,
}


def kinds_with_policies():
    return sorted(_BY_KIND)


def get_policy(kind, name):
    """Return policy(world, rnd) for a kind and a policy name. Unknown names raise ValueError."""
    if kind not in _BY_KIND:
        raise ValueError(f'no bot policies for kind {str(kind)[:50]}')
    if name not in POLICY_NAMES:
        raise ValueError(f'unknown policy {str(name)[:50]}')
    fn = _BY_KIND[kind]
    return lambda world, rnd: fn(name, world, rnd)


def expert_policy(kind):
    """The reference expert policy of a kind (spec A1: every kind ships with one)."""
    return get_policy(kind, 'expert')
