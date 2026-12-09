"""Kind `workspace` (P25-A1): the learner writes an artefact (an email, a SQL query, an ad) and a rubric grades it.

The P14/P20 graders are not in the code base yet, so this kind has its own small, fixed,
deterministic rubric checks. A later PR can add a check type that calls the P14 grader;
the model and the score stay the same. No LLM is called here: the LLM may write the
feedback text around the per-criterion numbers and never sets them.

spec = {'kind': 'workspace',
        'params': {'max_submissions': 1..10 (3), 'review_noise': 0..0.1 (0.02)},
        'fields': {name: {'max_chars': 1..5000 (2000)}}                     1 to 6 fields
        'rubric': {id: {'weight': >0..100, 'field': name,
                        'check': {'type': 'keywords', 'words': [text, ...], 'min': 1..len(words)}
                               | {'type': 'length', 'min_words': 0..5000, 'max_words': 1..5000}}}}   1 to 12 criteria

Action: {'artifact': {field: text}} submits a draft (a missing field counts as empty text), or
{'finish': true} ends the run after at least one draft. The run also ends at max_submissions.
Checks: `keywords` = share of the needed words found in the field (case-insensitive, capped at 1);
`length` = 1 inside the word range, falling off in a straight line to 0 at half the minimum or
twice the maximum. A draft scores the weighted mean of the checks, times 100, plus a small seeded
reviewer jitter of +-review_noise*100 points (stream 'review', one draw per draft).
Score 0..100: the best draft.
"""
from ..core.rng import RngStreams
from ..core.world import WorldConfigError
from ._common import check_params, clamp, clean_actions, dump_rng, load_rng, num, public_state

KIND = 'workspace'
_BOUNDS = {'max_submissions': (1, 10), 'review_noise': (0, 0.1)}
_DEFAULTS = {'max_submissions': 3, 'review_noise': 0.02}
_MAX_FIELDS, _MAX_CRITERIA, _MAX_WORDS = 6, 12, 20
_STREAMS = ('review',)


def _check_check(label, check, errors):
    if not isinstance(check, dict) or check.get('type') not in ('keywords', 'length'):
        errors.append(f'{label}.check.type must be keywords or length')
        return
    if check['type'] == 'keywords':
        words = check.get('words')
        if (set(check) != {'type', 'words', 'min'} or not isinstance(words, list)
                or not 1 <= len(words) <= _MAX_WORDS
                or any(not isinstance(w, str) or not 1 <= len(w) <= 50 for w in words)):
            errors.append(f'{label}.check needs words (1 to {_MAX_WORDS} short texts) and min')
        elif not (isinstance(check['min'], int) and not isinstance(check['min'], bool)
                  and 1 <= check['min'] <= len(words)):
            errors.append(f'{label}.check.min must be a whole number from 1 to the number of words')
    else:
        lo, hi = check.get('min_words'), check.get('max_words')
        if (set(check) != {'type', 'min_words', 'max_words'} or not (num(lo) and 0 <= lo <= 5000)
                or not (num(hi) and 1 <= hi <= 5000) or lo > hi):
            errors.append(f'{label}.check needs min_words 0..5000 and max_words 1..5000, min not above max')


def validate_spec(spec):
    errors = check_params(spec.get('params', {}), _BOUNDS, _DEFAULTS)
    fields = spec.get('fields')
    if not isinstance(fields, dict) or not 1 <= len(fields) <= _MAX_FIELDS:
        return errors + [f'fields must be an object with 1 to {_MAX_FIELDS} entries']
    for name, f in fields.items():
        if not isinstance(name, str) or not isinstance(f, dict) or set(f) - {'max_chars'}:
            errors.append(f'fields.{str(name)[:50]} needs a text name and only max_chars')
        elif 'max_chars' in f and not (isinstance(f['max_chars'], int) and not isinstance(f['max_chars'], bool)
                                        and 1 <= f['max_chars'] <= 5000):
            errors.append(f'fields.{name}.max_chars must be a whole number from 1 to 5000')
    rubric = spec.get('rubric')
    if not isinstance(rubric, dict) or not 1 <= len(rubric) <= _MAX_CRITERIA:
        return errors + [f'rubric must be an object with 1 to {_MAX_CRITERIA} entries']
    for cid, c in rubric.items():
        label = f'rubric.{str(cid)[:50]}'
        if not isinstance(cid, str) or not isinstance(c, dict) or set(c) != {'weight', 'field', 'check'}:
            errors.append(f'{label} needs a text id and keys weight, field, check')
            continue
        if not (num(c['weight']) and 0 < c['weight'] <= 100):
            errors.append(f'{label}.weight must be a number above 0, up to 100')
        if c['field'] not in fields:
            errors.append(f'{label}.field must be one of the fields')
        _check_check(label, c['check'], errors)
    return errors


