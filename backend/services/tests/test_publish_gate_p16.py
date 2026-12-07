"""P16: reviewer gate (GenerationAudit), card floor settings, approval/version tie."""

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.courses.admin import CourseAdmin
from api.courses.models import (
    Card, Course, CourseCategory, CourseModule, CourseRequest, Domain, Lesson,
)
from api.knowledge.admin import GenerationAuditAdmin
from api.knowledge.models import GenerationAudit, QualityStandard
from services.quality_assurance_service import get_quality_assurance_service

User = get_user_model()

PEER_MSG = "requires peer review"
STALE_MSG = "content changed since it was approved"
CARDS_MSG = "cards required"
FLOOR_WARN = "publishing floor"


def make_reviewer(email="rev@example.com", via="group"):
    user = User.objects.create_user(email=email, password="x", is_staff=True)
    if via == "group":
        group, _ = Group.objects.get_or_create(name=GenerationAudit.REVIEWER_GROUP)
        user.groups.add(group)
    else:
        perm = Permission.objects.get(
            content_type__app_label="knowledge", codename="change_generationaudit"
        )
        user.user_permissions.add(perm)
    return User.objects.get(pk=user.pk)  # drop the permission cache


class PublishGateP16Test(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="gate@example.com", password="x")
        self.reviewer = make_reviewer()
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

    def _audit(self, course, status="approved", reviewer=True, age_minutes=0, fingerprint=True):
        """Create an audit row directly in the DB (bypasses model rules on purpose)."""
        audit = GenerationAudit.objects.create(
            content_type=ContentType.objects.get_for_model(course),
            object_id=course.pk, model_id="m", status="pending",
        )
        fields = {"status": status}
        if reviewer:
            fields["reviewed_by"] = self.reviewer
            fields["reviewed_at"] = timezone.now()
        if age_minutes:
            fields["created_at"] = timezone.now() - timedelta(minutes=age_minutes)
        if fingerprint:
            fp = GenerationAudit.content_fingerprint(course)
            fields["metadata"] = {
                "content_fingerprint": fp,
                "content_fingerprint_sig": GenerationAudit.fingerprint_signature(
                    course.pk, fp["hash"]
                ),
            }
        GenerationAudit.objects.filter(pk=audit.pk).update(**fields)
        return audit

    def _result(self, course):
        return self.qa.validate_for_publishing(course)

    def _issues(self, course):
        return " ".join(self._result(course)["blocking_issues"])

    def _warnings(self, course):
        return " ".join(self._result(course)["warnings"])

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

    def test_is_peer_reviewed_attribute_no_longer_bypasses(self):
        course = self._course(35, peer=True)
        course.is_peer_reviewed = True
        self.assertIn(PEER_MSG, self._issues(course))

    def test_not_required_domain_ignores_audit(self):
        self.assertNotIn(PEER_MSG, self._issues(self._course(35, peer=False)))

    # --- approval tied to the course version ---
    def test_card_edit_after_approval_makes_it_stale(self):
        course = self._course(35, peer=True)
        self._audit(course)
        self.assertNotIn(PEER_MSG, self._issues(course))
        card = course.cards.first()
        card.content = "edited"
        card.save()
        self.assertIn(STALE_MSG, self._issues(course))

    def test_lesson_edit_after_approval_makes_it_stale(self):
        course = self._course(35, peer=True)
        module = CourseModule.objects.create(course=course, title="m", position=1)
        lesson = Lesson.objects.create(module=module, title="l", position=1)
        self._audit(course)
        self.assertNotIn(PEER_MSG, self._issues(course))
        lesson.title = "l2"
        lesson.save()
        self.assertIn(STALE_MSG, self._issues(course))

    def test_edit_before_approval_is_fine_and_new_approval_clears_stale(self):
        course = self._course(35, peer=True)
        self._audit(course)
        card = course.cards.first()
        card.save()
        self.assertIn(STALE_MSG, self._issues(course))
        self._audit(course)  # newer approval after the edit
        self.assertNotIn(PEER_MSG, self._issues(course))

    def test_deactivating_a_card_makes_approval_stale(self):
        course = self._course(36, peer=True)
        self._audit(course)
        card = course.cards.first()
        card.is_active = False
        card.save()
        self.assertIn(STALE_MSG, self._issues(course))

    def _approved_course(self, cards=36):
        course = self._course(cards, peer=True)
        self._audit(course)
        self.assertNotIn(PEER_MSG, self._issues(course))
        return course

    def test_untouched_content_stays_approved(self):
        course = self._approved_course()
        self.assertNotIn(PEER_MSG, self._issues(course))
        self.assertNotIn(PEER_MSG, self._issues(course))

    def test_bulk_queryset_update_makes_it_stale(self):
        # update() skips auto_now, so no timestamp moves; the hash still changes.
        course = self._approved_course()
        Card.objects.filter(course=course).update(content="bulk edit")
        self.assertIn(STALE_MSG, self._issues(course))

    def test_bulk_update_of_one_card_or_of_is_active_makes_it_stale(self):
        course = self._approved_course()
        Card.objects.filter(pk=course.cards.first().pk).update(title="one")
        self.assertIn(STALE_MSG, self._issues(course))
        course2 = self._approved_course()
        Card.objects.filter(course=course2).update(is_active=False)
        self.assertIn(STALE_MSG, self._issues(course2))

    def test_card_delete_makes_it_stale(self):
        course = self._approved_course()
        course.cards.first().delete()
        self.assertIn(STALE_MSG, self._issues(course))

    def test_bulk_card_delete_makes_it_stale(self):
        course = self._approved_course()
        Card.objects.filter(course=course).delete()
        self.assertIn(STALE_MSG, self._issues(course))

    def test_lesson_add_makes_it_stale(self):
        course = self._approved_course()
        module = CourseModule.objects.create(course=course, title="m", position=1)
        self.assertNotIn(STALE_MSG, self._issues(course))  # a module alone is not content
        Lesson.objects.create(module=module, title="new", position=1)
        self.assertIn(STALE_MSG, self._issues(course))

    def test_lesson_delete_and_bulk_update_make_it_stale(self):
        course = self._course(36, peer=True)
        module = CourseModule.objects.create(course=course, title="m", position=1)
        Lesson.objects.create(module=module, title="l1", position=1)
        Lesson.objects.create(module=module, title="l2", position=2)
        self._audit(course)
        self.assertNotIn(PEER_MSG, self._issues(course))
        Lesson.objects.filter(module=module).update(title="bulk")
        self.assertIn(STALE_MSG, self._issues(course))
        self._audit(course)
        self.assertNotIn(PEER_MSG, self._issues(course))
        Lesson.objects.filter(module=module, position=2).delete()
        self.assertIn(STALE_MSG, self._issues(course))

    def test_change_in_another_course_does_not_stale(self):
        course = self._approved_course()
        other = self._course(36, peer=True)
        Card.objects.filter(course=other).update(content="x")
        other.cards.first().delete()
        self.assertNotIn(PEER_MSG, self._issues(course))

    def test_approval_without_fingerprint_is_stale(self):
        course = self._course(36, peer=True)
        self._audit(course, fingerprint=False)
        self.assertIn(STALE_MSG, self._issues(course))

    def test_model_save_stores_fingerprint_and_gate_uses_it(self):
        course = self._course(36, peer=True)
        audit = GenerationAudit(
            content_type=ContentType.objects.get_for_model(course),
            object_id=course.pk, model_id="m", status="approved",
            reviewed_by=self.reviewer, metadata={"keep": 1},
        )
        audit.save()
        saved = GenerationAudit.objects.get(pk=audit.pk).metadata
        self.assertEqual(saved["keep"], 1)
        self.assertEqual(saved["content_fingerprint"]["cards"], 36)
        self.assertEqual(saved["content_fingerprint"]["lessons"], 0)
        self.assertNotIn(PEER_MSG, self._issues(course))
        Card.objects.filter(course=course).update(content="bulk edit")
        self.assertIn(STALE_MSG, self._issues(course))

    # --- fingerprint protection (HMAC + keep-on-save) ---
    def _saved_approval(self, course):
        audit = GenerationAudit(
            content_type=ContentType.objects.get_for_model(course),
            object_id=course.pk, model_id="m", status="approved",
            reviewed_by=self.reviewer,
        )
        audit.save()
        return GenerationAudit.objects.get(pk=audit.pk)

    def test_valid_signature_passes_and_is_stored(self):
        course = self._course(36, peer=True)
        audit = self._saved_approval(course)
        self.assertIn("content_fingerprint_sig", audit.metadata)
        self.assertTrue(audit.fingerprint_matches(course))
        self.assertNotIn(PEER_MSG, self._issues(course))

    def test_tampered_hash_fails(self):
        course = self._course(36, peer=True)
        audit = self._saved_approval(course)
        meta = dict(audit.metadata)
        meta["content_fingerprint"] = {**meta["content_fingerprint"], "hash": "0" * 64}
        GenerationAudit.objects.filter(pk=audit.pk).update(metadata=meta)
        self.assertIn(STALE_MSG, self._issues(course))

    def test_forged_fingerprint_with_new_hash_but_old_signature_fails(self):
        course = self._course(36, peer=True)
        audit = self._saved_approval(course)
        Card.objects.filter(course=course).update(content="changed")
        meta = dict(audit.metadata)
        meta["content_fingerprint"] = GenerationAudit.content_fingerprint(course)
        GenerationAudit.objects.filter(pk=audit.pk).update(metadata=meta)
        self.assertIn(STALE_MSG, self._issues(course))

    def test_missing_or_bad_signature_is_stale(self):
        course = self._course(36, peer=True)
        audit = self._saved_approval(course)
        meta = dict(audit.metadata)
        meta["content_fingerprint_sig"] = "bad"
        GenerationAudit.objects.filter(pk=audit.pk).update(metadata=meta)
        self.assertIn(STALE_MSG, self._issues(course))
        del meta["content_fingerprint_sig"]
        GenerationAudit.objects.filter(pk=audit.pk).update(metadata=meta)
        self.assertIn(STALE_MSG, self._issues(course))

    def test_caller_metadata_cannot_make_stale_approval_fresh(self):
        course = self._course(36, peer=True)
        audit = self._saved_approval(course)
        Card.objects.filter(course=course).update(content="changed")
        self.assertIn(STALE_MSG, self._issues(course))
        # A caller builds a fresh, fully signed fingerprint and saves it
        fp = GenerationAudit.content_fingerprint(course)
        audit.metadata = {
            "content_fingerprint": fp,
            "content_fingerprint_sig": GenerationAudit.fingerprint_signature(
                course.pk, fp["hash"]
            ),
        }
        audit.review_notes = "touch"
        audit.save()
        self.assertIn(STALE_MSG, self._issues(course))
        saved = GenerationAudit.objects.get(pk=audit.pk).metadata
        self.assertNotEqual(saved["content_fingerprint"]["hash"], fp["hash"])

    def test_caller_cannot_add_fingerprint_to_unapproved_row(self):
        course = self._course(36, peer=True)
        audit = GenerationAudit(
            content_type=ContentType.objects.get_for_model(course),
            object_id=course.pk, model_id="m", status="pending",
            metadata={"content_fingerprint": {"hash": "x"}, "content_fingerprint_sig": "y", "k": 1},
        )
        audit.save()
        self.assertEqual(GenerationAudit.objects.get(pk=audit.pk).metadata, {"k": 1})

    def test_other_metadata_keys_stay_editable(self):
        course = self._course(36, peer=True)
        audit = self._saved_approval(course)
        audit.metadata = {**audit.metadata, "note": "ok"}
        audit.save()
        self.assertEqual(GenerationAudit.objects.get(pk=audit.pk).metadata["note"], "ok")
        self.assertNotIn(PEER_MSG, self._issues(course))

    def test_signature_depends_on_secret_key(self):
        course = self._course(36, peer=True)
        audit = self._saved_approval(course)
        with override_settings(SECRET_KEY="another-secret-key"):
            self.assertFalse(audit.fingerprint_matches(course))

    def test_admin_metadata_is_read_only_and_form_cannot_edit_it(self):
        from django.contrib.admin.sites import AdminSite

        self.assertIn("metadata", GenerationAuditAdmin.readonly_fields)
        boss = User.objects.create_superuser(email="boss4@example.com", password="x")
        course = self._course(36, peer=True)
        audit = self._saved_approval(course)
        before = GenerationAudit.objects.get(pk=audit.pk).metadata
        request = RequestFactory().get("/")
        request.user = boss
        model_admin = GenerationAuditAdmin(GenerationAudit, AdminSite())
        form_class = model_admin.get_form(request, audit)
        self.assertNotIn("metadata", form_class.base_fields)
        self.client.force_login(boss)
        self.client.post(
            f"/django-admin/knowledge/generationaudit/{audit.pk}/change/",
            {"status": "approved", "review_notes": "n", "metadata": "{}"},
        )
        self.assertEqual(GenerationAudit.objects.get(pk=audit.pk).metadata, before)

    def test_serializer_ignores_metadata_writes(self):
        from api.knowledge.serializers import GenerationAuditSerializer

        course = self._course(36, peer=True)
        audit = self._saved_approval(course)
        ser = GenerationAuditSerializer(audit, data={"metadata": {}}, partial=True)
        self.assertTrue(ser.is_valid(), ser.errors)
        self.assertNotIn("metadata", ser.validated_data)

    def test_old_approval_without_signature_needs_reapproval(self):
        course = self._course(36, peer=True)
        audit = self._audit(course, fingerprint=False)
        fp = GenerationAudit.content_fingerprint(course)
        GenerationAudit.objects.filter(pk=audit.pk).update(metadata={"content_fingerprint": fp})
        self.assertIn(STALE_MSG, self._issues(course))

    # --- floor message ---
    def test_floor_warning_names_adr_and_35(self):
        warning = self._warnings(self._course(30))
        self.assertIn(FLOOR_WARN, warning)
        self.assertIn("ADR-P16-001", warning)
        self.assertIn("35", warning)

    # --- card floor settings ---
    def test_default_mode_is_warn_and_floor_35(self):
        from django.conf import settings
        self.assertEqual(settings.PUBLISH_MIN_CARDS_FLOOR, 35)
        self.assertEqual(settings.PUBLISH_FLOOR_MODE, "warn")

    @override_settings(PUBLISH_FLOOR_MODE="warn")
    def test_warn_mode_30_passes_with_warning(self):
        course = self._course(30, 20)
        self.assertNotIn(CARDS_MSG, self._issues(course))
        self.assertIn(FLOOR_WARN, self._warnings(course))
        self.assertIn("(current: 30)", self._warnings(course))

    @override_settings(PUBLISH_FLOOR_MODE="warn")
    def test_warn_mode_35_and_50_no_warning(self):
        for n in (35, 50):
            course = self._course(n, 20)
            self.assertNotIn(CARDS_MSG, self._issues(course), n)
            self.assertNotIn(FLOOR_WARN, self._warnings(course), n)

    @override_settings(PUBLISH_FLOOR_MODE="block")
    def test_block_mode_30_fails(self):
        course = self._course(30, 20)
        self.assertIn("Minimum 35 cards required (current: 30)", self._issues(course))
        self.assertFalse(self._result(course)["valid"])

    @override_settings(PUBLISH_FLOOR_MODE="block")
    def test_block_mode_35_and_50_pass(self):
        for n in (35, 50):
            course = self._course(n, 20)
            self.assertNotIn(CARDS_MSG, self._issues(course), n)
            self.assertNotIn(FLOOR_WARN, self._warnings(course), n)

    @override_settings(PUBLISH_FLOOR_MODE="block")
    def test_block_mode_34_fails(self):
        self.assertIn(CARDS_MSG, self._issues(self._course(34, 20)))

    @override_settings(PUBLISH_FLOOR_MODE="block", PUBLISH_MIN_CARDS_FLOOR=40)
    def test_floor_value_is_a_setting(self):
        self.assertIn("Minimum 40 cards required", self._issues(self._course(37, 20)))
        self.assertNotIn(CARDS_MSG, self._issues(self._course(40, 20)))

    @override_settings(PUBLISH_FLOOR_MODE="nonsense")
    def test_unknown_mode_falls_back_to_warn(self):
        course = self._course(30, 20)
        self.assertNotIn(CARDS_MSG, self._issues(course))
        self.assertIn(FLOOR_WARN, self._warnings(course))

    @override_settings(PUBLISH_FLOOR_MODE=" BLOCK ")
    def test_mode_is_trimmed_and_case_insensitive(self):
        self.assertIn(CARDS_MSG, self._issues(self._course(30, 20)))

    @override_settings(PUBLISH_FLOOR_MODE="warn")
    def test_domain_standard_above_floor_still_blocks_in_warn_mode(self):
        self.assertIn("Minimum 40 cards required", self._issues(self._course(37, 40)))
        self.assertNotIn(CARDS_MSG, self._issues(self._course(40, 40)))

    @override_settings(PUBLISH_FLOOR_MODE="warn")
    def test_domain_standard_below_floor_blocks_below_its_own_minimum(self):
        self.assertIn("Minimum 20 cards required", self._issues(self._course(15, 20)))

    def test_inactive_cards_not_counted(self):
        with override_settings(PUBLISH_FLOOR_MODE="block"):
            course = self._course(35, 20)
            Card.objects.filter(course=course, card_id="k0").update(is_active=False)
            self.assertIn("(current: 34)", self._issues(course))


