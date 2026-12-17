"""H5: teaching note and class dashboard for an instructor-led run. No AI, no network.

The teaching note is built from the scenario file, so it is the same every time.
The dashboard counts only. Learners are "Learner 1", "Learner 2": no name, email or id.
"""
import secrets

from ..engine.kinds.stakeholder_roleplay import APPROACHES
from ..models_rounds import SimulationRound
from . import stakeholder_run as sr

MAX_MEMBERS = 200
MAX_OPEN_RUNS = 20
_CODE_CHARS = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
BUCKETS = (('0-39', 0, 40), ('40-69', 40, 70), ('70-100', 70, 101))

_TEXT = {
    'en': {
        'objectives': ['Plan who to talk to first and why.',
                       'Match the approach to each person instead of pressing everyone the same way.',
                       'Say what you would change after the practice round.'],
        'questions': ['Which person did you talk to first, and why?',
                      'Which approach cost you trust? What did you do next?',
                      'What changed between the practice round and the scored round?',
                      'What would you do differently with a week more?'],
        'strategies': {'pressure': 'Pressure is quick but costs trust and score.'},
        'timing': 'Brief 10 min. Play {play} min. Class debrief 15 min.',
    },
    'ar': {
        'objectives': ['خطط لمن تتحدث معه أولا ولماذا.',
                       'اختر الأسلوب المناسب لكل شخص بدل الضغط على الجميع بنفس الطريقة.',
                       'اذكر ما ستغيره بعد جولة التدريب.'],
        'questions': ['مع من تحدثت أولا، ولماذا؟',
                      'أي أسلوب كلفك الثقة؟ وماذا فعلت بعد ذلك؟',
                      'ما الذي تغير بين جولة التدريب والجولة المحسوبة؟',
                      'ماذا ستفعل بشكل مختلف لو توفر لك أسبوع إضافي؟'],
        'strategies': {'pressure': 'الضغط سريع لكنه يكلف الثقة والدرجة.'},
        'timing': 'تمهيد 10 دقائق. اللعب {play} دقيقة. نقاش الصف 15 دقيقة.',
    },
}


def teaching_note(scenario, lang):
    """Educator-only note: objectives, timing, debrief questions, common strategies."""
    data = sr.load_scenario(scenario)
    pres = data['presentation'][lang]
    text = _TEXT[lang]
    rounds = sr.total_rounds(data)
    play = rounds * (data['spec']['params']['max_turns'] * 2)  # shortcut: 2 min a turn, tune with real class data
    return {
        'scenario': scenario, 'title': pres['title'], 'summary': pres['intro'],
        'objectives': text['objectives'],
        'timing': text['timing'].format(play=play),
        'rounds': {'practice': data['rounds']['practice'], 'scored': data['rounds']['scored']},
        'people': [{'name': s['name'], 'role': s['role']} for s in pres['stakeholders'].values()],
        'debrief_questions': text['questions'],
        'common_strategies': [{'approach': a, 'note': text['strategies'].get(a, '')} for a in APPROACHES],
    }


def new_join_code():
    from ..models_instructor import InstructorRun
    for _ in range(10):
        code = ''.join(secrets.choice(_CODE_CHARS) for _ in range(8))
        if not InstructorRun.objects.filter(join_code=code).exists():
            return code
    raise RuntimeError('could not make a join code')


def _bucket(score):
    for name, lo, hi in BUCKETS:
        if lo <= score < hi:
            return name
    return BUCKETS[-1][0]


def dashboard(run):
    members = list(run.members.all())
    by_session = {m.session_id: i + 1 for i, m in enumerate(members)}
    joined = {m.session_id: m.joined_at for m in members}
    rounds = SimulationRound.objects.filter(session_id__in=list(by_session))
    best, closed, strategies = {}, {}, {}
    for r in rounds:
        if r.created_at < joined[r.session_id]:
            continue  # H5b: played before the learner joined this run, so it does not count
        if r.status == 'closed':
            closed[r.session_id] = closed.get(r.session_id, 0) + 1
        if r.kind == 'scored' and r.status == 'closed' and r.score is not None:
            best[r.session_id] = max(best.get(r.session_id, 0), r.score)
        if r.kind == 'scored':
            for a in r.actions:
                strategies[a.get('approach')] = strategies.get(a.get('approach'), 0) + 1
    dist = {name: 0 for name, _, _ in BUCKETS}
    for score in best.values():
        dist[_bucket(score)] += 1
    return {
        'run_id': run.pk, 'scenario': run.scenario, 'status': run.status,
        'round_number': run.round_number, 'round_state': run.round_state,
        'members': len(members), 'with_scored_result': len(best),
        'score_distribution': dist,
        'strategy_counts': {a: strategies.get(a, 0) for a in APPROACHES},
        # member_id is the row id of the membership (not the user id); used only to remove a member.
        'learners': [{'label': f'Learner {n}', 'member_id': mid, 'closed_rounds': closed.get(sid, 0),
                      'best_score': round(best[sid], 1) if sid in best else None}
                     for (sid, n), mid in zip(by_session.items(), [m.pk for m in members])],
    }
