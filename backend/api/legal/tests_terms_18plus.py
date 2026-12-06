from importlib import import_module

from django.apps import apps as django_apps
from django.test import TestCase

from api.legal.models import Policy, PolicyVersion, PUBLIC_STATUSES

mig = import_module("api.legal.migrations.0006_terms_18plus_draft")


class Terms18PlusDraftTests(TestCase):
    def test_adds_draft_only_and_never_public(self):
        policy = Policy.objects.get(policy_type="terms")
        before = PolicyVersion.objects.filter(policy=policy).exclude(version=mig.VERSION).count()
        mig.add_clause(django_apps, None)
        mig.add_clause(django_apps, None)  # idempotent
        new = PolicyVersion.objects.filter(policy=policy, version=mig.VERSION)
        self.assertEqual(new.count(), 2)  # en + ar
        for v in new:
            self.assertEqual(v.status, "draft")
            self.assertNotIn(v.status, PUBLIC_STATUSES)
            self.assertTrue(v.requires_legal_review)
        self.assertIn("18", new.get(language="en").body)
        self.assertIn("18", new.get(language="ar").body)
        after = PolicyVersion.objects.filter(policy=policy).exclude(version=mig.VERSION).count()
        self.assertEqual(before, after)  # no existing version changed or added
