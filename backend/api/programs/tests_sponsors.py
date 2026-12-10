"""P19-A9-T1/T2 and A4-T6: certificate template FK, Sponsor, SeatPool. Flag off by default."""
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.courses.models import CertificateTemplate
from api.programs import certificates, sponsors
from api.programs.models import (
    Cohort,
    ProgramCertificate,
    ProgramEnrollment,
    SeatAssignment,
    SeatPool,
    Sponsor,
)
from api.programs.tests import Base, User

PW = "Str0ng-Test-Pass!42"
ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_SPONSORS_ENABLED=True)
API = "/api/v1/programs/admin/"


class SponsorBase(Base):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(email="staff@t.com", password=PW, is_staff=True)
        self.program.status = "published"
        self.program.save(update_fields=["status"])
        self.cohort = Cohort.objects.create(program=self.program, name="A", status="open", capacity=5)
        self.cohort2 = Cohort.objects.create(program=self.program, name="B", status="open")
        self.sponsor = Sponsor.objects.create(
            name="Acme", contact_name="Jo Doe", contact_email="jo@acme.test", contact_phone="+20100000000",
            agreement_status=Sponsor.AGREEMENT_SIGNED, logo_url="https://acme.test/logo.png",
        )
        self.users = [User.objects.create_user(email=f"s{i}@acme.com", password=PW) for i in range(4)]
        for u in self.users:
            u.profile.age_confirmed_at = timezone.now()
            u.profile.save(update_fields=["age_confirmed_at"])
        self.client = APIClient()
        self.client.force_authenticate(self.staff)


