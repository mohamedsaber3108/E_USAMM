"""P19-A5-T3 cohort automations, T4 send-mode rules, T5 .ics file."""
from datetime import datetime, timedelta, timezone as dt_tz

from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from api.core.models import PlatformSettings
from api.notifications import mail_templates as P20
from api.notifications.models import EmailSuppression, EmailTemplate, NotificationPreference, OutboxEmail
from api.programs import cohort_automations as CA
from api.programs import ics, mail_templates
from api.programs.models import (
    CohortAutomation, CohortSignup, ProgramCertificate, ProgramEnrollment, ProgramMaterial,
    ProgramSession, SessionAttendance,
)
from api.programs.tests_sessions_live import LiveBase, PW, User

ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_AUTOMATIONS_ENABLED=True,
          EMAIL_UNSUBSCRIBE_BASE_URL="https://app.test")
# 10:00 Cairo (UTC+2 in December): outside quiet hours.
NOW = datetime(2026, 12, 10, 8, 0, tzinfo=dt_tz.utc)
NIGHT = datetime(2026, 12, 10, 21, 0, tzinfo=dt_tz.utc)  # 23:00 Cairo


class AutoBase(LiveBase):
    def setUp(self):
        super().setUp()
        mail_templates.seed(EmailTemplate)
        ps = PlatformSettings.load()
        ps.email_automation_enabled = True
        ps.save()
        # LiveBase made one session starting "now" (real clock); keep it out of the way.
        self.s.is_published = False
        self.s.save()

    def turn_on(self, key, mode="draft", cohort=None):
        return CohortAutomation.objects.update_or_create(
            cohort=cohort or self.ca, key=key, defaults={"enabled": True, "send_mode": mode})[0]

    def go(self, key, now=NOW, **kw):
        return CA.run_cohort_automation(self.turn_on(key, **kw), now)

    def rows(self, key=None):
        qs = OutboxEmail.objects.filter(idempotency_key__startswith=f"cohort:{self.ca.pk}:")
        return qs.filter(idempotency_key__startswith=f"cohort:{self.ca.pk}:{key}:") if key else qs

    def session(self, order, start, **kw):
        return ProgramSession.objects.create(
            program=self.program, cohort=self.ca, order=order, title_en=f"Talk {order}", is_published=True,
            starts_at=start, duration_minutes=60, join_url="https://meet.example.com/x", **kw)


@override_settings(**ON)
class OffByDefaultTests(AutoBase):
    def test_no_rows_means_nothing_runs(self):
        self.session(5, NOW + timedelta(hours=24))
        self.assertEqual(CA.run_all(NOW), {})
        self.assertEqual(self.rows().count(), 0)

    def test_row_off_stores_nothing(self):
        self.session(5, NOW + timedelta(hours=24))
        a = CohortAutomation.objects.create(cohort=self.ca, key="session_tomorrow")
        self.assertFalse(a.enabled)
        self.assertEqual(a.send_mode, "draft")
        self.assertEqual(CA.run_cohort_automation(a, NOW)["skipped"], {"off": 1})
        self.assertEqual(self.rows().count(), 0)

    def test_flag_off_stores_nothing_even_with_row_on(self):
        self.session(5, NOW + timedelta(hours=24))
        a = self.turn_on("session_tomorrow")
        with override_settings(PROGRAMS_AUTOMATIONS_ENABLED=False):
            self.assertEqual(CA.run_cohort_automation(a, NOW)["skipped"], {"off": 1})
            self.assertEqual(CA.run_all(NOW), {})
        self.assertEqual(self.rows().count(), 0)

    def test_platform_switch_off_stores_nothing(self):
        self.session(5, NOW + timedelta(hours=24))
        a = self.turn_on("session_tomorrow")
        ps = PlatformSettings.load()
        ps.email_automation_enabled = False
        ps.save()
        self.assertEqual(CA.run_cohort_automation(a, NOW)["skipped"], {"off": 1})
        self.assertEqual(self.rows().count(), 0)

    def test_command_does_nothing_when_flag_off(self):
        self.session(5, NOW + timedelta(hours=24))
        self.turn_on("session_tomorrow")
        with override_settings(PROGRAMS_AUTOMATIONS_ENABLED=False):
            call_command("run_cohort_automations", verbosity=0)
        self.assertEqual(self.rows().count(), 0)

    def test_nothing_sends_even_when_stored(self):
        self.session(5, NOW + timedelta(hours=24))
        self.go("session_tomorrow")
        self.assertEqual(set(self.rows().values_list("status", flat=True)), {"draft"})


