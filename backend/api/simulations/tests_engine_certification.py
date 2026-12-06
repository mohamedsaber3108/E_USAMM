"""P04 T8: certification evaluator, entitlement stub, no duplicate certificate."""
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from unittest import mock

from api.simulations.engine.assessment import certification as cert
from api.simulations.engine.assessment.certification import RunSummary
from api.simulations.models import (
    CompetencyEvidence, SimCertificationRule, SimulationAssessment, SimulationCertificate,
    SimulationSession, SimulationTemplate)

GOOD = {'adaptability': 0.8, 'financial_management': 0.75}


class Rule:
    competencies = ['adaptability', 'financial_management']
    min_scenarios = 3
    min_difficulty = 'intermediate'
    min_estimate = 0.7


def run(sid, diff='intermediate', est=None, critical=False):
    return RunSummary(sid, diff, est or GOOD, critical)


class EvaluatorTests(SimpleTestCase):
    def test_three_scenarios_pass(self):
        r = cert.evaluate_runs(Rule, [run(1), run(2), run(3)])
        self.assertTrue(r.passed)
        self.assertEqual(r.scenarios, [1, 2, 3])
        self.assertEqual(r.scores['adaptability'], 0.8)

    def test_two_scenarios_fail(self):
        self.assertFalse(cert.evaluate_runs(Rule, [run(1), run(2)]).passed)

    def test_same_scenario_three_times_counts_once(self):
        self.assertFalse(cert.evaluate_runs(Rule, [run(1), run(1), run(1)]).passed)

    def test_difficulty_below_minimum_does_not_count(self):
        r = cert.evaluate_runs(Rule, [run(1), run(2), run(3, 'beginner')])
        self.assertFalse(r.passed)

    def test_critical_flag_run_does_not_count(self):
        r = cert.evaluate_runs(Rule, [run(1), run(2), run(3, critical=True)])
        self.assertFalse(r.passed)

    def test_low_estimate_does_not_count(self):
        low = {'adaptability': 0.8, 'financial_management': 0.5}
        self.assertFalse(cert.evaluate_runs(Rule, [run(1), run(2), run(3, est=low)]).passed)

    def test_floor_of_three_even_if_rule_says_less(self):
        class Loose(Rule):
            min_scenarios = 1
        self.assertFalse(cert.evaluate_runs(Loose, [run(1), run(2)]).passed)

    def test_empty_competencies_never_pass(self):
        class Empty(Rule):
            competencies = []
        self.assertFalse(cert.run_passes(Empty, run(1)))
        self.assertFalse(cert.evaluate_runs(Empty, [run(1), run(2), run(3)]).passed)

    def test_unknown_rule_difficulty_fails_closed(self):
        class Odd(Rule):
            min_difficulty = 'legendary'
        self.assertFalse(cert.evaluate_runs(Odd, [run(1), run(2), run(3, 'advanced')]).passed)

    def test_unknown_run_difficulty_does_not_crash_or_pass(self):
        r = cert.evaluate_runs(Rule, [run(1), run(2), run(3, 'weird')])
        self.assertFalse(r.passed)

    def test_stub_denies(self):
        self.assertFalse(cert.has_entitlement(object(), 'cert.sim_verified'))


class IssueTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email='cert@t.com', password='Str0ng-Test-Pass!42')
        self.rule = SimCertificationRule.objects.create(
            name='Decisions', slug='decisions', competencies=list(GOOD))
        for i in range(3):
            t = SimulationTemplate.objects.create(
                title=f'T{i}', slug=f't{i}', description='d', difficulty='intermediate')
            s = SimulationSession.objects.create(
                user=self.user, template=t, status='completed', engine_version=2)
            SimulationAssessment.objects.create(
                session=s, competencies={k: {'mean': v} for k, v in GOOD.items()})

    def test_no_entitlement_no_certificate(self):
        c, why = cert.issue(self.rule, self.user)
        self.assertIsNone(c)
        self.assertEqual(why, 'no_entitlement')
        self.assertEqual(SimulationCertificate.objects.count(), 0)

    def test_issue_when_entitled_and_no_duplicate(self):
        with mock.patch.object(cert, 'has_entitlement', return_value=True):
            c1, why1 = cert.issue(self.rule, self.user)
            c2, why2 = cert.issue(self.rule, self.user)
        self.assertEqual((why1, why2), ('issued', 'already_issued'))
        self.assertEqual(c1.pk, c2.pk)
        self.assertEqual(SimulationCertificate.objects.count(), 1)

    def test_revoked_certificate_returns_revoked(self):
        with mock.patch.object(cert, 'has_entitlement', return_value=True):
            c, _ = cert.issue(self.rule, self.user)
            c.revoked_at = timezone.now()
            c.save()
            c2, why = cert.issue(self.rule, self.user)
        self.assertEqual(why, 'revoked')
        self.assertEqual(c2.pk, c.pk)
        self.assertEqual(SimulationCertificate.objects.count(), 1)

    def test_other_users_sessions_are_ignored(self):
        other = get_user_model().objects.create_user(
            email='other@t.com', password='Str0ng-Test-Pass!42')
        with mock.patch.object(cert, 'has_entitlement', return_value=True):
            c, why = cert.issue(self.rule, other)
        self.assertEqual((c, why), (None, 'not_passed'))
        self.assertEqual(len(cert.load_runs(other)), 0)

    def test_v1_sessions_are_ignored(self):
        SimulationSession.objects.update(engine_version=1)
        self.assertEqual(cert.load_runs(self.user), [])
        with mock.patch.object(cert, 'has_entitlement', return_value=True):
            c, why = cert.issue(self.rule, self.user)
        self.assertEqual((c, why), (None, 'not_passed'))

    def test_empty_competencies_rule_cannot_issue(self):
        self.rule.competencies = []
        self.rule.save()
        with mock.patch.object(cert, 'has_entitlement', return_value=True):
            c, why = cert.issue(self.rule, self.user)
        self.assertEqual((c, why), (None, 'not_passed'))

    def test_rule_clean_refuses_empty_competencies(self):
        r = SimCertificationRule(name='x', slug='x', competencies=[])
        with self.assertRaises(ValidationError):
            r.full_clean()

    def test_db_blocks_duplicate(self):
        kw = dict(user=self.user, rule=self.rule, difficulty='intermediate')
        SimulationCertificate.objects.create(verification_code='A', **kw)
        with self.assertRaises(IntegrityError), transaction.atomic():
            SimulationCertificate.objects.create(verification_code='B', **kw)

    def test_critical_evidence_blocks(self):
        a = SimulationAssessment.objects.first()
        CompetencyEvidence.objects.create(
            assessment=a, competency='financial_management', rule='budget_burn_health',
            tick=2, positive=False)
        with mock.patch.object(cert, 'has_entitlement', return_value=True):
            c, why = cert.issue(self.rule, self.user)
        self.assertEqual(why, 'not_passed')

    def test_rule_min_scenarios_validator(self):
        r = SimCertificationRule(name='x', slug='x', min_scenarios=2)
        with self.assertRaises(ValidationError):
            r.full_clean()
