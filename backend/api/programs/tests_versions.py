"""P19-A3-T1/T5/T6: program versions, price band suggestion, AIUsageLog program scope."""
from decimal import Decimal

from django.test import override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog, AIUsageLog
from api.programs.models import Cohort, ProgramItem, ProgramVersion, ProgramVersionOffer
from api.programs.tests import Base, User
from services import ai_usage_log

PW = "Str0ng-Test-Pass!42"
ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_VERSIONS_ENABLED=True)
API = "/api/v1/programs/admin/"


@override_settings(**ON)
class VersionBase(Base):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(email="staff@t.com", password=PW, is_staff=True)
        self.boss = User.objects.create_user(email="boss@t.com", password=PW, is_staff=True, is_superuser=True)
        for n, c in enumerate(self.courses):
            ProgramItem.objects.create(program=self.program, order=n, item_type="course", course=c)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)
        self.boss_client = APIClient()
        self.boss_client.force_authenticate(self.boss)

    def draft(self, en="first"):
        r = self.client.post(f"{API}programs/{self.program.pk}/versions/", {"changelog_en": en}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def published(self, en="first"):
        v = self.draft(en)
        r = self.boss_client.post(f"{API}versions/{v['id']}/publish/")
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()


class AccessTests(VersionBase):
    URL = f"{API}programs/1/versions/"

    def test_anonymous_401_nonstaff_403(self):
        self.assertEqual(APIClient().get(self.URL).status_code, 401)
        c = APIClient()
        c.force_authenticate(self.user)
        self.assertEqual(c.get(self.URL).status_code, 403)

    def test_flag_off_is_404_for_staff_only(self):
        with override_settings(PROGRAMS_VERSIONS_ENABLED=False):
            self.assertEqual(self.client.get(f"{API}programs/{self.program.pk}/versions/").status_code, 404)
            self.assertEqual(self.client.get(f"{API}programs/{self.program.pk}/price-band/").status_code, 404)
            self.assertEqual(APIClient().get(self.URL).status_code, 401)
            c = APIClient()
            c.force_authenticate(self.user)
            self.assertEqual(c.get(self.URL).status_code, 403)

    def test_flag_default_is_off(self):
        from api.programs.flags import versions_enabled

        with override_settings(PROGRAMS_VERSIONS_ENABLED=None):
            self.assertFalse(versions_enabled())


class VersionTests(VersionBase):
    def test_draft_snapshots_items_and_numbers_up(self):
        v1 = self.draft()
        self.assertEqual(v1["number"], 1)
        self.assertEqual([i["course_id"] for i in v1["items"]], [c.pk for c in self.courses])
        ProgramItem.objects.filter(program=self.program, order=2).delete()
        v2 = self.draft("second")
        self.assertEqual((v2["number"], len(v2["items"])), (2, 2))
        self.assertEqual(ProgramVersion.objects.get(pk=v1["id"]).items_snapshot, v1["items"])
        self.assertTrue(AdminAuditLog.objects.filter(model_name="ProgramVersion", action="create").exists())

    def test_publish_needs_superuser_and_changelog(self):
        v = self.draft("")
        self.assertEqual(self.client.post(f"{API}versions/{v['id']}/publish/").status_code, 403)
        r = self.boss_client.post(f"{API}versions/{v['id']}/publish/")
        self.assertEqual((r.status_code, r.json()["code"]), (400, "changelog_required"))
        self.assertTrue(r.json()["detail_ar"])
        v = self.published()
        self.assertEqual(self.boss_client.post(f"{API}versions/{v['id']}/publish/").status_code, 409)

    def test_offer_never_pins_open_or_legacy_running_cohort(self):
        v = self.published()
        for status in ("open", "running"):
            cohort = Cohort.objects.create(program=self.program, name=status, status=status)  # legacy: no version
            r = self.client.post(f"{API}cohorts/{cohort.pk}/version/", {"version_id": v["id"]}, format="json")
            self.assertEqual((r.status_code, r.json()["result"]), (201, "offered"))
            cohort.refresh_from_db()
            self.assertIsNone(cohort.version_id)

    def test_no_self_approval(self):
        v = self.published()
        other_boss = User.objects.create_user(email="boss2@t.com", password=PW, is_staff=True, is_superuser=True)
        cohort = Cohort.objects.create(program=self.program, name="A", status="running")
        r = self.boss_client.post(f"{API}cohorts/{cohort.pk}/version/", {"version_id": v["id"]}, format="json")
        offer = r.json()["offer"]["id"]
        r = self.boss_client.post(f"{API}version-offers/{offer}/approve/")
        self.assertEqual((r.status_code, r.json()["code"]), (403, "self_approval"))
        cohort.refresh_from_db()
        self.assertIsNone(cohort.version_id)
        c2 = APIClient()
        c2.force_authenticate(other_boss)
        self.assertEqual(c2.post(f"{API}version-offers/{offer}/approve/").json()["status"], "approved")
        cohort.refresh_from_db()
        self.assertEqual(cohort.version_id, v["id"])

    def test_decide_rechecks_cohort_state_under_lock(self):
        v = self.published()
        cohort = Cohort.objects.create(program=self.program, name="A", status="running")
        offer = self.client.post(f"{API}cohorts/{cohort.pk}/version/", {"version_id": v["id"]}, format="json").json()["offer"]["id"]
        Cohort.objects.filter(pk=cohort.pk).update(status="completed")
        r = self.boss_client.post(f"{API}version-offers/{offer}/approve/")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "cohort_closed"))
        Cohort.objects.filter(pk=cohort.pk).update(status="running", version_id=v["id"])
        r = self.boss_client.post(f"{API}version-offers/{offer}/approve/")
        self.assertEqual(r.json()["code"], "already_pinned")
        ProgramVersion.objects.filter(pk=v["id"]).update(status="draft")
        Cohort.objects.filter(pk=cohort.pk).update(version_id=None)
        r = self.boss_client.post(f"{API}version-offers/{offer}/approve/")
        self.assertEqual(r.json()["code"], "offer_stale")
        ProgramVersionOffer.objects.filter(pk=offer).update(status="declined")
        r = self.boss_client.post(f"{API}version-offers/{offer}/approve/")
        self.assertEqual(r.json()["code"], "already_decided")

    def test_unpublished_or_foreign_version_refused(self):
        d = self.draft()
        cohort = Cohort.objects.create(program=self.program, name="A", status="open")
        r = self.client.post(f"{API}cohorts/{cohort.pk}/version/", {"version_id": d["id"]}, format="json")
        self.assertEqual(r.json()["code"], "not_published")
        other = type(self.program).objects.create(slug="p2", title_en="Other")
        ov = ProgramVersion.objects.create(program=other, number=1, status="published")
        r = self.client.post(f"{API}cohorts/{cohort.pk}/version/", {"version_id": ov.pk}, format="json")
        self.assertEqual(r.json()["code"], "wrong_program")
        r = self.client.post(f"{API}cohorts/{cohort.pk}/version/", {"version_id": True}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_running_cohort_needs_super_admin_approval(self):
        v1 = self.published("one")
        cohort = Cohort.objects.create(program=self.program, name="A", status="open")
        Cohort.objects.filter(pk=cohort.pk).update(status="running", version_id=v1["id"])
        v2 = self.published("two")
        r = self.client.post(f"{API}cohorts/{cohort.pk}/version/", {"version_id": v2["id"]}, format="json")
        self.assertEqual((r.status_code, r.json()["result"]), (201, "offered"))
        cohort.refresh_from_db()
        self.assertEqual(cohort.version_id, v1["id"])  # still pinned to v1
        offer = r.json()["offer"]["id"]
        again = self.client.post(f"{API}cohorts/{cohort.pk}/version/", {"version_id": v2["id"]}, format="json")
        self.assertEqual(again.json()["code"], "offer_pending")
        self.assertEqual(self.client.post(f"{API}version-offers/{offer}/approve/").json()["code"], "superuser_required")
        r = self.boss_client.post(f"{API}version-offers/{offer}/approve/")
        self.assertEqual(r.json()["status"], "approved")
        cohort.refresh_from_db()
        self.assertEqual(cohort.version_id, v2["id"])
        self.assertEqual(self.boss_client.post(f"{API}version-offers/{offer}/decline/").status_code, 409)

    def test_decline_keeps_pin_and_older_version_not_offered(self):
        v1 = self.published("one")
        v2 = self.published("two")
        cohort = Cohort.objects.create(program=self.program, name="A", status="running", version_id=v2["id"])
        r = self.client.post(f"{API}cohorts/{cohort.pk}/version/", {"version_id": v1["id"]}, format="json")
        self.assertEqual(r.json()["code"], "not_newer")
        cohort.version_id = v1["id"]
        cohort.save()
        r = self.client.post(f"{API}cohorts/{cohort.pk}/version/", {"version_id": v2["id"]}, format="json")
        r = self.boss_client.post(f"{API}version-offers/{r.json()['offer']['id']}/decline/")
        self.assertEqual(r.json()["status"], "declined")
        cohort.refresh_from_db()
        self.assertEqual(cohort.version_id, v1["id"])
        self.assertEqual(ProgramVersionOffer.objects.count(), 1)


class PriceBandTests(VersionBase):
    def test_band_is_a_suggestion_and_writes_nothing(self):
        self.program.duration_hours = 3
        self.program.save()
        before = [(c.pk, c.price) for c in self.courses]
        r = self.client.get(f"{API}programs/{self.program.pk}/price-band/")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertTrue(d["suggestion_only"])
        self.assertEqual(d["basis"]["items_sum"], 750)  # 3 courses x 250 EGP
        self.assertEqual(d["basis"]["per_hour"], 250)
        self.assertLessEqual(d["low"], d["mid"])
        self.assertLessEqual(d["mid"], d["high"])
        self.assertEqual(d["mid"], 750)
        self.assertTrue(d["note_ar"])
        from api.courses.models import Course

        self.assertEqual([(c.pk, c.price) for c in Course.objects.filter(pk__in=[b[0] for b in before]).order_by("pk")], before)
        self.assertNotIn("price", d)

    def test_no_data_gives_empty_band(self):
        from api.programs.models import Program

        empty = Program.objects.create(slug="empty", title_en="Empty")
        d = self.client.get(f"{API}programs/{empty.pk}/price-band/").json()
        self.assertEqual((d["low"], d["mid"], d["high"], d["reason"]), (None, None, None, "duration_missing"))
        self.assertTrue(d["reason_ar"])
        empty.duration_hours = 5
        empty.save()
        d = self.client.get(f"{API}programs/{empty.pk}/price-band/").json()
        self.assertEqual(d["reason"], "")  # hours now give a band from comparable courses
        self.assertIsNotNone(d["mid"])

    def test_null_duration_returns_reason_not_error(self):
        from api.programs.models import Program
        from api.programs import price_band

        d = price_band.suggest(Program(pk=999999, slug="x", duration_hours=None))
        self.assertEqual((d["low"], d["reason"]), (None, "duration_missing"))

    def test_free_courses_do_not_count(self):
        from api.courses.models import Course

        Course.objects.filter(pk=self.courses[0].pk).update(price=Decimal("0"), pricing_type="free")
        d = self.client.get(f"{API}programs/{self.program.pk}/price-band/").json()
        self.assertEqual(d["basis"]["items_sum"], 500)


class UsageScopeTests(VersionBase):
    def test_old_rows_unchanged_and_scope_columns_null(self):
        row = ai_usage_log.record_call("chat", "m", {"usage": {"inputTokens": 1, "outputTokens": 1}})
        self.assertEqual((row.program_id, row.cohort_id, row.cost_usd), (None, None, None))

    def test_scope_logs_program_and_cost(self):
        from services import ai_service as svc

        cfg = next(iter(svc.STANDARD_MODELS.values()))
        resp = {"usage": {"inputTokens": 1000, "outputTokens": 1000}}
        with ai_usage_log.program_scope(self.program.pk, 5):
            priced = ai_usage_log.record_call("program_builder", cfg.model_id, resp)
            unpriced = ai_usage_log.record_call("program_builder", "no-such-model", resp)
        after = ai_usage_log.record_call("program_builder", cfg.model_id, resp)
        self.assertEqual((priced.program_id, priced.cohort_id), (self.program.pk, 5))
        field = AIUsageLog._meta.get_field("cost_usd")
        self.assertIn("ESTIMATE", field.help_text)
        self.assertIn("تقدير", field.help_text)
        self.assertEqual(priced.cost_usd, Decimal(str(round(cfg.cost_per_1k_input + cfg.cost_per_1k_output, 6))))
        self.assertIsNone(unpriced.cost_usd)  # a model with no price is not guessed
        self.assertIsNone(after.program_id)
        self.assertEqual(AIUsageLog.objects.filter(program_id=self.program.pk).count(), 2)
