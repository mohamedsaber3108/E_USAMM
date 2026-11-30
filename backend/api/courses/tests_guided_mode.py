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
