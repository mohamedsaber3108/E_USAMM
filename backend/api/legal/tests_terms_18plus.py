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

    def test_copies_published_body_not_a_newer_unpublished_one(self):
        policy = Policy.objects.get(policy_type="terms")
        PolicyVersion.objects.filter(policy=policy, version=mig.VERSION).delete()
        # The seeded Terms are drafts; publish the English one for this test.
        pub = PolicyVersion.objects.filter(
            policy=policy, language="en", jurisdiction="default", audience="all"
        ).exclude(status="retired").first()
        pub.status = "published"
        pub.save()
        PolicyVersion.objects.create(
            policy=policy, language="en", jurisdiction="default", audience="all",
            version="9.9.9", title="newer", body="NEWER-UNPUBLISHED-BODY", status="approved",
        )
        mig.add_clause(django_apps, None)
        v = PolicyVersion.objects.get(policy=policy, language="en", version=mig.VERSION)
        self.assertTrue(v.body.startswith(pub.body))
        self.assertNotIn("NEWER-UNPUBLISHED-BODY", v.body)

    def test_version_string_fits_the_column(self):
        self.assertLessEqual(len(mig.VERSION), PolicyVersion._meta.get_field("version").max_length)
