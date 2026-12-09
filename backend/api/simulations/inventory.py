"""P25-A4 T1-T3: read-only inventory, v1 -> v3 draft extractor, archetype classifier.

Pure functions work on plain dicts so they test without a database. Nothing here
writes to the database. It does not import the ScenarioSpec store (PR 343).
"""
import re

KINDS = (
    'stocks_flows', 'queue_ops', 'agent_market', 'supply_chain', 'competitive_rounds',
    'stakeholder_roleplay', 'investigation', 'crisis_timeline', 'portfolio_project', 'workspace',
)
FALLBACK_KIND = 'crisis_timeline'  # v1 guided choices are branching narrative: closest shape.

# shortcut: keyword scoring, not an AI classifier. Upgrade when the AI studio pipeline lands;
# a human still confirms every result (spec A4 step 2).
KEYWORDS = {
    'stocks_flows': ['budget', 'cash flow', 'unit economics', 'habit', 'growth', 'churn', 'runway',
                     'funnel', 'subscription', 'savings', 'pricing model', 'ميزانية', 'تدفق نقدي'],
    'queue_ops': ['support', 'call center', 'call centre', 'helpdesk', 'ticket', 'queue', 'clinic',
                  'kitchen', 'devops', 'on-call', 'sla', 'capacity', 'staffing', 'دعم', 'طابور'],
    'agent_market': ['market adoption', 'word of mouth', 'word-of-mouth', 'viral', 'competitors',
                     'price war', 'pricing war', 'network effect', 'team dynamics', 'تبني السوق'],
    'supply_chain': ['supply chain', 'inventory', 'logistics', 'warehouse', 'procurement', 'stock-out',
                     'fulfilment', 'fulfillment', 'e-commerce operations', 'سلسلة التوريد', 'مخزون'],
    'competitive_rounds': ['strategy', 'market share', 'rival', 'compete', 'quarter', 'marketing mix',
                           'business strategy', 'finance', 'استراتيجية', 'حصة سوقية'],
    'stakeholder_roleplay': ['negotiat', 'sales', 'leadership', 'manager', 'hr ', 'interview',
                             'customer success', 'consult', 'conflict', 'feedback conversation',
                             'stakeholder', 'تفاوض', 'مبيعات', 'قيادة'],
    'investigation': ['security', 'incident analysis', 'forensic', 'anomaly', 'audit', 'debug',
                      'troubleshoot', 'root cause', 'user research', 'threat', 'breach',
                      'أمن', 'تحقيق', 'مراجعة'],
    'crisis_timeline': ['crisis', 'incident response', 'outage', 'pr ', 'emergency', 'deadline',
                        'expedition', 'disaster', 'أزمة', 'طوارئ'],
    'portfolio_project': ['project management', 'roadmap', 'portfolio', 'invest', 'risk register',
                          'product management', 'sprint', 'resource allocation', 'prioriti',
                          'إدارة المشاريع', 'محفظة'],
    'workspace': ['write', 'design', 'build', 'create', 'sql', 'dashboard', 'copy', 'ad ', 'email',
                  'code', 'data analysis', 'uiux', 'ui/ux', 'campaign', 'تصميم', 'كتابة'],
}
EXPERIENCE_HINT = {
    'incident': 'crisis_timeline', 'conversation': 'stakeholder_roleplay', 'debug': 'investigation',
    'audit': 'investigation', 'build': 'workspace', 'campaign': 'workspace',
}
INTERFACE_HINT = {'conversation': 'stakeholder_roleplay', 'code': 'workspace', 'data': 'investigation',
                  'command_center': 'queue_ops'}


def _text(t):
    parts = [t.get('title'), t.get('title_ar'), t.get('description'), t.get('slug'),
             t.get('domain'), t.get('specialization')]
    parts += [str(s) for s in (t.get('target_skills') or [])]
    parts += [str(s) for s in (t.get('learning_objectives') or [])]
    return ' ' + ' '.join(str(p) for p in parts if p).lower().replace('-', ' ').replace('_', ' ') + ' '


def classify(t):
    """Map one v1 template dict to one of the 10 kinds.

    Returns {'kind', 'confidence' (0..1), 'reason', 'runner_up'}.
    """
    text = _text(t)
    scores = {k: 0.0 for k in KINDS}
    hits = {k: [] for k in KINDS}
    for kind, words in KEYWORDS.items():
        for w in words:
            if w in text:
                scores[kind] += 1.0
                hits[kind].append(w.strip())
    for hint_map, field, weight in ((EXPERIENCE_HINT, 'experience_type', 1.5),
                                    (INTERFACE_HINT, 'interface_type', 1.0)):
        kind = hint_map.get(t.get(field))
        if kind:
            scores[kind] += weight
            hits[kind].append(f"{field}={t.get(field)}")
    ranked = sorted(KINDS, key=lambda k: (-scores[k], KINDS.index(k)))
    top, second = ranked[0], ranked[1]
    if scores[top] <= 0:
        return {'kind': FALLBACK_KIND, 'confidence': 0.2, 'runner_up': '',
                'reason': 'no keyword or type signal; defaulted to branching narrative'}
    conf = scores[top] / (scores[top] + scores[second] + 1.0)
    conf = round(min(0.95, max(0.25, conf + min(scores[top], 4) * 0.05)), 2)
    return {'kind': top, 'confidence': conf, 'runner_up': second if scores[second] else '',
            'reason': 'matched: ' + ', '.join(hits[top][:6])}


