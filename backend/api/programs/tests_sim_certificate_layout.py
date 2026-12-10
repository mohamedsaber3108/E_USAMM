"""P05 T17: the simulation verify page takes its accent from a template with layout_kind simulation."""
from django.test import override_settings
from rest_framework.test import APIClient

from api.courses.models import CertificateTemplate
from api.programs.tests import Base
from api.simulations.models import SimCertificationRule, SimulationCertificate

URL = "/api/v1/programs/certificates/verify/SIM-LAYOUT0123456789/"


@override_settings(PROGRAMS_ENABLED=True)
class SimCertificateLayoutTests(Base):
    def setUp(self):
        super().setUp()
        rule = SimCertificationRule.objects.create(name="Rule", slug="r1", competencies=["x"])
        SimulationCertificate.objects.create(
            user=self.user, rule=rule, difficulty="intermediate", verification_code="SIM-LAYOUT0123456789")
        self.client = APIClient()

    def accent(self):
        return self.client.get(URL).json()["certificate"]["accent_color"]

    def test_no_template_means_no_accent(self):
        self.assertIsNone(self.accent())

    def test_simulation_template_sets_accent(self):
        CertificateTemplate.objects.create(name="sim", layout_kind="simulation", primary_color="#112233")
        self.assertEqual(self.accent(), "#112233")

    def test_course_template_and_bad_color_are_ignored(self):
        CertificateTemplate.objects.create(name="course", primary_color="#445566")
        CertificateTemplate.objects.create(name="bad", layout_kind="simulation", primary_color="red;x")
        self.assertIsNone(self.accent())

    def test_draft_template_is_ignored(self):
        CertificateTemplate.objects.create(
            name="d", layout_kind="simulation", primary_color="#112233", status="draft")
        self.assertIsNone(self.accent())

    def test_unknown_code_is_404_and_no_email_in_body(self):
        self.assertEqual(self.client.get("/api/v1/programs/certificates/verify/nope/").status_code, 404)
        self.assertNotIn(self.user.email, self.client.get(URL).content.decode())
