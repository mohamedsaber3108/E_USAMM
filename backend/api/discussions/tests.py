"""P03 A4b: lesson discussions API, flag ON and OFF."""
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.throttles import DiscussionWriteThrottle
from api.courses.models import (
    Card, CardProgress, Course, CourseCategory, CourseEnrollment, CourseModule, Domain, Lesson,
)
from api.discussions.flags import discussions_enabled
from api.discussions.models import Post, Report, Thread

User = get_user_model()
BASE = "/api/v1/discussions/"
PW = "Str0ng-Test-Pass!42"


@override_settings(DISCUSSIONS_ENABLED=True)
class Base(TestCase):
    def setUp(self):
        cache.clear()
        p = patch("django_rq.get_queue")
        p.start()
        self.addCleanup(p.stop)
        self.alice = User.objects.create_user(email="alice.secret@t.com", password=PW, first_name="Alice")
        self.bob = User.objects.create_user(email="bob@t.com", password=PW, first_name="Bob")
        self.outsider = User.objects.create_user(email="out@t.com", password=PW, first_name="Out")
        self.staff = User.objects.create_user(email="staff@t.com", password=PW, first_name="Sam", is_staff=True)
        domain = Domain.objects.create(name="Technology", slug="technology", icon="x")
        cat = CourseCategory.objects.create(name="Tech", slug="tech", domain=domain)
        self.course = Course.objects.create(
            title="C", slug="c", description="d", category=cat, instructor=self.staff,
            status="published", duration_hours=1, pricing_type="one_time", price=Decimal("250"), currency="EGP",
        )
        module = CourseModule.objects.create(course=self.course, title="M", position=1)
        self.lesson = Lesson.objects.create(module=module, title="L", position=1)
        self.card = Card.objects.create(
            course=self.course, card_id="a1", card_type="action", title="t", content="c", lesson=self.lesson
        )
        self.enr = {}
        for u in (self.alice, self.bob):
            self.enr[u.pk] = CourseEnrollment.objects.create(user=u, course=self.course)
        self.client = APIClient()

    def login(self, user):
        self.client.force_authenticate(user)

    def threads_url(self):
        return f"{BASE}lessons/{self.lesson.pk}/threads/"

    def make_thread(self, author=None, **kw):
        return Thread.objects.create(
            scope="lesson", lesson=self.lesson, title=kw.pop("title", "Q?"), author=author or self.alice, **kw
        )

    def complete_card(self, user):
        CardProgress.objects.create(enrollment=self.enr[user.pk], card=self.card, is_completed=True)


class FlagTests(Base):
    def test_flag_helper(self):
        with override_settings(DISCUSSIONS_ENABLED=False):
            self.assertFalse(discussions_enabled())
        self.assertTrue(discussions_enabled())

    def test_off_is_404_everywhere_but_401_for_anonymous(self):
        t = self.make_thread()
        self.login(self.staff)
        with override_settings(DISCUSSIONS_ENABLED=False):
            for method, url in [
                ("get", self.threads_url()),
                ("post", self.threads_url()),
                ("get", f"{BASE}threads/{t.pk}/"),
                ("post", f"{BASE}threads/{t.pk}/posts/"),
                ("post", f"{BASE}threads/{t.pk}/report/"),
                ("get", f"{BASE}moderation/reports/"),
            ]:
                with self.subTest(url=url):
                    self.assertEqual(getattr(self.client, method)(url, {}, format="json").status_code, 404)
            self.client.force_authenticate(None)
            self.assertEqual(self.client.get(self.threads_url()).status_code, 401)

    def test_off_keeps_stored_rows(self):
        self.make_thread()
        with override_settings(DISCUSSIONS_ENABLED=False):
            self.login(self.alice)
            self.client.get(self.threads_url())
        self.assertEqual(Thread.objects.count(), 1)

    def test_on_works(self):
        self.login(self.alice)
        self.assertEqual(self.client.get(self.threads_url()).status_code, 200)


