"""B1c: builder price band and cost log. The AI gateway is mocked: no real call, no spend.

The mock writes a real AIUsageLog row the way the gateway does, so the cost log is checked against real rows.
"""
import json
from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from django.db.models import QuerySet
from django.test import override_settings
from rest_framework.test import APIClient

from api.access.models import Grant
from api.core.models import AIUsageLog, AdminAuditLog
from api.programs import builder, builder_pricing
from api.programs.models_builder import BuilderCostLog, BuilderJob, BuilderPriceBand
from api.programs.tests import Base, User
from api.programs.throttles import BuilderPriceDecideThrottle, BuilderPricingThrottle
from services import ai_usage_log

PW = "Str0ng-Test-Pass!42"
ON = dict(PROGRAMS_ENABLED=True, PROGRAM_BUILDER_ENABLED=True)
API = "/api/v1/programs/admin/program-builder/"
GOOD = json.dumps({
    "rationale_en": "The band is 8000 to 12000 EGP. The admin sets the price. No market data was used.",
    "rationale_ar": "النطاق من 8000 إلى 12000 جنيه. المسؤول يحدد السعر. لم تستخدم بيانات السوق.",
})
PRICES = {"m1": (0.003, 0.015)}  # per 1k tokens: 1000 in + 500 out = 0.003 + 0.0075 = 0.0105


def fake_ai(module, reply=GOOD, tokens=(1000, 500), error=None):
    """Patch get_ai_service in `module`. The fake writes one AIUsageLog row, like the gateway does."""
    service = mock.Mock()

    def call(**kwargs):
        ai_usage_log.record_call("course_generation", "m1", {"usage": {"inputTokens": tokens[0], "outputTokens": tokens[1]}})
        if error:
            raise error
        return reply

    service._call_api.side_effect = call
    return mock.patch(f"api.programs.{module}.get_ai_service", return_value=service), service


@override_settings(**ON)
class PricingBase(Base):
    def setUp(self):
        super().setUp()
        p = mock.patch("services.ai_budget._prices", return_value=PRICES)
        p.start()
        self.addCleanup(p.stop)
        cache.clear()
        self.staff = User.objects.create_user(email="pstaff@t.com", password=PW, is_staff=True, is_superuser=True)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)
        self.program.duration_hours = 40  # 40 h x 250 EGP per hour (the 3 published paid courses) = 10000
        self.program.save(update_fields=["duration_hours"])
        self.bjob = BuilderJob.objects.create(title="Data", program=self.program, created_by=self.staff, brief={})

    def band_url(self, job=None):
        return f"{API}jobs/{(job or self.bjob).pk}/price-band/"

    def suggest(self, **kw):
        patcher, service = fake_ai("builder_pricing", **kw)
        with patcher:
            return self.client.post(self.band_url()), service


class AccessTests(PricingBase):
    def test_access_order(self):
        urls = [(self.band_url(), "post"), (self.band_url(), "get"), (self.band_url() + "decide/", "post"),
                (f"{API}jobs/{self.bjob.pk}/costs/", "get")]
        for url, verb in urls:
            self.assertEqual(getattr(APIClient(), verb)(url).status_code, 401)
        c = APIClient()
        c.force_authenticate(self.user)
        plain = User.objects.create_user(email="plain3@t.com", password=PW, is_staff=True)
        for who in (self.user, plain):
            c.force_authenticate(who)
            for url, verb in urls:
                self.assertEqual(getattr(c, verb)(url).status_code, 403)
        Grant.objects.create(user=plain, code="programs.builder.run")
        self.assertEqual(c.get(urls[3][0]).status_code, 200)

    def test_flag_off_is_404_and_spends_nothing(self):
        with override_settings(PROGRAM_BUILDER_ENABLED=False):
            r, service = self.suggest()
            self.assertEqual(r.status_code, 404)
            self.assertEqual(self.client.post(self.band_url() + "decide/", {"low": 1, "high": 2}, format="json").status_code, 404)
            self.assertEqual(self.client.get(f"{API}jobs/{self.bjob.pk}/costs/").status_code, 404)
        service._call_api.assert_not_called()
        self.assertEqual(BuilderPriceBand.objects.count(), 0)

    def test_recheck_when_the_job_runs(self):
        plain = User.objects.create_user(email="plain4@t.com", password=PW, is_staff=True)
        patcher, service = fake_ai("builder_pricing")
        with patcher:
            with self.assertRaises(builder.BuilderRefused) as ctx:
                builder_pricing.suggest_band(self.bjob.pk, plain)
            self.assertEqual(ctx.exception.code, "not_allowed")
            with override_settings(PROGRAM_BUILDER_ENABLED=False):
                with self.assertRaises(builder.BuilderRefused) as ctx:
                    builder_pricing.suggest_band(self.bjob.pk, self.staff)
                self.assertEqual(ctx.exception.code, "builder_off")
        service._call_api.assert_not_called()
        self.assertEqual(BuilderPriceBand.objects.count(), 0)


