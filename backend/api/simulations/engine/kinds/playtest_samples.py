"""One small valid sample scenario per kind. They are test data for the playtest harness, not curriculum.

The three P25-F kinds (decision_tree, negotiation, resource_allocation) use the spec of their
learner example in engine/fixtures/<kind>_v3.json, so the example a learner plays is the one the
publish gate checks.
"""
import json
from pathlib import Path

_FIXTURES = Path(__file__).resolve().parent.parent / 'fixtures'


def _example_spec(kind):
    return json.loads((_FIXTURES / f'{kind}_v3.json').read_text(encoding='utf-8'))['spec']


SAMPLE_SPECS = {
    'decision_tree': _example_spec('decision_tree'),
    'negotiation': _example_spec('negotiation'),
    'resource_allocation': _example_spec('resource_allocation'),
    'queue_ops': {'kind': 'queue_ops', 'params': {'arrival_rate': 6, 'service_rate': 2, 'max_servers': 8,
                                                  'start_servers': 2, 'max_ticks': 20}},
    'stakeholder_roleplay': {
        'kind': 'stakeholder_roleplay', 'params': {'max_turns': 12, 'goal': 60},
        'stakeholders': {'cfo': {'style': 'analytical', 'trust': 30, 'weight': 2},
                         'lead': {'style': 'relational', 'trust': 25, 'weight': 1},
                         'ceo': {'style': 'dominant', 'trust': 35, 'weight': 2}}},
    'investigation': {
        'kind': 'investigation', 'params': {'budget': 20}, 'hypotheses': ['h1', 'h2', 'h3'],
        'clues': {'c1': {'indicates': 'h1', 'reliability': 0.8, 'cost': 3},
                  'c2': {'indicates': 'h2', 'reliability': 0.75, 'cost': 3},
                  'c3': {'indicates': 'h3', 'reliability': 0.85, 'cost': 4},
                  'c4': {'indicates': 'h1', 'reliability': 0.9, 'cost': 8}}},
    'agent_market': {'kind': 'agent_market', 'params': {'profit_target': 200000}},
    'supply_chain': {'kind': 'supply_chain', 'params': {}},
    'competitive_rounds': {
        'kind': 'competitive_rounds', 'params': {},
        'firms': {'r1': 'aggressive', 'r2': 'premium'},
        'segments': {'budget': {'size': 1000, 'price_sensitivity': 2, 'quality_sensitivity': 0.5},
                     'premium': {'size': 400, 'price_sensitivity': 0.5, 'quality_sensitivity': 2}}},
    'crisis_timeline': {
        'kind': 'crisis_timeline', 'params': {'clock': 60},
        'meters': {'safety': {'start': 60, 'weight': 2, 'critical': True}, 'trust': {'start': 50, 'weight': 1}},
        'start': 'n0',
        'nodes': {
            'n0': {'choices': {'fix': {'time': 10, 'effects': {'safety': 15}, 'next': 'n1'},
                               'tell': {'time': 5, 'effects': {'trust': 10}, 'next': 'n1'},
                               'ignore': {'time': 1, 'effects': {'safety': -20}, 'next': 'n1'}}},
            'n1': {'choices': {'close': {'time': 10, 'effects': {'trust': 10, 'safety': 5}, 'next': None},
                               'wait': {'time': 20, 'effects': {'trust': -10}, 'next': None}}}},
        'escalations': [{'at': 15, 'chance': 0.5, 'effects': {'trust': -10}}]},
    'portfolio_project': {
        'kind': 'portfolio_project', 'params': {},
        'projects': {'p1': {'work': 300, 'value': 100, 'deadline': 6},
                     'p2': {'work': 500, 'value': 300, 'deadline': 10},
                     'p3': {'work': 200, 'value': 50, 'deadline': 3}}},
    'workspace': {
        'kind': 'workspace', 'params': {}, 'fields': {'email': {'max_chars': 1000}},
        'rubric': {'greeting': {'weight': 1, 'field': 'email',
                                'check': {'type': 'keywords', 'words': ['dear', 'regards'], 'min': 2}},
                   'content': {'weight': 3, 'field': 'email',
                               'check': {'type': 'keywords', 'words': ['refund', 'order', 'apology'], 'min': 2}},
                   'length': {'weight': 1, 'field': 'email',
                              'check': {'type': 'length', 'min_words': 40, 'max_words': 120}}}},
}
