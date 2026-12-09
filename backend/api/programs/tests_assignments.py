"""P19-A7-T1..T3: assignments, submission API, grader queue."""
import tempfile
from datetime import timedelta
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from api.programs.models import Assignment, Cohort, CohortMember, Grade, ProgramEnrollment, Rubric, Submission
from api.programs.tests_sessions_live import LiveBase, PW, User

ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_ASSIGNMENTS_ENABLED=True)
PDF = b"%PDF-1.4 test"


def pdf(name="work.pdf", body=PDF):
    return SimpleUploadedFile(name, body, content_type="application/pdf")


class AssBase(LiveBase):
    def setUp(self):
        super().setUp()
        self._media = tempfile.TemporaryDirectory()
        self.addCleanup(self._media.cleanup)
        self._ov = override_settings(MEDIA_ROOT=self._media.name, **ON)
        self._ov.enable()
        self.addCleanup(self._ov.disable)
        self.instr2 = User.objects.create_user(email="i2@t.com", password=PW)
        CohortMember.objects.create(cohort=self.ca, user=self.instr2, role="instructor")
        self.learner2 = User.objects.create_user(email="l2@t.com", password=PW)
        ProgramEnrollment.objects.create(user=self.learner2, program=self.program, cohort=self.ca)
        self.a = self.mk()

    def mk(self, **kw):
        base = dict(program=self.program, cohort=self.ca, title_en="HW1", title_ar="واجب",
                    submission_types=["text", "link", "file"], visibility="published", max_points=100,
                    due_at=timezone.now() + timedelta(days=1))
        base.update(kw)
        return Assignment.objects.create(**base)

    def lurl(self, name, *args, cohort=None):
        return reverse(f"programs:{name}", args=[self.program.slug, (cohort or self.ca).pk, *args])

    def surl(self, name, *args, cohort=None):
        return reverse(f"programs:{name}", args=[(cohort or self.ca).pk, *args])

    def submit(self, user, a=None, **data):
        a = a or self.a
        return self.api(user).post(self.lurl("assignment-submit", a.pk), data, format="multipart")

    def mksub(self, user, text="hi", a=None, **kw):
        a = a or self.a
        n = Submission.objects.filter(assignment=a, user=user).count()
        return Submission.objects.create(assignment=a, user=user, attempt=n + 1, text=text, **kw)

    def grade(self, user, sub, **data):
        return self.api(user).post(self.surl("cohort-submission-grade", sub.pk), data, format="json")

    def claim(self, user, sub):
        return self.api(user).post(self.surl("cohort-submission-claim", sub.pk))