def _check_value(check, text):
    """0..1 for one check on one text."""
    if check['type'] == 'keywords':
        low = text.lower()
        found = sum(1 for w in set(check['words']) if w.lower() in low)
        return min(1.0, found / check['min'])
    n = len(text.split())
    lo, hi = check['min_words'], check['max_words']
    if lo <= n <= hi:
        return 1.0
    if n < lo:
        return clamp((n - lo / 2) / (lo / 2), 0.0, 1.0) if lo > 0 else 1.0
    return clamp((2 * hi - n) / hi, 0.0, 1.0)


class WorkspaceWorld:
    def __init__(self, spec, seed, session_id=None):
        errors = validate_spec(spec)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        self.p = {**_DEFAULTS, **spec.get('params', {})}
        self.fields = {k: int(v.get('max_chars', 2000)) for k, v in sorted(spec['fields'].items())}
        self.rubric = {k: {'weight': float(v['weight']), 'field': v['field'], 'check': dict(v['check'])}
                       for k, v in sorted(spec['rubric'].items())}
        self.rng = RngStreams(seed, session_id=session_id)
        self.tick = 0
        self.scores = []  # one score per draft
        self.finished = False

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec, seed, session_id=session_id)

    @property
    def done(self):
        return self.finished or self.tick >= int(self.p['max_submissions'])

    def grade(self, artifact):
        """Per-criterion 0..1 values for a draft (no jitter, no state change)."""
        return {cid: _check_value(c['check'], artifact.get(c['field'], '')) for cid, c in self.rubric.items()}

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        a = clean_actions(actions)
        if a.get('finish') is True and 'artifact' not in a:
            if not self.scores:
                raise WorldConfigError('submit a draft before finishing')
            self.finished = True
            return public_state(self.snapshot_state())
        art = a.get('artifact')
        if not isinstance(art, dict):
            raise WorldConfigError('artifact must be an object of field texts')
        clean = {}
        for k, v in art.items():
            if k not in self.fields or not isinstance(v, str) or len(v) > self.fields[k]:
                raise WorldConfigError(f'field {str(k)[:50]} is unknown, not text, or too long')
            clean[k] = v
        self.tick += 1
        values = self.grade(clean)
        total = sum(c['weight'] for c in self.rubric.values())
        raw = 100.0 * sum(self.rubric[c]['weight'] * v for c, v in values.items()) / total
        jitter = self.rng.stream('review').uniform(-1.0, 1.0) * self.p['review_noise'] * 100.0
        self.scores.append(round(clamp(raw + jitter, 0.0, 100.0), 4))
        return {**public_state(self.snapshot_state()), 'criteria': {c: round(v, 4) for c, v in values.items()}}

    def snapshot_state(self):
        """Plain JSON. '_engine' holds the RNG positions for restore_state."""
        return {'tick': self.tick, 'drafts': len(self.scores), 'best': max(self.scores, default=0.0),
                'finished': self.finished,
                '_engine': {'scores': list(self.scores), 'rng': dump_rng(self.rng, _STREAMS)}}

    def restore_state(self, snap):
        extra = snap['_engine']
        self.tick, self.finished = snap['tick'], snap['finished']
        self.scores = [float(x) for x in extra['scores']]
        load_rng(self.rng, extra['rng'])

    def score(self):
        return round(max(self.scores, default=0.0), 4)