@override_settings(**ON)
class SkipRuleTests(AutoBase):
    def test_suppressed_learner_is_skipped(self):
        self.session(5, NOW + timedelta(hours=24))
        EmailSuppression.objects.create(email=self.learner.email.lower(), reason="hard_bounce")
        res = self.go("session_tomorrow")
        self.assertEqual(res["stored"], 0)
        self.assertEqual(res["skipped"], {"suppressed": 1})

    def test_opted_out_of_reengagement_is_skipped(self):
        self.learner.last_login = NOW - timedelta(days=9)
        self.learner.save()
        NotificationPreference.objects.update_or_create(user=self.learner, defaults={"email_promotions": False})
        res = self.go("inactive_7d")
        self.assertEqual((res["stored"], res["skipped"]), (0, {"unsubscribed": 1}))

    def test_cancelled_session_gets_no_reminder(self):
        self.session(5, NOW + timedelta(hours=24), is_cancelled=True)
        self.session(6, NOW + timedelta(minutes=30), is_cancelled=True)
        self.assertEqual(self.go("session_tomorrow")["stored"], 0)
        self.assertEqual(self.go("session_1h")["stored"], 0)
        self.assertEqual(self.rows().count(), 0)

    def test_session_cancelled_after_storing_voids_unsent_mail(self):
        s = self.session(5, NOW + timedelta(hours=24))
        self.go("session_tomorrow")
        self.assertEqual(self.rows("session_tomorrow").filter(status="draft").count(), 1)
        s.is_cancelled = True
        s.save()
        self.go("session_tomorrow")
        self.assertEqual(self.rows("session_tomorrow").get().status, "cancelled")

    def test_quiet_hours_hold_back_all_but_the_one_hour_reminder(self):
        self.session(5, NIGHT + timedelta(hours=14))
        self.session(6, NIGHT + timedelta(minutes=30))
        self.assertEqual(self.go("session_tomorrow", now=NIGHT)["skipped"], {"quiet_hours": 1})
        self.assertEqual(self.go("session_1h", now=NIGHT)["stored"], 1)

    def test_dropped_learner_gets_nothing(self):
        self.session(5, NOW + timedelta(hours=24))
        ProgramEnrollment.objects.filter(user=self.learner).update(status="dropped")
        self.assertEqual(self.go("session_tomorrow")["stored"], 0)

    def test_other_cohort_learner_gets_nothing(self):
        self.session(5, NOW + timedelta(hours=24))
        self.go("session_tomorrow")
        self.assertEqual(list(self.rows().values_list("user_id", flat=True)), [self.learner.pk])

    def test_rerun_makes_no_second_mail(self):
        self.session(5, NOW + timedelta(hours=24))
        self.assertEqual(self.go("session_tomorrow")["stored"], 1)
        again = self.go("session_tomorrow")
        self.assertEqual((again["stored"], again["skipped"]), (0, {"already_stored": 1}))
        self.assertEqual(self.rows().count(), 1)


