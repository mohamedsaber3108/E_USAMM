"""P10-S2-T15: one list for program and simulation certificates, public verify for both."""
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.programs.models import ProgramCertificate
from api.programs.tests import Base
from api.simulations.models import SimCertificationRule, SimulationCertificate

BASE = "/api/v1/programs/"


class CombinedCertificateTests(Base):
    def setUp(self):
        super().setUp()
        self.user.first_name, self.user.last_name = "Sara", "Ali"
        self.user.save()
        self.rule = SimCertificationRule.objects.create(name="Negotiation verified", slug="neg", competencies=["x"])
        self.sim_cert = SimulationCertificate.objects.create(
            user=self.user, rule=self.rule, difficulty="intermediate",
            scores={"secret": 0.9}, scenarios_passed=[1, 2, 3], verification_code="SIM-ABCDEF0123456789",
        )
        self.prog_cert = ProgramCertificate.objects.create(user=self.user, program=self.program)
        self.client = APIClient()

    @override_settings(PROGRAMS_ENABLED=True)
    def test_list_has_both_kinds_newest_first(self):
        self.client.force_authenticate(self.user)
        rows = self.client.get(BASE + "me/certificates/").json()["results"]
        self.assertEqual({r["kind"] for r in rows}, {"program", "simulation"})
        self.assertEqual(rows[0]["issued_at"] >= rows[1]["issued_at"], True)
        sim = next(r for r in rows if r["kind"] == "simulation")
        self.assertEqual(sim["program_title"], "Negotiation verified")
        self.assertEqual(sim["verify_path"], "/certificates/verify/SIM-ABCDEF0123456789")
        self.assertNotIn("scores", sim)

    @override_settings(PROGRAMS_ENABLED=True)
    def test_revoked_simulation_certificate_not_listed(self):
        self.sim_cert.revoked_at = timezone.now()
        self.sim_cert.save()
        self.client.force_authenticate(self.user)
        rows = self.client.get(BASE + "me/certificates/").json()["results"]
        self.assertEqual([r["kind"] for r in rows], ["program"])

    @override_settings(PROGRAMS_ENABLED=True)
    def test_other_users_certificates_not_listed(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(BASE + "me/certificates/").json()["results"], [])

    @override_settings(PROGRAMS_ENABLED=True)
    def test_anonymous_list_is_401(self):
        self.assertEqual(self.client.get(BASE + "me/certificates/").status_code, 401)

    @override_settings(PROGRAMS_ENABLED=True)
    def test_verify_simulation_is_public_without_scores(self):
        res = self.client.get(f"{BASE}certificates/verify/SIM-ABCDEF0123456789/")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertTrue(body["valid"])
        cert = body["certificate"]
        self.assertEqual((cert["kind"], cert["program_title"], cert["recipient_name"]), ("simulation", "Negotiation verified", "Sara Ali"))
        self.assertNotIn("secret", res.content.decode())
        self.assertNotIn("scenarios_passed", cert)

    @override_settings(PROGRAMS_ENABLED=True)
    def test_verify_revoked_simulation_is_not_valid(self):
        self.sim_cert.revoked_at = timezone.now()
        self.sim_cert.save()
        body = self.client.get(f"{BASE}certificates/verify/SIM-ABCDEF0123456789/").json()
        self.assertFalse(body["valid"])

    @override_settings(PROGRAMS_ENABLED=True)
    def test_verify_program_still_works_and_unknown_is_404(self):
        code = self.prog_cert.verification_code
        self.assertEqual(self.client.get(f"{BASE}certificates/verify/{code}/").json()["certificate"]["kind"], "program")
        self.assertEqual(self.client.get(f"{BASE}certificates/verify/SIM-NOPE/").status_code, 404)

    @override_settings(PROGRAMS_ENABLED=False)
    def test_flag_off_is_404_for_list_and_verify(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get(BASE + "me/certificates/").status_code, 404)
        self.assertEqual(self.client.get(f"{BASE}certificates/verify/SIM-ABCDEF0123456789/").status_code, 404)