class PermissionTests(AssBase):
    def test_anonymous_401_everywhere(self):
        for url in (self.lurl("assignments-learner"), self.lurl("assignment-learner", self.a.pk),
                    self.surl("cohort-assignments"), self.surl("cohort-grading-queue")):
            self.assertEqual(self.api().get(url).status_code, 401, url)
        self.assertEqual(self.api().post(self.lurl("assignment-submit", self.a.pk)).status_code, 401)
        self.assertEqual(self.api().post(self.surl("cohort-submission-grade", 1)).status_code, 401)

    def test_other_cohort_learner_403(self):
        out = self.outsider
        self.assertEqual(self.api(out).get(self.lurl("assignments-learner")).status_code, 403)
        self.assertEqual(self.submit(out, text="x").status_code, 403)
        self.assertEqual(self.api(out).get(self.surl("cohort-grading-queue")).status_code, 403)
        # a cohort that does not exist answers like "not yours"
        bad = reverse("programs:assignments-learner", args=[self.program.slug, 99999])
        self.assertEqual(self.api(out).get(bad).status_code, 403)

    def test_dropped_learner_403(self):
        ProgramEnrollment.objects.filter(user=self.learner2).update(status="dropped")
        self.assertEqual(self.api(self.learner2).get(self.lurl("assignments-learner")).status_code, 403)
        self.assertEqual(self.submit(self.learner2, text="x").status_code, 403)

    def test_completed_enrolment_can_read_but_not_submit(self):
        ProgramEnrollment.objects.filter(user=self.learner2).update(status="completed")
        self.assertEqual(self.api(self.learner2).get(self.lurl("assignments-learner")).status_code, 200)
        self.assertEqual(self.submit(self.learner2, text="x").status_code, 403)

    def test_learner_cannot_use_staff_routes(self):
        sub = self.mksub(self.learner)
        self.assertEqual(self.api(self.learner).get(self.surl("cohort-assignments")).status_code, 403)
        self.assertEqual(self.api(self.learner).post(self.surl("cohort-assignments"), {}, format="json").status_code, 403)
        self.assertEqual(self.claim(self.learner, sub).status_code, 403)
        self.assertEqual(self.grade(self.learner, sub, points=5).status_code, 403)
        self.assertEqual(self.api(self.learner).get(self.surl("cohort-submission-file", sub.pk)).status_code, 403)

    def test_instructor_of_other_cohort_403(self):
        other = User.objects.create_user(email="i3@t.com", password=PW)
        CohortMember.objects.create(cohort=self.cb, user=other, role="instructor")
        self.assertEqual(self.api(other).get(self.surl("cohort-grading-queue")).status_code, 403)

    def test_instructor_cannot_submit_and_cannot_create_assignment(self):
        self.assertEqual(self.submit(self.instr, text="x").status_code, 403)
        r = self.api(self.instr).post(self.surl("cohort-assignments"), {"title_en": "x"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.api(self.instr).get(self.surl("cohort-assignments")).status_code, 200)

    def test_flag_off_404_for_signed_in_after_auth(self):
        with override_settings(PROGRAMS_ASSIGNMENTS_ENABLED=False):
            self.assertEqual(self.api().get(self.lurl("assignments-learner")).status_code, 401)
            self.assertEqual(self.api(self.outsider).get(self.lurl("assignments-learner")).status_code, 403)
            self.assertEqual(self.api(self.learner).get(self.lurl("assignments-learner")).status_code, 404)
            self.assertEqual(self.submit(self.learner, text="x").status_code, 404)
            self.assertEqual(self.api(self.staff).get(self.surl("cohort-assignments")).status_code, 404)
            self.assertEqual(self.api(self.instr).get(self.surl("cohort-grading-queue")).status_code, 404)
            self.assertEqual(self.api(self.learner).get(self.surl("cohort-grading-queue")).status_code, 403)
        self.assertFalse(Submission.objects.exists())

    def test_flag_needs_cohorts_flag(self):
        with override_settings(PROGRAMS_COHORTS_ENABLED=False):
            self.assertEqual(self.api(self.learner).get(self.lurl("assignments-learner")).status_code, 404)


class AssignmentStaffTests(AssBase):
    def test_staff_creates_with_rubric_and_audit(self):
        crit = [{"key": "c1", "title_en": "Clarity", "max_points": 10, "levels": [{"points": 10}, {"points": 5}]}]
        r = self.api(self.staff).post(self.surl("cohort-assignments"), {
            "title_en": "New", "submission_types": ["text"], "visibility": "published", "max_points": 10,
            "cohort": self.cb.pk, "rubric": crit}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data["cohort"], self.ca.pk)  # body cohort ignored
        self.assertEqual(r.data["rubric"], crit)
        from api.core.models import AdminAuditLog
        self.assertTrue(AdminAuditLog.objects.filter(model_name="Assignment", action="create").exists())

    def test_bad_inputs_400(self):
        url = self.surl("cohort-assignments")
        for body in (
            {"title_en": "x", "submission_types": []},
            {"title_en": "x", "submission_types": ["quiz"]},
            {"title_en": "x", "submission_types": ["text"], "max_attempts": 0},
            {"title_en": "x", "submission_types": ["text"], "visibility": "scheduled"},
            {"title_en": "x", "submission_types": ["text"], "rubric": [{"key": "a"}]},
            {"title_en": "x", "submission_types": ["text"], "session": ProgramSessionOther.make(self)},
        ):
            self.assertEqual(self.api(self.staff).post(url, body, format="json").status_code, 400, body)

    def test_rubric_locked_after_grades(self):
        crit = [{"key": "c1", "title_en": "C", "max_points": 10}]
        Rubric.objects.create(assignment=self.a, criteria=crit)
        sub = self.mksub(self.learner)
        Grade.objects.create(submission=sub, points=1, final_points=1)
        r = self.api(self.staff).patch(self.surl("cohort-assignment", self.a.pk), {"rubric": crit}, format="json")
        self.assertEqual(r.status_code, 409)


class ProgramSessionOther:
    @staticmethod
    def make(test):
        from api.programs.models import ProgramSession
        return ProgramSession.objects.create(program=test.program, cohort=test.cb, order=5, title_en="B",
                                             starts_at=timezone.now()).pk


class VisibilityTests(AssBase):
    def titles(self, user):
        r = self.api(user).get(self.lurl("assignments-learner"))
        self.assertEqual(r.status_code, 200)
        return [x["title"] for x in r.json()["results"]]

    def test_only_released_learner_visible_rows(self):
        self.mk(title_en="internal", visibility="internal")
        self.mk(title_en="instr", visibility="instructor_only")
        self.mk(title_en="later", visibility="scheduled", release_at=timezone.now() + timedelta(hours=1))
        self.mk(title_en="past", visibility="scheduled", release_at=timezone.now() - timedelta(hours=1))
        self.mk(title_en="otherc", cohort=self.cb)
        self.assertEqual(sorted(self.titles(self.learner)), ["HW1", "past"])
        body = self.api(self.learner).get(self.lurl("assignments-learner")).content.decode()
        self.assertNotIn("visibility", body)

    def test_unreleased_detail_and_submit_404(self):
        hidden = self.mk(visibility="internal")
        self.assertEqual(self.api(self.learner).get(self.lurl("assignment-learner", hidden.pk)).status_code, 404)
        self.assertEqual(self.submit(self.learner, a=hidden, text="x").status_code, 404)

    def test_scheduled_session_without_start_never_releases(self):
        from api.programs.models import ProgramSession
        s = ProgramSession.objects.create(program=self.program, cohort=self.ca, order=7, title_en="N")
        self.mk(title_en="after-s", visibility="scheduled", session=s)
        self.assertNotIn("after-s", self.titles(self.learner))


class SubmitTests(AssBase):
    def test_text_link_submit_ok(self):
        r = self.submit(self.learner, text=" hello ", link_url="https://example.com/a")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual((r.data["attempt"], r.data["text"], r.data["is_late"]), (1, "hello", False))

    def test_empty_and_type_not_allowed(self):
        self.assertEqual(self.submit(self.learner).status_code, 400)
        only_text = self.mk(submission_types=["text"])
        r = self.submit(self.learner, a=only_text, link_url="https://example.com")
        self.assertEqual((r.status_code, r.data["code"]), (400, "type_not_allowed"))

    def test_bad_links_rejected(self):
        for bad in ("javascript:alert(1)", "ftp://x.com/a", "not a url", "https://" + "a" * 600 + ".com"):
            self.assertEqual(self.submit(self.learner, link_url=bad).status_code, 400, bad)

    def test_text_too_long(self):
        self.assertEqual(self.submit(self.learner, text="x" * 20_001).status_code, 400)

    def test_json_body_works_and_non_string_rejected(self):
        c = self.api(self.learner)
        url = self.lurl("assignment-submit", self.a.pk)
        self.assertEqual(c.post(url, {"text": "ok"}, format="json").status_code, 201)
        self.assertEqual(c.post(url, {"text": ["a"]}, format="json").status_code, 400)

    def test_file_ok_random_stored_name_and_safe_display_name(self):
        r = self.submit(self.learner, file=pdf("../../etc/My Résumé.pdf"))
        self.assertEqual(r.status_code, 201, r.content)
        s = Submission.objects.get()
        self.assertNotIn("etc", s.file.name)
        self.assertNotIn("..", s.file.name)
        self.assertTrue(s.file.name.startswith(f"programs/assignments/{self.a.pk}/"))
        self.assertNotIn("/", s.original_name)
        self.assertNotIn(" ", s.original_name)
        self.assertEqual(s.file_size, len(PDF))

    def test_file_type_and_size_limits(self):
        cases = [
            (SimpleUploadedFile("a.exe", b"MZ..."), "file_type_not_allowed"),
            (SimpleUploadedFile("a.html", b"<script>"), "file_type_not_allowed"),
            (SimpleUploadedFile("a", b"%PDF-"), "file_type_not_allowed"),
            (SimpleUploadedFile("a.pdf.exe", b"%PDF-"), "file_type_not_allowed"),
            (SimpleUploadedFile("a.pdf", b"not a pdf"), "file_type_mismatch"),
            (SimpleUploadedFile("a.png", b"%PDF-1"), "file_type_mismatch"),
            (SimpleUploadedFile("a.txt", b"bin\x00ary"), "file_type_mismatch"),
            (SimpleUploadedFile("a.pdf", b""), "file_empty"),
        ]
        for f, code in cases:
            r = self.submit(self.learner, file=f)
            self.assertEqual((r.status_code, r.data["code"]), (400, code), code)
        with override_settings(PROGRAMS_ASSIGNMENT_MAX_UPLOAD_BYTES=10):
            r = self.submit(self.learner, file=pdf(body=PDF))
            self.assertEqual((r.status_code, r.data["code"]), (413, "file_too_large"))
        self.assertFalse(Submission.objects.exists())

    def test_default_limit_is_10mb(self):
        from api.programs import assignments
        self.assertEqual(assignments.max_upload_bytes(), 10 * 1024 * 1024)

    def test_file_not_allowed_when_assignment_is_text_only(self):
        a = self.mk(submission_types=["text"])
        r = self.submit(self.learner, a=a, file=pdf())
        self.assertEqual(r.data["code"], "type_not_allowed")

    def test_deadline_reject_and_allow_late(self):
        past = timezone.now() - timedelta(hours=1)
        rej = self.mk(due_at=past)
        r = self.submit(self.learner, a=rej, text="x")
        self.assertEqual((r.status_code, r.data["code"]), (409, "deadline_passed"))
        allow = self.mk(due_at=past, late_policy="allow", late_penalty_percent=20)
        r = self.submit(self.learner, a=allow, text="x")
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.data["is_late"])

    def test_no_deadline_never_late(self):
        a = self.mk(due_at=None)
        self.assertFalse(self.submit(self.learner, a=a, text="x").data["is_late"])

    def test_max_attempts(self):
        a = self.mk(max_attempts=2)
        self.assertEqual(self.submit(self.learner, a=a, text="1").data["attempt"], 1)
        self.assertEqual(self.submit(self.learner, a=a, text="2").data["attempt"], 2)
        r = self.submit(self.learner, a=a, text="3")
        self.assertEqual((r.status_code, r.data["code"]), (409, "max_attempts"))
        # another learner has their own count
        self.assertEqual(self.submit(self.learner2, a=a, text="1").status_code, 201)

    def test_single_attempt_default(self):
        self.assertEqual(self.submit(self.learner, text="1").status_code, 201)
        self.assertEqual(self.submit(self.learner, text="2").status_code, 409)

    def test_archived_cohort_closed(self):
        Cohort.objects.filter(pk=self.ca.pk).update(status="archived")
        self.assertEqual(self.submit(self.learner, text="x").status_code, 409)


