"""Scenario list seam for the P05 learner experience (T1).

The UI reads scenarios through list_v2_scenarios() so it never hard-codes names.
Source is the P04 allow-list (views_v2.SCENARIOS); no id or path comes from a request.
"""

# shortcut: no presentation store yet (P05 T2 adds ScenarioPresentation); until then
# every title is the definition title. T2 replaces this with a published-record lookup.
_PRESENTATION_TITLES = {}


def list_v2_scenarios():
    """Return [{'id', 'title', 'ticks'}] for every allow-listed v2 scenario, sorted by id."""
    from ..views_v2 import SCENARIOS, _total_ticks, load_spec  # lazy: views_v2 imports this package

    out = []
    for scenario_id in sorted(SCENARIOS):
        spec = load_spec(scenario_id)
        title = _PRESENTATION_TITLES.get(scenario_id) or spec['definition'].get('title') or scenario_id
        out.append({'id': scenario_id, 'title': title, 'ticks': _total_ticks(spec)})
    return out
