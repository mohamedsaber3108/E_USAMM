"""P05 T3: the briefing a learner reads before a v2 scenario (ADR-P05-001).

Only published presentation rows are used; a draft is never returned.
The seed is part of a session, so it is shown only for a started session of the caller.
"""
from ..models_experience import ScenarioPresentation

LOCALES = ('en', 'ar')


def pick_language(request):
    """?lang=en|ar first, then the first supported tag in Accept-Language, else 'en'."""
    lang = (request.query_params.get('lang') or '').lower()
    if lang in LOCALES:
        return lang
    header = request.META.get('HTTP_ACCEPT_LANGUAGE', '')
    for part in header.split(','):
        tag = part.split(';')[0].strip().lower()[:2]
        if tag in LOCALES:
            return tag
    return 'en'


def build_briefing(scenario, lang, session=None):
    """Briefing payload, or None when nothing is published for the scenario.

    Falls back to the other language when the asked one is not published.
    """
    other = 'ar' if lang == 'en' else 'en'
    row = ScenarioPresentation.get_published(scenario, lang)
    used = lang
    if row is None:
        row = ScenarioPresentation.get_published(scenario, other)
        used = other
    if row is None:
        return None
    data = {
        'scenario': scenario,
        'language': used,
        'requested_language': lang,
        'fallback': used != lang,
        'briefing': {k: row.briefing.get(k) for k in ScenarioPresentation.BRIEFING_KEYS
                     if k in row.briefing},
        'is_tutorial': row.is_tutorial,
        'difficulty_labels': row.difficulty_labels,
        'session_id': None,
    }
    if session is not None:
        data['session_id'] = session.pk
        data['seed'] = session.seed
    return data
