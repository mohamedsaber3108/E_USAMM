"""P19-A2-T3/T4/T5: learner path, instructor /teach page, deck kind of material."""
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from api.decks.models import Deck
from api.programs.models import CohortMember, ProgramMaterial, ProgramSession
from api.users.models import User
from api.programs.tests_materials import mk
from api.programs.tests_sessions_live import LiveBase

V = ProgramMaterial
ON = dict(
    PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_MATERIALS_ENABLED=True,
    PROGRAMS_LEARNER_PATH_ENABLED=True, DECKS_ENABLED=True,
)


class PathBase(LiveBase):
    def path_url(self, cohort=None):
        return reverse("programs:cohort-path-learner", args=[self.program.slug, (cohort or self.ca).pk])

    def teach_url(self, cohort=None):
        return reverse("programs:cohort-teach", args=[(cohort or self.ca).pk])

    def deck(self, **kw):
        kw.setdefault("status", Deck.STATUS_PUBLISHED)
        kw.setdefault("program", self.program)
        return Deck.objects.create(title="Deck", title_ar="عرض", **kw)

    def deck_material(self, deck, title="deck-m", **kw):
        return V.objects.create(program=self.program, cohort=self.ca, kind=V.KIND_DECK, deck=deck, title_en=title,
                                visibility=V.VIS_PUBLISHED, **kw)

    def titles(self, user=None, cohort=None):
        r = self.api(user or self.learner).get(self.path_url(cohort))
        self.assertEqual(r.status_code, 200, r.content)
        return [i["title"] for i in r.json()["items"]]


@override_settings(**ON)
class LearnerPathTests(PathBase):
    def test_order_and_only_released_of_own_cohort(self):
        mk(self.program, self.ca, "second", order=2)
        mk(self.program, self.ca, "first", order=1)
        mk(self.program, self.ca, "draft", V.VIS_INTERNAL, order=0)
        mk(self.program, self.ca, "instr", V.VIS_INSTRUCTOR, order=0)
        mk(self.program, self.ca, "later", V.VIS_SCHEDULED, order=3, release_at=timezone.now() + timezone.timedelta(days=1))
        mk(self.program, self.cb, "other-cohort", order=0)
        self.assertEqual(self.titles(), ["first", "second"])

    def test_sessions_listed_without_join_url(self):
        ProgramSession.objects.create(program=self.program, cohort=self.ca, order=2, title_en="Hidden", is_published=False)
        ProgramSession.objects.create(program=self.program, cohort=self.ca, order=3, title_en="Gone", is_published=True,
                                      is_cancelled=True)
        body = self.api(self.learner).get(self.path_url()).json()
        self.assertEqual([s["title"] for s in body["sessions"]], ["S1"])
        self.assertNotIn("join_url", body["sessions"][0])

    def test_live_flag_in_payload_follows_both_live_switches(self):
        # RQ-065: the page shows "Join a live class" only when this is true.
        self.assertIs(self.api(self.learner).get(self.path_url()).json()["live_enabled"], False)
        with override_settings(LIVE_REALTIME_ENABLED=True):
            self.assertIs(self.api(self.learner).get(self.path_url()).json()["live_enabled"], True)
            with override_settings(DECKS_ENABLED=False):
                self.assertIs(self.api(self.learner).get(self.path_url()).json()["live_enabled"], False)

    def test_permissions_and_flag(self):
        self.assertEqual(self.api().get(self.path_url()).status_code, 401)
        self.assertEqual(self.api(self.outsider).get(self.path_url()).status_code, 403)  # other cohort
        bad = reverse("programs:cohort-path-learner", args=[self.program.slug, 99999])
        self.assertEqual(self.api(self.outsider).get(bad).status_code, 403)
        with override_settings(PROGRAMS_LEARNER_PATH_ENABLED=False):
            self.assertEqual(self.api(self.learner).get(self.path_url()).status_code, 404)
            self.assertEqual(self.api(self.outsider).get(self.path_url()).status_code, 403)

    def test_published_deck_shows(self):
        d = self.deck()
        self.deck_material(d)
        r = self.api(self.learner).get(self.path_url()).json()["items"]
        self.assertEqual([(i["kind"], i["deck_id"]) for i in r], [("deck", d.pk)])

    def test_ai_draft_deck_hidden_until_published_and_approved(self):
        d = self.deck(ai_generated=True, status=Deck.STATUS_PUBLISHED)  # published but not approved
        self.deck_material(d)
        self.assertEqual(self.titles(), [])
        d.approved_by = self.staff
        d.save()
        self.assertEqual(self.titles(), ["deck-m"])
        d.status = Deck.STATUS_DRAFT
        d.save()
        self.assertEqual(self.titles(), [])

    def test_draft_and_foreign_decks_hidden(self):
        self.deck_material(self.deck(status=Deck.STATUS_DRAFT), "draft-deck")
        # Old or imported rows may point at a foreign deck. (The model refuses it on save, so point the row at the foreign deck with update.)
        for title, foreign in (("foreign-deck", self.deck(cohort=self.cb)), ("other-program-deck", self.deck(program=None))):
            m = self.deck_material(self.deck(), title)
            V.objects.filter(pk=m.pk).update(deck=foreign)
        V.objects.create(program=self.program, cohort=self.ca, kind=V.KIND_DECK, title_en="x", visibility=V.VIS_PUBLISHED,
                         deck=None)  # no deck at all
        self.assertEqual(self.titles(), [])
        # Control: a deck of this very cohort does show.
        self.deck_material(self.deck(cohort=self.ca), "own-deck")
        self.assertEqual(self.titles(), ["own-deck"])

    def test_removed_deck_does_not_500(self):
        d = self.deck()
        m = self.deck_material(d)
        mk(self.program, self.ca, "link", order=5)
        d.delete()
        m.refresh_from_db()
        self.assertIsNone(m.deck_id)
        self.assertEqual(self.titles(), ["link"])
        self.assertEqual(self.api(self.instr).get(self.teach_url()).status_code, 200)

    def test_decks_flag_off_hides_deck_items(self):
        self.deck_material(self.deck())
        with override_settings(DECKS_ENABLED=False):
            self.assertEqual(self.titles(), [])