class ReviewerRuleTest(TestCase):
    def setUp(self):
        self.author = User.objects.create_user(
            email="author@example.com", password="x", is_staff=True
        )
        domain = Domain.objects.create(name="RD", slug="rd", icon="x")
        cat = CourseCategory.objects.create(name="RC", slug="rc", domain=domain)
        self.course = Course.objects.create(
            title="T", slug="rr-1", description="d", category=cat,
            difficulty="intermediate", duration_hours=1, instructor=self.author,
        )

    def _new(self, status="pending", reviewer=None, course=None):
        course = course or self.course
        return GenerationAudit(
            content_type=ContentType.objects.get_for_model(course),
            object_id=course.pk, model_id="m", status=status, reviewed_by=reviewer,
        )

    def test_author_cannot_approve_own_course(self):
        for via in ("group", "perm"):
            author = make_reviewer(f"a-{via}@example.com", via)
            self.course.instructor = author
            self.course.save()
            with self.assertRaises(ValidationError):
                self._new("approved", author).save()
        self.assertEqual(GenerationAudit.objects.count(), 0)

    def test_superuser_author_cannot_approve_own_course(self):
        boss = User.objects.create_superuser(email="boss@example.com", password="x")
        self.course.instructor = boss
        self.course.save()
        with self.assertRaises(ValidationError):
            self._new("approved", boss).save()

    def test_other_reviewer_via_group_or_permission_can_approve(self):
        for via in ("group", "perm"):
            audit = self._new("approved", make_reviewer(f"r-{via}@example.com", via))
            audit.save()
            self.assertEqual(GenerationAudit.objects.get(pk=audit.pk).status, "approved")

    def test_staff_without_role_cannot_approve(self):
        plain = User.objects.create_user(email="plain@example.com", password="x", is_staff=True)
        with self.assertRaises(ValidationError):
            self._new("approved", plain).save()

    def test_non_staff_with_group_cannot_approve(self):
        user = make_reviewer("ns@example.com")
        user.is_staff = False
        user.save()
        with self.assertRaises(ValidationError):
            self._new("approved", user).save()

    def test_inactive_reviewer_cannot_approve(self):
        user = make_reviewer("inactive@example.com")
        user.is_active = False
        user.save()
        with self.assertRaises(ValidationError):
            self._new("approved", user).save()

    def test_approved_without_reviewer_rejected(self):
        with self.assertRaises(ValidationError):
            self._new("approved", None).save()

    def test_full_clean_enforces_rule(self):
        with self.assertRaises(ValidationError):
            self._new("approved", self.author).clean()

    def test_non_approved_statuses_need_no_role(self):
        for status in ("pending", "rejected", "auto_approved"):
            self._new(status, None).save()

    def test_editing_notes_of_old_approval_is_not_blocked(self):
        reviewer = make_reviewer()
        audit = self._new("approved", reviewer)
        audit.save()
        reviewer.groups.clear()  # reviewer loses the role later
        audit = GenerationAudit.objects.get(pk=audit.pk)
        audit.review_notes = "typo"
        audit.save()

    def test_instructor_of_card_parent_course_is_the_author(self):
        card = Card.objects.create(
            course=self.course, card_id="c1", card_type="knowledge", title="t",
            content="c", points=1, order=1,
        )
        author = make_reviewer("cardauthor@example.com")
        self.course.instructor = author
        self.course.save()
        with self.assertRaises(ValidationError):
            self._new("approved", author, course=card).save()

    def _lesson(self):
        module = CourseModule.objects.create(course=self.course, title="m", position=1)
        return Lesson.objects.create(module=module, title="l", position=1)

    def test_lesson_audit_resolves_course_and_blocks_its_instructor(self):
        lesson = self._lesson()
        author = make_reviewer("lessonauthor@example.com")
        self.course.instructor = author
        self.course.save()
        audit = self._new("approved", author, course=lesson)
        self.assertEqual(audit._content_author_id(), author.pk)
        with self.assertRaises(ValidationError):
            audit.save()
        self.assertEqual(GenerationAudit.objects.count(), 0)

    def test_lesson_card_course_audits_allow_a_different_reviewer(self):
        lesson = self._lesson()
        card = Card.objects.create(
            course=self.course, card_id="c9", card_type="knowledge", title="t",
            content="c", points=1, order=1,
        )
        for target in (lesson, card, self.course):
            self._new("approved", make_reviewer(f"ok{target.__class__.__name__}@example.com"),
                      course=target).save()
        self.assertEqual(GenerationAudit.objects.count(), 3)

    def test_missing_content_is_refused(self):
        course = Course.objects.create(
            title="G", slug="gone-1", description="d", category=self.course.category,
            difficulty="intermediate", duration_hours=1, instructor=self.author,
        )
        audit = self._new("pending", course=course)
        audit.save()
        course.delete()
        audit = GenerationAudit.objects.get(pk=audit.pk)
        audit.status, audit.reviewed_by = "approved", make_reviewer("gone@example.com")
        self.assertIsNone(audit._content_author_id())
        with self.assertRaises(ValidationError):
            audit.save()

    def test_unsupported_content_type_is_refused(self):
        other = make_reviewer("target@example.com")
        audit = GenerationAudit(
            content_type=ContentType.objects.get_for_model(other), object_id=other.pk,
            model_id="m", status="approved", reviewed_by=make_reviewer("who@example.com"),
        )
        self.assertIsNone(audit._author_ids())
        with self.assertRaises(ValidationError):
            audit.save()

    def test_instructor_missing_is_refused(self):
        audit = self._new("approved", make_reviewer("noinst@example.com"))
        with patch.object(
            GenerationAudit, "_content_course", return_value=SimpleNamespace(instructor_id=None)
        ):
            self.assertIsNone(audit._author_ids())
            with self.assertRaises(ValidationError):
                audit.check_approval_allowed()

    def test_other_authors_are_counted(self):
        # Requester of the course (CourseRequest.requested_by)
        requester = make_reviewer("requester@example.com")
        CourseRequest.objects.create(
            title="r", reason="r", requested_by=requester, generated_course=self.course
        )
        with self.assertRaises(ValidationError):
            self._new("approved", requester).save()
        # Creator named in the audit metadata
        creator = make_reviewer("creator@example.com")
        for key in GenerationAudit.CREATOR_METADATA_KEYS:
            audit = self._new("approved", creator)
            audit.metadata = {key: creator.pk}
            with self.assertRaises(ValidationError, msg=key):
                audit.save()
        self.assertEqual(GenerationAudit.objects.count(), 0)

    def test_nearby_metadata_values_do_not_block_or_crash(self):
        reviewer = make_reviewer("nearby@example.com")
        for meta in ({"user_id": str(reviewer.pk)}, {"user_id": True}, {"user_id": None},
                     {"created_by_id": 10**9}, {}, None):
            audit = self._new("approved", reviewer)
            audit.metadata = meta
            audit.save()
        self.assertEqual(GenerationAudit.objects.count(), 6)

    def test_author_set_is_the_union(self):
        requester = make_reviewer("req2@example.com")
        CourseRequest.objects.create(
            title="r", reason="r", requested_by=requester, generated_course=self.course
        )
        CourseRequest.objects.create(title="r2", reason="r", generated_course=self.course)
        audit = self._new("pending")
        audit.metadata = {"requested_by_id": 777}
        self.assertEqual(audit._author_ids(), {self.author.pk, requester.pk, 777})

    # --- API path ---
    def _api(self, user, audit, status="approved"):
        client = APIClient()
        client.force_authenticate(user)
        return client.post(
            f"/api/v1/knowledge/audits/{audit.pk}/review/", {"status": status}, format="json"
        )

    def test_api_author_cannot_approve(self):
        author = make_reviewer("apiauthor@example.com")
        self.course.instructor = author
        self.course.save()
        audit = self._new("pending")
        audit.save()
        resp = self._api(author, audit)
        self.assertEqual(resp.status_code, 403, resp.content)
        self.assertEqual(GenerationAudit.objects.get(pk=audit.pk).status, "pending")

    def test_api_staff_without_role_cannot_approve(self):
        plain = User.objects.create_user(email="p2@example.com", password="x", is_staff=True)
        audit = self._new("pending")
        audit.save()
        self.assertEqual(self._api(plain, audit).status_code, 403)
        self.assertEqual(GenerationAudit.objects.get(pk=audit.pk).status, "pending")

    def test_api_reviewer_can_approve_and_staff_can_reject(self):
        audit = self._new("pending")
        audit.save()
        reviewer = make_reviewer()
        self.assertEqual(self._api(reviewer, audit).status_code, 200)
        saved = GenerationAudit.objects.get(pk=audit.pk)
        self.assertEqual((saved.status, saved.reviewed_by_id), ("approved", reviewer.pk))
        audit2 = self._new("pending")
        audit2.save()
        plain = User.objects.create_user(email="p3@example.com", password="x", is_staff=True)
        self.assertEqual(self._api(plain, audit2, "rejected").status_code, 200)

    # --- admin path ---
    def _admin_save(self, user, audit, changed=("status",)):
        from django.contrib.admin.sites import AdminSite

        model_admin = GenerationAuditAdmin(GenerationAudit, AdminSite())
        request = RequestFactory().post("/")
        request.user = user
        request._messages = SimpleNamespace(add=lambda *a, **k: None)
        audit.status = "approved"
        model_admin.save_model(request, audit, SimpleNamespace(changed_data=list(changed)), True)

    def test_admin_author_cannot_approve(self):
        author = make_reviewer("adminauthor@example.com")
        self.course.instructor = author
        self.course.save()
        audit = self._new("pending")
        audit.save()
        self._admin_save(author, audit)
        self.assertEqual(GenerationAudit.objects.get(pk=audit.pk).status, "pending")

    def test_admin_reviewer_approves_as_self(self):
        audit = self._new("pending")
        audit.save()
        reviewer = make_reviewer()
        self._admin_save(reviewer, audit)
        saved = GenerationAudit.objects.get(pk=audit.pk)
        self.assertEqual((saved.status, saved.reviewed_by_id), ("approved", reviewer.pk))