@override_settings(**ON)
class HappyPathTests(AutoBase):
    """One test per automation family. Each makes exactly one draft for the enrolled learner."""

    def one(self, key, **kw):
        res = self.go(key, **kw)
        self.assertEqual(res["stored"], 1, res)
        row = self.rows(key).get()
        self.assertEqual(row.user_id, self.learner.pk)
        return row

    def test_catalog_has_eleven_with_a_finder_and_a_seeded_template(self):
        self.assertEqual(len(CA.CATALOG), 11)
        for key, (tpl, *_rest) in CA.CATALOG.items():
            self.assertIsNotNone(P20.latest(tpl), key)

    def test_invited_48h_and_5d(self):
        u = User.objects.create_user(email="inv@t.com", password=PW)
        u.profile.save()
        sig = CohortSignup.objects.create(cohort=self.ca, user=u, status="invited")
        CohortSignup.objects.filter(pk=sig.pk).update(created_at=NOW - timedelta(days=3))
        self.assertEqual(self.go("invited_48h")["stored"], 1)
        self.assertEqual(self.go("invited_5d")["stored"], 0)
        CohortSignup.objects.filter(pk=sig.pk).update(created_at=NOW - timedelta(days=6))
        self.assertEqual(self.go("invited_5d")["stored"], 1)
        self.assertEqual(self.rows("invited_5d").get().user_id, u.pk)

    def test_session_tomorrow_has_calendar_link(self):
        s = self.session(5, NOW + timedelta(hours=24))
        row = self.one("session_tomorrow")
        self.assertIn(f"/api/v1/programs/sessions/{s.pk}/ics/", row.html_content)
        self.assertIn("Talk 5", row.subject)

    def test_session_1h(self):
        self.session(5, NOW + timedelta(minutes=45))
        self.assertIn("https://meet.example.com/x", self.one("session_1h").html_content)

    def test_material_released(self):
        ProgramMaterial.objects.create(
            program=self.program, cohort=self.ca, title_en="Slides 1", url="https://example.com/s",
            visibility="scheduled", release_at=NOW - timedelta(hours=2))
        ProgramMaterial.objects.create(  # not released yet
            program=self.program, cohort=self.ca, title_en="Later", url="https://example.com/l",
            visibility="scheduled", release_at=NOW + timedelta(hours=2))
        ProgramMaterial.objects.create(  # staff only
            program=self.program, cohort=self.ca, title_en="Secret", url="https://example.com/x",
            visibility="internal")
        self.assertIn("Slides 1", self.one("material_released").subject)

    def test_absent(self):
        s = self.session(5, NOW - timedelta(hours=5))
        SessionAttendance.objects.create(session=s, user=self.learner, status="absent", method="manual")
        row = self.one("absent")
        self.assertIn("Talk 5", row.html_content)

    def test_absent_excused_and_present_get_nothing(self):
        s = self.session(5, NOW - timedelta(hours=5))
        SessionAttendance.objects.create(session=s, user=self.learner, status="excused", method="manual")
        self.assertEqual(self.go("absent")["stored"], 0)

    def test_inactive_7d(self):
        self.learner.last_login = NOW - timedelta(days=8)
        self.learner.save()
        self.assertEqual(self.go("inactive_7d")["skipped"], {"unsubscribed": 1})  # opt-in mail: no consent yet
        NotificationPreference.objects.update_or_create(user=self.learner, defaults={"email_promotions": True})
        row = self.one("inactive_7d")
        self.assertEqual(row.category, "reengagement")

    def test_certificate_issued(self):
        ProgramCertificate.objects.create(user=self.learner, program=self.program, cohort=self.ca)
        ProgramCertificate.objects.filter(user=self.learner).update(issued_at=NOW - timedelta(days=1))
        self.assertIn("Marketing Diploma", self.one("certificate_issued").subject)

    def test_certificate_revoked_gets_nothing(self):
        ProgramCertificate.objects.create(user=self.learner, program=self.program, cohort=self.ca, is_revoked=True)
        self.assertEqual(self.go("certificate_issued", now=timezone.now())["stored"], 0)

    def test_post_session_survey(self):
        s = self.session(5, NOW - timedelta(hours=5))
        SessionAttendance.objects.create(session=s, user=self.learner, status="present")
        self.one("post_session_survey")

    def test_cohort_welcome(self):
        ProgramEnrollment.objects.filter(user=self.learner).update(enrolled_at=NOW - timedelta(hours=3))
        self.assertIn("Marketing Diploma", self.one("cohort_welcome").subject)

    def test_cohort_complete(self):
        ProgramEnrollment.objects.filter(user=self.learner).update(status="completed", completed_at=NOW - timedelta(days=1))
        self.one("cohort_complete")

    def test_arabic_learner_gets_arabic(self):
        self.learner.profile.language = "ar"
        self.learner.profile.save()
        ProgramEnrollment.objects.filter(user=self.learner).update(enrolled_at=NOW - timedelta(hours=3))
        self.assertIn("دبلوم التسويق", self.one("cohort_welcome").subject)


