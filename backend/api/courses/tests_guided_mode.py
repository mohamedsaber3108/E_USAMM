"""O19-3.2b guided mode: cards open in order; browse mode unchanged."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.courses.models import Card, Course, CourseCategory, CourseEnrollment, Domain

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"


class GuidedModeTests(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        self.teacher = User.objects.create_user(email="t@t.com", password=PASSWORD)
        self.course = Course.objects.create(
            title="Guided", slug="guided", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=self.teacher, status="published", learning_mode="guided",
        )
        self.cards = [
            Card.objects.create(course=self.course, card_id=f"k{i}", card_type="knowledge",
                                title=f"Card {i}", content=f"secret content {i}", order=i)
            for i in range(1, 4)
        ]
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        CourseEnrollment.objects.create(user=self.learner, course=self.course)
        self.client = APIClient()
        self.client.force_authenticate(self.learner)

    def content(self):
        r = self.client.get(f"/api/v1/courses/{self.course.slug}/content/")
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def complete(self, card):
        self.client.post(f"/api/v1/cards/{card.id}/reveal/")
        return self.client.post(f"/api/v1/cards/{card.id}/complete/", {"user_answer": "done"}, format="json")

    def test_only_the_first_card_is_open_at_start(self):
        data = self.content()
        self.assertEqual(data["learning_mode"], "guided")
        self.assertEqual([c["locked"] for c in data["cards"]], [False, True, True])
        self.assertEqual(data["next_card_id"], self.cards[0].id)

    def test_a_locked_card_hides_its_content(self):
        locked = self.content()["cards"][1]
        self.assertEqual(locked["title"], "Card 2")
        self.assertIsNone(locked["content"])
        self.assertIsNone(locked["details"])

    def test_a_locked_card_cannot_be_revealed_or_completed(self):
        for action in ("reveal", "complete"):
            r = self.client.post(f"/api/v1/cards/{self.cards[2].id}/{action}/", {"user_answer": "x"}, format="json")
            self.assertEqual(r.status_code, 403)
            self.assertEqual(r.json()["code"], "card_locked")

    def test_completing_a_card_opens_the_next_one(self):
        self.assertEqual(self.complete(self.cards[0]).status_code, 200)
        data = self.content()
        self.assertEqual([c["locked"] for c in data["cards"]], [False, False, True])
        self.assertEqual(data["next_card_id"], self.cards[1].id)

    def test_all_done_has_no_next_card(self):
        for card in self.cards:
            self.assertEqual(self.complete(card).status_code, 200)
        data = self.content()
        self.assertFalse(any(c["locked"] for c in data["cards"]))
        self.assertIsNone(data["next_card_id"])

    def test_browse_mode_has_nothing_locked(self):
        Course.objects.filter(pk=self.course.pk).update(learning_mode="browse")
        data = self.content()
        self.assertFalse(any(c["locked"] for c in data["cards"]))
        self.assertEqual(self.complete(self.cards[2]).status_code, 200)

    def test_staff_are_never_locked(self):
        staff = User.objects.create_user(email="s@t.com", password=PASSWORD, is_staff=True)
        c = APIClient()
        c.force_authenticate(staff)
        data = c.get(f"/api/v1/courses/{self.course.slug}/content/").json()
        self.assertFalse(any(card["locked"] for card in data["cards"]))

    def test_new_courses_default_to_browse(self):
        self.assertEqual(Course._meta.get_field("learning_mode").default, "browse")


class GuidedReviewFindings(GuidedModeTests):
    """Review of #62. Inherits the setUp (guided course, 3 cards, enrolled learner)."""

    def test_a_done_card_after_an_undone_one_stays_open(self):
        from api.courses.models import CardProgress
        enrollment = CourseEnrollment.objects.get(user=self.learner, course=self.course)
        CardProgress.objects.create(enrollment=enrollment, card=self.cards[2], is_revealed=True, is_completed=True)
        data = self.content()
        self.assertEqual([c["locked"] for c in data["cards"]], [False, True, False])
        self.assertEqual(data["cards"][2]["content"], "secret content 3")

    def test_locked_cards_mask_answer_fields(self):
        locked = self.content()["cards"][2]
        for key in ("content", "details", "user_answer", "is_correct"):
            self.assertIsNone(locked[key], key)

    def test_the_403_carries_no_card_content(self):
        r = self.client.post(f"/api/v1/cards/{self.cards[2].id}/reveal/")
        self.assertNotIn("secret content", r.content.decode())

    def test_equal_order_uses_id_as_tiebreak(self):
        Card.objects.filter(pk__in=[c.pk for c in self.cards]).update(order=1)
        data = self.content()
        self.assertEqual([c["id"] for c in data["cards"]], [c.id for c in self.cards])
        self.assertEqual([c["locked"] for c in data["cards"]], [False, True, True])

    def test_an_inactive_card_in_the_middle_is_skipped(self):
        Card.objects.filter(pk=self.cards[1].pk).update(is_active=False)
        self.assertEqual(self.complete(self.cards[0]).status_code, 200)
        data = self.content()
        self.assertEqual([c["id"] for c in data["cards"]], [self.cards[0].id, self.cards[2].id])
        self.assertEqual([c["locked"] for c in data["cards"]], [False, False])

    def test_an_enrolled_staff_member_is_never_locked(self):
        staff = User.objects.create_user(email="s2@t.com", password=PASSWORD, is_staff=True)
        CourseEnrollment.objects.create(user=staff, course=self.course)
        c = APIClient()
        c.force_authenticate(staff)
        c.post(f"/api/v1/cards/{self.cards[2].id}/reveal/")
        self.assertEqual(c.post(f"/api/v1/cards/{self.cards[2].id}/complete/", {"user_answer": "x"}, format="json").status_code, 200)

    def test_guided_assessment_waits_for_every_card(self):
        from api.courses.guided import all_cards_done
        enrollment = CourseEnrollment.objects.get(user=self.learner, course=self.course)
        self.assertFalse(all_cards_done(self.course, enrollment))
        for card in self.cards:
            self.complete(card)
        self.assertTrue(all_cards_done(self.course, enrollment))

    def test_the_ai_tutor_cannot_use_a_locked_card_or_a_card_from_another_course(self):
        from api.courses.guided import tutor_card
        self.assertEqual(tutor_card(self.learner, self.course, self.cards[0].id), self.cards[0])
        self.assertIsNone(tutor_card(self.learner, self.course, self.cards[2].id))
        other = Course.objects.create(title="Other", slug="other", description="d", category=self.course.category,
                                      difficulty="beginner", duration_hours=1, instructor=self.teacher)
        self.assertIsNone(tutor_card(self.learner, other, self.cards[0].id))


