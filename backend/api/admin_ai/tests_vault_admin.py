"""P18-S2-T27: Django admin for the vault credential model shows no secret and refuses add."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from api.admin_ai.models import AIProviderCredential

User = get_user_model()
CANARY = "CIPHERTEXT-CANARY-0001"


class VaultAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.cred = AIProviderCredential.objects.create(
            provider="bedrock", label="main", encrypted_secret=CANARY, fingerprint="abc123",
        )

    def setUp(self):
        self.client.force_login(self.root)

    def test_add_is_refused(self):
        url = reverse("admin:admin_ai_aiprovidercredential_add")
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url, {"provider": "bedrock", "label": "x"}).status_code, 403)
        self.assertEqual(AIProviderCredential.objects.count(), 1)

    def test_list_and_detail_never_show_the_secret(self):
        listing = self.client.get(reverse("admin:admin_ai_aiprovidercredential_changelist"))
        self.assertEqual(listing.status_code, 200)
        self.assertNotContains(listing, CANARY)
        detail = self.client.get(reverse("admin:admin_ai_aiprovidercredential_change", args=[self.cred.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertNotContains(detail, CANARY)
        self.assertNotContains(detail, "encrypted_secret")

    def test_change_and_delete_are_refused(self):
        change = reverse("admin:admin_ai_aiprovidercredential_change", args=[self.cred.pk])
        self.client.post(change, {"label": "changed"})
        self.cred.refresh_from_db()
        self.assertEqual(self.cred.label, "main")
        delete = reverse("admin:admin_ai_aiprovidercredential_delete", args=[self.cred.pk])
        self.assertEqual(self.client.post(delete, {"post": "yes"}).status_code, 403)
        self.assertEqual(AIProviderCredential.objects.count(), 1)