class SuggestTests(PricingBase):
    def test_suggestion_numbers_come_from_the_rules_and_nothing_is_applied(self):
        r, service = self.suggest()
        body = r.json()
        self.assertEqual(r.status_code, 201)
        self.assertEqual((body["low"], body["high"], body["currency"], body["status"]),
                         ("8000.00", "12000.00", "EGP", "suggested"))
        self.assertFalse(body["applied"])
        self.assertIn("market data: not available", body["rationale"])
        self.assertIn("بيانات السوق: غير متاحة", body["rationale"])
        self.assertTrue(body["note"] and body["note_ar"])
        service._call_api.assert_called_once()
        self.assertEqual(BuilderPriceBand.objects.count(), 1)
        row = AdminAuditLog.objects.get(model_name="BuilderPriceBand", action="create")
        self.assertEqual(row.changes["applied"], False)
        self.program.refresh_from_db()
        self.assertEqual(self.program.duration_hours, 40)  # no price field exists on Program (ProgramTests)

    def test_cost_log_has_the_real_token_counts(self):
        self.suggest()
        log = BuilderCostLog.objects.get()
        self.assertEqual((log.job_id, log.step, log.tokens_in, log.tokens_out), (self.bjob.pk, "price_band", 1000, 500))
        self.assertEqual(log.usd, Decimal("0.0105"))
        usage = AIUsageLog.objects.get()
        self.assertEqual((usage.program_id, usage.input_tokens, usage.output_tokens), (self.program.pk, 1000, 500))
        r = self.client.get(f"{API}jobs/{self.bjob.pk}/costs/").json()
        self.assertEqual((r["tokens_in"], r["tokens_out"], r["usd"], r["usd_is_estimate"]), (1000, 500, "0.0105", True))
        self.assertEqual(len(r["rows"]), 1)

    def test_second_request_is_409_and_spends_nothing(self):  # re-run guard
        self.suggest()
        r, service = self.suggest()
        body = r.json()
        self.assertEqual((r.status_code, body["code"]), (409, "band_exists"))
        self.assertTrue(body["detail"] and body["detail_ar"])
        service._call_api.assert_not_called()
        self.assertEqual(BuilderCostLog.objects.count(), 1)

    def test_running_reservation_blocks_a_second_run(self):
        BuilderPriceBand.objects.create(job=self.bjob, low=1, high=2, currency="EGP", rationale="")
        r, service = self.suggest()
        self.assertEqual((r.status_code, r.json()["code"]), (409, "band_running"))
        service._call_api.assert_not_called()

    def test_budget_is_checked_before_the_call_and_the_row_is_released(self):
        with mock.patch("api.programs.builder_pricing.ai_budget.breach", return_value="global"):
            r, service = self.suggest()
        self.assertEqual((r.status_code, r.json()["code"]), (429, "ai_budget_reached"))
        service._call_api.assert_not_called()
        self.assertEqual(BuilderPriceBand.objects.count(), 0)
        self.assertEqual(BuilderCostLog.objects.count(), 0)

    def test_switch_off_is_checked_before_the_call(self):
        with mock.patch("api.programs.builder_pricing.ai_switches.is_off", return_value=True):
            r, service = self.suggest()
        self.assertEqual((r.status_code, r.json()["code"]), (503, "ai_switched_off"))
        service._call_api.assert_not_called()
        self.assertEqual(BuilderPriceBand.objects.count(), 0)

    def test_ai_may_not_invent_a_number(self):
        bad = json.dumps({"rationale_en": "Charge 9999 EGP.", "rationale_ar": "النطاق ٩٩٩٩ جنيه."})
        r, service = self.suggest(reply=bad)
        self.assertEqual((r.status_code, r.json()["code"]), (502, "ai_invalid"))
        self.assertEqual(BuilderPriceBand.objects.count(), 0)  # released
        self.assertEqual(BuilderCostLog.objects.count(), 1)  # the call was made, so it is logged

    def test_arabic_digits_are_checked_too(self):
        allowed = {Decimal("8000"), Decimal("12000")}
        self.assertTrue(builder_pricing._numbers_ok("من ٨٠٠٠ إلى ١٢٠٠٠", allowed))
        self.assertFalse(builder_pricing._numbers_ok("من ٩٠٠٠", allowed))

    def test_decimals_thousands_marks_and_percentages_are_read_as_one_number(self):
        ok = builder_pricing._numbers_ok
        allowed = {Decimal("250.5"), Decimal("8000"), Decimal("12000"), Decimal("20"), Decimal("40")}
        self.assertTrue(ok("About 250.5 EGP per hour.", allowed))  # not 250 and 5
        self.assertTrue(ok("From 8,000 to 12,000 EGP.", allowed))  # not 8 and 000
        self.assertTrue(ok("A spread of 20% around the middle.", allowed))
        self.assertTrue(ok("من ٨٬٠٠٠ إلى ١٢٬٠٠٠ بمعدل ٢٥٠٫٥", allowed))  # Arabic digits and marks
        self.assertTrue(ok("The band is 8000 to 12000.", allowed))  # a full stop after a number
        self.assertFalse(ok("About 250 EGP per hour.", allowed))  # 250 is not 250.5
        self.assertFalse(ok("A spread of 25%.", allowed))  # an invented percentage
        self.assertFalse(ok("From 8,001 to 12,000.", allowed))
        self.assertFalse(ok("From 1,8000 to 12,000.", allowed))

    def test_ai_error_releases_the_row_and_still_logs_the_cost(self):
        r, _ = self.suggest(error=RuntimeError("boom"))
        self.assertEqual((r.status_code, r.json()["code"]), (503, "ai_unavailable"))
        self.assertEqual(BuilderPriceBand.objects.count(), 0)
        self.assertEqual(BuilderCostLog.objects.count(), 1)
        r, _ = self.suggest()  # after the release a new request works
        self.assertEqual(r.status_code, 201)

    def test_job_without_program_is_refused_before_the_call(self):
        BuilderJob.objects.filter(pk=self.bjob.pk).update(program=None)
        r, service = self.suggest()
        self.assertEqual((r.status_code, r.json()["code"]), (409, "no_program"))
        self.assertTrue(r.json()["detail_ar"])
        service._call_api.assert_not_called()

    def test_no_price_data_is_refused_before_the_call(self):
        self.program.duration_hours = 0
        self.program.save(update_fields=["duration_hours"])
        r, service = self.suggest()
        self.assertEqual((r.status_code, r.json()["code"]), (409, "no_price_data"))
        service._call_api.assert_not_called()
        self.assertEqual(BuilderPriceBand.objects.count(), 0)

    def test_throttle(self):
        with mock.patch.object(BuilderPricingThrottle, "THROTTLE_RATES", {"program_builder_pricing": "1/min"}):
            self.assertEqual(self.suggest()[0].status_code, 201)
            self.assertEqual(self.suggest()[0].status_code, 429)


