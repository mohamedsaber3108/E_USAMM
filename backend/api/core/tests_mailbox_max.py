"""RQ-013: the mailbox list tells the page the limit from the ops.mailboxes_max registry row."""
import json

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.billing.models import FeatureDefinition
from api.core.models import GmailAccount

User = get_user_model()
LIST_URL = "/api/v1/admin/mailboxes/"


@override_settings(MAILBOX_ADMIN_API_ENABLED=True)
class MailboxMaxTests(TestCase):
    def setUp(self):
        root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        self.client = APIClient()
        self.client.force_authenticate(root)
        GmailAccount.objects.create(name="Ops", email="ops@t.local", provider="smtp")

    def test_no_row_means_null_not_a_code_default(self):
        self.assertIsNone(self.client.get(LIST_URL).json()["max_mailboxes"])

    def test_limit_comes_from_registry_and_follows_an_edit(self):
        call_command("seed_entitlement_registry", verbosity=0)
        self.assertEqual(self.client.get(LIST_URL).json()["max_mailboxes"], 5)
        FeatureDefinition.objects.filter(key="ops.mailboxes_max").update(default_value=2)
        self.assertEqual(self.client.get(LIST_URL).json()["max_mailboxes"], 2)

    def test_list_shows_updated_at_and_no_secret_fields(self):
        item = self.client.get(LIST_URL).json()["results"][0]
        self.assertTrue(item["updated_at"])
        self.assertNotIn("ciphertext", json.dumps(item))