def language(t):
    ar = bool(t.get('title_ar')) and bool(t.get('description_ar'))
    return 'en+ar' if ar else ('ar' if re.search(r'[\u0600-\u06FF]', t.get('title') or '') else 'en')


def engine_label(t):
    return 'v2' if (t.get('engine_version') or 1) >= 2 else 'v1'


def extract_v1_draft(t, phases=None):
    """Turn a v1 template dict (+ its phase dicts) into a draft v3 spec dict. Pure, no DB."""
    phases = sorted(phases or t.get('phases') or [], key=lambda p: p.get('order', 0))
    c = classify(t)
    stages = []
    for i, p in enumerate(phases):
        actions = p.get('available_actions') or []
        stages.append({
            'id': p.get('phase_id') or f'stage_{i + 1}',
            'title': {'en': p.get('title', ''), 'ar': p.get('title_ar', '')},
            'narrative': {'en': p.get('static_narrative') or p.get('narrative_prompt', ''),
                          'ar': p.get('static_narrative_ar') or p.get('narrative_prompt_ar', '')},
            'input_mode': p.get('input_mode', ''),
            'decisions': actions if isinstance(actions, list) else [],
            'transitions': p.get('transitions') or {},
            'rubric': p.get('evaluation_criteria') or [],
            'terminal': bool(p.get('is_terminal')),
            'max_score': p.get('max_phase_score'),
        })
    resources = t.get('resources_config') or []
    kpis = [{'id': r.get('id'), 'name': {'en': r.get('name', ''), 'ar': r.get('name_ar', '')},
             'start': r.get('initial_value'), 'min': r.get('min'), 'max': r.get('max'),
             'unit': r.get('unit', '')} for r in resources if isinstance(r, dict)]
    ctx = t.get('scenario_context') or {}
    return {
        'schema': 'v3-draft',
        'status': 'draft',
        'needs_review': True,
        'kind': c['kind'],
        'classification': {k: c[k] for k in ('confidence', 'reason', 'runner_up')},
        'source': {'template_id': t.get('id'), 'slug': t.get('slug'), 'engine': engine_label(t),
                   'mode': t.get('simulation_mode')},
        'title': {'en': t.get('title', ''), 'ar': t.get('title_ar', '')},
        'description': {'en': t.get('description', ''), 'ar': t.get('description_ar', '')},
        'difficulty': t.get('difficulty'),
        'context': ctx,
        'role': t.get('learner_role') or {},
        'objectives': t.get('learning_objectives') or [],
        'competencies': t.get('target_skills') or [],
        'kpis': kpis,
        'stages': stages,
        'stakeholders': t.get('personas') or [],
        'events': t.get('random_events') or [],
        'endings': t.get('endings') or [],
        'scoring': {'max': t.get('max_score'), 'passing': t.get('passing_score')},
        'debrief_plan': {'todo': 'to be written by the convert pipeline (A4 step 3)'},
        'gaps': [g for g, ok in (('no phases', stages), ('no kpis', kpis), ('no arabic', language(t) == 'en+ar'),
                                 ('no endings', t.get('endings'))) if not ok],
    }


def template_to_dict(tpl, plays=0, completions=0, with_phases=True):
    """Plain dict from a SimulationTemplate row. Reads only."""
    d = {f: getattr(tpl, f) for f in (
        'id', 'title', 'title_ar', 'slug', 'description', 'description_ar', 'difficulty',
        'experience_type', 'interface_type', 'simulation_mode', 'learning_objectives', 'target_skills',
        'scenario_context', 'learner_role', 'resources_config', 'personas', 'endings', 'random_events',
        'max_score', 'passing_score', 'engine_version', 'is_active', 'completion_count', 'average_score')}
    d['domain'] = tpl.domain.slug if tpl.domain_id else ''
    d['specialization'] = tpl.specialization.slug if tpl.specialization_id else ''
    d['plays'] = plays
    d['completions'] = completions
    if with_phases:
        d['phases'] = [{f: getattr(p, f) for f in (
            'phase_id', 'title', 'title_ar', 'narrative_prompt', 'narrative_prompt_ar', 'static_narrative',
            'static_narrative_ar', 'input_mode', 'available_actions', 'evaluation_criteria', 'transitions',
            'is_terminal', 'max_phase_score', 'order')} for p in tpl.phases.all()]
    return d


def inventory_row(t):
    c = classify(t)
    return {
        'id': t.get('id'), 'slug': t.get('slug'), 'title': t.get('title'),
        'type': t.get('simulation_mode') or 'guided', 'domain': t.get('domain', ''),
        'difficulty': t.get('difficulty'), 'language': language(t), 'engine': engine_label(t),
        'active': bool(t.get('is_active', True)), 'phases': len(t.get('phases') or []),
        'plays': t.get('plays', 0), 'completions': t.get('completions', 0),
        'avg_score': t.get('average_score'),
        'target_kind': c['kind'], 'confidence': c['confidence'], 'reason': c['reason'],
    }
