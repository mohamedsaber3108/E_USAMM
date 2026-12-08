"""P24-A1 PR2 round 2: judge findings (invite caps, approval freeze, daily cap, purge, resume, locks, safe undo)."""
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import models
from django.db.models import ProtectedError
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Grant
from api.core.models import AdminAuditLog
from api.ops import services as approvals
from api.ops.models import ApprovalRequest
from api.people import adapters, service
from api.people.models import ImportBatch, ImportRow
from api.people.tests_commit import BASE, Base, paste


class InviteCapTests(Base):
    def test_queued_invites_of_other_batches_count(self):  # SECURITY 1
        with override_settings(PEOPLE_INVITES_PER_HOUR=10):
            a, _ = self.make(paste(6))
            self.assertEqual(self.commit(a, action="invite").status_code, 202)  # queued, job NOT run
            b, _ = self.make(paste(6, start=100))
            self.assertEqual(self.commit(b, action="invite").status_code, 429)

    def test_global_cap_across_staff(self):
        with override_settings(PEOPLE_INVITES_ALL_PER_HOUR=10):
            a, _ = self.make(paste(6))
            self.assertEqual(self.commit(a, action="invite").status_code, 202)
            other = APIClient()
            other.force_authenticate(self.boss)
            r = other.post(BASE + "batches/", {"text": paste(6, start=100)}, format="json")
            with self.captureOnCommitCallbacks(execute=True):
                r = other.post(f"{BASE}batches/{r.json()['id']}/commit/",
                               {"action": "invite", "adults_attested": True}, format="json")
            self.assertEqual(r.status_code, 429)

    def test_daily_cap(self):
        with override_settings(PEOPLE_INVITES_PER_DAY=10):
            a, _ = self.make(paste(6))
            self.commit(a, action="invite")
            self.run_job(a)
            ImportRow.objects.filter(batch_id=a).update(acted_at=timezone.now() - timedelta(hours=5))
            b, _ = self.make(paste(6, start=100))
            self.assertEqual(self.commit(b, action="invite").status_code, 429)


@override_settings(PEOPLE_IMPORT_APPROVAL_ROWS=5)
class ApprovalFreezeTests(Base):
    def test_batch_frozen_while_approval_open(self):  # SECURITY 2
        bid, _ = self.make(paste(8))
        aid = self.commit(bid, reason="r").json()["approval_id"]
        url = f"{BASE}batches/{bid}/rows/1/"
        self.assertEqual(self.client.patch(url, {"first_name": "Z"}, format="json").status_code, 409)
        approvals.decide(ApprovalRequest.objects.get(pk=aid), self.boss, True)
        self.assertEqual(self.client.patch(url, {"first_name": "Z"}, format="json").status_code, 409)

    def test_edit_after_rejection_needs_a_new_approval(self):
        bid, _ = self.make(paste(8))
        aid = self.commit(bid, reason="r").json()["approval_id"]
        approvals.decide(ApprovalRequest.objects.get(pk=aid), self.boss, False)
        url = f"{BASE}batches/{bid}/rows/1/"
        self.assertEqual(self.client.patch(url, {"first_name": "Z"}, format="json").status_code, 200)
        r = self.commit(bid, reason="again")
        self.assertTrue(r.json()["approval_required"])
        self.assertNotEqual(r.json()["approval_id"], aid)

    def test_splitting_into_small_batches_still_needs_approval(self):  # SECURITY 3
        first, _ = self.make(paste(3))
        self.assertEqual(self.commit(first).json()["status"], "committing")
        second, _ = self.make(paste(3, start=50))
        r = self.commit(second, reason="second half")
        self.assertTrue(r.json()["approval_required"])  # 3 + 3 > 5 in 24 hours
        self.assertEqual(ImportBatch.objects.get(pk=second).status, "preview")

    def test_old_commits_do_not_count(self):
        first, _ = self.make(paste(3))
        self.commit(first)
        ImportBatch.objects.filter(pk=first).update(commit_started_at=timezone.now() - timedelta(hours=25))
        second, _ = self.make(paste(3, start=50))
        self.assertEqual(self.commit(second).json()["status"], "committing")


