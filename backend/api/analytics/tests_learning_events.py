"""T1 tests: LearningEvent model and services.learning_events.emit()."""

import uuid
from unittest import mock

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase

from api.admin_ai.models import FeatureFlag
from api.analytics.models import LearningEvent
from services import learning_events
from services.learning_events import emit, validate_payload, InvalidEventData

User = get_user_model()


def flag(on=True):
    FeatureFlag.objects.update_or_create(key="learning_events", defaults={"enabled": on})


class EmitBase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="le@t.com", password="pw-Strong-123!")
        flag(True)


class FlagTests(EmitBase):
    def test_default_off_without_row(self):
        FeatureFlag.objects.all().delete()
        self.assertIsNone(emit(self.user, "attempted", "card", "1"))
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_flag_row_off_is_noop(self):
        flag(False)
        self.assertIsNone(emit(self.user, "attempted", "card", "1"))
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_flag_on_writes(self):
        ev = emit(self.user, "attempted", "card", 7, context={"course": 3}, result={"success": True})
        self.assertIsNotNone(ev)
        ev.refresh_from_db()
        self.assertEqual(ev.object_id, "7")
        self.assertEqual(ev.context, {"course": 3})
        self.assertEqual(ev.result, {"success": True})


class ValidatorTests(EmitBase):
    def refused(self, **kw):
        before = LearningEvent.objects.count()
        self.assertIsNone(emit(self.user, "answered", "card", "1", **kw))
        self.assertEqual(LearningEvent.objects.count(), before)

    def test_free_text_key_refused(self):
        self.refused(context={"answer_text": "abc"})
        self.refused(result={"message": "hello"})
        self.refused(context={"course": 1, "note": "x"})

    def test_sentence_value_refused(self):
        self.refused(context={"card": "my answer is forty two"})

    def test_long_string_refused(self):
        self.refused(context={"card": "a" * 33})
        self.refused(context={"card": "a" * 5000})

    def test_nested_and_list_refused(self):
        self.refused(context={"course": {"id": 1}})
        self.refused(context={"course": [1, 2]})
        self.refused(result={"score": {"a": {"b": 1}}})

    def test_none_and_bytes_refused(self):
        self.refused(context={"course": None})
        self.refused(context={"course": b"x"})

    def test_non_dict_refused(self):
        self.refused(context=["course"])
        self.refused(context="course=1")

    def test_nan_inf_and_huge_refused(self):
        self.refused(result={"score": float("nan")})
        self.refused(result={"score": float("inf")})
        self.refused(result={"score": 10 ** 30})

    def test_bool_as_string_stays_a_string(self):
        ev = emit(self.user, "answered", "card", "1", result={"success": "true"})
        self.assertEqual(ev.result, {"success": "true"})
        self.assertIsInstance(ev.result["success"], str)

    def test_real_bool_stays_bool(self):
        ev = emit(self.user, "answered", "card", "1", result={"success": False})
        self.assertIs(ev.result["success"], False)

    def test_uuid_values_ok(self):
        u = uuid.uuid4()
        ev = emit(self.user, "answered", "card", u, context={"card": u, "lesson": str(u)})
        ev.refresh_from_db()
        self.assertEqual(ev.object_id, str(u))
        self.assertEqual(ev.context, {"card": str(u), "lesson": str(u)})

    def test_numbers_and_enum_ok(self):
        ev = emit(self.user, "answered", "card", "1",
                  context={"difficulty": "hard", "hint_level": 2},
                  result={"score": 0.75, "duration_sec": 12, "rating": "good"})
        self.assertEqual(ev.result["score"], 0.75)

    def test_none_payload_is_empty(self):
        ev = emit(self.user, "answered", "card", "1")
        self.assertEqual((ev.context, ev.result), ({}, {}))

    def test_validate_payload_raises(self):
        with self.assertRaises(InvalidEventData):
            validate_payload({"free": "x"})

    def test_unknown_verb_refused(self):
        self.assertIsNone(emit(self.user, "wrote_essay", "card", "1"))
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_bad_object_fields_refused(self):
        self.assertIsNone(emit(self.user, "answered", "", "1"))
        self.assertIsNone(emit(self.user, "answered", "card", ""))
        self.assertIsNone(emit(self.user, "answered", "card", "x" * 65))
        self.assertIsNone(emit(self.user, "answered", "card", "has space"))
        self.assertIsNone(emit(self.user, "answered", "card", None))
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_missing_actor_refused(self):
        self.assertIsNone(emit(None, "answered", "card", "1"))
        self.assertIsNone(emit(User(), "answered", "card", "1"))
        self.assertEqual(LearningEvent.objects.count(), 0)