class AdminErrorPathTest(TestCase):
    """A refused approval shows only the error, never 'changed successfully'."""

    def setUp(self):
        self.boss = User.objects.create_superuser(email="boss2@example.com", password="x")
        domain = Domain.objects.create(name="AD", slug="ad", icon="x")
        cat = CourseCategory.objects.create(name="AC", slug="ac", domain=domain)
        self.course = Course.objects.create(
            title="T", slug="ad-1", description="d", category=cat,
            difficulty="intermediate", duration_hours=1, instructor=self.boss,
        )
        self.audit = GenerationAudit.objects.create(
            content_type=ContentType.objects.get_for_model(self.course),
            object_id=self.course.pk, model_id="m", status="pending",
        )

    def _post(self):
        self.client.force_login(self.boss)
        return self.client.post(
            f"/django-admin/knowledge/generationaudit/{self.audit.pk}/change/",
            {"status": "approved", "review_notes": "ok"}, follow=True,
        )

    def test_refused_approval_shows_error_and_no_success_message(self):
        resp = self._post()
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.redirect_chain, [])  # form re-shown, no redirect
        errors = " ".join(resp.context["adminform"].form.non_field_errors())
        self.assertIn("cannot approve their own course", errors)
        texts = [str(m) for m in resp.context["messages"]]
        self.assertFalse(any("successfully" in t for t in texts), texts)
        self.assertEqual(GenerationAudit.objects.get(pk=self.audit.pk).status, "pending")

    def test_save_model_fallback_shows_error_level_and_skips_success(self):
        from django.contrib import messages
        from django.contrib.admin.sites import AdminSite
        from django.http import HttpResponseRedirect

        added = []
        request = RequestFactory().post("/django-admin/x/")
        request.user = self.boss
        request._messages = SimpleNamespace(add=lambda level, msg, extra="": added.append(level))
        model_admin = GenerationAuditAdmin(GenerationAudit, AdminSite())
        self.audit.status = "approved"
        model_admin.save_model(request, self.audit, SimpleNamespace(changed_data=["status"]), True)
        response = model_admin.response_change(request, self.audit)
        self.assertIsInstance(response, HttpResponseRedirect)
        self.assertEqual(added, [messages.ERROR])  # error only, no success message
        self.assertIsNone(model_admin.log_change(request, self.audit, "x"))
        self.assertEqual(GenerationAudit.objects.get(pk=self.audit.pk).status, "pending")

    def test_allowed_approval_still_shows_success(self):
        reviewer = make_reviewer("okrev@example.com")
        reviewer.is_superuser = True
        reviewer.save()
        self.client.force_login(reviewer)
        resp = self.client.post(
            f"/django-admin/knowledge/generationaudit/{self.audit.pk}/change/",
            {"status": "approved", "review_notes": "ok"}, follow=True,
        )
        texts = [str(m) for m in resp.context["messages"]]
        self.assertTrue(any("successfully" in t for t in texts), texts)
        self.assertEqual(GenerationAudit.objects.get(pk=self.audit.pk).status, "approved")


