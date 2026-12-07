"""P10 T4 wiring: recompute() issues the certificate; the API shows it."""
from django.test import override_settings
from rest_framework.test import APIClient

from api.courses.models import CourseEnrollment
from api.programs import services
from api.programs.models import Program, ProgramCertificate, ProgramEnrollment, ProgramItem
from api.programs.tests import Base

BASE = "/api/v1/programs/"


@override_settings(PROGRAMS_ENABLED=True)
class WiringTests(Base):
    def setUp(self):
        super().setUp()
        self.program.status = "published"
        self.program.access_mode = "free"
        self.program.save()
        for i, c in enumerate(self.courses):
            ProgramItem.objects.create(program=self.program, order=i, item_type="course", course=c)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def finish_all(self, user=None):
        for c in self.courses:
            CourseEnrollment.objects.update_or_create(
                user=user or self.user, course=c, defaults={"status": "completed"}
            )

    def enroll(self):
        return ProgramEnrollment.objects.create(user=self.user, program=self.program)

    # recompute() call site
    def test_recompute_issues_on_completion(self):
        enr = self.enroll()
        services.recompute(enr)
        self.assertEqual(ProgramCertificate.objects.count(), 0)
        self.finish_all()
        services.recompute(enr)
        cert = ProgramCertificate.objects.get()
        self.assertEqual((cert.user_id, cert.program_id, cert.enrollment_id), (self.user.id, self.program.id, enr.id))

    def test_recompute_twice_keeps_one_certificate(self):
        enr = self.enroll()
        self.finish_all()
        services.recompute(enr)
        code = ProgramCertificate.objects.get().verification_code
        services.recompute(enr)
        services.recompute(enr)
        self.assertEqual(ProgramCertificate.objects.count(), 1)
        self.assertEqual(ProgramCertificate.objects.get().verification_code, code)

    def test_sim_verified_rule_blocks_issue_from_recompute(self):
        self.program.completion_rules = {"requires_sim_verified": True}
        self.program.save()
        enr = self.enroll()
        self.finish_all()
        services.recompute(enr)
        self.assertEqual(ProgramCertificate.objects.count(), 0)

    def test_revoked_is_not_reissued_by_recompute(self):
        enr = self.enroll()
        self.finish_all()
        services.recompute(enr)
        ProgramCertificate.objects.get().revoke("test")
        services.recompute(enr)
        self.assertEqual(ProgramCertificate.objects.count(), 1)

    # API: detail and me/programs
    def test_detail_shows_certificate_after_completion(self):
        self.client.post(BASE + "p1/enroll/")
        body = self.client.get(BASE + "p1/").json()
        self.assertIsNone(body["enrollment"]["certificate"])
        self.finish_all()
        body = self.client.get(BASE + "p1/").json()
        cert = body["enrollment"]["certificate"]
        code = ProgramCertificate.objects.get().verification_code
        self.assertEqual(cert["verification_code"], code)
        self.assertEqual(cert["verify_path"], f"/certificates/verify/{code}")

    def test_me_programs_shows_certificate(self):
        self.client.post(BASE + "p1/enroll/")
        self.finish_all()
        row = self.client.get(BASE + "me/").json()["results"][0]
        self.assertEqual(row["certificate"]["verification_code"], ProgramCertificate.objects.get().verification_code)

    def test_revoked_certificate_is_not_shown_as_earned(self):
        self.client.post(BASE + "p1/enroll/")
        self.finish_all()
        self.client.get(BASE + "p1/")
        ProgramCertificate.objects.get().revoke("test")
        self.assertIsNone(self.client.get(BASE + "p1/").json()["enrollment"]["certificate"])
        self.assertEqual(self.client.get(BASE + "me/certificates/").json()["results"], [])

    # API: my certificates and verify
    def test_my_certificates_lists_own_only(self):
        self.client.post(BASE + "p1/enroll/")
        self.finish_all()
        self.client.get(BASE + "me/")
        rows = self.client.get(BASE + "me/certificates/").json()["results"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["program_slug"], "p1")
        self.assertEqual(rows[0]["program_title"], "Marketing Diploma")
        other = APIClient()
        other.force_authenticate(self.other)
        self.assertEqual(other.get(BASE + "me/certificates/").json()["results"], [])

    def test_my_certificates_needs_login(self):
        self.assertEqual(APIClient().get(BASE + "me/certificates/").status_code, 401)

    def test_verify_is_public_and_shows_name_and_program_only(self):
        self.user.first_name, self.user.last_name = "Sara", "Ali"
        self.user.save()
        self.client.post(BASE + "p1/enroll/")
        self.finish_all()
        self.client.get(BASE + "me/")
        code = ProgramCertificate.objects.get().verification_code
        res = APIClient().get(f"{BASE}certificates/verify/{code}/")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertTrue(body["valid"])
        self.assertEqual(body["certificate"]["recipient_name"], "Sara Ali")
        self.assertEqual(body["certificate"]["program_title"], "Marketing Diploma")
        self.assertNotIn("l@t.com", res.content.decode())

    def test_verify_revoked_and_unknown(self):
        self.client.post(BASE + "p1/enroll/")
        self.finish_all()
        self.client.get(BASE + "me/")
        cert = ProgramCertificate.objects.get()
        cert.revoke("test")
        self.assertFalse(APIClient().get(f"{BASE}certificates/verify/{cert.verification_code}/").json()["valid"])
        res = APIClient().get(f"{BASE}certificates/verify/{'0' * 64}/")
        self.assertEqual(res.status_code, 404)
        self.assertFalse(res.json()["valid"])

    def test_flag_off_hides_new_routes(self):
        self.client.post(BASE + "p1/enroll/")
        self.finish_all()
        self.client.get(BASE + "me/")
        code = ProgramCertificate.objects.get().verification_code
        with override_settings(PROGRAMS_ENABLED=False):
            self.assertEqual(self.client.get(BASE + "me/certificates/").status_code, 404)
            self.assertEqual(APIClient().get(f"{BASE}certificates/verify/{code}/").status_code, 404)
