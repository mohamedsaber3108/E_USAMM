"""my-courses exposes the course's structure_version (read-only) so the dashboard can pick /learn or /player."""

from rest_framework.test import APIClient

from api.courses.tests_journey_service import JourneyServiceBase


class EnrollmentStructureVersionTests(JourneyServiceBase):
    def test_my_courses_exposes_course_structure_version(self):
        c = APIClient()
        c.force_authenticate(self.learner)
        r = c.get("/api/v1/enrollments/my-courses/")
        self.assertEqual(r.status_code, 200)
        rows = r.json().get("results", r.json())
        self.assertEqual(rows[0]["course_structure_version"], 2)
        self.course.structure_version = 1
        self.course.save()
        rows = c.get("/api/v1/enrollments/my-courses/").json()
        rows = rows.get("results", rows)
        self.assertEqual(rows[0]["course_structure_version"], 1)