class EditPublishedCourseAdminTest(TestCase):
    """Saving a published course in the admin does not call the gate or unpublish it."""

    def test_admin_save_of_published_course_does_not_regate(self):
        boss = User.objects.create_superuser(email="boss3@example.com", password="x")
        domain = Domain.objects.create(name="AE", slug="ae", icon="x")
        cat = CourseCategory.objects.create(name="AE", slug="ae-c", domain=domain)
        course = Course.objects.create(
            title="T", slug="ae-1", description="d", category=cat,
            difficulty="intermediate", duration_hours=1, instructor=boss,
            status="published", published_at=timezone.now(),
        )
        from django.contrib.admin.sites import AdminSite

        model_admin = CourseAdmin(Course, AdminSite())
        request = RequestFactory().post("/")
        request.user = boss
        service = get_quality_assurance_service()
        with patch.object(type(service), "validate_for_publishing") as gate:
            course.title = "Edited in admin"
            model_admin.save_model(request, course, SimpleNamespace(changed_data=["title"]), True)
            gate.assert_not_called()
        course.refresh_from_db()
        self.assertEqual((course.title, course.status), ("Edited in admin", "published"))


class EditPublishedCourseApiTest(TestCase):
    """Through the real HTTP endpoint: editing a published course does not re-gate."""

    def test_api_edit_attempts_do_not_regate_or_unpublish(self):
        boss = User.objects.create_superuser(email="boss5@example.com", password="x")
        domain = Domain.objects.create(name="AP", slug="ap", icon="x")
        cat = CourseCategory.objects.create(name="AP", slug="ap-c", domain=domain)
        course = Course.objects.create(
            title="T", slug="ap-1", description="d", category=cat,
            difficulty="intermediate", duration_hours=1, instructor=boss,
            status="published", published_at=timezone.now(),
        )
        client = APIClient()
        client.force_authenticate(boss)
        service = get_quality_assurance_service()
        url = f"/api/v1/courses/{course.slug}/"
        with patch.object(type(service), "validate_for_publishing") as gate:
            self.assertEqual(client.get(url).status_code, 200)
            for method in (client.patch, client.put):
                resp = method(url, {"title": "Hacked"}, format="json")
                self.assertEqual(resp.status_code, 405, resp.content)
            gate.assert_not_called()
        course.refresh_from_db()
        self.assertEqual((course.title, course.status), ("T", "published"))


