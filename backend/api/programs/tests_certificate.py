"""P10 T4: ProgramCertificate model and evaluator."""
from api.courses.models import CourseEnrollment
from api.programs.certificates import evaluate_certificate
from api.programs.models import ProgramCertificate, ProgramEnrollment, ProgramItem
from api.programs.tests import Base


class CertificateTests(Base):
    def setUp(self):
        super().setUp()
        for i, c in enumerate(self.courses):
            ProgramItem.objects.create(program=self.program, order=i, item_type="course", course=c)
        self.enr = ProgramEnrollment.objects.create(user=self.user, program=self.program)

    def finish(self, courses):
        for c in courses:
            CourseEnrollment.objects.update_or_create(user=self.user, course=c, defaults={"status": "completed"})

    def test_incomplete_gives_none(self):
        self.finish(self.courses[:2])
        self.assertIsNone(evaluate_certificate(self.enr))
        self.assertEqual(ProgramCertificate.objects.count(), 0)

    def test_complete_gives_certificate_with_code(self):
        self.finish(self.courses)
        cert = evaluate_certificate(self.enr)
        self.assertIsNotNone(cert)
        self.assertEqual(len(cert.verification_code), 64)
        self.assertEqual((cert.user_id, cert.program_id, cert.enrollment_id), (self.user.id, self.program.id, self.enr.id))
        self.assertTrue(cert.is_valid)

    def test_second_call_returns_same_row(self):
        self.finish(self.courses)
        first = evaluate_certificate(self.enr)
        second = evaluate_certificate(self.enr)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(first.verification_code, second.verification_code)
        self.assertEqual(ProgramCertificate.objects.count(), 1)

    def test_revoked_is_not_valid_and_not_reissued(self):
        self.finish(self.courses)
        cert = evaluate_certificate(self.enr)
        cert.revoke("test reason")
        again = evaluate_certificate(self.enr)
        self.assertEqual(again.pk, cert.pk)
        self.assertFalse(again.is_valid)
        self.assertEqual(again.revoked_reason, "test reason")
        self.assertIsNotNone(again.revoked_at)

    def test_sim_verified_rule_denies(self):
        self.program.completion_rules = {"requires_sim_verified": True}
        self.program.save()
        self.finish(self.courses)
        self.assertIsNone(evaluate_certificate(self.enr))
        self.assertEqual(ProgramCertificate.objects.count(), 0)

    def test_sim_verified_false_does_not_block(self):
        self.program.completion_rules = {"requires_sim_verified": False}
        self.program.save()
        self.finish(self.courses)
        self.assertIsNotNone(evaluate_certificate(self.enr))

    def test_dropped_gets_none(self):
        self.finish(self.courses)
        self.enr.status = "dropped"
        self.enr.save()
        self.assertIsNone(evaluate_certificate(self.enr))

    def test_codes_differ_between_users(self):
        self.finish(self.courses)
        a = evaluate_certificate(self.enr)
        other_enr = ProgramEnrollment.objects.create(user=self.other, program=self.program)
        for c in self.courses:
            CourseEnrollment.objects.create(user=self.other, course=c, status="completed")
        b = evaluate_certificate(other_enr)
        self.assertNotEqual(a.verification_code, b.verification_code)
