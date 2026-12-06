"""Legacy (v1) guided template -> v2 narrative layer. Read-only.

to_narrative_layer(template) reads a SimulationTemplate and its phases and
returns a plain dict. It never saves, never changes the template, and never
touches sessions. Bad or missing fields give empty values, not errors.

layer = {
    'schema_version': 2,
    'source': 'legacy_v1',
    'template_id', 'slug', 'title': {'en', 'ar'}, 'description': {'en', 'ar'},
    'scenario': {'en', 'ar'},
    'start': phase_id or None,
    'phases': [{
        'id', 'order', 'title': {'en', 'ar'}, 'narrative': {'en', 'ar'},
        'input_mode', 'terminal': bool, 'persona_id',
        'choices': [{'id', 'label': {'en', 'ar'}, 'description', 'next'}],
        'default_next': phase_id or None,
    }],
}

shortcut: only guided templates convert; dynamic ones raise ValueError.
Open-ended scoring criteria are not carried over (narrative layer only).
"""

SCHEMA_VERSION = 2
SOURCE = 'legacy_v1'


def _text(value):
    return value if isinstance(value, str) else ''


def _pair(en, ar):
    return {'en': _text(en), 'ar': _text(ar)}


def _scenario(ctx):
    if isinstance(ctx, dict):
        return _pair(ctx.get('en'), ctx.get('ar'))
    return _pair(ctx, '')


def _choices(actions, transitions):
    out = []
    if not isinstance(actions, list):
        return out
    for item in actions:
        if not isinstance(item, dict) or not item.get('id'):
            continue
        aid = str(item['id'])
        nxt = transitions.get(aid, transitions.get('default'))
        out.append({
            'id': aid,
            'label': _pair(item.get('label'), item.get('label_ar')),
            'description': _text(item.get('description')),
            'next': nxt if isinstance(nxt, str) and nxt else None,
        })
    return out


def _phase(phase):
    transitions = phase.transitions if isinstance(phase.transitions, dict) else {}
    default_next = transitions.get('default')
    return {
        'id': phase.phase_id,
        'order': phase.order,
        'title': _pair(phase.title, phase.title_ar),
        # static text only; AI prompts are not narrative and stay in v1
        'narrative': _pair(phase.static_narrative, phase.static_narrative_ar),
        'input_mode': phase.input_mode,
        'terminal': bool(phase.is_terminal),
        'persona_id': phase.active_persona_id or None,
        'choices': _choices(phase.available_actions, transitions),
        'default_next': default_next if isinstance(default_next, str) and default_next else None,
    }


def to_narrative_layer(template):
    if template.simulation_mode != 'guided':
        raise ValueError('only guided templates can be converted')
    # same order the legacy start endpoint uses (Meta.ordering = order)
    phases = [_phase(p) for p in template.phases.all()]
    return {
        'schema_version': SCHEMA_VERSION,
        'source': SOURCE,
        'template_id': template.pk,
        'slug': template.slug,
        'title': _pair(template.title, template.title_ar),
        'description': _pair(template.description, template.description_ar),
        'scenario': _scenario(template.scenario_context),
        'start': phases[0]['id'] if phases else None,
        'phases': phases,
    }