class PurgeTests(Base):
    def old(self, bid, hours=25):
        ImportBatch.objects.filter(pk=bid).update(created_at=timezone.now() - timedelta(hours=hours))

    def test_stale_preview_loses_cells_and_personal_data(self):  # SECURITY 4
        bid, _ = self.make(paste(3))
        self.old(bid)
        out = StringIO()
        call_command("purge_import_cells", stdout=out)
        self.assertIn("expired=1", out.getvalue())
        b = ImportBatch.objects.get(pk=bid)
        self.assertEqual(b.status, "expired")
        self.assertEqual(b.counts["new"], 3)  # status numbers stay
        for r in ImportRow.objects.filter(batch_id=bid):
            self.assertEqual((r.raw, r.normalized, r.existing), ([], {}, {}))
        self.assertEqual(self.commit(bid).status_code, 409)

    def test_fresh_preview_is_kept(self):
        bid, _ = self.make(paste(3))
        service.purge_stale()
        self.assertEqual(ImportBatch.objects.get(pk=bid).status, "preview")
        self.assertTrue(ImportRow.objects.filter(batch_id=bid).exclude(raw=[]).exists())

    def test_failed_rows_lose_cells_after_ttl(self):
        bid, _ = self.make("name,email\nA,bad\nB,b@example.test\n")
        self.commit(bid)
        self.run_job(bid)
        self.assertEqual(ImportRow.objects.get(batch_id=bid, row_no=1).raw, ["A", "bad"])
        service.purge_stale()  # too early
        self.assertEqual(ImportRow.objects.get(batch_id=bid, row_no=1).raw, ["A", "bad"])
        ImportBatch.objects.filter(pk=bid).update(committed_at=timezone.now() - timedelta(hours=25))
        service.purge_stale()
        r = ImportRow.objects.get(batch_id=bid, row_no=1)
        self.assertEqual((r.raw, r.normalized, r.outcome, r.error), ([], {}, "error", "invalid_email"))


class ResumeTests(Base):
    def test_failed_batch_resumes_and_finishes_idempotently(self):  # ENG 1
        User = get_user_model()
        bid, _ = self.make(paste(4))
        self.commit(bid)
        real = adapters.PeopleAdapter.apply
        seen = []

        def flaky(self_, batch, row, ctx):
            seen.append(row.row_no)
            if row.row_no == 3 and len(seen) < 4:
                raise KeyboardInterrupt  # kills the job, not caught by except Exception
            return real(self_, batch, row, ctx)

        with mock.patch.object(adapters.PeopleAdapter, "apply", flaky):
            with self.assertRaises(KeyboardInterrupt):
                self.run_job(bid)
        ImportBatch.objects.filter(pk=bid).update(status="failed")
        self.assertEqual(User.objects.filter(email__startswith="p").count(), 2)
        with mock.patch("api.people.service.enqueue_commit") as enq, self.captureOnCommitCallbacks(execute=True):
            service.resume_batch(bid)
        enq.assert_called_once_with(bid)
        self.assertEqual(self.run_job(bid).status, "committed")
        self.assertEqual(User.objects.filter(email__startswith="p").count(), 4)  # no row done twice

    def test_stalled_batch_resumes_but_a_live_one_does_not(self):
        bid, _ = self.make(paste(2))
        self.commit(bid)
        with self.assertRaises(service.ImportRefused):
            service.resume_batch(bid)
        ImportBatch.objects.filter(pk=bid).update(heartbeat_at=timezone.now() - timedelta(hours=2))
        with mock.patch("api.people.service.enqueue_commit"), self.captureOnCommitCallbacks(execute=True):
            service.resume_batch(bid)
        self.assertEqual(self.run_job(bid).status, "committed")

    def test_resume_command_refuses_a_batch_that_is_fine(self):
        from django.core.management.base import CommandError

        bid, _ = self.make(paste(2))
        with self.assertRaises(CommandError):
            call_command("resume_import_batch", str(bid))

    def test_failed_batch_can_be_undone(self):
        User = get_user_model()
        bid, _ = self.make(paste(3))
        self.commit(bid)
        self.run_job(bid)
        ImportBatch.objects.filter(pk=bid).update(status="failed", undo_deadline=None)
        r = self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(User.objects.filter(email__startswith="p").count(), 0)

    def test_stalled_batch_can_be_undone(self):
        bid, _ = self.make(paste(2))
        self.commit(bid)
        self.assertEqual(self.client.post(f"{BASE}batches/{bid}/undo/").status_code, 409)  # still alive
        ImportBatch.objects.filter(pk=bid).update(heartbeat_at=timezone.now() - timedelta(hours=2))
        self.assertEqual(self.client.post(f"{BASE}batches/{bid}/undo/").status_code, 200)


