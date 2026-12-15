"""RQ-104b: the paths RQ-104 left open (journey, assessment, decks, tutor), the memo, the readiness command."""

from io import StringIO
from types import SimpleNamespace
from unittest import mock

from django.core.management import call_command
from django.test import override_settings

from api.admin_ai.flags import is_enabled
from api.admin_ai.models import FeatureFlag
from api.billing.models import EntitlementOverride, FeatureDefinition
from api.courses import access_gate
from api.courses.models import AssessmentQuestion, CourseAssessment, CourseEnrollment
from api.courses.tests_access_gate import KEY, GateBase, flag
from api.decks.models import Deck, DeckCard, DeckSettings

CODE = "course_access_locked"


def locked(test, r):
    test.assertEqual(r.status_code, 403, r.content)
    body = r.json()
    test.assertEqual(body["code"], CODE)
    test.assertTrue(body["detail_en"] and body["detail_ar"])
    test.assertEqual(body["upsell_key"], "course.package_upgrade")


class MissingRowTests(GateBase):
    def test_missing_flag_row_means_off(self):
        FeatureFlag.objects.filter(key="entitlements.course_access").delete()
        self.assertFalse(is_enabled("entitlements.course_access", self.learner))
        sub = self.course("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=sub, status="dropped")
        self.assertEqual(self.content(sub).status_code, 200)  # as today

    def test_flag_row_off_means_off(self):
        flag(False)
        sub = self.course("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=sub, status="dropped")
        self.assertEqual(self.content(sub).status_code, 200)


class EnrolmentStateTests(GateBase):
    """ADR-P13B-004: active and completed are access, dropped is not. No other states exist."""

    def setUp(self):
        super().setUp()
        flag(True)

    def test_states(self):
        paid = self.course("one_time", "50")
        free = self.course("free", "0")
        for state, ok in (("active", 200), ("completed", 200), ("dropped", 403)):
            CourseEnrollment.objects.filter(user=self.learner).delete()
            CourseEnrollment.objects.create(user=self.learner, course=paid, status=state)
            self.assertEqual(self.content(paid).status_code, ok, state)
        CourseEnrollment.objects.create(user=self.learner, course=free, status="dropped")
        self.assertEqual(self.content(free).status_code, 200)  # free stays readable

    def test_choices_are_only_the_three_known_states(self):
        self.assertEqual({c[0] for c in CourseEnrollment.STATUS_CHOICES}, {"active", "completed", "dropped"})


@override_settings(JOURNEY_V2_ENABLED=True)
class JourneyOnTests(GateBase):
    def v2(self, pricing, price):
        c = self.course(pricing, price)
        c.structure_version = 2
        c.save()
        return c

    def urls(self, c):
        card = c.cards.first()
        b = f"/api/v1/courses/{c.slug}/journey/"
        return [("get", b + "outline/"), ("get", b + "map/"), ("get", b + "next/"),
                ("get", f"{b}card/{card.id}/"), ("post", f"{b}card/{card.id}/attempt/")]

    def call(self, verb, url):
        self.client.force_authenticate(self.learner)
        return getattr(self.client, verb)(url, {"answer": "completed"}, format="json") if verb == "post" else self.client.get(url)

    def test_locked_when_on(self):
        flag(True)
        c = self.v2("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=c, status="dropped")
        for verb, url in self.urls(c):
            locked(self, self.call(verb, url))

    def test_not_locked_when_off(self):
        c = self.v2("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=c, status="dropped")
        for verb, url in self.urls(c):
            r = self.call(verb, url)
            self.assertNotEqual(r.json().get("code") if r.status_code == 403 else None, CODE, url)

    def test_owned_and_package_pass_when_on(self):
        flag(True)
        owned = self.v2("one_time", "50")
        CourseEnrollment.objects.create(user=self.learner, course=owned)
        self.assertEqual(self.call("get", self.urls(owned)[0][1]).status_code, 200)
        sub = self.v2("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=sub, status="dropped")
        EntitlementOverride.objects.create(user=self.learner, feature=FeatureDefinition.objects.get(key=KEY), value=True)
        self.assertEqual(self.call("get", self.urls(sub)[0][1]).status_code, 200)


class AssessmentOnTests(GateBase):
    def setUp(self):
        super().setUp()
        self.sub = self.course("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=self.sub, status="dropped")
        afields = {f.name for f in CourseAssessment._meta.get_fields()}
        a = CourseAssessment.objects.create(**{k: v for k, v in {
            "course": self.sub, "is_active": True, "passing_score": 50, "max_attempts": 3,
            "time_limit_minutes": 0, "question_count": 1}.items() if k in afields})
        qfields = {f.name for f in AssessmentQuestion._meta.get_fields()}
        AssessmentQuestion.objects.create(**{k: v for k, v in {
            "assessment": a, "question_text": "2+2?", "question_type": "multiple_choice",
            "options": [{"text": "3"}, {"text": "4", "is_correct": True}], "is_active": True, "order": 1,
            "points": 1}.items() if k in qfields})
        self.base = f"/api/v1/courses/{self.sub.slug}/assessment/"

    def hit(self):
        return [self.client.get(self.base), self.client.post(self.base + "start/"),
                self.client.post(self.base + "submit/", {"attempt_id": 1, "answers": {}}, format="json"),
                self.client.get(self.base + "results/")]

    def test_all_four_locked_when_on(self):
        flag(True)
        for r in self.hit():
            locked(self, r)

    def test_none_locked_when_off(self):
        for r in self.hit():
            self.assertNotEqual(r.json().get("code") if r.status_code == 403 else None, CODE)

    def test_free_course_results_pass_when_on(self):
        flag(True)
        free = self.course("free", "0")
        CourseEnrollment.objects.create(user=self.learner, course=free)
        r = self.client.get(f"/api/v1/courses/{free.slug}/assessment/results/")
        self.assertEqual(r.status_code, 404)  # no assessment: past the gate


class MemoTests(GateBase):
    def test_one_lookup_per_request_user_course(self):
        flag(True)
        sub = self.course("subscription", "0")
        other = self.course("subscription", "0")
        req = SimpleNamespace(user=self.learner)
        with mock.patch("services.entitlements.can_access_course") as m:
            m.return_value = SimpleNamespace(allowed=True)
            for _ in range(5):
                access_gate.require_course_access(req, sub)
            access_gate.require_course_access(req, other)
            self.assertEqual(m.call_count, 2)
        # a new request asks again
        with mock.patch("services.entitlements.can_access_course") as m:
            m.return_value = SimpleNamespace(allowed=True)
            access_gate.require_course_access(SimpleNamespace(user=self.learner), sub)
            self.assertEqual(m.call_count, 1)


class DeckAndTutorTests(GateBase):
    def deck(self, course):
        d = Deck.objects.create(title="L1", course=course, owner=self.staff, status="published")
        DeckSettings.objects.create(deck=d)
        DeckCard.objects.create(deck=d, card=course.cards.first(), order=0)
        return d

    @override_settings(DECKS_ENABLED=True)
    def test_deck_read_follows_course_rule(self):
        sub = self.course("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=sub)
        d = self.deck(sub)
        url = f"/api/v1/decks/{d.pk}/"
        self.assertEqual(self.client.get(url).status_code, 200)  # off
        flag(True)
        self.assertEqual(self.client.get(url).status_code, 200)  # enrolled active = access
        with mock.patch("services.entitlements.can_access_course") as m:
            m.return_value = SimpleNamespace(allowed=False)
            locked(self, self.client.get(url))
        self.client.force_authenticate(self.staff)
        with mock.patch("services.entitlements.can_access_course") as m:
            m.return_value = SimpleNamespace(allowed=False)
            self.assertEqual(self.client.get(url).status_code, 200)  # staff pass

    def test_tutor_create_and_message_locked_when_on(self):
        sub = self.course("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=sub, status="dropped")
        self.assertEqual(self.client.post("/api/v1/ai-coach/tutor/", {"course_id": sub.id}, format="json").status_code, 201)
        from api.ai_coach.models import TutorSession

        sid = TutorSession.objects.get(user=self.learner, course=sub).pk
        flag(True)
        locked(self, self.client.post("/api/v1/ai-coach/tutor/", {"course_id": sub.id}, format="json"))
        locked(self, self.client.post(f"/api/v1/ai-coach/tutor/{sid}/message/", {"message": "hi"}, format="json"))
        free = self.course("free", "0")
        self.assertEqual(self.client.post("/api/v1/ai-coach/tutor/", {"course_id": free.id}, format="json").status_code, 201)


class DroppedOwnerTests(GateBase):
    """Product decision: dropped + paid order = read OK, writes still locked; dropped without order = 403."""

    def setUp(self):
        super().setUp()
        flag(True)
        self.paid = self.course("one_time", "50")
        CourseEnrollment.objects.create(user=self.learner, course=self.paid, status="dropped")

    def order(self, status="paid"):
        from api.payments.models import Order

        Order.objects.create(user=self.learner, item_type="course", course=self.paid, amount=50, status=status)

    def test_dropped_without_purchase_is_403(self):
        locked(self, self.content(self.paid))

    def test_dropped_with_paid_order_can_read(self):
        self.order()
        self.assertEqual(self.content(self.paid).status_code, 200)

    def test_dropped_with_refunded_order_is_403(self):
        self.order("refunded")
        locked(self, self.content(self.paid))

    def test_dropped_with_order_cannot_write(self):
        self.order()
        r = self.client.post(f"/api/v1/courses/{self.paid.slug}/assessment/start/")
        locked(self, r)

    def test_null_course_is_not_gated(self):
        access_gate.require_course_access(SimpleNamespace(user=self.learner), None)


class ReadinessCommandTests(GateBase):
    def test_dropped_owner_does_not_block_ready_and_query_count_is_flat(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        from api.payments.models import Order

        def run():
            with CaptureQueriesContext(connection) as q:
                self.run_cmd()
            return len(q)

        paid = self.course("one_time", "50")
        CourseEnrollment.objects.create(user=self.learner, course=paid, status="dropped")
        Order.objects.create(user=self.learner, item_type="course", course=paid, amount=50, status="paid")
        self.assertIn("would lose access, status=dropped: 0 users", self.run_cmd())
        base = run()
        for i in range(5):
            u = type(self.learner).objects.create_user(email=f"x{i}@t.com", password="pw-test-123")
            c = self.course("one_time", "50")
            CourseEnrollment.objects.create(user=u, course=c, status="dropped")
            Order.objects.create(user=u, course=c, item_type="course", amount=50, status="paid")
        self.assertEqual(run(), base)

    def test_not_ready_prints_fix_hints(self):
        sub = self.course("one_time", "50")
        CourseEnrollment.objects.create(user=self.learner, course=sub, status="dropped")
        text = self.run_cmd()
        self.assertIn("FIX: no active package grants courses.paid_access", text)
        self.assertIn("FIX: 1 dropped paid learner(s) have no paid order", text)

    def run_cmd(self):
        out = StringIO()
        call_command("check_course_access_readiness", stdout=out)
        return out.getvalue()

    def test_not_ready_when_a_dropped_paid_reader_would_lose_access(self):
        sub = self.course("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=sub, status="dropped")
        text = self.run_cmd()
        self.assertIn("would lose access, status=dropped: 1 users", text)
        self.assertIn(str(self.learner.pk), text)
        self.assertTrue(text.strip().endswith("READY|no"))

    def test_ready_when_a_package_grants_and_nobody_loses(self):
        from api.billing.models import Package, PackageFeature

        p = Package.objects.create(code="pro", name="Pro", status="draft")
        PackageFeature.objects.create(package=p, feature=FeatureDefinition.objects.get(key=KEY), value=True)
        p.status = "active"
        p.save()
        Package.objects.create(code="basic", name="Basic", status="active")
        paid = self.course("one_time", "50")
        CourseEnrollment.objects.create(user=self.learner, course=paid)
        text = self.run_cmd()
        self.assertIn("not granting: basic", text)
        self.assertTrue(text.strip().endswith("READY|yes"))

    def test_command_writes_nothing(self):
        sub = self.course("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=sub, status="dropped")
        before = (CourseEnrollment.objects.count(), FeatureFlag.objects.count())
        self.run_cmd()
        self.assertEqual(before, (CourseEnrollment.objects.count(), FeatureFlag.objects.count()))
