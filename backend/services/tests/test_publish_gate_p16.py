"""P16 T1+T2: human review gate (GenerationAudit) and 35-card floor."""

from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.utils import timezone

from api.courses.models import Card, Course, CourseCategory, Domain
from api.knowledge.models import GenerationAudit, QualityStandard
from services.quality_assurance_service import get_quality_assurance_service

User = get_user_model()

PEER_MSG = "requires peer review"
CARDS_MSG = "cards required"


class PublishGateP16Test(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="gate@example.com", password="x")
        self.reviewer = User.objects.create_user(email="rev@example.com", password="x")
        self.qa = get_quality_assurance_service()
        self.n = 0

    def _course(self, cards, min_cards=20, peer=False):
        self.n += 1
        domain = Domain.objects.create(name=f"D{self.n}", slug=f"d{self.n}", icon="x")
        cat = CourseCategory.objects.create(name=f"C{self.n}", slug=f"c{self.n}", domain=domain)
        QualityStandard.objects.create(
            domain=domain, min_sources_per_course=0, min_sources_per_card=0,
            min_quality_score=0, min_cards_per_course=min_cards,
            min_learning_outcomes=1, require_peer_review=peer,
            max_ai_temperature=0.5,
            card_distribution={"knowledge": 100},
        )
        course = Course.objects.create(
            title="T", title_ar="ت", slug=f"gate-{self.n}", description="d",
            description_ar="و", category=cat, difficulty="intermediate",
            duration_hours=1, instructor=self.user,
        )
        for i in range(cards):
            Card.objects.create(
                course=course, card_id=f"k{i}", card_type="knowledge", title=f"c{i}",
                title_ar=f"ب{i}", content="c", content_ar="م", points=1, order=i,
            )
        return course

    def _audit(self, course, status="approved", reviewer=True, age_minutes=0):
        audit = GenerationAudit.objects.create(
            content_type=ContentType.objects.get_for_model(course),
            object_id=course.pk, model_id="m", status=status,
            reviewed_by=self.reviewer if reviewer else None,
        )
        if age_minutes:
            GenerationAudit.objects.filter(pk=audit.pk).update(
                created_at=timezone.now() - timedelta(minutes=age_minutes)
            )
        return audit

    def _issues(self, course):
        return " ".join(self.qa.validate_for_publishing(course)["blocking_issues"])

    # --- review gate ---
    def test_approved_audit_with_reviewer_passes(self):
        course = self._course(35, peer=True)
        self._audit(course)
        self.assertNotIn(PEER_MSG, self._issues(course))

    def test_no_audit_fails(self):
        self.assertIn(PEER_MSG, self._issues(self._course(35, peer=True)))

    def test_pending_rejected_auto_approved_fail(self):
        for status in ("pending", "rejected", "auto_approved"):
            course = self._course(35, peer=True)
            self._audit(course, status=status)
            self.assertIn(PEER_MSG, self._issues(course), status)

    def test_approved_without_reviewer_fails(self):
        course = self._course(35, peer=True)
        self._audit(course, reviewer=False)
        self.assertIn(PEER_MSG, self._issues(course))

    def test_only_latest_audit_counts(self):
        course = self._course(35, peer=True)
        self._audit(course, status="approved", age_minutes=10)
        self._audit(course, status="rejected")
        self.assertIn(PEER_MSG, self._issues(course))
        course2 = self._course(35, peer=True)
        self._audit(course2, status="rejected", age_minutes=10)
        self._audit(course2, status="approved")
        self.assertNotIn(PEER_MSG, self._issues(course2))

    def test_audit_of_other_course_does_not_count(self):
        a = self._course(35, peer=True)
        b = self._course(35, peer=True)
        self._audit(a)
        self.assertIn(PEER_MSG, self._issues(b))

    def test_legacy_is_peer_reviewed_attribute_accepted(self):
        course = self._course(35, peer=True)
        course.is_peer_reviewed = True  # field does not exist today
        self.assertNotIn(PEER_MSG, self._issues(course))

    def test_not_required_domain_ignores_audit(self):
        self.assertNotIn(PEER_MSG, self._issues(self._course(35, peer=False)))

    # --- card floor ---
    def test_standard_20_with_30_cards_blocked(self):
        self.assertIn("Minimum 35 cards required (current: 30)", self._issues(self._course(30, 20)))

    def test_34_blocked_35_and_50_pass(self):
        self.assertIn(CARDS_MSG, self._issues(self._course(34, 20)))
        self.assertNotIn(CARDS_MSG, self._issues(self._course(35, 20)))
        self.assertNotIn(CARDS_MSG, self._issues(self._course(50, 20)))

    def test_standard_above_floor_still_wins(self):
        self.assertIn("Minimum 40 cards required", self._issues(self._course(37, 40)))
        self.assertNotIn(CARDS_MSG, self._issues(self._course(40, 40)))

    def test_inactive_cards_not_counted(self):
        course = self._course(35, 20)
        Card.objects.filter(course=course, card_id="k0").update(is_active=False)
        self.assertIn("(current: 34)", self._issues(course))