class AssessmentEndpointTests(GuidedModeTests):
    """Assessment GET: was a 500 for everyone (is_published is not a field); guided waits for all cards."""

    def setUp(self):
        super().setUp()
        from api.courses.models import AssessmentQuestion, CourseAssessment
        fields = {f.name for f in CourseAssessment._meta.get_fields()}
        self.assessment = CourseAssessment.objects.create(**{k: v for k, v in {"course": self.course, "is_active": True}.items() if k in fields})
        qfields = {f.name for f in AssessmentQuestion._meta.get_fields()}
        AssessmentQuestion.objects.create(**{k: v for k, v in {
            "assessment": self.assessment, "question_text": "What is 2+2?", "question_type": "multiple_choice",
            "options": [{"text": "3"}, {"text": "4"}], "correct_answer": 1, "is_active": True, "order": 1}.items() if k in qfields})
        self.url = f"/api/v1/courses/{self.course.slug}/assessment/"

    def test_guided_assessment_is_closed_until_every_card_is_done(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "cards_first")
        self.assertNotIn("2+2", r.content.decode())
        for card in self.cards:
            self.complete(card)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_browse_assessment_answers_200_not_500(self):
        Course.objects.filter(pk=self.course.pk).update(learning_mode="browse")
        self.assertEqual(self.client.get(self.url).status_code, 200)
