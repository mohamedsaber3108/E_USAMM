"""B1b rq job: make the deck draft for one builder session (rq "default" queue, same pattern as people/jobs.py)."""
from django_rq import job


@job("default")
def run_session(job_id, user_id):
    """Run one session job. The run guard in builder_sessions makes a second run a no-op. Returns the status or None."""
    from .builder_sessions import run_session_job

    return run_session_job(job_id, user_id)
