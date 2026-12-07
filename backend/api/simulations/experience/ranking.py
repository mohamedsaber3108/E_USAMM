"""P05 T14: run ranking per (scenario, seed, difficulty, definition version).

Boards never mix seeds, difficulties or definition versions (the board shows the newest
version that has rows for that seed and difficulty). Only the best run of a user counts.
Opted-out learners (profile.leaderboard_opt_out) are not shown to anyone else.
Runs made by rewinding another run (parent_session set) are not ranked, so a learner
cannot retry from the best point of a seed.
shortcut: the board ranks the top BOARD_LIMIT rows of one seed, enough for a daily seed;
use a window query when one seed gets more players than that.
"""
from api.gamification.leaderboard_privacy import display_name, is_staff_viewer, request_language

from .. import flags
from ..models_experience import SimulationRunRank

DIFFICULTIES = ('easy', 'standard', 'hard')
DEFAULT_DIFFICULTY = 'standard'
BOARD_LIMIT = 1000
TOP = 10
NEIGHBOURS = 5


def known_scenarios():
    from ..views_v2 import SCENARIOS
    return SCENARIOS


def difficulty_of(session):
    d = (session.resources_state or {}).get('difficulty')
    return d if d in DIFFICULTIES else DEFAULT_DIFFICULTY


def composite_of(assessment):
    means = [c.get('mean', 0.0) for c in (assessment.competencies or {}).values()]
    return round(sum(means) / len(means), 4) if means else 0.0


def record_run(session, spec, assessment, scenario):
    """Keep the best composite for this user and seed. Returns the row, or None when not ranked."""
    if not flags.daily_enabled() or session.seed is None or session.parent_session_id is not None:
        return None
    score = composite_of(assessment)
    row, created = SimulationRunRank.objects.get_or_create(
        user=session.user, scenario=scenario, seed=session.seed, difficulty=difficulty_of(session),
        definition_version=int(spec['definition'].get('version', 1)),
        defaults={'composite': score, 'run': session})
    if not created and score > row.composite:
        row.composite, row.run = score, session
        row.save(update_fields=['composite', 'run'])
    return row


def board(request, scenario, seed, difficulty):
    base = SimulationRunRank.objects.filter(scenario=scenario, seed=seed, difficulty=difficulty)
    newest = base.order_by('-definition_version').values_list('definition_version', flat=True).first()
    me = request.user
    mine = base.filter(user=me, definition_version=newest).first() if newest is not None else None
    out = {'scenario': scenario, 'seed': seed, 'difficulty': difficulty, 'rows': [],
           'me': {'composite': mine.composite} if mine else None}
    if newest is None:
        return out
    rows = list(base.filter(definition_version=newest)
                .exclude(user__profile__leaderboard_opt_out=True)
                .select_related('user').order_by('-composite', 'created_at', 'pk')[:BOARD_LIMIT])
    lang, staff = request_language(request), is_staff_viewer(request)
    mine_at = next((i for i, r in enumerate(rows) if r.user_id == me.pk), None)
    keep = set(range(min(TOP, len(rows))))
    if mine_at is not None:
        keep |= set(range(max(0, mine_at - NEIGHBOURS), min(len(rows), mine_at + NEIGHBOURS + 1)))
        out['me']['rank'] = mine_at + 1
    out['rows'] = [{'rank': i + 1, 'name': display_name(rows[i].user, i + 1, lang),
                    'composite': rows[i].composite, 'is_self': rows[i].user_id == me.pk,
                    'user_id': rows[i].user_id if staff else None}
                   for i in sorted(keep)]
    return out