class OwnOnlyTests(AssBase):
    def test_learner_sees_only_own_submissions(self):
        self.mksub(self.learner, text="MINE")
        self.mksub(self.learner2, text="CANARY-theirs")
        r = self.api(self.learner).get(self.lurl("assignment-learner", self.a.pk))
        self.assertEqual([s["text"] for s in r.json()["submissions"]], ["MINE"])
        self.assertNotIn("CANARY", r.content.decode())

    def test_file_download_own_only(self):
        self.assertEqual(self.submit(self.learner2, file=pdf()).status_code, 201)
        sub = Submission.objects.get()
        url = self.lurl("assignment-submission-file", self.a.pk, sub.pk)
        self.assertEqual(self.api(self.learner).get(url).status_code, 404)  # other learner, same cohort
        self.assertEqual(self.api(self.outsider).get(url).status_code, 403)
        self.assertEqual(self.api().get(url).status_code, 401)
        r = self.api(self.learner2).get(url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(b"".join(r.streaming_content), PDF)
        self.assertEqual(r["X-Content-Type-Options"], "nosniff")
        self.assertIn("attachment", r["Content-Disposition"])
        # staff of the cohort may read it, a learner on the staff route may not
        staff_url = self.surl("cohort-submission-file", sub.pk)
        self.assertEqual(self.api(self.instr).get(staff_url).status_code, 200)
        self.assertEqual(self.api(self.learner).get(staff_url).status_code, 403)

    def test_staff_file_route_other_cohort_404(self):
        self.submit(self.learner, file=pdf())
        sub = Submission.objects.get()
        self.assertEqual(self.api(self.staff).get(self.surl("cohort-submission-file", sub.pk, cohort=self.cb)).status_code, 404)

    def test_grade_hidden_until_released(self):
        sub = self.mksub(self.learner)
        Grade.objects.create(submission=sub, points=9, final_points=9, feedback="CANARY-draft")
        r = self.api(self.learner).get(self.lurl("assignment-learner", self.a.pk))
        self.assertIsNone(r.json()["submissions"][0]["grade"])
        self.assertNotIn("CANARY", r.content.decode())
        Grade.objects.filter(submission=sub).update(status="released", released_at=timezone.now())
        r = self.api(self.learner).get(self.lurl("assignment-learner", self.a.pk))
        self.assertEqual(r.json()["submissions"][0]["grade"]["feedback"], "CANARY-draft")

    def test_learner_payload_has_no_claim_or_staff_fields(self):
        sub = self.mksub(self.learner)
        self.claim(self.instr, sub)
        body = self.api(self.learner).get(self.lurl("assignment-learner", self.a.pk)).content.decode()
        for word in ("claimed", "graded_by", "released_by", "user_email"):
            self.assertNotIn(word, body)


class GraderTests(AssBase):
    def test_queue_oldest_first_latest_attempt_only_excludes_released(self):
        now = timezone.now()
        a2 = self.mk(max_attempts=3)
        s_old = self.mksub(self.learner2, a=a2, submitted_at=now - timedelta(hours=3))
        s_l1 = self.mksub(self.learner, a=a2, submitted_at=now - timedelta(hours=5))
        s_l2 = self.mksub(self.learner, a=a2, submitted_at=now - timedelta(hours=1))  # supersedes s_l1
        done = self.mksub(self.learner, a=self.a, submitted_at=now - timedelta(hours=9))
        Grade.objects.create(submission=done, points=1, final_points=1, status="released", released_at=now)
        other = self.mksub(self.outsider, a=self.mk(cohort=self.cb), submitted_at=now - timedelta(hours=8))
        r = self.api(self.instr).get(self.surl("cohort-grading-queue"))
        ids = [x["id"] for x in r.json()["results"]]
        self.assertEqual(ids, [s_old.pk, s_l2.pk])
        self.assertNotIn(s_l1.pk, ids)
        self.assertNotIn(other.pk, ids)
        r = self.api(self.instr).get(self.surl("cohort-grading-queue") + "?assignment=abc")
        self.assertEqual(r.status_code, 400)

    def test_claim_race_second_grader_gets_409_same_grader_idempotent(self):
        sub = self.mksub(self.learner)
        self.assertEqual(self.claim(self.instr, sub).status_code, 200)
        self.assertEqual(self.claim(self.instr, sub).status_code, 200)
        r = self.claim(self.instr2, sub)
        self.assertEqual(r.status_code, 409)
        sub.refresh_from_db()
        self.assertEqual(sub.claimed_by_id, self.instr.pk)

    def test_claim_is_one_atomic_update(self):
        from api.programs import assignments as logic
        sub = self.mksub(self.learner)
        first = logic.claim(sub.pk, self.ca, self.instr)
        second = logic.claim(sub.pk, self.ca, self.instr2)
        self.assertEqual((first, second), (True, False))

    def test_expired_claim_can_be_taken(self):
        sub = self.mksub(self.learner, claimed_by=self.instr, claimed_at=timezone.now() - timedelta(hours=1))
        self.assertEqual(self.claim(self.instr2, sub).status_code, 200)
        sub.refresh_from_db()
        self.assertEqual(sub.claimed_by_id, self.instr2.pk)

    def test_other_cohort_and_unknown_submission_404(self):
        sub = self.mksub(self.learner)
        self.assertEqual(self.api(self.staff).post(self.surl("cohort-submission-claim", sub.pk, cohort=self.cb)).status_code, 404)
        self.assertEqual(self.claim(self.staff, type("S", (), {"pk": 999999})).status_code, 404)

    def test_grade_by_other_grader_409_then_holder_grades_and_releases(self):
        sub = self.mksub(self.learner)
        self.claim(self.instr, sub)
        self.assertEqual(self.grade(self.instr2, sub, points=50).status_code, 409)
        r = self.grade(self.instr, sub, points=80, feedback="good")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["grade"]["status"], "draft")
        # draft is not visible to the learner
        got = self.api(self.learner).get(self.lurl("assignment-learner", self.a.pk)).json()
        self.assertIsNone(got["submissions"][0]["grade"])
        r = self.grade(self.instr, sub, points=85, feedback="better", release=True)
        self.assertEqual(r.data["grade"]["status"], "released")
        got = self.api(self.learner).get(self.lurl("assignment-learner", self.a.pk)).json()
        self.assertEqual(Decimal(str(got["submissions"][0]["grade"]["points"])), Decimal("85"))
        # released grade is final and leaves the queue
        self.assertEqual(self.grade(self.instr, sub, points=1).status_code, 409)
        self.assertEqual(self.api(self.instr).get(self.surl("cohort-grading-queue")).json()["results"], [])
        self.assertEqual(self.claim(self.instr2, sub).status_code, 409)

    def test_grade_by_unclaimed_takes_the_claim(self):
        sub = self.mksub(self.learner)
        self.assertEqual(self.grade(self.instr, sub, points=10).status_code, 200)
        sub.refresh_from_db()
        self.assertEqual(sub.claimed_by_id, self.instr.pk)

    def test_points_validation(self):
        sub = self.mksub(self.learner)
        for bad in (-1, 101, "abc", None, "NaN", "Infinity"):
            self.assertEqual(self.grade(self.instr, sub, points=bad).status_code, 400, bad)
        self.assertEqual(self.grade(self.instr, sub, points=5, feedback="x" * 5001).status_code, 400)
        self.assertFalse(Grade.objects.exists())

    def test_late_penalty_applied(self):
        a = self.mk(due_at=timezone.now() - timedelta(hours=1), late_policy="allow", late_penalty_percent=25)
        sub = self.mksub(self.learner, a=a, is_late=True)
        r = self.grade(self.instr, sub, points=80)
        self.assertEqual(Decimal(str(r.data["grade"]["final_points"])), Decimal("60"))
        self.assertEqual(Decimal(str(r.data["grade"]["points"])), Decimal("80"))

    def test_rubric_scoring(self):
        Rubric.objects.create(assignment=self.a, criteria=[
            {"key": "a", "title_en": "A", "max_points": 10}, {"key": "b", "title_en": "B", "max_points": 20}])
        sub = self.mksub(self.learner)
        for bad in ({"a": 5}, {"a": 11, "b": 1}, {"a": 1, "b": 1, "z": 1}, {"a": "x", "b": 1}, "nope", None):
            r = self.grade(self.instr, sub, rubric_scores=bad)
            self.assertEqual(r.status_code, 400, bad)
        r = self.grade(self.instr, sub, rubric_scores={"a": 7, "b": 15})
        self.assertEqual(Decimal(str(r.data["grade"]["points"])), Decimal("22"))

    def test_resubmission_supersedes_and_old_attempt_cannot_be_graded(self):
        a = self.mk(max_attempts=2)
        s1 = self.mksub(self.learner, a=a)
        self.mksub(self.learner, a=a)
        r = self.grade(self.instr, s1, points=5)
        self.assertEqual((r.status_code, r.data["code"]), (409, "superseded"))

    def test_no_release_without_staff_action(self):
        sub = self.mksub(self.learner)
        self.grade(self.instr, sub, points=5)
        self.assertEqual(Grade.objects.get().status, "draft")
        self.assertIsNone(Grade.objects.get().released_at)

    def test_grade_audited(self):
        from api.core.models import AdminAuditLog
        self.grade(self.instr, self.mksub(self.learner), points=5)
        self.assertTrue(AdminAuditLog.objects.filter(model_name="Grade").exists())
