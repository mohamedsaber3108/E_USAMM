from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from api.practice.models import ItemInstance, ItemTemplate
from api.practice.tests_helpers import create_published


def make_template(code="t1", status="published", version=1):
    kw = dict(code=code, family="mcq_param", title="T", stem="2+{a}", version=version)
    if status == "published":
        return create_published(**kw)
    return ItemTemplate.objects.create(status=status, **kw)


class ItemInstanceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(email="u1@example.com", password="pw-not-real-123")
        self.tpl = make_template()

    def test_create_from_published(self):
        inst = ItemInstance.objects.create(
            template=self.tpl, user=self.user, seed=7, params={"a": 3},
            stem="2+3", stem_ar="٢+٣", answer_key={"value": 5}, difficulty=1.5,
        )
        self.assertEqual(inst.template_version, 1)
        self.assertEqual(inst.stem_ar, "٢+٣")
        self.assertEqual(inst.answer_key, {"value": 5})

    def test_version_copied_from_template(self):
        tpl = make_template("t2", version=4)
        self.assertEqual(ItemInstance.objects.create(template=tpl, user=self.user).template_version, 4)

    def test_non_published_templates_refused(self):
        for status in ("draft", "review", "retired"):
            tpl = make_template(f"x-{status}", status=status)
            with self.assertRaises(ValidationError, msg=status):
                ItemInstance.objects.create(template=tpl, user=self.user)
        self.assertEqual(ItemInstance.objects.count(), 0)

    def test_existing_instance_saves_after_template_retired(self):
        inst = ItemInstance.objects.create(template=self.tpl, user=self.user)
        ItemTemplate.objects.filter(pk=self.tpl.pk).update(status="retired")
        inst.refresh_from_db()
        inst.difficulty = 2.0
        inst.save()
        self.assertEqual(ItemInstance.objects.get(pk=inst.pk).difficulty, 2.0)

    def test_unique_user_template_attempt(self):
        ItemInstance.objects.create(template=self.tpl, user=self.user, attempt_no=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ItemInstance.objects.create(template=self.tpl, user=self.user, attempt_no=1)

    def test_other_attempt_user_or_template_allowed(self):
        other = get_user_model().objects.create_user(email="u2@example.com", password="pw-not-real-123")
        ItemInstance.objects.create(template=self.tpl, user=self.user, attempt_no=1)
        ItemInstance.objects.create(template=self.tpl, user=self.user, attempt_no=2)
        ItemInstance.objects.create(template=self.tpl, user=other, attempt_no=1)
        ItemInstance.objects.create(template=make_template("t3"), user=self.user, attempt_no=1)
        self.assertEqual(ItemInstance.objects.count(), 4)

    def test_anonymous_instances_allowed(self):
        ItemInstance.objects.create(template=self.tpl, user=None)
        ItemInstance.objects.create(template=self.tpl, user=None)
        self.assertEqual(ItemInstance.objects.filter(user=None).count(), 2)

    def test_no_serializer_exposes_answer_key(self):
        from api.practice import serializers

        for name in dir(serializers):
            cls = getattr(serializers, name)
            meta = getattr(cls, "Meta", None)
            if getattr(meta, "model", None) in (ItemInstance, ItemTemplate):
                fields = getattr(meta, "fields", None)
                self.assertIsInstance(fields, (list, tuple), name)
                for banned in ("answer_key", "answer_spec", "worked_solution", "validation_report"):
                    self.assertNotIn(banned, fields, name)
