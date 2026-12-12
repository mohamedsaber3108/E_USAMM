"""P25-A1-T2: queue_ops against reference numbers. See docs/benchmarks/queue_ops-P25-A1-T2.md.

Seeded and counted only. No clock reads, so nothing here can flake in CI.
"""
from django.test import SimpleTestCase

from .engine.kinds.queue_ops import QueueOpsWorld

REF = {'kind': 'queue_ops',
       'params': {'max_ticks': 200, 'arrival_rate': 3.0, 'service_rate': 2.0, 'max_servers': 5,
                  'start_servers': 2, 'queue_cap': 50, 'patience': 8, 'sla_ticks': 3,
                  'cost_per_server': 10.0}}
SEEDS = range(20)


def run(servers, seed, spec=REF):
    w = QueueOpsWorld.from_spec(spec, seed)
    while not w.done:
        w.step({'servers': servers})
    return w


def pooled(servers):
    ws = [run(servers, s) for s in SEEDS]
    return ws, sum(w.arrived for w in ws), sum(w.on_time for w in ws)


class QueueOpsReferenceTests(SimpleTestCase):
    def test_arrivals_match_poisson_mean(self):
        # 20 seeds x 200 ticks = 4000 ticks at mean 3.0. The standard error is about 0.027.
        # OBSERVED mean 2.951; the bound is 5 percent.
        _, arrived, _ = pooled(2)
        self.assertAlmostEqual(arrived / 4000, 3.0, delta=0.15)

    def test_every_job_is_accounted_for(self):
        for servers in (1, 2, 5):
            for w in [run(servers, s) for s in SEEDS]:
                self.assertEqual(w.arrived, w.served + w.abandoned + w.rejected + len(w.queue))
                self.assertLessEqual(w.on_time, w.served)

    def test_stable_when_capacity_beats_load(self):
        # 2 servers x 2 per tick = 4 > 3 arrivals. OBSERVED 99.9 percent on time, none lost.
        ws, arrived, on_time = pooled(2)
        self.assertGreaterEqual(100.0 * on_time / arrived, 98.0)
        self.assertEqual(sum(w.abandoned + w.rejected for w in ws), 0)

    def test_overloaded_when_capacity_is_short(self):
        # 1 server x 2 per tick = 2 < 3 arrivals. OBSERVED 4 percent on time, 3296 gave up.
        ws, arrived, on_time = pooled(1)
        self.assertLess(100.0 * on_time / arrived, 15.0)
        self.assertGreater(sum(w.abandoned for w in ws), 1000)

    def test_score_follows_the_formula(self):
        # 3 servers, 200 ticks: cost 6000 of a top 10000, so the penalty is 0.6 x 30 = 18.
        # Seed 7 served all 570 jobs on time, so the score is 100 - 18 = 82.
        w = run(3, 7)
        self.assertEqual((w.arrived, w.served, w.on_time, w.abandoned, w.rejected), (570, 570, 570, 0, 0))
        self.assertEqual(w.cost, 6000.0)
        self.assertEqual(w.score(), 82.0)

    def test_more_servers_cost_more_score_once_stable(self):
        s3 = sum(w.score() for w in [run(3, s) for s in SEEDS])
        s5 = sum(w.score() for w in [run(5, s) for s in SEEDS])
        self.assertGreater(s3, s5)

    def test_queue_cap_rejects(self):
        spec = {'kind': 'queue_ops', 'params': {**REF['params'], 'queue_cap': 5, 'patience': 100}}
        w = run(1, 3, spec)
        self.assertGreater(w.rejected, 0)
        self.assertLessEqual(len(w.queue), 5)

    def test_snapshot_restore_continues_the_same_run(self):
        a = QueueOpsWorld.from_spec(REF, 11)
        for _ in range(100):
            a.step({'servers': 2})
        b = QueueOpsWorld.from_spec(REF, 11)
        b.restore_state(a.snapshot_state())
        for _ in range(100):
            a.step({'servers': 3})
            b.step({'servers': 3})
        self.assertEqual(a.snapshot_state(), b.snapshot_state())
        self.assertEqual(a.score(), b.score())

    def test_one_thousand_ticks_is_five_runs_of_the_tick_cap(self):
        # max_ticks is capped at 200, so a 1000-tick benchmark chains 5 seeded worlds.
        total = sum(run(3, 100 + k).tick for k in range(5))
        self.assertEqual(total, 1000)
