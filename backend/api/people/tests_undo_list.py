"""WG-4: GET batches/ lists my batches that can still be undone (24 hour window). Counts only."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.people.models import ImportBatch

URL = "/api/v1/admin/import/batches/"
PW = "pw-12345-x"


@override_settings(PEOPLE_IMPORT_ENABLED=True)
class UndoListTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.other = User.objects.create_user(email="o@t.com", password=PW, is_staff=True)
        self.boss = User.objects.create_user(email="boss@t.com", password=PW, is_staff=True, is_superuser=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)
        self.now = timezone.now()

    def batch(self, actor, status="committed", hours=5, **kw):
        return ImportBatch.objects.create(
            actor=actor, source_hash="h", source_kind="paste", status=status, action="create",
            committed_at=self.now, undo_deadline=self.now + timedelta(hours=hours), **kw,
        )

    def get(self, user):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c.get(URL)

    def test_lists_only_open_undo_windows_of_my_batches(self):
        mine = self.batch(self.staff)
        self.batch(self.staff, hours=-1)  # window over
        self.batch(self.staff, status="undone")
        self.batch(self.staff, status="preview")
        self.batch(self.other)  # someone else's
        r = self.get(self.staff)
        self.assertEqual(r.status_code, 200)
        self.assertEqual([b["id"] for b in r.json()["results"]], [mine.pk])
        self.assertNotIn("rows", r.json()["results"][0])

    def test_super_admin_sees_every_open_batch(self):
        self.batch(self.staff)
        self.batch(self.other)
        self.assertEqual(len(self.get(self.boss).json()["results"]), 2)

    def test_answers_401_403_and_404_when_flag_off(self):
        self.assertEqual(self.get(None).status_code, 401)
        self.assertEqual(self.get(self.learner).status_code, 403)
        with override_settings(PEOPLE_IMPORT_ENABLED=False):
            self.assertEqual(self.get(self.staff).status_code, 404)
