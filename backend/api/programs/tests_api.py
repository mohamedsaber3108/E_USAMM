"""P10 T3: learner API behind the programs flag."""
from django.test import override_settings
from rest_framework.test import APIClient

from api.courses.models import CourseEnrollment
from api.programs.models import Program, ProgramEnrollment, ProgramItem
from api.programs.tests import Base

BASE = "/api/v1/programs/"


@override_settings(PROGRAMS_ENABLED=True)
class ProgramApiTests(Base):
    def setUp(self):
        super().setUp()
        self.program.status = "published"
        self.program.access_mode = "free"
        self.program.save()
        for i, c in enumerate(self.courses):
            ProgramItem.objects.create(program=self.program, order=i, item_type="course", course=c)
        ProgramItem.objects.create(program=self.program, order=3, item_type="simulation", simulation_template=self.sim)
        self.client = APIClient()

    def login(self, user=None):
        self.client.force_authenticate(user or self.user)

    # flag
    def test_flag_off_is_404_everywhere(self):
        self.login()
        with override_settings(PROGRAMS_ENABLED=False):
            for method, url in [
                ("get", BASE),
                ("get", BASE + "p1/"),
                ("post", BASE + "p1/enroll/"),
                ("get", BASE + "me/"),
            ]:
                with self.subTest(url=url):
                    self.assertEqual(getattr(self.client, method)(url).status_code, 404)

    # list
    def test_list_shows_only_published(self):
        Program.objects.create(slug="d", title_en="Draft one")
        Program.objects.create(slug="a", title_en="Archived one", status="archived")
        res = self.client.get(BASE)
        self.assertEqual(res.status_code, 200)
        slugs = [p["slug"] for p in res.json()["results"]]
        self.assertEqual(slugs, ["p1"])
        self.assertEqual(res.json()["results"][0]["item_count"], 4)

    def test_list_is_public_and_hides_internals(self):
        row = self.client.get(BASE).json()["results"][0]
        self.assertNotIn("completion_rules", row)
        self.assertNotIn("certificate_template", row)
        self.assertNotIn("status", row)

    def test_list_query_count_does_not_grow(self):
        with self.assertNumQueries(1):
            self.client.get(BASE)
        for i in range(5):
            Program.objects.create(slug=f"x{i}", title_en=f"X{i}", status="published")
        with self.assertNumQueries(1):
            self.client.get(BASE)

    def test_arabic_title(self):
        row = self.client.get(BASE + "?lang=ar").json()["results"][0]
        self.assertEqual(row["title"], "دبلوم التسويق")
        row = self.client.get(BASE).json()["results"][0]
        self.assertEqual(row["title"], "Marketing Diploma")

    # detail
    def test_detail_anonymous_has_items_and_no_enrollment(self):
        res = self.client.get(BASE + "p1/")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertIsNone(body["enrollment"])
        self.assertEqual([i["type"] for i in body["items"]], ["course"] * 3 + ["simulation"])
        self.assertTrue(all(i["status"] == "not_started" for i in body["items"]))

    def test_detail_draft_and_unknown_are_404(self):
        Program.objects.create(slug="d", title_en="Draft one")
        self.assertEqual(self.client.get(BASE + "d/").status_code, 404)
        self.assertEqual(self.client.get(BASE + "nope/").status_code, 404)

    def test_detail_shows_item_states_for_owner_only(self):
        self.login()
        self.client.post(BASE + "p1/enroll/")
        CourseEnrollment.objects.create(user=self.user, course=self.courses[0], status="completed")
        body = self.client.get(BASE + "p1/").json()
        self.assertEqual(body["items"][0]["status"], "completed")
        self.assertEqual(body["enrollment"]["progress_percentage"], 25)
        self.login(self.other)
        body = self.client.get(BASE + "p1/").json()
        self.assertIsNone(body["enrollment"])
        self.assertEqual(body["items"][0]["status"], "not_started")

    def test_ordered_program_locks_later_items(self):
        self.program.completion_rules = {"ordered": True}
        self.program.save()
        self.login()
        self.client.post(BASE + "p1/enroll/")
        items = self.client.get(BASE + "p1/").json()["items"]
        self.assertEqual([i["locked"] for i in items], [False, True, True, True])

    # enroll
    def test_enroll_anonymous_is_401(self):
        self.assertEqual(self.client.post(BASE + "p1/enroll/").status_code, 401)

    def test_enroll_free_once(self):
        self.login()
        first = self.client.post(BASE + "p1/enroll/")
        second = self.client.post(BASE + "p1/enroll/")
        self.assertEqual((first.status_code, second.status_code), (201, 200))
        self.assertEqual(ProgramEnrollment.objects.filter(user=self.user, program=self.program).count(), 1)
        self.assertEqual(first.json()["status"], "active")

    def test_enroll_paid_is_402(self):
        self.program.access_mode = "paid"
        self.program.save()
        self.login()
        res = self.client.post(BASE + "p1/enroll/")
        self.assertEqual(res.status_code, 402)
        self.assertEqual(res.json()["code"], "purchase_required")
        self.assertFalse(ProgramEnrollment.objects.exists())

    def test_enroll_default_access_is_paid(self):
        Program.objects.create(slug="q", title_en="Q", status="published")
        self.login()
        self.assertEqual(self.client.post(BASE + "q/enroll/").status_code, 402)

    def test_enroll_draft_is_404(self):
        Program.objects.create(slug="d", title_en="D", access_mode="free")
        self.login()
        self.assertEqual(self.client.post(BASE + "d/enroll/").status_code, 404)

    def test_enroll_get_not_allowed(self):
        self.login()
        self.assertEqual(self.client.get(BASE + "p1/enroll/").status_code, 405)

    def test_dropped_enrollment_comes_back(self):
        ProgramEnrollment.objects.create(user=self.user, program=self.program, status="dropped")
        self.login()
        self.assertEqual(self.client.post(BASE + "p1/enroll/").json()["status"], "active")

    def test_enroll_is_throttled(self):
        from unittest.mock import patch

        from django.core.cache import cache

        from api.core.throttles import ProgramEnrollThrottle

        cache.clear()
        self.login()
        with patch.object(ProgramEnrollThrottle, "THROTTLE_RATES", {"program_enroll": "2/min"}):
            codes = [self.client.post(BASE + "p1/enroll/").status_code for _ in range(3)]
        cache.clear()
        self.assertEqual(codes, [201, 200, 429])

    # me
    def test_me_requires_login(self):
        self.assertEqual(self.client.get(BASE + "me/").status_code, 401)

    def test_me_lists_only_my_programs(self):
        self.login()
        self.client.post(BASE + "p1/enroll/")
        self.login(self.other)
        self.assertEqual(self.client.get(BASE + "me/").json()["results"], [])
        self.login()
        res = self.client.get(BASE + "me/").json()["results"]
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["program"]["slug"], "p1")
        self.assertEqual(res[0]["status"], "active")
        self.assertEqual(res[0]["program"]["item_count"], 4)

    def test_me_does_not_list_dropped(self):
        ProgramEnrollment.objects.create(user=self.user, program=self.program, status="dropped")
        self.login()
        self.assertEqual(self.client.get(BASE + "me/").json()["results"], [])

    def test_me_is_not_read_as_slug(self):
        Program.objects.create(slug="me2", title_en="x", status="published")
        self.login()
        self.assertIn("results", self.client.get(BASE + "me/").json())
