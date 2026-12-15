"""P24-A1 PR2: statuses, commit actions, approval, undo, error file, adapters (T4, T5, T7, T11)."""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.ops import services as approvals
from api.people import adapters, service
from api.people.models import Contact, ImportBatch, ImportRow

BASE = "/api/v1/admin/import/"
PW = "pw-12345-x"
FRONT = "https://app.example.test"


def paste(n, start=0):
    lines = ["name,email,phone"]
    for i in range(start, start + n):
        lines.append(f"Person{i} Test,p{i}@example.test,0101{i:07d}")
    return "\n".join(lines)


@override_settings(PEOPLE_IMPORT_ENABLED=True, FRONTEND_URL=FRONT)
class Base(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.boss = User.objects.create_user(email="boss@t.com", password=PW, is_staff=True, is_superuser=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)
        self.queue = mock.Mock()
        p = mock.patch("django_rq.get_queue", return_value=self.queue)
        p.start()
        self.addCleanup(p.stop)

    def make(self, text, **kw):
        r = self.client.post(BASE + "batches/", {"text": text}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()["id"], r.json()

    def commit(self, bid, **body):
        body.setdefault("action", "create")
        body.setdefault("adults_attested", True)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(f"{BASE}batches/{bid}/commit/", body, format="json")

    def run_job(self, bid):
        return service.run_commit_batch(bid)

    def mails(self):
        """Calls that queued an email (the commit job itself is also queued on the same mock)."""
        return [c for c in self.queue.enqueue.call_args_list if c.kwargs.get("category")]


class StatusTests(Base):
    def test_existing_by_email_then_phone_and_invalid_and_duplicate(self):
        User = get_user_model()
        User.objects.create_user(email="old@example.test", password=PW)
        Contact.objects.create(email="c@example.test")
        Contact.objects.create(phone="+201012345678")
        text = ("name,email,phone\nA,OLD@example.test,\nB,c@example.test,\nC,,01012345678\n"
                "D,new@example.test,\nE,new@example.test,\nF,bad,\n")
        r = self.client.post(BASE + "preview/", {"text": text}, format="json")
        rows = r.json()["rows"]
        self.assertEqual([x["status"] for x in rows],
                         ["existing", "existing", "existing", "new", "duplicate", "invalid"])
        self.assertEqual(rows[0]["existing"], {"kind": "user", "id": User.objects.get(email="old@example.test").pk, "by": "email"})
        self.assertEqual(rows[2]["existing"]["by"], "phone")
        self.assertEqual(r.json()["counts"], {"total": 6, "new": 1, "existing": 3, "duplicate": 1, "invalid": 1})
        self.assertEqual(ImportBatch.objects.count(), 0)  # preview still saves nothing

    def test_inline_fix_turns_invalid_into_new(self):
        bid, data = self.make("name,email\nA,bad\nB,b@example.test\n")
        self.assertEqual(data["rows"][0]["status"], "invalid")
        r = self.client.patch(f"{BASE}batches/{bid}/rows/1/", {"email": " Good@Example.test "}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["row"]["status"], "new")
        self.assertEqual(r.json()["batch"]["counts"]["new"], 2)
        # fixing it to the same email as row 2 makes it a duplicate of nothing: row 1 comes first
        r = self.client.patch(f"{BASE}batches/{bid}/rows/1/", {"email": "b@example.test"}, format="json")
        self.assertEqual(r.json()["batch"]["counts"]["duplicate"], 1)
        self.assertEqual(self.client.patch(f"{BASE}batches/{bid}/rows/1/", {"role": "x"}, format="json").status_code, 400)
        self.assertEqual(self.client.patch(f"{BASE}batches/{bid}/rows/99/", {"email": "x@y.com"}, format="json").status_code, 404)

    def test_fix_refused_after_commit(self):
        bid, _ = self.make(paste(2))
        self.commit(bid)
        self.run_job(bid)
        r = self.client.patch(f"{BASE}batches/{bid}/rows/1/", {"first_name": "Z"}, format="json")
        self.assertEqual(r.status_code, 409)


class CommitTests(Base):
    def test_fifty_rows_paste_preview_commit_undo(self):
        User = get_user_model()
        before = User.objects.count()
        pr = self.client.post(BASE + "preview/", {"text": paste(50)}, format="json")
        self.assertEqual(pr.json()["counts"]["new"], 50)
        self.assertEqual(User.objects.count(), before)
        bid, _ = self.make(paste(50))
        r = self.commit(bid, action="invite")
        self.assertEqual(r.status_code, 202, r.content)
        self.assertEqual(r.json()["status"], "committing")
        self.assertEqual(User.objects.count(), before)  # nothing until the job runs
        self.assertEqual(self.run_job(bid).status, "committed")
        self.assertEqual(User.objects.count(), before + 50)
        u = User.objects.get(email="p7@example.test")
        self.assertFalse(u.has_usable_password())
        self.assertIsNone(u.profile.age_confirmed_at)  # never stamped for someone else
        d = self.client.get(f"{BASE}batches/{bid}/").json()
        self.assertEqual(d["counts"]["outcomes"], {"invited": 50})
        self.assertEqual(d["progress"], {"done": 50, "total": 50})
        self.assertIsNotNone(d["undo_deadline"])
        self.assertFalse(ImportRow.objects.filter(batch_id=bid).exclude(raw=[]).exists())  # raw cells cleared
        # 50 invites went to the email queue with an allowlisted category
        calls = self.mails()
        self.assertEqual(len(calls), 50)
        self.assertEqual({c.kwargs["category"] for c in calls}, {"transactional"})
        self.assertIn(FRONT + "/reset-password/", calls[0].args[2])
        self.assertEqual(calls[0].args[3], ["p0@example.test"])
        # undo removes exactly those 50
        r = self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(User.objects.count(), before)
        self.assertEqual(r.json()["status"], "undone")
        names = set(AdminAuditLog.objects.filter(model_name="ImportBatch").values_list("action", flat=True))
        self.assertTrue({"import_preview_saved", "import_commit_started", "import_commit_done", "import_undone"} <= names)

    def test_audit_has_no_personal_data(self):
        bid, _ = self.make(paste(3))
        self.commit(bid)
        self.run_job(bid)
        text = " ".join(str(c) for c in AdminAuditLog.objects.values_list("changes", flat=True))
        self.assertNotIn("example.test", text)
        self.assertNotIn("Person", text)

    def test_create_without_invite_sends_nothing(self):
        bid, _ = self.make(paste(3))
        self.commit(bid, action="create")
        self.run_job(bid)
        self.assertEqual(self.mails(), [])
        self.assertEqual(get_user_model().objects.filter(email__startswith="p").count(), 3)

    def test_add_as_contact_makes_no_account(self):
        User = get_user_model()
        n = User.objects.count()
        bid, _ = self.make("name,email,phone\nA B,a@example.test,\nC D,,01012345678\n")
        r = self.commit(bid, action="contact", adults_attested=False)
        self.assertEqual(r.status_code, 202, r.content)
        self.run_job(bid)
        self.assertEqual(User.objects.count(), n)
        self.assertEqual(Contact.objects.count(), 2)
        self.assertEqual(Contact.objects.get(email="a@example.test").source_batch_id, bid)
        self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(Contact.objects.count(), 0)

    def test_needs_age_attestation_and_known_action(self):
        bid, _ = self.make(paste(2))
        self.assertEqual(self.commit(bid, adults_attested=False).status_code, 400)
        self.assertEqual(self.commit(bid, adults_attested="yes").status_code, 400)
        self.assertEqual(self.commit(bid, action="delete").status_code, 400)
        self.assertEqual(ImportBatch.objects.get(pk=bid).status, "preview")

    def test_existing_duplicate_and_invalid_rows_are_skipped_and_listed(self):
        get_user_model().objects.create_user(email="old@example.test", password=PW)
        text = "name,email\nA,old@example.test\nB,n@example.test\nC,N@example.test\nD,bad\n"
        bid, _ = self.make(text)
        self.commit(bid)
        self.run_job(bid)
        out = dict(ImportRow.objects.filter(batch_id=bid).values_list("row_no", "outcome"))
        self.assertEqual(out, {1: "skipped_existing", 2: "created_user", 3: "skipped_duplicate", 4: "error"})

    def test_second_commit_is_refused(self):
        bid, _ = self.make(paste(2))
        self.assertEqual(self.commit(bid).status_code, 202)
        self.assertEqual(self.commit(bid).status_code, 409)

    def test_job_run_twice_changes_nothing(self):
        bid, _ = self.make(paste(3))
        self.commit(bid)
        self.run_job(bid)
        n = get_user_model().objects.count()
        self.assertIsNone(self.run_job(bid))
        self.assertEqual(get_user_model().objects.count(), n)

    def test_commit_queues_the_background_job(self):
        bid, _ = self.make(paste(2))
        with mock.patch("api.people.service.enqueue_commit") as enq:
            self.commit(bid)
        enq.assert_called_once_with(bid)

    def test_invite_rate_limit(self):
        with override_settings(PEOPLE_INVITES_PER_HOUR=10):
            bid, _ = self.make(paste(6))
            self.commit(bid, action="invite")
            self.run_job(bid)
            bid2, _ = self.make(paste(6, start=100))
            r = self.commit(bid2, action="invite")
            self.assertEqual(r.status_code, 429, r.content)
            self.assertEqual(self.commit(bid2, action="create").status_code, 202)  # no invites, no limit

    def test_undo_does_not_reset_invite_cap(self):
        with override_settings(PEOPLE_INVITES_PER_HOUR=10):
            bid, _ = self.make(paste(6))
            self.commit(bid, action="invite")
            self.run_job(bid)
            self.assertEqual(self.client.post(f"{BASE}batches/{bid}/undo/").status_code, 200)
            bid2, _ = self.make(paste(6, start=100))
            r = self.commit(bid2, action="invite")
            self.assertEqual(r.status_code, 429, r.content)

    def test_invite_needs_link_address(self):
        bid, _ = self.make(paste(2))
        with override_settings(FRONTEND_URL="", SITE_URL=""), mock.patch.dict("os.environ", {"FRONTEND_URL": ""}):
            self.assertEqual(self.commit(bid, action="invite").status_code, 400)


@override_settings(PEOPLE_IMPORT_APPROVAL_ROWS=5)
class ApprovalTests(Base):
    def test_big_batch_needs_another_persons_approval(self):
        User = get_user_model()
        n = User.objects.count()
        bid, _ = self.make(paste(8))
        r = self.commit(bid)
        self.assertEqual(r.status_code, 400)  # reason missing
        r = self.commit(bid, reason="Spring cohort list")
        self.assertEqual(r.status_code, 202, r.content)
        self.assertTrue(r.json()["approval_required"])
        aid = r.json()["approval_id"]
        self.assertEqual(ImportBatch.objects.get(pk=bid).status, "preview")
        # still pending: the same call asks again, makes no second request
        r = self.commit(bid, reason="again")
        self.assertEqual(r.json()["approval_id"], aid)
        self.assertEqual(r.json()["approval_status"], "pending")
        # no self-approval: neither the requester nor a non-superuser may decide
        from api.ops.models import ApprovalRequest
        req = ApprovalRequest.objects.get(pk=aid)
        with self.assertRaises(PermissionDenied):
            approvals.decide(req, self.staff, True)
        # a superuser who is also the requester is refused as well
        own = approvals.request("other", {}, self.boss, "x")
        with self.assertRaises(PermissionDenied):
            approvals.decide(own, self.boss, True)
        approvals.decide(req, self.boss, True)
        r = self.commit(bid, reason="go")
        self.assertEqual(r.status_code, 202, r.content)
        self.assertEqual(r.json()["status"], "committing")
        self.run_job(bid)
        self.assertEqual(User.objects.count(), n + 8)
        req.refresh_from_db()
        self.assertEqual(req.status, "executed")
        self.assertTrue(AdminAuditLog.objects.filter(action="import_commit_done", approval_id=str(aid)).exists())

    def test_approval_does_not_cover_another_action_or_size(self):
        bid, _ = self.make(paste(8))
        aid = self.commit(bid, reason="r").json()["approval_id"]
        from api.ops.models import ApprovalRequest
        approvals.decide(ApprovalRequest.objects.get(pk=aid), self.boss, True)
        r = self.commit(bid, action="contact", adults_attested=False, reason="other action")
        # Fix r1: the approved request is kept as it is. A commit for another action is refused
        # and does not replace batch.approval_id; the approved action still runs.
        self.assertEqual((r.status_code, r.json()["code"]), (409, "approval_other_settings"))
        self.assertEqual(ImportBatch.objects.get(pk=bid).approval_id, aid)
        r = self.commit(bid, reason="r")
        self.assertEqual((r.status_code, r.json()["status"]), (202, "committing"))

    def test_rejected_approval_does_not_start(self):
        bid, _ = self.make(paste(8))
        aid = self.commit(bid, reason="r").json()["approval_id"]
        from api.ops.models import ApprovalRequest
        approvals.decide(ApprovalRequest.objects.get(pk=aid), self.boss, False)
        r = self.commit(bid, reason="try again")
        self.assertTrue(r.json()["approval_required"])
        self.assertNotEqual(r.json()["approval_id"], aid)
        self.assertEqual(ImportBatch.objects.get(pk=bid).status, "preview")

    def test_small_batch_needs_none(self):
        bid, _ = self.make(paste(5))
        self.assertEqual(self.commit(bid).json()["status"], "committing")


class UndoTests(Base):
    def committed(self, n=4, action="create"):
        bid, _ = self.make(paste(n))
        self.commit(bid, action=action)
        self.run_job(bid)
        return bid

    def test_undo_keeps_users_who_logged_in_set_a_password_or_paid(self):
        User = get_user_model()
        bid = self.committed(5)
        User.objects.filter(email="p0@example.test").update(last_login=timezone.now())
        u1 = User.objects.get(email="p1@example.test")
        u1.set_password(PW)
        u1.save()
        u2 = User.objects.get(email="p2@example.test")
        with mock.patch("api.payments.models.Order.objects") as orders:  # u2 has an order
            orders.filter.side_effect = lambda user: mock.Mock(exists=lambda: user.pk == u2.pk)
            r = self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(r.status_code, 200, r.content)
        left = set(User.objects.filter(email__startswith="p").values_list("email", flat=True))
        self.assertEqual(left, {"p0@example.test", "p1@example.test", "p2@example.test"})
        out = dict(ImportRow.objects.filter(batch_id=bid).values_list("row_no", "outcome"))
        self.assertEqual(out, {1: "kept_in_use", 2: "kept_in_use", 3: "kept_in_use", 4: "undone", 5: "undone"})
        self.assertEqual(r.json()["counts"]["undo"], {"kept_in_use": 3, "undone": 2})

    def test_undo_never_touches_staff_or_old_accounts(self):
        User = get_user_model()
        bid = self.committed(2)
        User.objects.filter(email="p0@example.test").update(is_staff=True)
        self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertTrue(User.objects.filter(email="p0@example.test").exists())
        self.assertFalse(User.objects.filter(email="p1@example.test").exists())

    def test_undo_window_is_24_hours(self):
        bid = self.committed(2)
        ImportBatch.objects.filter(pk=bid).update(undo_deadline=timezone.now() - timedelta(minutes=1))
        r = self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(get_user_model().objects.filter(email__startswith="p").count(), 2)

    def test_undo_twice_and_uncommitted_refused(self):
        bid = self.committed(2)
        self.assertEqual(self.client.post(f"{BASE}batches/{bid}/undo/").status_code, 200)
        self.assertEqual(self.client.post(f"{BASE}batches/{bid}/undo/").status_code, 409)
        other, _ = self.make(paste(2, start=50))
        self.assertEqual(self.client.post(f"{BASE}batches/{other}/undo/").status_code, 409)

    def test_undo_only_removes_rows_this_batch_created(self):
        User = get_user_model()
        bid = self.committed(2)
        keep = User.objects.create_user(email="other@example.test", password=PW)
        self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertTrue(User.objects.filter(pk=keep.pk).exists())


class ErrorFileTests(Base):
    def test_csv_safe(self):
        for bad in ("=1+1", "+201012345678", "-5", "@SUM(A1)", "\tx"):
            self.assertEqual(service.csv_safe(bad), "'" + bad)
        self.assertEqual(service.csv_safe("Ahmed"), "Ahmed")
        self.assertEqual(service.csv_safe(None), "")

    def test_error_file_quotes_formula_cells(self):
        text = 'name,email,phone\n=HYPERLINK("http://x"),bad-email,\nOk One,ok@example.test,\n'
        bid, _ = self.make(text)
        self.commit(bid)
        self.run_job(bid)
        r = self.client.get(f"{BASE}batches/{bid}/errors.csv")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/csv", r["Content-Type"])
        body = r.content.decode()
        self.assertIn("attachment", r["Content-Disposition"])
        self.assertIn("invalid_email", body)
        self.assertIn("'=HYPERLINK", body)
        self.assertNotIn(",=HYPERLINK", body)
        self.assertNotIn("ok@example.test", body)

    def test_invalid_and_failed_rows_keep_their_cells_others_do_not(self):
        bid, _ = self.make("name,email\nA,bad\nB,b@example.test\n")
        self.commit(bid)
        self.run_job(bid)
        raws = dict(ImportRow.objects.filter(batch_id=bid).values_list("row_no", "raw"))
        self.assertEqual(raws[1], ["A", "bad"])
        self.assertEqual(raws[2], [])


class AdapterTests(TestCase):
    def test_registry_and_contract(self):
        self.assertIsInstance(adapters.get_adapter("people"), adapters.PeopleAdapter)
        with self.assertRaises(ImproperlyConfigured):
            adapters.get_adapter("nope")

        class Roster(adapters.ImportAdapter):
            name = "roster-test"

        a = adapters.register(Roster())
        self.addCleanup(adapters.REGISTRY.pop, "roster-test")
        self.assertIs(adapters.get_adapter("roster-test"), a)
        self.assertEqual(a.validate(None, "x"), [])
        with self.assertRaises(ImproperlyConfigured):
            adapters.register(Roster())
        with self.assertRaises(NotImplementedError):
            a.apply(None, None, {})
        with self.assertRaises(NotImplementedError):
            a.undo(None, None, {})

    @override_settings(PEOPLE_IMPORT_ENABLED=True)
    def test_commit_runs_through_the_registered_adapter(self):
        calls = []

        class Spy(adapters.ImportAdapter):
            name = "spy"
            actions = ("go",)

            def validate(self, batch, action):
                calls.append("validate")
                return []

            def apply(self, batch, row, ctx):
                calls.append("apply")
                return "created_user", ""

            def undo(self, batch, row, ctx):
                calls.append("undo")
                return "undone"

        adapters.register(Spy())
        self.addCleanup(adapters.REGISTRY.pop, "spy")
        staff = get_user_model().objects.create_user(email="s@t.com", password=PW, is_staff=True)
        batch, _ = service.create_batch(staff, kind="paste", data="a@example.test\nb@example.test\n")
        ImportBatch.objects.filter(pk=batch.pk).update(adapter="spy")
        with mock.patch("api.people.service.enqueue_commit"):
            service.request_commit(staff, batch.pk, action="go", adults_attested=False)
        service.run_commit_batch(batch.pk)
        service.undo_batch(staff, batch.pk)
        self.assertEqual(calls, ["validate", "apply", "apply", "undo", "undo"])


class PermissionTests(Base):
    def routes(self):
        return [
            ("post", "batches/", {"text": "a@example.test"}), ("get", "batches/1/", None),
            ("patch", "batches/1/rows/1/", {"first_name": "x"}), ("post", "batches/1/commit/", {}),
            ("post", "batches/1/undo/", None), ("get", "batches/1/errors.csv", None),
        ]

    def call(self, client, method, path, body):
        return getattr(client, method)(BASE + path, body, format="json")

    def test_anonymous_learner_and_staff(self):
        anon = APIClient()
        learner = APIClient()
        learner.force_authenticate(self.learner)
        for m, p, b in self.routes():
            self.assertIn(self.call(anon, m, p, b).status_code, (401, 403), p)
            self.assertEqual(self.call(learner, m, p, b).status_code, 403, p)
            self.assertIn(self.call(self.client, m, p, b).status_code, (200, 201, 404, 409, 400), p)

    @override_settings(PEOPLE_IMPORT_ENABLED=False)
    def test_flag_off_is_404_for_staff_only(self):
        anon = APIClient()
        learner = APIClient()
        learner.force_authenticate(self.learner)
        for m, p, b in self.routes():
            self.assertIn(self.call(anon, m, p, b).status_code, (401, 403), p)
            self.assertEqual(self.call(learner, m, p, b).status_code, 403, p)
            self.assertEqual(self.call(self.client, m, p, b).status_code, 404, p)
        self.assertEqual(ImportBatch.objects.count(), 0)
