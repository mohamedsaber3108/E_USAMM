"""Learner-safe view of SimulationPhase.available_actions.

Each action is a dict stored as JSON. Server-only keys (hidden_consequences,
expected_output, score, is_best, consequence, effects ...) must not reach a
learner, because they reveal the best choice. We use an allow-list, so any
new key is private until someone adds it here.
"""

PUBLIC_ACTION_KEYS = (
    'id', 'label', 'label_ar', 'description', 'description_ar',
    'cost', 'icon', 'type',
    # Non-choice input modes (code, conversation) read these in the UI.
    'language', 'starter_code', 'npc_name',
)


def public_actions(actions):
    """Return actions with only allow-listed keys. Bad shapes give []."""
    if not isinstance(actions, list):
        return []
    return [
        {k: a[k] for k in PUBLIC_ACTION_KEYS if k in a}
        for a in actions
        if isinstance(a, dict)
    ]
