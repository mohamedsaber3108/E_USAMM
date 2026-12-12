"""P25-A5-T3 publish gate: a scenario spec with a failing playtest report cannot be published.

check_spec(spec) runs the offline bot playtest (engine/kinds/playtest.py) and returns its report.
enforce(spec_row) raises PublishGateError when the report has issues.
ScenarioSpec.save calls enforce_on_save, which does nothing unless SIM_PUBLISH_GATE_ENABLED is exactly True.

shortcut: QuerySet.update() and bulk_create skip save(), so they bypass the gate. Use the
publish_gate_check command or save() to publish. Specs with no 'kind' (v2 engine specs) are
not playtestable and pass through; move them to a kind before relying on the gate for them.
"""
from django.conf import settings

from .engine.kinds.playtest import playtest

DEFAULT_RUNS = 1000  # O16: 200 seeds in CI, 1,000 before publish


class PublishGateError(Exception):
    def __init__(self, report):
        self.report = report
        super().__init__('publish refused by playtest: ' + '; '.join(report.get('issues', [])))


def gate_enabled():
    return getattr(settings, 'SIM_PUBLISH_GATE_ENABLED', False) is True


def check_spec(spec, runs=None, seed=0):
    """Playtest a spec. Returns the playtest report, or None when the spec has no kind."""
    if not isinstance(spec, dict) or not spec.get('kind'):
        return None
    if runs is None:
        runs = getattr(settings, 'SIM_PUBLISH_GATE_RUNS', DEFAULT_RUNS)
    return playtest(spec, runs=runs, seed=seed)


def enforce(spec, runs=None, seed=0):
    """Return the report; raise PublishGateError if it has issues."""
    report = check_spec(spec, runs=runs, seed=seed)
    if report is not None and not report['ok']:
        raise PublishGateError(report)
    return report


def enforce_on_save(row):
    """Called before a ScenarioSpec is saved. Gates only a move into 'published'."""
    if not gate_enabled() or row.status != row.PUBLISHED:
        return
    if row.pk and type(row).objects.filter(pk=row.pk, status=row.PUBLISHED, checksum=row.checksum).exists():
        return  # already published and unchanged
    enforce(row.spec)