class DedupeTests(EmitBase):
    def test_second_emit_is_noop(self):
        key = f"done:{self.user.pk}:l5"
        first = emit(self.user, "completed", "lesson", "5", dedupe_key=key)
        second = emit(self.user, "completed", "lesson", "5", dedupe_key=key)
        self.assertIsNotNone(first)
        self.assertIsNone(second)
        self.assertEqual(LearningEvent.objects.count(), 1)

    def test_no_key_allows_many(self):
        emit(self.user, "attempted", "card", "1")
        emit(self.user, "attempted", "card", "1")
        self.assertEqual(LearningEvent.objects.count(), 2)

    def test_race_on_unique_returns_none(self):
        k = f"k1:{self.user.pk}"
        emit(self.user, "completed", "lesson", "5", dedupe_key=k)
        # Pretend the pre-check missed it: the unique constraint still holds.
        with mock.patch("api.analytics.models.LearningEvent.objects.filter") as f:
            f.return_value.exists.return_value = False
            self.assertIsNone(emit(self.user, "completed", "lesson", "5", dedupe_key=k))
        self.assertEqual(LearningEvent.objects.count(), 1)

    def test_bad_dedupe_key_refused(self):
        self.assertIsNone(emit(self.user, "completed", "lesson", "5", dedupe_key="a b"))
        self.assertIsNone(emit(self.user, "completed", "lesson", "5", dedupe_key="k" * 101))
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_dedupe_key_without_actor_id_refused(self):
        other = User.objects.create_user(email="le2@t.com", password="pw-Strong-123!")
        self.assertIsNone(emit(self.user, "completed", "lesson", "5", dedupe_key="done:l5"))
        # Another learner's id does not count.
        self.assertIsNone(emit(self.user, "completed", "lesson", "5",
                               dedupe_key=f"done:{other.pk}:l5"))
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_dedupe_key_actor_id_must_be_whole_segment(self):
        user = User.objects.create_user(email="le3@t.com", password="pw-Strong-123!")
        key = f"done:{user.pk}0:l5"  # e.g. 5 vs 50
        self.assertIsNone(emit(user, "completed", "lesson", "5", dedupe_key=key))

    def test_dedupe_key_with_actor_id_ok(self):
        ev = emit(self.user, "completed", "lesson", "5", dedupe_key=f"done:{self.user.pk}:l5")
        self.assertIsNotNone(ev)


class SessionKeyTests(EmitBase):
    def test_uuid_session_ok(self):
        u = uuid.uuid4()
        ev = emit(self.user, "answered", "card", "1", context={"session": str(u)})
        self.assertEqual(ev.context, {"session": str(u)})
        ev2 = emit(self.user, "answered", "card", "1", context={"session": u})
        self.assertEqual(ev2.context, {"session": str(u)})

    def test_validate_payload_session(self):
        u = str(uuid.uuid4())
        self.assertEqual(validate_payload({"session": u}), {"session": u})
        with self.assertRaises(InvalidEventData):
            validate_payload({"session": "a" * 32})

    def test_django_session_key_refused(self):
        key = "abcdefghijklmnopqrstuvwxyz012345"  # 32 chars, like session_key
        self.assertEqual(len(key), 32)
        self.assertIsNone(emit(self.user, "answered", "card", "1", context={"session": key}))
        # 32 hex chars without hyphens (uuid4().hex) is also not accepted.
        self.assertIsNone(emit(self.user, "answered", "card", "1",
                               context={"session": uuid.uuid4().hex}))
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_other_strings_refused(self):
        for bad in ("abc", "1", "enum_value", "not-a-uuid", 5, True, None):
            self.assertIsNone(
                emit(self.user, "answered", "card", "1", context={"session": bad}), bad)
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_session_in_result_also_checked(self):
        self.assertIsNone(emit(self.user, "answered", "card", "1", result={"session": "abc"}))


class NeverRaisesTests(EmitBase):
    def test_db_error_is_swallowed(self):
        with mock.patch("api.analytics.models.LearningEvent.objects.create",
                        side_effect=RuntimeError("db down")):
            self.assertIsNone(emit(self.user, "attempted", "card", "1"))

    def test_flag_lookup_error_is_swallowed(self):
        with mock.patch("api.admin_ai.flags.is_enabled", side_effect=RuntimeError("x")):
            self.assertIsNone(emit(self.user, "attempted", "card", "1"))

    def test_weird_inputs_do_not_raise(self):
        for bad in (object(), 1.5, [], {}, b"x", "x" * 10000):
            self.assertIsNone(emit(self.user, bad, bad, bad, context=bad, result=bad, dedupe_key=bad))

    def test_failure_inside_transaction_keeps_caller_usable(self):
        from django.db import transaction

        with transaction.atomic():
            k = f"k2:{self.user.pk}"
            emit(self.user, "completed", "lesson", "5", dedupe_key=k)
            with mock.patch("api.analytics.models.LearningEvent.objects.filter") as f:
                f.return_value.exists.return_value = False
                emit(self.user, "completed", "lesson", "5", dedupe_key=k)
            # The outer transaction is still alive.
            self.assertEqual(LearningEvent.objects.count(), 1)

    def test_log_has_no_payload(self):
        with self.assertLogs(learning_events.logger, level="WARNING") as cm:
            emit(self.user, "answered", "card", "1", context={"note": "secret words"})
        self.assertNotIn("secret words", "\n".join(cm.output))


class ModelTests(EmitBase):
    def test_indexes_exist(self):
        with connection.cursor() as cur:
            names = set(
                connection.introspection.get_constraints(
                    cur, LearningEvent._meta.db_table).keys()
            )
        self.assertIn("le_actor_ts_idx", names)
        self.assertIn("le_object_idx", names)

    def test_dedupe_key_unique_in_db(self):
        with connection.cursor() as cur:
            cons = connection.introspection.get_constraints(cur, LearningEvent._meta.db_table)
        unique_cols = [c["columns"] for c in cons.values() if c.get("unique")]
        self.assertIn(["dedupe_key"], unique_cols)

    def test_append_only(self):
        ev = emit(self.user, "attempted", "card", "1")
        ev.verb = "completed"
        with self.assertRaises(ValueError):
            ev.save()