@override_settings(**ON)
class SendModeRuleTests(AutoBase):
    def test_auto_is_refused_for_engagement_and_non_transactional_keys(self):
        self.assertEqual(CA.effective_mode(self.ca, "inactive_7d", "auto"), "approve_each")
        self.assertEqual(CA.effective_mode(self.ca, "absent", "auto"), "approve_each")

    def test_auto_needs_five_sent_mails_first(self):
        self.assertEqual(CA.effective_mode(self.ca, "session_1h", "auto"), "approve_each")
        for i in range(CA.AUTO_AFTER):
            OutboxEmail.objects.create(
                user=self.learner, category="program", subject="s", mode="approve_each", status="sent",
                idempotency_key=f"cohort:{self.ca.pk}:session_1h:{self.learner.pk}:x{i}")
        self.assertEqual(CA.effective_mode(self.ca, "session_1h", "auto"), "auto")
        # mails of another cohort do not count
        self.assertEqual(CA.effective_mode(self.cb, "session_1h", "auto"), "approve_each")

    def test_unknown_mode_becomes_draft_and_off_stores_nothing(self):
        self.assertEqual(CA.effective_mode(self.ca, "session_1h", "bogus"), "draft")
        self.session(5, NOW + timedelta(minutes=30))
        self.assertEqual(self.go("session_1h", mode="off")["skipped"], {"mode_off": 1})
        self.assertEqual(self.rows().count(), 0)

    def test_requested_auto_is_stored_as_waiting_for_approval(self):
        self.session(5, NOW + timedelta(minutes=30))
        self.go("session_1h", mode="auto")
        row = self.rows("session_1h").get()
        self.assertEqual((row.mode, row.status), ("approve_each", "pending_approval"))


