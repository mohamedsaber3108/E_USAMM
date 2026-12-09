"""P20-A1 T3: segment query builder, system segments, Segment model."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from api.analytics.models import LearnerDailyPresence, Segment
from api.billing.models import Package, UserPackage
from api.courses.models import Certificate, Course, CourseCategory, CourseEnrollment
from services import segments

User = get_user_model()
NOW = timezone.now()


def mk(n, **kw):
    return User.objects.create_user(email=f"sg{n}@example.test", password="pw-not-secret-1", **kw)


def ids(definition):
    return set(segments.build_queryset(definition, NOW).values_list("email", flat=True))


class SegmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = CourseCategory.objects.create(name="C", slug="c")
        teacher = mk(0, is_staff=True)
        cls.c1 = Course.objects.create(title="One", slug="one", category=cat, instructor=teacher,
                                       status="published", duration_hours=1)
        cls.c2 = Course.objects.create(title="Two", slug="two", category=cat, instructor=teacher,
                                       status="published", duration_hours=1)
        # never activated: no login, no enrolment, no presence
        cls.never = mk(1)
        # inactive 10 days (login only)
        cls.old = mk(2)
        User.objects.filter(pk=cls.old.pk).update(last_login=NOW - timedelta(days=10))
        # active today
        cls.fresh = mk(3)
        User.objects.filter(pk=cls.fresh.pk).update(last_login=NOW - timedelta(hours=1))
        # old login but a presence beat today: not inactive
        cls.beat = mk(4)
        User.objects.filter(pk=cls.beat.pk).update(last_login=NOW - timedelta(days=40))
        LearnerDailyPresence.objects.create(user=cls.beat, date=NOW.date(), first_seen=NOW, last_seen=NOW)
        # enrolled only (never logged in), accessed 20 days ago
        cls.enrolled = mk(5)
        e = CourseEnrollment.objects.create(user=cls.enrolled, course=cls.c1, progress_percentage=85)
        CourseEnrollment.objects.filter(pk=e.pk).update(last_accessed_at=NOW - timedelta(days=20))
        # completed without a certificate, and completed with one
        cls.nocert = mk(6)
        CourseEnrollment.objects.create(user=cls.nocert, course=cls.c1, status="completed",
                                        progress_percentage=100, completed_at=NOW)
        cls.cert = mk(7)
        CourseEnrollment.objects.create(user=cls.cert, course=cls.c1, status="completed",
                                        progress_percentage=100, completed_at=NOW)
        Certificate.objects.create(user=cls.cert, course=cls.c1, completion_date=NOW)
        # revoked certificate counts as none
        cls.revoked = mk(8)
        CourseEnrollment.objects.create(user=cls.revoked, course=cls.c1, status="completed",
                                        progress_percentage=100, completed_at=NOW)
        Certificate.objects.create(user=cls.revoked, course=cls.c1, completion_date=NOW, is_revoked=True)
        # staff and suspended never appear
        cls.staff = mk(9, is_staff=True)
        cls.suspended = mk(10, is_active=False)

    def test_never_activated(self):
        self.assertEqual(ids({"kind": "never_activated"}), {"sg1@example.test"})

    def test_inactive_windows_are_nested_and_use_all_signals(self):
        self.assertEqual(ids({"kind": "inactive", "days": 3}), {"sg2@example.test", "sg5@example.test"})
        self.assertEqual(ids({"kind": "inactive", "days": 7}), {"sg2@example.test", "sg5@example.test"})
        self.assertEqual(ids({"kind": "inactive", "days": 14}), {"sg5@example.test"})
        self.assertEqual(ids({"kind": "inactive", "days": 30}), set())

    def test_near_completion(self):
        self.assertEqual(ids({"kind": "near_completion"}), {"sg5@example.test"})
        self.assertEqual(ids({"kind": "near_completion", "min_progress": 90}), set())

    def test_completed_no_certificate(self):
        self.assertEqual(ids({"kind": "completed_no_certificate"}), {"sg6@example.test", "sg8@example.test"})

    def test_by_course(self):
        self.assertEqual(len(ids({"kind": "by_course", "course_id": self.c1.pk})), 4)
        self.assertEqual(ids({"kind": "by_course", "course_id": self.c2.pk}), set())

    def test_by_package_counts_active_and_not_ended(self):
        p = Package.objects.create(code="pro", name="Pro")
        UserPackage.objects.create(user=self.fresh, package=p, status="active")
        UserPackage.objects.create(user=self.old, package=p, status="active", ends_at=NOW - timedelta(days=1))
        UserPackage.objects.create(user=self.beat, package=p, status="cancelled")
        self.assertEqual(ids({"kind": "by_package", "package_id": p.pk}), {"sg3@example.test"})

    def test_by_language(self):
        from api.users.models import UserProfile

        UserProfile.objects.update_or_create(user=self.fresh, defaults={"language": "ar"})
        UserProfile.objects.update_or_create(user=self.old, defaults={"language": "en"})
        self.assertEqual(ids({"kind": "by_language", "language": "ar"}), {"sg3@example.test"})
        self.assertEqual(ids({"kind": "by_language", "language": "en"}) & {"sg2@example.test"},
                         {"sg2@example.test"})

    def test_one_query_for_list_and_one_for_count(self):
        for d in ({"kind": "never_activated"}, {"kind": "inactive", "days": 7},
                  {"kind": "near_completion"}, {"kind": "completed_no_certificate"},
                  {"kind": "by_course", "course_id": self.c1.pk}):
            with self.assertNumQueries(1):
                list(segments.build_queryset(d, NOW))
            with self.assertNumQueries(1):
                segments.count(d, NOW)

    def test_bad_definitions_are_refused(self):
        for bad in (None, [], {}, {"kind": "nope"}, {"kind": "inactive"}, {"kind": "inactive", "days": 0},
                    {"kind": "inactive", "days": True}, {"kind": "inactive", "days": "7"},
                    {"kind": "by_language", "language": "fr"}, {"kind": "by_course", "course_id": "1 OR 1=1"},
                    {"kind": "near_completion", "min_progress": 100}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                segments.validate_definition(bad)

    def test_validate_drops_unknown_keys(self):
        self.assertEqual(segments.validate_definition({"kind": "never_activated", "x": 1}),
                         {"kind": "never_activated"})

    def test_system_segments_are_seeded_and_valid(self):
        rows = Segment.objects.filter(is_system=True)
        self.assertEqual(rows.count(), 7)
        for row in rows:
            self.assertEqual(segments.validate_definition(row.definition), row.definition)
            segments.count(row.definition, NOW)

    def test_not_available_list_is_not_empty_and_has_reasons(self):
        self.assertTrue(all(isinstance(v, str) and v for v in segments.NOT_AVAILABLE.values()))
