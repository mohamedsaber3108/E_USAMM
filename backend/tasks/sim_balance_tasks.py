"""Balance job for engine v2 definitions (P04 T9). Runs as an rq job.

The result goes into SimulationTemplate.scenario_context['balance'] (an existing
JSON field, so no migration):
  {'status': 'done' | 'failed', 'gate': {...}, 'report': {...}, 'error': str, 'at': iso time}

This job never publishes. It never sets is_active, so a definition that was a
draft stays a draft whether the gate passes, fails, or the job crashes. A crash
stores status 'failed' with the error class name only (no message, no trace).

In tests call run_balance_job() directly with a small `rollouts`: it runs in the
calling process and needs no Redis.
"""
import logging

from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

JOB_TIMEOUT = 1800


def _store(template_id, payload):
    from api.simulations.models import SimulationTemplate

    with transaction.atomic():
        template = SimulationTemplate.objects.select_for_update().filter(pk=template_id, engine_version=2).first()
        if template is None:  # missing or legacy: nothing to store, never touch it
            return
        context = template.scenario_context if isinstance(template.scenario_context, dict) else {}
        context['balance'] = dict(payload, at=timezone.now().isoformat())
        template.scenario_context = context
        template.save(update_fields=['scenario_context', 'updated_at'])


def run_balance_job(template_id: int, rollouts: int = 500, base_seed: int = 1000):
    """Run the rollouts for a v2 template and store the report. Return {'ok', 'passed'?}."""
    from api.simulations.engine.analysis.balance import analyse
    from api.simulations.models import SimulationTemplate
    from api.simulations.views_v2 import load_spec

    try:
        template = SimulationTemplate.objects.get(pk=template_id, engine_version=2)
        scenario = template.slug.removeprefix('v2-').replace('-', '_')
        report = analyse(load_spec(scenario), rollouts=rollouts, base_seed=base_seed)
        _store(template_id, {'status': 'done', 'gate': report['gate'], 'report': report})
        return {'ok': True, 'passed': report['gate']['passed']}
    except Exception as exc:  # the job must not leave a half result; record and return
        logger.exception('balance job failed for template %s', template_id)
        try:
            _store(template_id, {'status': 'failed', 'gate': {'passed': False}, 'error': type(exc).__name__})
        except Exception:
            logger.exception('could not store the failure for template %s', template_id)
        return {'ok': False, 'error': type(exc).__name__}


def enqueue_balance_job(template_id: int, rollouts: int = 500, base_seed: int = 1000):
    """Put the job on the default rq queue."""
    import django_rq

    return django_rq.get_queue('default').enqueue(
        run_balance_job, template_id, rollouts, base_seed, job_timeout=JOB_TIMEOUT)
