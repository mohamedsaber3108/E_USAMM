"""E6 (P21-A8-T1): admin deck list with filters, titles and card counts."""
from django.test import override_settings
from rest_framework.test import APIClient

from api.decks.models import Deck, DeckCard
from api.decks.tests import ADMIN, PW, DecksBase
from api.programs.models import Program
from api.users.models import User


class AdminDeckListTests(DecksBase):
    def setUp(self):
        super().setUp()
        self.program = Program.objects.create(title_en="Diploma One", title_ar="دبلوم", slug="dip-one")
        self.d1 = self.make_deck(program=self.program)
        DeckCard.objects.create(deck=self.d1, card=self.c1, order=0)
        DeckCard.objects.create(deck=self.d1, card=self.c2, order=1)
        self.d2 = Deck.objects.create(title="Intro AI", owner=self.staff, ai_generated=True)

    def ids(self, query=""):
        r = self.api.get(ADMIN + query)
        self.assertEqual(r.status_code, 200, r.content)
        return {row["id"] for row in r.json()}

    def test_rows_have_titles_and_card_count_and_keep_old_fields(self):
        rows = {row["id"]: row for row in self.api.get(ADMIN).json()}
        row = rows[self.d1.pk]
        self.assertEqual((row["program_title"], row["program_title_ar"], row["card_count"]), ("Diploma One", "دبلوم", 2))
        self.assertEqual(row["course_title"], "c1")
        self.assertIn("ai_report", row)
        self.assertIsNone(rows[self.d2.pk]["program_title"])
        self.assertEqual(rows[self.d2.pk]["card_count"], 0)

    def test_filters(self):
        self.assertEqual(self.ids(), {self.d1.pk, self.d2.pk})
        self.assertEqual(self.ids(f"?program={self.program.pk}"), {self.d1.pk})
        self.assertEqual(self.ids("?ai_generated=1"), {self.d2.pk})
        self.assertEqual(self.ids("?q=intro"), {self.d2.pk})
        self.assertEqual(self.ids("?status=published"), set())

    def test_bad_filter_values_are_ignored(self):
        self.assertEqual(self.ids("?program=abc&ai_generated=zz&status=nope"), {self.d1.pk, self.d2.pk})

    def test_list_query_count_is_flat(self):
        for i in range(5):
            Deck.objects.create(title=f"x{i}", owner=self.staff, program=self.program)
        with self.assertNumQueries(2):
            self.api.get(ADMIN)

    def test_learner_and_anonymous_refused(self):
        learner = APIClient()
        learner.force_authenticate(User.objects.create_user(email="n@t.com", password=PW))
        self.assertEqual(learner.get(ADMIN).status_code, 403)
        self.assertIn(APIClient().get(ADMIN).status_code, (401, 403))

    @override_settings(DECKS_ENABLED=False)
    def test_flag_off_is_404_for_staff(self):
        self.assertEqual(self.api.get(ADMIN + "?q=x").status_code, 404)
