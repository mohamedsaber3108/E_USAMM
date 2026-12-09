"""P24-A3-T1/T2: schedule evaluator and pool selector. Pure functions, no database."""
from datetime import timedelta

from django.test import SimpleTestCase

from services.mailbox_pool import Candidate, select, why_not
from services.mailbox_schedule import evaluate, utc

# 2026-12-08 is a Tuesday. Africa/Cairo is UTC+2 in December.
NOON_CAIRO = utc(2026, 12, 8, 10, 0)
NIGHT_CAIRO = utc(2026, 12, 8, 21, 30)  # 23:30 Cairo


class ScheduleTests(SimpleTestCase):
    def test_empty_is_open(self):
        self.assertEqual(evaluate({}, NOON_CAIRO), (True, ""))
        self.assertEqual(evaluate(None, NOON_CAIRO), (True, ""))

    def test_global_pause_beats_everything(self):
        self.assertEqual(evaluate({}, NOON_CAIRO, global_pause=True), (False, "global_pause"))

    def test_paused_until(self):
        self.assertEqual(evaluate({}, NOON_CAIRO, paused_until=NOON_CAIRO + timedelta(minutes=1)), (False, "paused"))
        self.assertTrue(evaluate({}, NOON_CAIRO, paused_until=NOON_CAIRO)[0])

    def test_days(self):
        self.assertTrue(evaluate({"days": [1]}, NOON_CAIRO)[0])  # Tuesday
        self.assertEqual(evaluate({"days": [0, 2]}, NOON_CAIRO), (False, "day_not_allowed"))

    def test_hours_use_cairo_time(self):
        s = {"hours": {"start": "09:00", "end": "18:00"}}
        self.assertTrue(evaluate(s, NOON_CAIRO)[0])
        # 22:30 UTC is 00:30 Cairo next day: outside, though UTC hour 22 is also outside.
        self.assertEqual(evaluate(s, NIGHT_CAIRO), (False, "outside_hours"))
        # 07:30 UTC is 09:30 Cairo: inside, though a UTC reading (07:30) would be outside.
        self.assertTrue(evaluate(s, utc(2026, 12, 8, 7, 30))[0])

    def test_hours_cross_midnight(self):
        s = {"hours": {"start": "20:00", "end": "06:00"}}
        self.assertTrue(evaluate(s, NIGHT_CAIRO)[0])
        self.assertFalse(evaluate(s, NOON_CAIRO)[0])

    def test_quiet_hours(self):
        s = {"quiet_hours": {"start": "22:00", "end": "07:00"}}
        self.assertEqual(evaluate(s, NIGHT_CAIRO), (False, "quiet_hours"))
        self.assertTrue(evaluate(s, NOON_CAIRO)[0])

    def test_dates_and_blackout(self):
        self.assertTrue(evaluate({"dates": ["2026-12-08"]}, NOON_CAIRO)[0])
        self.assertEqual(evaluate({"dates": ["2026-12-09"]}, NOON_CAIRO), (False, "date_not_allowed"))
        self.assertEqual(evaluate({"blackout_dates": ["2026-12-08"]}, NOON_CAIRO), (False, "blackout_date"))

    def test_local_date_is_cairo_date(self):
        # 22:30 UTC on the 8th is already the 9th in Cairo.
        self.assertTrue(evaluate({"dates": ["2026-12-09"]}, utc(2026, 12, 8, 22, 30))[0])

    def test_bad_schedule_fails_closed(self):
        for bad in ({"hours": {"start": "x"}}, {"timezone": "Nowhere/Land"}, {"hours": {"start": "09:00"}}):
            self.assertEqual(evaluate(bad, NOON_CAIRO), (False, "bad_schedule"))


def cand(i, **kw):
    kw.setdefault("daily_left", 10)
    return Candidate(id=i, **kw)


class PoolTests(SimpleTestCase):
    def pick(self, cands, **kw):
        kw.setdefault("category", "transactional")
        kw.setdefault("now", NOON_CAIRO)
        return select(cands, **kw)

    def test_none_when_empty(self):
        self.assertIsNone(self.pick([]))

    def test_reasons(self):
        n = NOON_CAIRO
        self.assertEqual(why_not(cand(1, active=False), category="x", now=n), "inactive")
        self.assertEqual(why_not(cand(1, healthy=False), category="x", now=n), "unhealthy")
        self.assertEqual(why_not(cand(1, pool="a"), category="x", now=n, pool="b"), "other_pool")
        self.assertEqual(why_not(cand(1, categories=("y",)), category="x", now=n), "scope")
        self.assertEqual(why_not(cand(1, daily_left=0), category="x", now=n), "daily_quota")
        self.assertEqual(why_not(cand(1, hourly_left=0), category="x", now=n), "hourly_quota")
        self.assertEqual(why_not(cand(1, schedule={"days": [0]}), category="x", now=n), "day_not_allowed")
        self.assertEqual(why_not(cand(1), category="x", now=n, global_pause=True), "global_pause")
        self.assertEqual(why_not(cand(1), category="x", now=n), "")

    def test_scope_match(self):
        a = cand(1, categories=("certificate",))
        b = cand(2, categories=("transactional",))
        c = cand(3)  # empty scope matches all
        self.assertEqual(self.pick([a, b]), 2)
        self.assertEqual(self.pick([a, c]), 3)

    def test_skips_exhausted_unhealthy_paused(self):
        cands = [cand(1, daily_left=0), cand(2, healthy=False), cand(3, paused_until=NOON_CAIRO + timedelta(hours=1)), cand(4)]
        self.assertEqual(self.pick(cands), 4)

    def test_round_robin_wraps(self):
        cands = [cand(3), cand(1), cand(2)]
        self.assertEqual(self.pick(cands), 1)
        self.assertEqual(self.pick(cands, last_used_id=1), 2)
        self.assertEqual(self.pick(cands, last_used_id=2), 3)
        self.assertEqual(self.pick(cands, last_used_id=3), 1)

    def test_round_robin_skips_ineligible(self):
        cands = [cand(1), cand(2, daily_left=0), cand(3)]
        self.assertEqual(self.pick(cands, last_used_id=1), 3)

    def test_sticky_wins_when_eligible_else_falls_back(self):
        cands = [cand(1), cand(2), cand(3)]
        self.assertEqual(self.pick(cands, sticky_id=3, last_used_id=1), 3)
        cands[2] = cand(3, daily_left=0)
        self.assertEqual(self.pick(cands, sticky_id=3, last_used_id=1), 2)

    def test_pool_filter(self):
        cands = [cand(1, pool="a"), cand(2, pool="b")]
        self.assertEqual(self.pick(cands, pool="b"), 2)
        self.assertIsNone(self.pick(cands, pool="c"))

    def test_global_pause_returns_none(self):
        self.assertIsNone(self.pick([cand(1)], global_pause=True))
