"""Background job for the people import commit (rq "default" queue, same pattern as payments/jobs.py)."""
from django_rq import job

from .service import run_commit_batch


@job("default")
def run_commit(batch_id):
    """Commit one batch. Returns the batch status, or None if there was nothing to do."""
    batch = run_commit_batch(batch_id)
    return batch.status if batch else None
