"""C6 fix1: edit blocked after approve, no writes on GET, paging and filters, masked sender, urgent handled."""
from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.notifications.inbox_review import mask_email
from api.notifications.models_inbox import InboxMessage
from api.notifications.tests_inbox_draft import make_message
from api.users.models import User

BASE = "/api/v1/notifications/admin/inbox/messages/"
CLASSIFY = "/api/v1/notifications/admin/inbox/classify/"
ON = dict(INBOX_FETCH_ENABLED=True, INBOX_AI_DRAFT_ENABLED=True)


def url(pk, action=""):
    return f"{BASE}{pk}/{action + '/' if action else ''}"


@override_settings(**ON)
class ReviewFix1Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)
        cls.boss = User.objects.create_superuser(email="boss@t.local", password="pw12345!")

    def api(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    def drafted(self, **kw):
        m = make_message(**kw)
        m.draft_text, m.review_state, m.category = "Press Start.", "drafted", "question"
        m.save()
        return m

    # 1. edit after approve
    def test_edit_after_approve_is_409_with_both_languages_and_text_unchanged(self):
        m = self.drafted()
        c = self.api(self.staff)
        self.assertEqual(c.post(url(m.pk, "approve"), {}, format="json").status_code, 200)
        r = c.post(url(m.pk, "edit"), {"draft_text": "Changed"}, format="json")
        body = r.json()
        self.assertEqual((r.status_code, body["code"]), (409, "already_final"))
        self.assertIn("cannot be edited", body["detail"])
        self.assertIn("لا يمكن تعديله", body["detail_ar"])
        m.refresh_from_db()
        self.assertEqual((m.draft_text, m.review_state), ("Press Start.", "approved"))

    def test_edit_after_sent_is_409(self):
        m = self.drafted()
        InboxMessage.objects.filter(pk=m.pk).update(review_state="sent")
        r = self.api(self.staff).post(url(m.pk, "edit"), {"draft_text": "Changed"}, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "already_final"))

    # 2. no writes on GET
    def test_list_and_detail_get_write_nothing(self):
        make_message(subject="Delete", body="Please delete my account and all my data")  # category still empty
        m = make_message()
        c = self.api(self.staff)
        before = list(InboxMessage.objects.order_by("id").values())
        audits = AdminAuditLog.objects.count()
        self.assertEqual(c.get(BASE).status_code, 200)
        self.assertEqual(c.get(url(m.pk)).status_code, 200)
        self.assertEqual(list(InboxMessage.objects.order_by("id").values()), before)
        self.assertEqual(AdminAuditLog.objects.count(), audits)
        self.assertEqual(InboxMessage.objects.exclude(category="").count(), 0)

    def test_classify_is_an_explicit_post(self):
        make_message(subject="Delete", body="Please delete my account and all my data")
        c = self.api(self.staff)
        self.assertEqual(c.get(CLASSIFY).status_code, 405)
        self.assertEqual(c.post(CLASSIFY, {}, format="json").json(), {"classified": 1})
        self.assertEqual(InboxMessage.objects.exclude(category="").count(), 1)

    # 3. paging and filters
    def test_page_size_is_capped_and_offset_pages(self):
        for _ in range(5):
            make_message()
        c = self.api(self.staff)
        body = c.get(BASE, {"limit": 2, "offset": 2}).json()
        self.assertEqual((body["count"], len(body["results"]), body["limit"], body["offset"]), (5, 2, 2, 2))
        self.assertEqual(c.get(BASE, {"limit": 100000}).json()["limit"], 100)
        self.assertEqual(c.get(BASE, {"limit": "x"}).status_code, 400)

    def test_filters_status_assignee_urgent_and_date(self):
        a = make_message()
        b = make_message(subject="Help", body="I want to end my life", category="crisis")
        old = make_message()
        InboxMessage.objects.filter(pk=a.pk).update(status="handled", assigned_to=self.staff)
        InboxMessage.objects.filter(pk=old.pk).update(received_at=timezone.now() - timedelta(days=10))
        c = self.api(self.staff)
        ids = lambda **p: {r["id"] for r in c.get(BASE, p).json()["results"]}  # noqa: E731
        self.assertEqual(ids(status="handled"), {a.pk})
        self.assertEqual(ids(assigned=self.staff.pk), {a.pk})
        self.assertEqual(ids(assigned="none"), {b.pk, old.pk})
        self.assertEqual(ids(urgent="1"), {b.pk})
        today = timezone.now().date().isoformat()
        self.assertEqual(ids(received_from=today), {a.pk, b.pk})
        self.assertEqual(ids(received_to=(timezone.now() - timedelta(days=5)).date().isoformat()), {old.pk})
        self.assertEqual(c.get(BASE, {"received_from": "nope"}).status_code, 400)
        self.assertEqual(c.get(BASE, {"assigned": "nope"}).status_code, 400)

    # 4. masked sender
    def test_mask_email_shape(self):
        self.assertEqual(mask_email("ann@t.local"), "a***@t.local")
        self.assertEqual(mask_email("bad"), "***")

    def test_staff_sees_masked_sender_superuser_sees_full(self):
        m = make_message(sender="ann@t.local")
        for path in (BASE, url(m.pk)):
            staff_json = self.api(self.staff).get(path).json()
            boss_json = self.api(self.boss).get(path).json()
            staff_row = staff_json["results"][0] if "results" in staff_json else staff_json
            boss_row = boss_json["results"][0] if "results" in boss_json else boss_json
            self.assertEqual(staff_row["sender_email"], "a***@t.local")
            self.assertEqual(boss_row["sender_email"], "ann@t.local")
        r = self.api(self.staff).post(url(m.pk, "assign"), {"user_id": None}, format="json")
        self.assertEqual(r.json()["sender_email"], "a***@t.local")

    # 5. urgent: handled, not rejected
    def test_urgent_cannot_be_rejected_but_can_be_marked_handled(self):
        m = make_message(subject="Help", body="I want to end my life")
        c = self.api(self.staff)
        r = c.post(url(m.pk, "reject"), {"reason": "no"}, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "urgent_use_handled"))
        r = c.post(url(m.pk, "handled"), {}, format="json")
        self.assertEqual((r.status_code, r.json()["status"]), (200, "handled"))
        self.assertEqual(InboxMessage.objects.get(pk=m.pk).review_state, "new")
        self.assertTrue(AdminAuditLog.objects.filter(reason="inbox_handled").exists())
