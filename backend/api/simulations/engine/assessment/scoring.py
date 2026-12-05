"""Beta(alpha, beta) update per competency (P04 T7).

Evidence for adds its weight to alpha; evidence against adds it to beta. Adding
evidence for never lowers the mean, and adding evidence against never raises it.
"""
from . import competencies as C


def beta_update(evidence):
    """{competency: {'alpha', 'beta', 'mean', 'n'}} for every competency in the list."""
    out = {c: {'alpha': C.PRIOR_ALPHA, 'beta': C.PRIOR_BETA, 'n': 0} for c in C.COMPETENCIES}
    for e in evidence:
        w = float(e['weight'])
        if w < 0 or e['competency'] not in out:
            continue
        slot = out[e['competency']]
        slot['alpha' if e['positive'] else 'beta'] += w
        slot['n'] += 1
    for slot in out.values():
        slot['mean'] = slot['alpha'] / (slot['alpha'] + slot['beta'])
    return out