@override_settings(**ON)
class DeckMaterialApiTests(PathBase):
    def post(self, **body):
        data = {"kind": "deck", "title_en": "T", "visibility": "published", **body}
        return self.api(self.staff).post(reverse("programs:cohort-materials", args=[self.ca.pk]), data, format="json")

    def test_deck_material_needs_deck_and_same_program(self):
        self.assertEqual(self.post().status_code, 400)
        self.assertEqual(self.post().json()["code"], "deck_required")
        d = self.deck()
        r = self.post(deck=d.pk)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["url"], "")
        other = self.deck(program=None)
        r = self.post(deck=other.pk)
        self.assertEqual((r.status_code, r.json()["code"]), (400, "deck_other_program"))
        r = self.post(deck=self.deck(cohort=self.cb).pk)
        self.assertEqual((r.status_code, r.json()["code"]), (400, "deck_other_cohort"))

    def test_link_still_needs_url_and_cannot_carry_a_deck(self):
        r = self.post(kind="link")
        self.assertEqual(r.status_code, 400)
        r = self.post(kind="link", url="https://example.com/x", deck=self.deck().pk)
        self.assertEqual(r.status_code, 400)

    def test_path_flag_off_hides_deck_in_old_list(self):
        self.deck_material(self.deck())
        url = reverse("programs:cohort-materials-learner", args=[self.program.slug, self.ca.pk])
        self.assertEqual(len(self.api(self.learner).get(url).json()["results"]), 1)
        with override_settings(PROGRAMS_LEARNER_PATH_ENABLED=False):
            self.assertEqual(self.api(self.learner).get(url).json()["results"], [])


@override_settings(**ON)
class TeachTests(PathBase):
    def test_permission_order(self):
        self.assertEqual(self.api().get(self.teach_url()).status_code, 401)
        self.assertEqual(self.api(self.learner).get(self.teach_url()).status_code, 403)
        self.assertEqual(self.api(self.outsider).get(self.teach_url()).status_code, 403)
        self.assertEqual(self.api(self.instr).get(self.teach_url(self.cb)).status_code, 403)  # instructor of A only
        self.assertEqual(self.api(self.instr).get(self.teach_url()).status_code, 200)
        self.assertEqual(self.api(self.staff).get(self.teach_url()).status_code, 200)

    def test_flag_off_is_404_for_signed_in_staff_roles_only(self):
        with override_settings(PROGRAMS_LEARNER_PATH_ENABLED=False):
            self.assertEqual(self.api().get(self.teach_url()).status_code, 401)
            self.assertEqual(self.api(self.learner).get(self.teach_url()).status_code, 403)
            self.assertEqual(self.api(self.instr).get(self.teach_url()).status_code, 404)
            self.assertEqual(self.api(self.staff).get(self.teach_url()).status_code, 404)

    def test_instructor_never_sees_internal_or_other_cohort_rows_but_staff_sees_internal(self):
        mk(self.program, self.ca, "own")
        mk(self.program, self.ca, "own-internal", V.VIS_INTERNAL)
        mk(self.program, self.cb, "other-cohort")
        mk(self.program, None, "shared")
        mk(self.program, None, "shared-internal", V.VIS_INTERNAL)
        titles = lambda u: sorted(m["title_en"] for m in self.api(u).get(self.teach_url()).json()["materials"])
        self.assertEqual(titles(self.instr), ["own", "shared"])
        self.assertEqual(titles(self.staff), ["own", "own-internal", "shared", "shared-internal"])

    def test_instructor_can_present_deck_of_own_cohort_material(self):
        d = self.deck()
        pres = f"/api/v1/decks/{d.pk}/present/"
        self.assertEqual(self.api(self.instr).get(pres).status_code, 403)  # no material yet
        self.deck_material(d)
        self.assertEqual(self.api(self.instr).get(pres).status_code, 200)
        self.assertEqual(self.api(self.learner).get(pres).status_code, 403)
        self.assertEqual(self.api(self.outsider).get(pres).status_code, 403)
        other = User.objects.create_user(email="i3@t.com", password="Str0ng-Test-Pass!42")
        CohortMember.objects.create(cohort=self.cb, user=other, role="instructor")
        self.assertEqual(self.api(other).get(pres).status_code, 403)  # instructor of cohort B only

    def test_instructor_sees_instructor_only_and_deck_state(self):
        mk(self.program, self.ca, "instr-only", V.VIS_INSTRUCTOR)
        mk(self.program, self.cb, "other-cohort")
        d = self.deck(ai_generated=True)
        self.deck_material(d)
        body = self.api(self.instr).get(self.teach_url()).json()
        by = {m["title_en"]: m for m in body["materials"]}
        self.assertEqual(sorted(by), ["deck-m", "instr-only"])
        self.assertFalse(by["instr-only"]["released"])  # instructors see it, learners do not
        self.assertFalse(by["deck-m"]["released"])  # AI deck not approved
        self.assertFalse(by["deck-m"]["deck"]["approved"])
        self.assertEqual(body["cohort"]["id"], self.ca.pk)
