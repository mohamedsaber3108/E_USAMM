"""P05 T7: advisors. They read the state and give advice. They never change a lever.

Cost is fixed by the advisor profile, not by any text: consult_cost = {'ticks': n}
(whole number 0 to MAX_COST_TICKS, default DEFAULT_COST_TICKS). The consult spends
those ticks of game time. Advice is a template by default. AI text is used only
when settings.SIM_V2_ADVISOR_AI_ENABLED is true; on any AI failure the template is used.
"""
import logging

from django.conf import settings

from ..engine.actions.levers import ActionError

logger = logging.getLogger(__name__)

DEFAULT_COST_TICKS = 1
MAX_COST_TICKS = 5
MAX_TEXT = 1200
MAX_VARS_SHOWN = 6

_T = {
    'en': {
        'lead': '{name} says: {view}',
        'state': 'At tick {tick} your numbers are: {values}.',
        'limits': 'Keep in mind: {limits}',
        'bare': '{name} has no written view for this scenario yet.',
    },
    'ar': {
        'lead': '{name} يقول: {view}',
        'state': 'عند الخطوة {tick} أرقامك هي: {values}.',
        'limits': 'تذكّر: {limits}',
        'bare': '{name} ليس لديه رأي مكتوب لهذا السيناريو بعد.',
    },
}


def cost_ticks(profile):
    """Whole ticks this consult costs. A bad profile value is a 400, never a silent default."""
    raw = (profile.consult_cost or {}).get('ticks', DEFAULT_COST_TICKS)
    if isinstance(raw, bool) or not isinstance(raw, int) or not 0 <= raw <= MAX_COST_TICKS:
        raise ActionError(f'advisor cost ticks must be a whole number from 0 to {MAX_COST_TICKS}')
    return raw


def _pick(profile, field, lang):
    return (getattr(profile, f'{field}_{lang}', '') or getattr(profile, f'{field}_en', '') or '').strip()


def template_advice(profile, lang, tick, state):
    t = _T[lang]
    name = _pick(profile, 'name', lang)
    view = _pick(profile, 'viewpoint', lang)
    limits = _pick(profile, 'limits', lang)
    parts = [t['lead'].format(name=name, view=view) if view else t['bare'].format(name=name)]
    shown = ', '.join(f'{k} = {round(v, 2)}' for k, v in sorted(state.items())[:MAX_VARS_SHOWN])
    if shown:
        parts.append(t['state'].format(tick=tick, values=shown))
    if limits:
        parts.append(t['limits'].format(limits=limits))
    return ' '.join(parts)[:MAX_TEXT]


def ai_advice(profile, lang, tick, state, user_id):
    """AI text, or None when the setting is off or anything goes wrong."""
    if not getattr(settings, 'SIM_V2_ADVISOR_AI_ENABLED', False):
        return None
    try:
        from services import ai_budget
        from services.ai_service import TaskType
        from services.simulation_ai_service import get_simulation_ai_service
        system = (f'You are {_pick(profile, "name", "en")}, an advisor in a business simulation. '
                  f'Viewpoint: {_pick(profile, "viewpoint", "en")}. Limits: {_pick(profile, "limits", "en")}. '
                  f'Answer in {"Arabic" if lang == "ar" else "English"} in at most 3 sentences. '
                  'Do not give numbers that are not in the state. Do not tell the learner to change a setting by name.')
        user = f'Tick {tick}. State: {sorted(state.items())[:MAX_VARS_SHOWN * 3]}'
        with ai_budget.for_user(user_id):
            text = get_simulation_ai_service()._call_model(
                TaskType.SIMULATION_HINT, system, user, max_tokens=200)
        text = (text or '').strip()
        return text[:MAX_TEXT] or None
    except Exception:  # any AI failure falls back to the template
        logger.warning('advisor AI failed; template used', exc_info=True)
        return None


def advise(profile, lang, tick, state, user_id):
    """Return (text, source) where source is 'ai' or 'template'."""
    text = ai_advice(profile, lang, tick, state, user_id)
    if text:
        return text, 'ai'
    return template_advice(profile, lang, tick, state), 'template'
