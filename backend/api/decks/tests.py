"""RQ-040 / P21-A1: decks API. Flag off by default; staff CRUD; learner read needs published and entitled."""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.courses.models import Card, CardExperience, Course, CourseCategory, CourseEnrollment, Domain
from api.decks.models import Deck, DeckCard, DeckSettings
from api.programs.models import Program, ProgramEnrollment
from api.users.models import User
from services.tests.test_scene_spec import make_spec

PW = "Str0ng-Test-Pass!42"
ADMIN = "/api/v1/decks/admin/decks/"


def mkcourse(slug, owner, cat, **kw):
    return Course.objects.create(
        title=slug, slug=slug, description="d", category=cat, difficulty="beginner",
        duration_hours=1, instructor=owner, status="published", **kw,
    )


@override_settings(DECKS_ENABLED=True)
class DecksBase(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)
        self.other = User.objects.create_user(email="o@t.com", password=PW)
        self.course = mkcourse("c1", self.staff, cat, is_internal=True)
        self.course2 = mkcourse("c2", self.staff, cat)
        self.c1 = Card.objects.create(course=self.course, card_id="a1", order=1, title="A", content="x",
                                      card_type="quiz", details={"correctAnswer": 1, "options": ["a", "b"]})
        self.c2 = Card.objects.create(course=self.course, card_id="a2", order=2, title="B", content="y", card_type="knowledge")
        self.foreign = Card.objects.create(course=self.course2, card_id="z1", order=1, title="Z", content="z", card_type="knowledge")
        self.api = APIClient()
        self.api.force_authenticate(self.staff)

    def make_deck(self, **kw):
        d = Deck.objects.create(title="Lecture 1", course=self.course, owner=self.staff, **kw)
        DeckSettings.objects.create(deck=d)
        return d


