"""P27-04a: print old vs hint-weighted p_mastery per concept, and how many mastered decisions would flip.

Read only. Judges read this before HINT_WEIGHTS_MODE=live is allowed. No learner ids are printed:
rows are per concept, with counts and averages.

Module checks: pass or fail uses the check's own score total against its threshold
(views_mastery_check.py), not p_mastery, so hint weights cannot flip it. Which items a check picks and the
weakest concept read p_mastery (services/mastery_check.py); that effect is NOT simulated here. The command
counts concept "mastered" decisions that would flip.
"""

from django.core.management.base import BaseCommand

from api.learning.models import ConceptMasteryShadow
from services import concept_mastery


class Command(BaseCommand):
    help = "Report hint-weighted vs real concept mastery from the shadow table (read only)."

    def handle(self, *args, **options):
        cfg = concept_mastery.config()
        threshold, min_n = cfg["CONCEPT_MASTERY_THRESHOLD"], cfg["CONCEPT_MASTERY_MIN_ATTEMPTS"]
        per_concept, flips, rows = {}, 0, 0
        for row in ConceptMasteryShadow.objects.all().iterator():
            rows += 1
            old_m = row.p_mastery_old >= threshold and row.n >= min_n
            new_m = row.p_mastery_weighted >= threshold and row.n >= min_n
            flips += old_m != new_m
            agg = per_concept.setdefault(row.concept_id, [0, 0.0, 0.0])
            agg[0] += 1
            agg[1] += row.p_mastery_old
            agg[2] += row.p_mastery_weighted
        self.stdout.write("concept_id  learners  avg_p_old  avg_p_weighted  avg_delta")
        for concept_id in sorted(per_concept):
            n, old, new = per_concept[concept_id]
            self.stdout.write(
                f"{concept_id:<11} {n:<9} {old / n:<10.3f} {new / n:<15.3f} {(new - old) / n:+.3f}"
            )
        self.stdout.write(f"shadow_rows: {rows}")
        self.stdout.write(f"concept_mastered_decisions_that_would_flip: {flips}")
        self.stdout.write(
            "module_check_pass_fail_that_would_flip: null (not computed: needs 04b); "
            "pass uses the check's own score, not p_mastery; item choice and the weakest-concept pick "
            "read p_mastery and are not simulated here"
        )