class DecideTests(PricingBase):
    def decide(self, payload):
        return self.client.post(self.band_url() + "decide/", payload, format="json")

    def test_admin_decision_is_saved_audited_and_not_applied(self):
        self.suggest()
        r = self.decide({"low": "9000", "high": "11000.50", "currency": "EGP"})
        body = r.json()
        self.assertEqual((r.status_code, body["status"], body["low"], body["high"]), (201, "decided", "9000.00", "11000.50"))
        self.assertFalse(body["applied"])
        self.assertEqual(BuilderPriceBand.objects.filter(status="suggested").get().low, Decimal("8000"))  # kept
        self.assertTrue(AdminAuditLog.objects.filter(model_name="BuilderPriceBand", object_repr__endswith="decided").exists())

    def test_decision_needs_no_ai_call(self):
        patcher, service = fake_ai("builder_pricing")
        with patcher:
            self.assertEqual(self.decide({"low": 100, "high": 200}).status_code, 201)
        service._call_api.assert_not_called()

    def test_same_decision_twice_saves_once(self):
        self.assertEqual(self.decide({"low": 100, "high": 200}).status_code, 201)
        self.assertEqual(self.decide({"low": 100, "high": 200}).status_code, 200)
        self.assertEqual(BuilderPriceBand.objects.filter(status="decided").count(), 1)
        self.assertEqual(self.decide({"low": 100, "high": 250}).status_code, 201)  # a changed decision is a new row
        self.assertEqual(BuilderPriceBand.objects.filter(status="decided").count(), 2)

    def test_bad_values_are_400_in_en_and_ar(self):
        for payload in ({"low": 200, "high": 100}, {"low": -1, "high": 5}, {"low": 0, "high": 5}, {"low": "1.234", "high": 5},
                        {"low": True, "high": 5}, {"low": 1.5, "high": 5}, {"low": "x", "high": 5}, {"low": "NaN", "high": 5},
                        {"low": 1, "high": 10 ** 12}, {"low": 1, "high": 2, "currency": "XXX"}, {"low": 1}, {}):
            r = self.decide(payload)
            self.assertEqual((r.status_code, r.json().get("code")), (400, "invalid_price"), payload)
            self.assertTrue(r.json()["detail_ar"])
        self.assertEqual(self.client.post(self.band_url() + "decide/", [1], format="json").status_code, 400)
        self.assertEqual(BuilderPriceBand.objects.count(), 0)

    def test_decide_throttle(self):
        with mock.patch.object(BuilderPriceDecideThrottle, "THROTTLE_RATES", {"program_builder_price_decide": "1/min"}):
            self.assertEqual(self.decide({"low": 100, "high": 200}).status_code, 201)
            self.assertEqual(self.decide({"low": 100, "high": 300}).status_code, 429)

    def test_the_job_lock_skips_the_nullable_program_join(self):  # Postgres refuses FOR UPDATE on an outer join
        seen = []
        original = QuerySet.select_for_update

        def spy(qs, *a, **k):
            seen.append(k.get("of"))
            return original(qs, *a, **k)

        with mock.patch.object(QuerySet, "select_for_update", spy):
            builder_pricing._reserve(self.bjob.pk, self.staff)
        self.assertEqual(seen, [("self",)])

    def test_unknown_job_is_404(self):
        self.assertEqual(self.client.post(f"{API}jobs/99999/price-band/decide/", {"low": 1, "high": 2}, format="json").status_code, 404)