class RowLockTests(Base):
    def test_rows_are_locked_with_skip_locked_and_no_join(self):  # ENG 2
        bid, _ = self.make(paste(2))
        self.commit(bid)
        seen = []
        orig = models.QuerySet.select_for_update

        def spy(qs, *a, **k):
            seen.append(k)
            return orig(qs, *a, **k)

        with mock.patch.object(models.QuerySet, "select_for_update", spy):
            self.run_job(bid)
        self.assertIn({"skip_locked": True, "of": ("self",)}, seen)

    def test_a_row_held_by_another_worker_is_left_and_batch_not_finished(self):
        bid, _ = self.make(paste(2))
        self.commit(bid)
        with mock.patch.object(service, "_take_row", return_value=None):
            self.assertEqual(self.run_job(bid).status, "committing")
        self.assertEqual(self.run_job(bid).status, "committed")


class SafeUndoTests(Base):
    def committed(self, n=3):
        bid, _ = self.make(paste(n))
        self.commit(bid)
        self.run_job(bid)
        return bid

    def test_users_with_grants_or_enrolments_are_kept(self):  # DATA 1
        User = get_user_model()
        bid = self.committed(3)
        Grant.objects.create(user=User.objects.get(email="p0@example.test"), code="x.y")
        u1 = User.objects.get(email="p1@example.test")
        with mock.patch("api.courses.models.CourseEnrollment.objects") as en:
            en.filter.side_effect = lambda user: mock.Mock(exists=lambda: user.pk == u1.pk)
            r = self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(set(User.objects.filter(email__startswith="p").values_list("email", flat=True)),
                         {"p0@example.test", "p1@example.test"})
        out = dict(ImportRow.objects.filter(batch_id=bid).values_list("row_no", "outcome"))
        self.assertEqual(out, {1: "kept_in_use", 2: "kept_in_use", 3: "undone"})

    def test_one_protected_error_does_not_stop_the_undo(self):  # DATA 2
        User = get_user_model()
        bid = self.committed(4)
        real = User.delete

        def delete(self_, *a, **k):
            if self_.email == "p1@example.test":
                raise ProtectedError("protected", [self_])
            return real(self_, *a, **k)

        with mock.patch.object(User, "delete", delete):
            r = self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["counts"]["undo"], {"undone": 3, "kept_in_use": 1})
        self.assertEqual(list(User.objects.filter(email__startswith="p").values_list("email", flat=True)),
                         ["p1@example.test"])

    def test_an_unexpected_row_failure_is_reported_and_undo_can_be_retried(self):
        User = get_user_model()
        bid = self.committed(3)
        real = adapters.PeopleAdapter.undo

        def undo(self_, batch, row, ctx):
            if row.row_no == 2:
                raise RuntimeError("boom")
            return real(self_, batch, row, ctx)

        with mock.patch.object(adapters.PeopleAdapter, "undo", undo):
            r = self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(r.json()["counts"]["undo"], {"undone": 2, "undo_failed": 1})
        self.assertEqual(r.json()["status"], "committed")  # still open
        self.assertEqual(User.objects.filter(email__startswith="p").count(), 1)
        r = self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(r.json()["status"], "undone")
        self.assertEqual(User.objects.filter(email__startswith="p").count(), 0)

    def test_audit_lists_ids_not_emails(self):  # DATA 3
        User = get_user_model()
        bid = self.committed(3)
        keep = User.objects.get(email="p0@example.test")
        User.objects.filter(pk=keep.pk).update(last_login=timezone.now())
        gone = list(User.objects.exclude(pk=keep.pk).filter(email__startswith="p").values_list("pk", flat=True))
        self.client.post(f"{BASE}batches/{bid}/undo/")
        ch = AdminAuditLog.objects.get(action="import_undone").changes
        self.assertEqual(ch["kept_user_ids"], [keep.pk])
        self.assertEqual(sorted(ch["deleted_user_ids"]), sorted(gone))
        self.assertNotIn("example.test", str(ch))
