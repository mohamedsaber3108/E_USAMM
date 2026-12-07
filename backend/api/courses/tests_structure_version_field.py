"""Read-only structure_version on the course and enrollment payloads (guided-path entry button)."""

from rest_framework.test import APIClient

from api.courses.tests_journey_service import JourneyServiceBase


class StructureVersionFieldTests(JourneyServiceBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)

    def test_course_detail_exposes_structure_version(self):
        r = self.client.get(f"/api/v1/courses/{self.course.slug}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["structure_version"], 2)
        self.course.structure_version = 1
        self.course.save()
        r = self.client.get(f"/api/v1/courses/{self.course.slug}/")
        self.assertEqual(r.json()["structure_version"], 1)

    def test_my_courses_exposes_course_structure_version(self):
        r = self.client.get("/api/v1/enrollments/my-courses/")
        self.assertEqual(r.status_code, 200)
        rows = r.json().get("results", r.json())
        self.assertEqual(rows[0]["course_structure_version"], 2)

    def test_structure_version_cannot_be_written_through_the_serializer(self):
        from api.courses.serializers import CourseListSerializer

        self.assertIn("structure_version", CourseListSerializer.Meta.read_only_fields)