@override_settings(**ON)
class SeatPoolTests(SponsorBase):
    def pool(self, seats=2, **kw):
        return sponsors.create_pool(self.sponsor.pk, self.cohort.pk, seats, **kw)

    def test_over_assign_is_refused(self):
        pool = self.pool(2)
        sponsors.assign(pool.pk, self.users[0].pk)
        sponsors.assign(pool.pk, self.users[1].pk)
        with self.assertRaises(sponsors.SeatError) as ctx:
            sponsors.assign(pool.pk, self.users[2].pk)
        self.assertEqual(ctx.exception.code, "pool_full")
        pool.refresh_from_db()
        self.assertEqual(pool.seats_used, 2)
        self.assertEqual(SeatAssignment.objects.filter(pool=pool, status="active").count(), 2)

    def test_counter_cannot_pass_seats_even_when_written_directly(self):
        pool = self.pool(1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            SeatPool.objects.filter(pk=pool.pk).update(seats_used=2)

    def test_assign_same_user_twice_takes_one_seat(self):
        pool = self.pool(2)
        _, first = sponsors.assign(pool.pk, self.users[0].pk)
        _, second = sponsors.assign(pool.pk, self.users[0].pk)
        self.assertEqual((first, second), (True, False))
        pool.refresh_from_db()
        self.assertEqual(pool.seats_used, 1)

    def test_release_is_idempotent_and_frees_the_seat(self):
        pool = self.pool(1)
        sponsors.assign(pool.pk, self.users[0].pk)
        self.assertTrue(sponsors.release(pool.pk, self.users[0].pk))
        self.assertFalse(sponsors.release(pool.pk, self.users[0].pk))
        self.assertFalse(sponsors.release(pool.pk, self.users[3].pk))  # never seated
        pool.refresh_from_db()
        self.assertEqual(pool.seats_used, 0)
        sponsors.assign(pool.pk, self.users[1].pk)  # the seat is free again
        released = SeatAssignment.objects.get(pool=pool, user=self.users[0])
        self.assertEqual(released.status, "released")
        # The same user can take a seat again later.
        sponsors.release(pool.pk, self.users[1].pk)
        sponsors.assign(pool.pk, self.users[0].pk)

    def test_email_domain_rule(self):
        pool = self.pool(2, domain="@Acme.com")
        outsider = User.objects.create_user(email="x@other.com", password=PW)
        with self.assertRaises(sponsors.SeatError) as ctx:
            sponsors.assign(pool.pk, outsider.pk)
        self.assertEqual(ctx.exception.code, "domain_not_allowed")
        sponsors.assign(pool.pk, self.users[0].pk)

    def test_pools_cannot_reserve_more_than_cohort_capacity(self):
        self.pool(4)
        with self.assertRaises(sponsors.SeatError) as ctx:
            self.pool(2)
        self.assertEqual(ctx.exception.code, "capacity_exceeded")

    def refused(self, pool, user):
        with self.assertRaises(sponsors.SeatError) as ctx:
            sponsors.assign(pool.pk, user.pk)
        pool.refresh_from_db()
        self.assertEqual(pool.seats_used, 0)
        self.assertFalse(ProgramEnrollment.objects.filter(user=user, cohort=self.cohort).exists())
        return ctx.exception

    def test_fix1_closed_cohort_refused_with_arabic_text(self):
        pool = self.pool(1)
        Cohort.objects.filter(pk=self.cohort.pk).update(status="archived")
        err = self.refused(pool, self.users[0])
        self.assertEqual((err.code, err.status), ("cohort_closed", 409))
        self.assertTrue(err.detail_ar)
        r = self.client.post(f"{API}seat-pools/{pool.pk}/assign/", {"user_id": self.users[0].pk}, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "cohort_closed"))
        self.assertTrue(r.json()["detail_ar"])

    def test_fix1_ended_sponsor_refused(self):
        pool = self.pool(1)
        Sponsor.objects.filter(pk=self.sponsor.pk).update(agreement_status="ended")
        self.assertEqual(self.refused(pool, self.users[0]).code, "sponsor_inactive")

    def test_fix1_full_cohort_refused(self):
        pool = self.pool(1)
        Cohort.objects.filter(pk=self.cohort.pk).update(capacity=1)
        ProgramEnrollment.objects.create(user=self.staff, program=self.program, cohort=self.cohort)
        self.assertEqual(self.refused(pool, self.users[0]).code, "cohort_full")

    def test_fix1_user_without_age_confirmation_refused(self):
        pool = self.pool(1)
        self.users[0].profile.age_confirmed_at = None
        self.users[0].profile.save(update_fields=["age_confirmed_at"])
        self.assertEqual(self.refused(pool, self.users[0]).code, "age_confirmation_required")

    def test_fix2_two_pools_cannot_overfill_one_cohort(self):
        Cohort.objects.filter(pk=self.cohort.pk).update(capacity=2)
        a, b = self.pool(1), self.pool(1)
        ProgramEnrollment.objects.create(user=self.staff, program=self.program, cohort=self.cohort)
        sponsors.assign(a.pk, self.users[0].pk)
        with self.assertRaises(sponsors.SeatError) as ctx:
            sponsors.assign(b.pk, self.users[1].pk)
        self.assertEqual(ctx.exception.code, "cohort_full")
        self.assertEqual(self.cohort.enrollments.exclude(status="dropped").count(), 2)

    def test_transfer_keeps_seats_and_checks_program(self):
        pool = self.pool(2)
        sponsors.assign(pool.pk, self.users[0].pk)
        moved = sponsors.transfer(pool.pk, self.cohort2.pk)
        self.assertEqual((moved.cohort_id, moved.seats_used), (self.cohort2.pk, 1))
        other = Cohort.objects.create(program=self.program, name="C", status="archived")
        with self.assertRaises(sponsors.SeatError):
            sponsors.transfer(pool.pk, other.pk)

    def test_no_payment_objects_are_touched(self):
        from api.payments.models import Order

        pool = self.pool(1)
        sponsors.assign(pool.pk, self.users[0].pk)
        self.assertEqual(Order.objects.count(), 0)
        # The seat is tied to a cohort enrolment, made by the signup service.
        self.assertTrue(
            ProgramEnrollment.objects.filter(user=self.users[0], cohort=self.cohort, status="active").exists()
        )

    def test_api_assign_release_and_audit(self):
        pool = self.pool(1)
        r = self.client.post(f"{API}seat-pools/{pool.pk}/assign/", {"user_id": self.users[0].pk}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        full = self.client.post(f"{API}seat-pools/{pool.pk}/assign/", {"user_id": self.users[1].pk}, format="json")
        self.assertEqual((full.status_code, full.json()["code"]), (409, "pool_full"))
        for _ in range(2):
            rel = self.client.post(f"{API}seat-pools/{pool.pk}/release/", {"user_id": self.users[0].pk}, format="json")
            self.assertEqual(rel.status_code, 200)
        self.assertEqual(AdminAuditLog.objects.filter(action="seat_released").count(), 1)
        bad = self.client.post(f"{API}seat-pools/{pool.pk}/assign/", {"user_id": "1"}, format="json")
        self.assertEqual(bad.status_code, 400)


@override_settings(**ON)
class SponsorPiiTests(SponsorBase):
    def test_contact_details_are_staff_only(self):
        r = self.client.get(f"{API}sponsors/{self.sponsor.pk}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["contact_email"], "jo@acme.test")
        learner = APIClient()
        learner.force_authenticate(self.users[0])
        for url in (f"{API}sponsors/", f"{API}sponsors/{self.sponsor.pk}/", f"{API}cohorts/{self.cohort.pk}/seat-pools/"):
            self.assertEqual(learner.get(url).status_code, 403, url)
        self.assertEqual(APIClient().get(f"{API}sponsors/").status_code, 401)

    def test_public_data_has_no_contact_and_logo_only_when_signed(self):
        data = self.sponsor.public_data()
        self.assertEqual(data, {"name": "Acme", "logo_url": "https://acme.test/logo.png"})
        self.sponsor.agreement_status = Sponsor.AGREEMENT_PENDING
        self.assertEqual(self.sponsor.public_data()["logo_url"], "")
        self.assertNotIn("contact", " ".join(self.sponsor.public_data()))

    def test_fix3_logo_must_be_https(self):
        for bad in ("http://a.test/l.png", "ftp://a.test/l.png", "javascript:alert(1)", "data:image/png;base64,AA"):
            r = self.client.post(f"{API}sponsors/", {"name": "N" + bad[:4], "logo_url": bad}, format="json")
            self.assertEqual(r.status_code, 400, bad)
        ok = self.client.post(f"{API}sponsors/", {"name": "Good", "logo_url": "https://a.test/l.png"}, format="json")
        self.assertEqual(ok.status_code, 201, ok.content)

    def test_fix4_check_constraint_uses_condition(self):
        c = SeatPool._meta.constraints[0]
        self.assertIsNotNone(c.condition)
        self.assertEqual(c.name, "programs_seatpool_used_le_seats")

    def test_update_audit_row_has_no_contact_values(self):
        r = self.client.patch(f"{API}sponsors/{self.sponsor.pk}/", {"contact_email": "new@acme.test"}, format="json")
        self.assertEqual(r.status_code, 200)
        row = AdminAuditLog.objects.get(action="sponsor_updated")
        self.assertNotIn("new@acme.test", str(row.__dict__))


class FlagOffTests(SponsorBase):
    @override_settings(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_SPONSORS_ENABLED=False)
    def test_flag_off_order_401_403_404(self):
        url = f"{API}sponsors/"
        self.assertEqual(APIClient().get(url).status_code, 401)
        learner = APIClient()
        learner.force_authenticate(self.users[0])
        self.assertEqual(learner.get(url).status_code, 403)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(f"{API}seat-pools/1/assign/", {"user_id": 1}, format="json").status_code, 404)

    def test_flag_defaults_off(self):
        from api.programs.flags import sponsors_enabled

        with override_settings(PROGRAMS_SPONSORS_ENABLED=None, PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True):
            self.assertFalse(sponsors_enabled())


class CertificateTemplateTests(SponsorBase):
    def complete(self):
        e = ProgramEnrollment.objects.create(
            user=self.users[0], program=self.program, status=ProgramEnrollment.STATUS_COMPLETED,
            completed_at=timezone.now(),
        )
        return e

    def test_null_template_certificate_still_issues_and_reads(self):
        cert = certificates.issue_if_earned(self.complete())
        self.assertIsNotNone(cert)
        self.assertIsNone(cert.template_id)
        self.assertTrue(cert.is_valid)

    def test_legacy_row_without_template_keeps_working(self):
        cert = ProgramCertificate.objects.create(user=self.users[1], program=self.program)
        cert.refresh_from_db()
        self.assertIsNone(cert.template_id)
        cert.revoke("test")
        self.assertFalse(cert.is_valid)

    def test_program_template_is_copied_and_delete_sets_null(self):
        tpl = CertificateTemplate.objects.create(name="Diploma A")
        self.program.certificate_template = tpl
        self.program.save()
        cert = certificates.issue_if_earned(self.complete())
        self.assertEqual(cert.template_id, tpl.pk)
        tpl.delete()
        cert.refresh_from_db()
        self.assertIsNone(cert.template_id)
