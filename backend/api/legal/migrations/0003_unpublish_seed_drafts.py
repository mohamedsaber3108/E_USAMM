"""
Make the seeded placeholder policy versions NON-public.

The 0002 seed created draft placeholders with status='current' (public canonical),
which would expose [REQUIRES LEGAL REVIEW] text to real users. Flip those seeded
'1.0.0-draft' versions to status='draft' so they are no longer served to the
public — they remain visible to staff via admin preview (?preview=1) until the
owner publishes legally-approved text as a new 'published' version.

Idempotent + reversible.
"""

from django.db import migrations


def unpublish(apps, schema_editor):
    PolicyVersion = apps.get_model("legal", "PolicyVersion")
    PolicyVersion.objects.filter(version="1.0.0-draft", status="current").update(status="draft")


def republish(apps, schema_editor):
    PolicyVersion = apps.get_model("legal", "PolicyVersion")
    PolicyVersion.objects.filter(version="1.0.0-draft", status="draft").update(status="current")


class Migration(migrations.Migration):

    dependencies = [("legal", "0002_seed_legal_baseline")]

    operations = [migrations.RunPython(unpublish, republish)]