class EditPublishedCourseTest(TestCase):
    """Editing a published course never runs the gate and never unpublishes it."""

    def test_editing_published_course_does_not_regate_or_unpublish(self):
        author = User.objects.create_user(email="ed@example.com", password="x")
        domain = Domain.objects.create(name="ED", slug="ed", icon="x")
        cat = CourseCategory.objects.create(name="EC", slug="ec", domain=domain)
        QualityStandard.objects.create(
            domain=domain, min_sources_per_course=0, min_sources_per_card=0,
            min_quality_score=0, min_cards_per_course=35, min_learning_outcomes=1,
            require_peer_review=True, max_ai_temperature=0.5,
            card_distribution={"knowledge": 100},
        )
        course = Course.objects.create(
            title="T", slug="ed-1", description="d", category=cat,
            difficulty="intermediate", duration_hours=1, instructor=author,
            status="published", published_at=timezone.now(),
        )
        card = Card.objects.create(
            course=course, card_id="c1", card_type="knowledge", title="t",
            content="c", points=1, order=1,
        )
        service = get_quality_assurance_service()
        # The course would fail the gate today (1 card, no review).
        self.assertFalse(service.validate_for_publishing(course)["valid"])
        with patch.object(type(service), "validate_for_publishing") as gate:
            card.content = "edited"
            card.save()
            course.title = "New title"
            course.save()
            course.save(update_fields=["description"])
            gate.assert_not_called()
        course.refresh_from_db()
        self.assertEqual(course.status, "published")
        self.assertIsNotNone(course.published_at)