class StaffCrudTests(DecksBase):
    def test_create_defaults_to_draft_with_settings_and_owner(self):
        r = self.api.post(ADMIN, {"title": "L1", "title_ar": "م", "course": self.course.pk}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        body = r.json()
        self.assertEqual((body["status"], body["owner"]), ("draft", self.staff.pk))
        self.assertEqual(body["settings"]["target_minutes"], 60)

    def test_cannot_set_published_on_create_or_owner(self):
        r = self.api.post(ADMIN, {"title": "L1", "status": "published", "owner": self.learner.pk}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual((r.json()["status"], r.json()["owner"]), ("draft", self.staff.pk))

    def test_set_cards_in_order_and_replace(self):
        d = self.make_deck()
        r = self.api.put(f"{ADMIN}{d.pk}/cards/", {"card_ids": [self.c2.pk, self.c1.pk]}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["card_ids"], [self.c2.pk, self.c1.pk])
        r = self.api.put(f"{ADMIN}{d.pk}/cards/", {"card_ids": [self.c1.pk]}, format="json")
        self.assertEqual(r.json()["card_ids"], [self.c1.pk])
        self.assertEqual(DeckCard.objects.filter(deck=d).count(), 1)

    def test_card_of_another_course_or_unknown_or_duplicate_is_refused(self):
        d = self.make_deck()
        for ids in ([self.foreign.pk], [999999], [self.c1.pk, self.c1.pk]):
            r = self.api.put(f"{ADMIN}{d.pk}/cards/", {"card_ids": ids}, format="json")
            self.assertEqual(r.status_code, 400, ids)
        self.assertEqual(DeckCard.objects.count(), 0)

    def test_publish_needs_cards(self):
        d = self.make_deck()
        r = self.api.patch(f"{ADMIN}{d.pk}/", {"status": "published"}, format="json")
        self.assertEqual(r.status_code, 400)
        DeckCard.objects.create(deck=d, card=self.c1, order=0)
        r = self.api.patch(f"{ADMIN}{d.pk}/", {"status": "published"}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_cohort_must_match_program(self):
        from api.programs.models import Cohort
        p = Program.objects.create(slug="p", title_en="P")
        q = Program.objects.create(slug="q", title_en="Q")
        cohort = Cohort.objects.create(program=q, name="C")
        r = self.api.post(ADMIN, {"title": "x", "program": p.pk, "cohort": cohort.pk}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.api.post(ADMIN, {"title": "x", "program": q.pk, "cohort": cohort.pk}, format="json")
        self.assertEqual(r.status_code, 201, r.content)

    def test_settings_validation_and_update(self):
        d = self.make_deck()
        url = f"{ADMIN}{d.pk}/settings/"
        self.assertEqual(self.api.put(url, {"target_minutes": 1}, format="json").status_code, 400)
        self.assertEqual(self.api.put(url, {"languages": ["fr"]}, format="json").status_code, 400)
        r = self.api.put(url, {"target_minutes": 45, "density": "light", "languages": ["ar", "en"]}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.json()["target_minutes"], r.json()["languages"]), (45, ["ar", "en"]))
        self.assertEqual(self.api.get(url).json()["density"], "light")

    def test_delete_only_drafts(self):
        d = self.make_deck(status="published")
        self.assertEqual(self.api.delete(f"{ADMIN}{d.pk}/").status_code, 409)
        d.status = "draft"
        d.save()
        self.assertEqual(self.api.delete(f"{ADMIN}{d.pk}/").status_code, 204)
        self.assertFalse(Deck.objects.filter(pk=d.pk).exists())

    def test_writes_are_audited(self):
        from api.core.models import AdminAuditLog
        self.api.post(ADMIN, {"title": "L1"}, format="json")
        self.assertTrue(AdminAuditLog.objects.filter(action="deck.create").exists())


class LearnerReadTests(DecksBase):
    def setUp(self):
        super().setUp()
        self.deck = self.make_deck(status="published")
        DeckCard.objects.create(deck=self.deck, card=self.c1, order=0)
        DeckCard.objects.create(deck=self.deck, card=self.c2, order=1)
        self.me = APIClient()
        self.me.force_authenticate(self.learner)
        self.url = f"/api/v1/decks/{self.deck.pk}/"

    def test_not_enrolled_is_404(self):
        self.assertEqual(self.me.get(self.url).status_code, 404)

    def test_anonymous_is_refused(self):
        self.assertIn(APIClient().get(self.url).status_code, (401, 403))

    def test_enrolled_reads_published_deck_without_answer_keys(self):
        CourseEnrollment.objects.create(user=self.learner, course=self.course)
        r = self.me.get(self.url)
        self.assertEqual(r.status_code, 200, r.content)
        body = r.json()
        self.assertEqual([c["id"] for c in body["cards"]], [self.c1.pk, self.c2.pk])
        self.assertNotIn("correctAnswer", str(body))

    def test_dropped_enrolment_is_404(self):
        CourseEnrollment.objects.create(user=self.learner, course=self.course, status="dropped")
        self.assertEqual(self.me.get(self.url).status_code, 404)

    def test_draft_is_404_for_learner_but_staff_can_preview(self):
        CourseEnrollment.objects.create(user=self.learner, course=self.course)
        Deck.objects.filter(pk=self.deck.pk).update(status="draft")
        self.assertEqual(self.me.get(self.url).status_code, 404)
        self.assertEqual(self.api.get(self.url).status_code, 200)

    def test_program_enrolment_gives_access(self):
        p = Program.objects.create(slug="p", title_en="P")
        Deck.objects.filter(pk=self.deck.pk).update(course=None, program=p)
        self.assertEqual(self.me.get(self.url).status_code, 404)
        ProgramEnrollment.objects.create(user=self.learner, program=p)
        self.assertEqual(self.me.get(self.url).status_code, 200)

    def test_deck_without_course_or_program_is_staff_only(self):
        Deck.objects.filter(pk=self.deck.pk).update(course=None)
        self.assertEqual(self.me.get(self.url).status_code, 404)

    def test_card_scene_comes_from_the_one_card_engine(self):
        CourseEnrollment.objects.create(user=self.learner, course=self.course)
        CardExperience.objects.create(card=self.c2, spec=make_spec(), status="published")
        with override_settings(EXPERIENCE_ENGINE_ENABLED=True):
            cards = self.me.get(self.url).json()["cards"]
        self.assertNotIn("experience", cards[0])
        self.assertIn("experience", cards[1])


class FlagTests(TestCase):
    """DECKS_ENABLED is off by default: auth first (401/403), then 404 for signed-in users."""

    def setUp(self):
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)

    @override_settings(DECKS_ENABLED=None)
    def test_default_off(self):
        from api.decks.flags import decks_enabled
        self.assertFalse(decks_enabled())

    @override_settings(DECKS_ENABLED=False)
    def test_off_gives_401_403_then_404(self):
        self.assertIn(APIClient().get(ADMIN).status_code, (401, 403))
        self.assertIn(APIClient().get("/api/v1/decks/1/").status_code, (401, 403))
        learner = APIClient()
        learner.force_authenticate(self.learner)
        self.assertEqual(learner.get(ADMIN).status_code, 403)
        self.assertEqual(learner.get("/api/v1/decks/1/").status_code, 404)
        staff = APIClient()
        staff.force_authenticate(self.staff)
        self.assertEqual(staff.get(ADMIN).status_code, 404)
        self.assertEqual(staff.post(ADMIN, {"title": "x"}, format="json").status_code, 404)

    @override_settings(DECKS_ENABLED=True)
    def test_learner_cannot_use_admin_routes(self):
        learner = APIClient()
        learner.force_authenticate(self.learner)
        for method in ("get", "post"):
            self.assertEqual(getattr(learner, method)(ADMIN).status_code, 403)


class PresenterTests(DecksBase):
    """RQ-042 / P21-A4: presenter payload with speaker notes. Owner or staff only; learners never get notes."""

    def setUp(self):
        super().setUp()
        self.deck = self.make_deck(status="published")
        DeckCard.objects.create(deck=self.deck, card=self.c1, order=0, speaker_notes="SECRET-NOTE", speaker_notes_ar="ملاحظة")
        DeckCard.objects.create(deck=self.deck, card=self.c2, order=1)
        self.url = f"/api/v1/decks/{self.deck.pk}/present/"
        self.me = APIClient()
        self.me.force_authenticate(self.learner)

    def test_staff_owner_gets_notes_cards_and_plan(self):
        r = self.api.get(self.url)
        self.assertEqual(r.status_code, 200, r.content)
        body = r.json()
        self.assertEqual([c["id"] for c in body["cards"]], [self.c1.pk, self.c2.pk])
        self.assertEqual(body["cards"][0]["speaker_notes"], "SECRET-NOTE")
        self.assertEqual(body["settings"]["target_minutes"], 60)
        self.assertNotIn("correctAnswer", str(body))

    def test_anonymous_401_and_other_learner_403(self):
        self.assertIn(APIClient().get(self.url).status_code, (401, 403))
        self.assertEqual(self.me.get(self.url).status_code, 403)

    def test_enrolled_learner_who_is_not_owner_is_403(self):
        CourseEnrollment.objects.create(user=self.learner, course=self.course)
        self.assertEqual(self.me.get(self.url).status_code, 403)

    def test_non_staff_owner_can_present(self):
        Deck.objects.filter(pk=self.deck.pk).update(owner=self.learner)
        self.assertEqual(self.me.get(self.url).status_code, 200)

    def test_cohort_instructor_with_a_material_can_present_others_cannot(self):
        from api.programs.models import Cohort, CohortMember, ProgramMaterial

        program = Program.objects.create(title_en="P", slug="p-present")
        cohort = Cohort.objects.create(program=program, name="A")
        other_cohort = Cohort.objects.create(program=program, name="B")
        instr = User.objects.create_user(email="i@t.com", password=PW)
        instr_other = User.objects.create_user(email="i2@t.com", password=PW)
        CohortMember.objects.create(cohort=cohort, user=instr, role="instructor")
        CohortMember.objects.create(cohort=other_cohort, user=instr_other, role="instructor")
        CohortMember.objects.create(cohort=cohort, user=self.learner, role="learner")
        Deck.objects.filter(pk=self.deck.pk).update(program=program)
        self.deck.refresh_from_db()
        mat = ProgramMaterial.objects.create(program=program, cohort=cohort, kind="deck", deck=self.deck,
                                             title_en="m", visibility="internal")
        c_instr, c_other = APIClient(), APIClient()
        c_instr.force_authenticate(instr)
        c_other.force_authenticate(instr_other)
        self.assertEqual(c_instr.get(self.url).status_code, 403)  # internal material opens nothing
        ProgramMaterial.objects.filter(pk=mat.pk).update(visibility="published")
        self.assertEqual(c_instr.get(self.url).status_code, 200)
        self.assertEqual(c_other.get(self.url).status_code, 403)  # instructor of another cohort
        self.assertEqual(self.me.get(self.url).status_code, 403)  # learner of the cohort
        self.assertIn(APIClient().get(self.url).status_code, (401, 403))
        with override_settings(DECKS_ENABLED=False):
            self.assertEqual(c_instr.get(self.url).status_code, 404)

    def test_draft_can_be_rehearsed_by_owner(self):
        Deck.objects.filter(pk=self.deck.pk).update(status="draft")
        self.assertEqual(self.api.get(self.url).status_code, 200)

    @override_settings(DECKS_ENABLED=False)
    def test_flag_off_is_404_for_staff_and_403_for_learner(self):
        self.assertEqual(self.api.get(self.url).status_code, 404)
        self.assertEqual(self.me.get(self.url).status_code, 403)

    def test_missing_deck_is_404_for_staff_and_403_for_learner(self):
        self.assertEqual(self.api.get("/api/v1/decks/99999/present/").status_code, 404)
        self.assertEqual(self.me.get("/api/v1/decks/99999/present/").status_code, 403)

    def test_learner_read_never_carries_notes(self):
        CourseEnrollment.objects.create(user=self.learner, course=self.course)
        r = self.me.get(f"/api/v1/decks/{self.deck.pk}/")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("SECRET-NOTE", r.content.decode())
        self.assertNotIn("speaker_notes", r.content.decode())

    def test_staff_notes_api_saves_and_replacing_cards_keeps_notes(self):
        url = f"{ADMIN}{self.deck.pk}/notes/"
        r = self.api.put(url, {"notes": [{"card_id": self.c2.pk, "speaker_notes": "N2"}]}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual({n["card_id"]: n["speaker_notes"] for n in r.json()["notes"]}, {self.c1.pk: "SECRET-NOTE", self.c2.pk: "N2"})
        self.api.put(f"{ADMIN}{self.deck.pk}/cards/", {"card_ids": [self.c2.pk, self.c1.pk]}, format="json")
        got = {n["card_id"]: n["speaker_notes"] for n in self.api.get(url).json()["notes"]}
        self.assertEqual(got, {self.c1.pk: "SECRET-NOTE", self.c2.pk: "N2"})

    def test_notes_for_a_card_not_in_the_deck_are_refused(self):
        r = self.api.put(f"{ADMIN}{self.deck.pk}/notes/", {"notes": [{"card_id": self.foreign.pk, "speaker_notes": "x"}]}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_learner_cannot_use_notes_api(self):
        self.assertEqual(self.me.put(f"{ADMIN}{self.deck.pk}/notes/", {"notes": []}, format="json").status_code, 403)