class CostViewTests(PricingBase):
    def test_unknown_model_price_is_null_with_a_reason_not_zero(self):
        with mock.patch("services.ai_budget._prices", return_value={}):  # no list price for m1
            self.suggest()
        self.assertIsNone(AIUsageLog.objects.get().cost_usd)
        r = self.client.get(f"{API}jobs/{self.bjob.pk}/costs/").json()
        self.assertIsNone(r["usd"])
        self.assertEqual((r["tokens_in"], r["tokens_out"]), (1000, 500))  # tokens are still real
        self.assertEqual(r["usd_reason"], "price unknown for model")
        self.assertTrue(r["usd_reason_ar"])
        self.assertEqual((r["rows"][0]["step"], r["rows"][0]["usd"]), ("price_band", None))
        self.assertEqual(r["rows"][0]["usd_reason"], "price unknown for model")

    def test_known_price_has_a_number_and_no_reason(self):
        self.suggest()
        r = self.client.get(f"{API}jobs/{self.bjob.pk}/costs/").json()
        self.assertEqual((r["usd"], r["usd_reason"], r["rows"][0]["usd"]), ("0.0105", "", "0.0105"))

    def test_program_sum_covers_all_jobs_of_the_program_only(self):
        self.suggest()  # job 1: 1000 + 500, 0.0105 USD
        other = BuilderJob.objects.create(title="More", program=self.program, created_by=self.staff, brief={})
        patcher, _ = fake_ai("builder_pricing", tokens=(2000, 0))
        with patcher:
            self.assertEqual(self.client.post(self.band_url(other)).status_code, 201)  # job 2: 0.006 USD
        with ai_usage_log.program_scope(self.program.pk + 1000, None, "staff"), ai_usage_log.feature_tag("program_builder"):
            ai_usage_log.record_call("course_generation", "m1", {"usage": {"inputTokens": 9, "outputTokens": 9}})
        with ai_usage_log.program_scope(self.program.pk, None, "staff"):  # same program, not a builder call
            ai_usage_log.record_call("course_generation", "m1", {"usage": {"inputTokens": 7, "outputTokens": 7}})
        r = self.client.get(f"{API}programs/{self.program.pk}/costs/").json()
        self.assertEqual((r["calls"], r["tokens_in"], r["tokens_out"]), (2, 3000, 500))
        self.assertEqual((r["usd"], r["unpriced_calls"], r["usd_reason"]), ("0.0165", 0, ""))
        self.assertEqual(self.client.get(f"{API}programs/999999/costs/").status_code, 404)
        self.assertEqual(APIClient().get(f"{API}programs/{self.program.pk}/costs/").status_code, 401)

    def test_program_sum_is_unknown_when_a_call_has_no_price(self):
        self.suggest()
        with mock.patch("services.ai_budget._prices", return_value={}):
            other = BuilderJob.objects.create(title="More", program=self.program, created_by=self.staff, brief={})
            patcher, _ = fake_ai("builder_pricing")
            with patcher:
                self.client.post(self.band_url(other))
        r = self.client.get(f"{API}programs/{self.program.pk}/costs/").json()
        self.assertEqual((r["usd"], r["unpriced_calls"], r["usd_known_part"]), (None, 1, "0.0105"))
        self.assertEqual(r["usd_reason"], "price unknown for model")


class OutlineCostTests(PricingBase):
    def test_outline_call_is_logged_to_the_job(self):
        outline = json.dumps({"sessions": [{"title_en": "A", "title_ar": "أ", "objectives": ["x"]}]})
        patcher, _ = fake_ai("builder", reply=outline, tokens=(200, 100))
        BuilderJob.objects.filter(pk=self.bjob.pk).update(brief={"session_count": 1, "language": "en"})
        with patcher:
            r = self.client.post(f"{API}jobs/{self.bjob.pk}/outline/")
        self.assertEqual(r.status_code, 201)
        log = BuilderCostLog.objects.get()
        self.assertEqual((log.step, log.tokens_in, log.tokens_out), ("outline", 200, 100))
        self.assertEqual(AIUsageLog.objects.get().program_id, self.program.pk)

    def test_a_call_outside_the_block_is_not_logged(self):
        ai_usage_log.record_call("course_generation", "m1", {"usage": {"inputTokens": 5, "outputTokens": 5}})
        self.assertEqual(BuilderCostLog.objects.count(), 0)