class ThreadTests(Base):
    def test_create_and_list(self):
        self.login(self.alice)
        res = self.client.post(self.threads_url(), {"title": "Why?", "body": "b", "type": "question"}, format="json")
        self.assertEqual(res.status_code, 201)
        data = self.client.get(self.threads_url()).json()
        self.assertEqual([t["title"] for t in data["results"]], ["Why?"])
        self.assertTrue(data["results"][0]["is_mine"])

    def test_validation(self):
        self.login(self.alice)
        for payload in ({"title": ""}, {"title": "x" * 201}, {"title": "ok", "type": "nope"}, {"title": "ok", "body": "x" * 4001}):
            with self.subTest(payload=payload):
                self.assertEqual(self.client.post(self.threads_url(), payload, format="json").status_code, 400)

    def test_outsider_gets_404(self):
        self.login(self.outsider)
        self.assertEqual(self.client.get(self.threads_url()).status_code, 404)
        self.assertEqual(self.client.post(self.threads_url(), {"title": "x"}, format="json").status_code, 404)

    def test_no_pii_in_responses(self):
        t = self.make_thread(author=self.alice, body="hello")
        Post.objects.create(thread=t, author=self.alice, body="reply")
        self.login(self.bob)
        listing = self.client.get(self.threads_url()).content.decode()
        detail = self.client.get(f"{BASE}threads/{t.pk}/").content.decode()
        for text in (listing, detail):
            self.assertNotIn("alice.secret", text)
            self.assertNotIn("@t.com", text)
            self.assertNotIn('"author"', text)
            self.assertNotIn('"user_id"', text)
            self.assertIn("Alice", text)

    def test_blank_name_gets_fallback(self):
        anon = User.objects.create_user(email="anon@t.com", password=PW)
        CourseEnrollment.objects.create(user=anon, course=self.course)
        t = self.make_thread(author=anon)
        self.login(self.bob)
        name = self.client.get(f"{BASE}threads/{t.pk}/").json()["thread"]["author_name"]
        self.assertEqual(name, "Learner #1")

    def test_owner_only_edit(self):
        t = self.make_thread(author=self.alice)
        self.login(self.bob)
        self.assertEqual(self.client.patch(f"{BASE}threads/{t.pk}/", {"title": "hack"}, format="json").status_code, 403)
        self.login(self.staff)
        self.assertEqual(self.client.patch(f"{BASE}threads/{t.pk}/", {"title": "hack"}, format="json").status_code, 403)
        self.login(self.alice)
        self.assertEqual(self.client.patch(f"{BASE}threads/{t.pk}/", {"title": "mine"}, format="json").status_code, 200)
        t.refresh_from_db()
        self.assertEqual(t.title, "mine")

    def test_hidden_thread_is_gone_for_learners(self):
        t = self.make_thread(status="hidden")
        self.login(self.bob)
        self.assertEqual(self.client.get(self.threads_url()).json()["results"], [])
        self.assertEqual(self.client.get(f"{BASE}threads/{t.pk}/").status_code, 404)

    def test_pinned_first(self):
        self.make_thread(title="old", pinned=True)
        self.make_thread(title="new")
        self.login(self.bob)
        titles = [t["title"] for t in self.client.get(self.threads_url()).json()["results"]]
        self.assertEqual(titles, ["old", "new"])


class PostTests(Base):
    def setUp(self):
        super().setUp()
        self.t = self.make_thread(author=self.alice)
        self.url = f"{BASE}threads/{self.t.pk}/posts/"

    def test_reply_and_thread_reply(self):
        self.login(self.bob)
        first = self.client.post(self.url, {"body": "hi"}, format="json")
        self.assertEqual(first.status_code, 201)
        child = self.client.post(self.url, {"body": "re", "parent_id": first.json()["id"]}, format="json")
        self.assertEqual(child.status_code, 201)
        self.assertEqual(child.json()["parent_id"], first.json()["id"])
        posts = self.client.get(f"{BASE}threads/{self.t.pk}/").json()["posts"]
        self.assertEqual(len(posts), 2)

    def test_bad_parent_and_body(self):
        self.login(self.bob)
        self.assertEqual(self.client.post(self.url, {"body": ""}, format="json").status_code, 400)
        self.assertEqual(self.client.post(self.url, {"body": "x", "parent_id": 9999}, format="json").status_code, 400)

    def test_locked_thread_rejects_posts(self):
        self.t.status = "locked"
        self.t.save()
        self.login(self.bob)
        self.assertEqual(self.client.post(self.url, {"body": "x"}, format="json").status_code, 409)

    def test_share_solution_needs_own_submission(self):
        self.login(self.bob)
        res = self.client.post(self.url, {"body": "mine", "kind": "solution"}, format="json")
        self.assertEqual(res.status_code, 403)
        self.assertFalse(self.client.get(self.threads_url()).json()["can_share_solution"])
        self.complete_card(self.bob)
        self.assertTrue(self.client.get(self.threads_url()).json()["can_share_solution"])
        res = self.client.post(self.url, {"body": "mine", "kind": "solution"}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json()["kind"], "solution")

    def test_other_learners_submission_does_not_count(self):
        self.complete_card(self.alice)
        self.login(self.bob)
        res = self.client.post(self.url, {"body": "x", "kind": "solution"}, format="json")
        self.assertEqual(res.status_code, 403)

    def test_owner_only_post_edit(self):
        p = Post.objects.create(thread=self.t, author=self.bob, body="b")
        self.login(self.alice)
        self.assertEqual(self.client.patch(f"{BASE}posts/{p.pk}/", {"body": "x"}, format="json").status_code, 403)
        self.login(self.bob)
        self.assertEqual(self.client.patch(f"{BASE}posts/{p.pk}/", {"body": "edited"}, format="json").status_code, 200)

    def test_accept_by_thread_author_only_one_at_a_time(self):
        p1 = Post.objects.create(thread=self.t, author=self.bob, body="1")
        p2 = Post.objects.create(thread=self.t, author=self.bob, body="2")
        self.login(self.bob)
        self.assertEqual(self.client.post(f"{BASE}posts/{p1.pk}/accept/").status_code, 403)
        self.login(self.alice)
        self.assertTrue(self.client.post(f"{BASE}posts/{p1.pk}/accept/").json()["is_accepted"])
        self.assertTrue(self.client.post(f"{BASE}posts/{p2.pk}/accept/").json()["is_accepted"])
        self.assertEqual(Post.objects.filter(thread=self.t, is_accepted=True).count(), 1)
        self.assertFalse(self.client.post(f"{BASE}posts/{p2.pk}/accept/").json()["is_accepted"])

    def test_reaction_toggle(self):
        p = Post.objects.create(thread=self.t, author=self.alice, body="1")
        self.login(self.bob)
        url = f"{BASE}posts/{p.pk}/react/"
        self.assertEqual(self.client.post(url, {"kind": "like"}, format="json").json(), {"kind": "like", "active": True, "count": 1})
        post = self.client.get(f"{BASE}threads/{self.t.pk}/").json()["posts"][0]
        self.assertEqual(post["reactions"]["like"], 1)
        self.assertEqual(post["my_reactions"], ["like"])
        self.assertFalse(self.client.post(url, {"kind": "like"}, format="json").json()["active"])
        self.assertEqual(self.client.post(url, {"kind": "bad"}, format="json").status_code, 400)