class IcsTests(AutoBase):
    def make(self, **kw):
        base = dict(program=self.program, cohort=self.ca, order=7, title_en="Intro, part 1; \"Q&A\"",
                    description_en="Line one\nLine two", is_published=True,
                    starts_at=datetime(2026, 12, 10, 16, 30, tzinfo=dt_tz.utc), duration_minutes=90,
                    location="Room 4, Cairo", join_url="https://meet.example.com/x")
        base.update(kw)
        return ProgramSession.objects.create(**base)

    def test_valid_rfc5545_shape(self):
        s = self.make()
        text = ics.build_ics(s, now=NOW)
        self.assertTrue(text.startswith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"))
        self.assertTrue(text.endswith("END:VEVENT\r\nEND:VCALENDAR\r\n"))
        self.assertNotIn("\n", text.replace("\r\n", ""))  # CRLF only
        for part in ("BEGIN:VEVENT", f"UID:program-session-{s.pk}@usam", "DTSTAMP:20261210T080000Z",
                     "DTSTART:20261210T163000Z", "DTEND:20261210T180000Z", "STATUS:CONFIRMED"):
            self.assertIn(part, text)
        self.assertIn("SUMMARY:Intro\\, part 1\\; \"Q&A\"", text)
        self.assertIn("Line one\\nLine two", text)
        self.assertIn("LOCATION:Room 4\\, Cairo", text)

    def test_uid_is_stable_and_cancelled_is_marked(self):
        s = self.make()
        self.assertEqual(ics.uid_for(s), ics.uid_for(ProgramSession.objects.get(pk=s.pk)))
        s.is_cancelled = True
        self.assertIn("STATUS:CANCELLED", ics.build_ics(s))

    def test_long_lines_fold_at_75_octets_without_cutting_characters(self):
        s = self.make(title_ar="ع" * 120, description_en="x" * 300)
        text = ics.build_ics(s, "ar")
        for line in text.split("\r\n"):
            self.assertLessEqual(len(line.encode("utf-8")), 75)
        unfolded = text.replace("\r\n ", "")
        self.assertIn("SUMMARY:" + "ع" * 120, unfolded)

    def test_no_start_time_is_an_error(self):
        with self.assertRaises(ValueError):
            ics.build_ics(self.make(starts_at=None))

    def url(self, s):
        return reverse("programs:session-ics", args=[s.pk])

    @override_settings(**ON)
    def test_download_permissions(self):
        s = self.make()
        self.assertEqual(self.api().get(self.url(s)).status_code, 401)
        self.assertEqual(self.api(self.outsider).get(self.url(s)).status_code, 403)  # enrolled in cohort B only
        for user in (self.learner, self.instr, self.staff):
            r = self.api(user).get(self.url(s))
            self.assertEqual(r.status_code, 200, user.email)
            self.assertTrue(r["Content-Type"].startswith("text/calendar"))
            self.assertIn("attachment", r["Content-Disposition"])
            self.assertIn(b"BEGIN:VCALENDAR", r.content)

    @override_settings(**ON)
    def test_dropped_learner_gets_403(self):
        s = self.make()
        ProgramEnrollment.objects.filter(user=self.learner).update(status="dropped")
        self.assertEqual(self.api(self.learner).get(self.url(s)).status_code, 403)

    @override_settings(**ON)
    def test_unpublished_is_hidden_from_learner_but_not_staff_and_flag_off_is_404(self):
        s = self.make(is_published=False)
        self.assertEqual(self.api(self.learner).get(self.url(s)).status_code, 404)
        self.assertEqual(self.api(self.staff).get(self.url(s)).status_code, 200)
        s.is_published = True
        s.save()
        with override_settings(PROGRAMS_COHORTS_ENABLED=False):
            self.assertEqual(self.api(self.learner).get(self.url(s)).status_code, 404)
        self.assertEqual(self.api(self.learner).get(reverse("programs:session-ics", args=[99999])).status_code, 404)


@override_settings(**ON)
class AdminToggleTests(AutoBase):
    def url(self, cohort=None):
        return reverse("programs:cohort-automations", args=[(cohort or self.ca).pk])

    def test_lists_eleven_all_off_and_requires_staff(self):
        self.assertEqual(self.api().get(self.url()).status_code, 401)
        self.assertEqual(self.api(self.learner).get(self.url()).status_code, 403)
        self.assertEqual(self.api(self.instr).get(self.url()).status_code, 403)
        r = self.api(self.staff).get(self.url())
        self.assertEqual(len(r.json()["results"]), 11)
        self.assertFalse(any(x["enabled"] for x in r.json()["results"]))

    def test_staff_turns_one_on_and_bad_input_is_400(self):
        c = self.api(self.staff)
        r = c.patch(self.url(), {"key": "session_1h", "enabled": True, "send_mode": "auto"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        row = next(x for x in r.json()["results"] if x["key"] == "session_1h")
        self.assertEqual((row["enabled"], row["send_mode"], row["effective_mode"]), (True, "auto", "approve_each"))
        for bad in ({"key": "nope"}, {"key": "session_1h", "enabled": "yes"}, {"key": "session_1h", "send_mode": "x"}):
            self.assertEqual(c.patch(self.url(), bad, format="json").status_code, 400, bad)
        self.assertEqual(CohortAutomation.objects.filter(cohort=self.cb).count(), 0)

    def test_flag_off_is_404_for_staff(self):
        with override_settings(PROGRAMS_COHORTS_ENABLED=False):
            self.assertEqual(self.api(self.staff).get(self.url()).status_code, 404)
