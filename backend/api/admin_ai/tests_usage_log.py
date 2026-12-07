"""P08 T1: one AIUsageLog row per model call, no prompt text. No live AI call."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.db import DatabaseError, connection, transaction
from django.test import TestCase

from api.core.models import AIUsageLog
from services import ai_budget
from services.ai_service import BedrockClient

User = get_user_model()
SECRET_PROMPT = "ZZ-UNIQUE-PROMPT-TEXT-91827"
SECRET_ANSWER = "ZZ-UNIQUE-ANSWER-TEXT-55512"


def reply(usage="missing", text=SECRET_ANSWER):
    out = {"output": {"message": {"content": [{"text": text}]}}}
    if usage != "missing":
        out["usage"] = usage
    return out


class UsageLogTests(TestCase):
    def setUp(self):
        self.fake = mock.Mock()
        patcher = mock.patch.object(
            BedrockClient, "client", new_callable=mock.PropertyMock, return_value=self.fake
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def _call(self, feature="tutor_response"):
        return BedrockClient().invoke_model("model-x", SECRET_PROMPT, feature=feature)

    def test_success_row_with_tokens(self):
        self.fake.converse.return_value = reply(
            {"inputTokens": 10, "outputTokens": 5, "totalTokens": 15}
        )
        self.assertEqual(self._call(), SECRET_ANSWER)
        row = AIUsageLog.objects.get()
        self.assertEqual(
            (row.feature, row.model_id, row.input_tokens, row.output_tokens, row.total_tokens),
            ("tutor_response", "model-x", 10, 5, 15),
        )
        self.assertTrue(row.success)
        self.assertGreaterEqual(row.latency_ms, 0)

    def test_failure_row(self):
        self.fake.converse.side_effect = RuntimeError("boom for a@b.com")
        self.assertEqual(self._call(), "")
        row = AIUsageLog.objects.get()
        self.assertFalse(row.success)
        self.assertIn("boom", row.error_message)
        self.assertNotIn("a@b.com", row.error_message)

    def test_error_message_cut_to_200(self):
        self.fake.converse.side_effect = RuntimeError("x" * 1000)
        self._call()
        self.assertLessEqual(len(AIUsageLog.objects.get().error_message), 200)

    def test_no_prompt_or_answer_stored(self):
        self.fake.converse.return_value = reply({"inputTokens": 1})
        self._call()
        self.fake.converse.side_effect = RuntimeError(f"fail {SECRET_PROMPT[:0]}")
        self._call()
        for row in AIUsageLog.objects.all():
            blob = " ".join(str(getattr(row, f.name)) for f in row._meta.fields)
            self.assertNotIn(SECRET_PROMPT, blob)
            self.assertNotIn(SECRET_ANSWER, blob)

    def test_missing_usage_gives_zero_tokens(self):
        for usage in ("missing", None, {}, "junk", {"inputTokens": None}, {"inputTokens": -3},
                      {"inputTokens": True}, {"inputTokens": "7"}):
            AIUsageLog.objects.all().delete()
            self.fake.converse.return_value = reply(usage)
            self.assertEqual(self._call(), SECRET_ANSWER)
            row = AIUsageLog.objects.get()
            self.assertEqual((row.input_tokens, row.output_tokens, row.total_tokens), (0, 0, 0), usage)

    def test_partial_usage_sums_total(self):
        self.fake.converse.return_value = reply({"inputTokens": 4, "outputTokens": 6})
        self._call()
        self.assertEqual(AIUsageLog.objects.get().total_tokens, 10)

    def test_db_error_never_breaks_call(self):
        self.fake.converse.return_value = reply({"inputTokens": 1})
        with mock.patch.object(AIUsageLog.objects, "create", side_effect=DatabaseError("down")):
            self.assertEqual(self._call(), SECRET_ANSWER)
        self.fake.converse.side_effect = RuntimeError("boom")
        with mock.patch.object(AIUsageLog.objects, "create", side_effect=DatabaseError("down")):
            self.assertEqual(self._call(), "")

    def test_real_db_error_inside_outer_atomic_keeps_caller_usable(self):
        def bad_insert(*args, **kwargs):
            with connection.cursor() as cursor:  # a real failing statement
                cursor.execute("SELECT * FROM no_such_table_p08_r2")

        self.fake.converse.return_value = reply({"inputTokens": 1})
        user = User.objects.create_user(email="u2@example.com", password="Str0ng-Test-Pass!42")
        with transaction.atomic():
            with mock.patch.object(AIUsageLog.objects, "create", side_effect=bad_insert):
                self.assertEqual(self._call(), SECRET_ANSWER)
            # Same outer block: the caller's next queries must still work.
            self.assertTrue(User.objects.filter(pk=user.pk).exists())
            self.assertEqual(AIUsageLog.objects.count(), 0)
            self.fake.converse.return_value = reply({"inputTokens": 2})
            self.assertEqual(self._call(), SECRET_ANSWER)
            self.assertEqual(AIUsageLog.objects.count(), 1)

    def test_user_from_budget_context(self):
        user = User.objects.create_user(email="u1@example.com", password="Str0ng-Test-Pass!42")
        self.fake.converse.return_value = reply({})
        with ai_budget.for_user(user.id):
            self._call()
        self._call()
        users = sorted(str(r.user_id) for r in AIUsageLog.objects.all())
        self.assertEqual(users, sorted([str(user.id), "None"]))

    def test_unknown_user_id_logs_no_user(self):
        self.fake.converse.return_value = reply({})
        with mock.patch.dict("os.environ", {"AI_USER_DAILY_CALL_MAX": "100"}):
            with ai_budget.for_user(999999):
                self._call()
        self.assertIsNone(AIUsageLog.objects.get().user_id)

    def test_no_feature_and_long_inputs(self):
        self.fake.converse.return_value = reply({})
        BedrockClient().invoke_model("m" * 300, "p", feature="f" * 80)
        row = AIUsageLog.objects.get()
        self.assertEqual(len(row.model_id), 100)
        self.assertEqual(len(row.feature), 50)
        AIUsageLog.objects.all().delete()
        BedrockClient().invoke_model("m", "p")
        self.assertEqual(AIUsageLog.objects.get().feature, "unknown")

    def test_capped_call_writes_no_row(self):
        with mock.patch("services.ai_budget.reserve_call", return_value=False):
            self.assertEqual(self._call(), "")
        self.assertEqual(AIUsageLog.objects.count(), 0)