class ReportAndModerationTests(Base):
    def setUp(self):
        super().setUp()
        self.t = self.make_thread(author=self.alice)
        self.p = Post.objects.create(thread=self.t, author=self.alice, body="rude words")

    def test_report_post_and_duplicate(self):
        self.login(self.bob)
        url = f"{BASE}posts/{self.p.pk}/report/"
        self.assertEqual(self.client.post(url, {"reason": "abuse"}, format="json").status_code, 201)
        self.assertEqual(self.client.post(url, {"reason": "abuse"}, format="json").status_code, 200)
        self.assertEqual(Report.objects.count(), 1)

    def test_cannot_report_own_or_bad_reason(self):
        self.login(self.alice)
        self.assertEqual(self.client.post(f"{BASE}posts/{self.p.pk}/report/", {}, format="json").status_code, 400)
        self.login(self.bob)
        res = self.client.post(f"{BASE}posts/{self.p.pk}/report/", {"reason": "zzz"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_moderation_is_staff_only(self):
        self.login(self.bob)
        self.assertEqual(self.client.get(f"{BASE}moderation/reports/").status_code, 403)

    def test_staff_lists_and_hides(self):
        self.login(self.bob)
        self.client.post(f"{BASE}posts/{self.p.pk}/report/", {"reason": "abuse", "note": "n"}, format="json")
        self.login(self.staff)
        rows = self.client.get(f"{BASE}moderation/reports/").json()["results"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["target"], "post")
        self.assertNotIn("@t.com", str(rows))
        res = self.client.post(f"{BASE}moderation/reports/{rows[0]['id']}/hide/")
        self.assertEqual(res.json()["status"], "actioned")
        self.p.refresh_from_db()
        self.assertEqual(self.p.status, "hidden")
        self.login(self.bob)
        self.assertEqual(self.client.get(f"{BASE}threads/{self.t.pk}/").json()["posts"], [])
        self.login(self.staff)
        self.assertEqual(self.client.get(f"{BASE}moderation/reports/").json()["results"], [])

    def test_staff_hides_thread_and_dismiss(self):
        self.login(self.bob)
        self.client.post(f"{BASE}threads/{self.t.pk}/report/", {"reason": "spam"}, format="json")
        r = Report.objects.get()
        self.login(self.staff)
        self.client.post(f"{BASE}moderation/reports/{r.pk}/hide/")
        self.t.refresh_from_db()
        self.assertEqual(self.t.status, "hidden")
        other = Post.objects.create(thread=self.make_thread(author=self.alice), author=self.alice, body="ok")
        self.login(self.bob)
        self.client.post(f"{BASE}posts/{other.pk}/report/", {}, format="json")
        r2 = Report.objects.get(post=other)
        self.login(self.staff)
        self.client.post(f"{BASE}moderation/reports/{r2.pk}/dismiss/")
        r2.refresh_from_db()
        self.assertEqual(r2.status, "dismissed")
        other.refresh_from_db()
        self.assertEqual(other.status, "visible")


class ThrottleTests(Base):
    def test_write_throttle_applies_to_writes_only(self):
        self.login(self.alice)
        rates = {**DiscussionWriteThrottle.THROTTLE_RATES, "discussion_write": "2/min"}
        with patch.object(DiscussionWriteThrottle, "THROTTLE_RATES", rates):
            codes = [self.client.post(self.threads_url(), {"title": f"t{i}"}, format="json").status_code for i in range(3)]
            self.assertEqual(codes, [201, 201, 429])
            self.assertEqual(self.client.get(self.threads_url()).status_code, 200)

    def test_scope_is_configured_in_settings(self):
        from django.conf import settings
        self.assertIn("discussion_write", settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"])
