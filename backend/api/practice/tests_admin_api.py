"""P14 T8 (staff API) and T12 (history adapter)."""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.practice.models import ItemInstance, ItemTemplate, PracticeAttempt, PracticeAttemptV2, PracticeProblem
from api.practice.pilot_templates import PILOT_TEMPLATES

A = "/api/v1/practice/admin/templates/"


def make(index=0, **extra):
    row = {k: v for k, v in PILOT_TEMPLATES[index].items() if k != "course_slug"}
    row.update(extra)
    return ItemTemplate.objects.create(**row)


class StaffApiTests(TestCase):
    def setUp(self):
        cache.clear()
        User = get_user_model()
        self.staff = User.objects.create_user(email="s@example.com", password="pw-not-real-123", is_staff=True)
        self.learner = User.objects.create_user(email="l@example.com", password="pw-not-real-123")
        self.c = APIClient()
        self.c.force_authenticate(self.staff)

    def audit(self):
        return AdminAuditLog.objects.filter(model_name="ItemTemplate")

    def test_non_staff_and_anonymous_are_refused_everywhere(self):
        t = make()
        urls = [A, A + "%d/" % t.pk, A + "%d/preview/" % t.pk]
        for who in (APIClient(), self._as(self.learner)):
            for u in urls:
                self.assertIn(who.get(u).status_code, (401, 403), u)
            for u in (A, A + "%d/validate/" % t.pk, A + "%d/review/" % t.pk, A + "%d/publish/" % t.pk, A + "%d/retire/" % t.pk):
                self.assertIn(who.post(u, {}, format="json").status_code, (401, 403), u)
            self.assertIn(who.patch(A + "%d/" % t.pk, {"title": "x"}, format="json").status_code, (401, 403))
        self.assertEqual(self.audit().count(), 0)

    def _as(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    def test_works_with_the_learner_flag_off(self):
        with override_settings(PRACTICE_V2_ENABLED=False):
            make()
            self.assertEqual(self.c.get(A).status_code, 200)

    def test_list_create_and_audit(self):
        make()
        self.assertEqual(self.c.get(A).json()["count"], 1)
        body = {k: v for k, v in PILOT_TEMPLATES[1].items() if k != "course_slug"}
        body["code"] = "new-one"
        r = self.c.post(A, body, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["status"], "draft")
        self.assertEqual(self.audit().filter(action="create").count(), 1)
        self.assertEqual(self.c.post(A, body, format="json").status_code, 409)
        bad = dict(body, code="Bad Code!")
        self.assertEqual(self.c.post(A, bad, format="json").status_code, 400)
        self.assertEqual(self.c.post(A, dict(body, code="x2", family="nope"), format="json").status_code, 400)

    def test_cannot_create_as_published(self):
        body = {k: v for k, v in PILOT_TEMPLATES[0].items() if k != "course_slug"}
        body["status"] = "published"
        body["code"] = "sneaky"
        r = self.c.post(A, body, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["status"], "draft")

    def test_edit_draft_audited_and_immutable_fields(self):
        t = make()
        r = self.c.patch(A + "%d/" % t.pk, {"title": "New title"}, format="json")
        self.assertEqual(r.status_code, 200)
        t.refresh_from_db()
        self.assertEqual((t.title, t.version, t.status), ("New title", 1, "draft"))
        self.assertEqual(self.audit().filter(action="update").count(), 1)
        self.assertEqual(self.c.patch(A + "%d/" % t.pk, {"status": "published"}, format="json").status_code, 400)
        self.assertEqual(self.c.patch(A + "%d/" % t.pk, {"estimated_seconds": True}, format="json").status_code, 400)

    def test_preview_shows_key_and_seeds(self):
        num = make(next(i for i, r in enumerate(PILOT_TEMPLATES) if r["family"] == "numeric_calc"))
        r = self.c.get(A + "%d/preview/?n=3" % num.pk)
        self.assertEqual(r.status_code, 200, r.content)
        seeds = r.json()["seeds"]
        self.assertEqual(len(seeds), 3)
        self.assertTrue(all(s["answer_key"] for s in seeds))
        self.assertEqual(self.c.get(A + "%d/preview/?n=x" % num.pk).status_code, 400)

    def test_publish_flow_gated_by_validator(self):
        t = make()
        base = A + "%d/" % t.pk
        # not in review yet
        self.assertEqual(self.c.post(base + "publish/").status_code, 409)
        self.assertEqual(self.c.post(base + "review/").status_code, 200)
        # review, but no passing report: refused
        r = self.c.post(base + "publish/")
        self.assertEqual(r.status_code, 400, r.content)
        self.assertEqual(r.json()["code"], "publish_blocked")
        t.refresh_from_db()
        self.assertEqual(t.status, "review")
        v = self.c.post(base + "validate/")
        self.assertEqual(v.status_code, 200)
        self.assertTrue(v.json()["passed"], v.json())
        r = self.c.post(base + "publish/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["status"], "published")
        self.assertEqual(self.c.post(base + "retire/").json()["status"], "retired")
        self.assertEqual(self.c.patch(base, {"title": "z"}, format="json").status_code, 409)
        actions = list(self.audit().order_by("id").values_list("changes__action", flat=True))
        self.assertEqual(actions, ["review", "validate", "publish", "retire"])

    def test_edit_after_validation_blocks_publish(self):
        t = make()
        base = A + "%d/" % t.pk
        self.c.post(base + "validate/")
        self.c.post(base + "review/")
        self.c.patch(base, {"stem": t.stem + " (edited)"}, format="json")
        t.refresh_from_db()
        self.assertEqual(t.status, "draft")  # content changed: review starts again
        self.c.post(base + "review/")
        self.assertEqual(self.c.post(base + "publish/").status_code, 400)

    def test_edit_of_published_makes_version_plus_one_and_keeps_old_instances(self):
        t = make()
        base = A + "%d/" % t.pk
        self.c.post(base + "validate/")
        self.c.post(base + "review/")
        self.assertEqual(self.c.post(base + "publish/").status_code, 200)
        t.refresh_from_db()
        inst = ItemInstance.objects.create(
            template=t, user=self.learner, attempt_no=1, stem="old stem", answer_key={"k": 1},
        )
        r = self.c.patch(base, {"title": "Edited"}, format="json")
        self.assertEqual(r.status_code, 200)
        t.refresh_from_db()
        inst.refresh_from_db()
        self.assertEqual((t.version, t.status), (2, "draft"))
        self.assertEqual((inst.template_version, inst.stem, inst.answer_key), (1, "old stem", {"k": 1}))
        last = self.audit().order_by("-id").first()
        self.assertEqual(last.changes["version"], {"from": 1, "to": 2})

    def test_write_fails_closed_when_audit_fails(self):
        from unittest import mock

        t = make()
        with mock.patch("api.practice.views_admin.record", side_effect=RuntimeError("audit down")):
            c = APIClient(raise_request_exception=False)
            c.force_authenticate(self.staff)
            r = c.patch(A + "%d/" % t.pk, {"title": "Nope"}, format="json")
        self.assertEqual(r.status_code, 500)
        t.refresh_from_db()
        self.assertNotEqual(t.title, "Nope")


@override_settings(PRACTICE_V2_ENABLED=True)
class HistoryTests(TestCase):
    URL = "/api/v1/practice/v2/history/"

    def setUp(self):
        cache.clear()
        User = get_user_model()
        self.me = User.objects.create_user(email="me@example.com", password="pw-not-real-123")
        self.other = User.objects.create_user(email="ot@example.com", password="pw-not-real-123")
        self.c = APIClient()
        self.c.force_authenticate(self.me)

    def _published(self):
        from services.practice_validator import validate_template

        t = make(0, code="hist-tpl")
        t.validation_report = validate_template(t)
        t.status = "published"
        t.save()
        return t

    def test_requires_sign_in_and_flag(self):
        self.assertIn(APIClient().get(self.URL).status_code, (401, 403))
        with override_settings(PRACTICE_V2_ENABLED=False):
            self.assertEqual(self.c.get(self.URL).status_code, 404)

    def test_merged_newest_first_own_only_and_no_state_rows(self):
        t = self._published()
        prob = PracticeProblem.objects.create(title="Old one", prompt="p")
        inst = ItemInstance.objects.create(template=t, user=self.me, attempt_no=1, answer_key={"secret": 1})
        other_inst = ItemInstance.objects.create(template=t, user=self.other, attempt_no=1)
        legacy = PracticeAttempt.objects.create(user=self.me, problem=prob, submission="a", score=80, passed=True)
        v2 = PracticeAttemptV2.objects.create(user=self.me, instance=inst, idempotency_key="k1", score=100, correct=True)
        PracticeAttemptV2.objects.create(user=self.me, instance=inst, idempotency_key="state:%d" % inst.pk)
        PracticeAttemptV2.objects.create(user=self.other, instance=other_inst, idempotency_key="k2")
        PracticeAttempt.objects.create(user=self.other, problem=prob, submission="x")
        rows = self.c.get(self.URL).json()
        self.assertEqual([(r["source"], r["id"]) for r in rows], [("v2", v2.pk), ("legacy", legacy.pk)])
        self.assertNotIn("secret", str(rows))
        self.assertNotIn("answer_key", str(rows))

    def test_legacy_history_url_is_unchanged(self):
        prob = PracticeProblem.objects.create(title="Old one", prompt="p")
        PracticeAttempt.objects.create(user=self.me, problem=prob, submission="a", score=80, passed=True)
        rows = self.c.get("/api/v1/practice/history/").json()
        rows = rows["results"] if isinstance(rows, dict) else rows
        self.assertEqual(len(rows), 1)
        self.assertNotIn("source", rows[0])
