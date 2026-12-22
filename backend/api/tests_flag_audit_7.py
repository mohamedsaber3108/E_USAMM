"""Flag audit batch 7: flags 61-70 of the *_ENABLED settings in config/settings/base.py, sorted A-Z.

 61 REVIEW_QUEUE_ENABLED         already tested: api/learning/tests_review.py (ON in setUp, OFF -> 404 at the
                                 override_settings(REVIEW_QUEUE_ENABLED=False) case)
 62 SIM_DAILY_ENABLED            already tested: api/simulations/tests_daily_v2.py (class ON, one method OFF)
 63 SIM_DB_SPECS_ENABLED         already tested: api/simulations/tests_spec_store.py (OFF and ON methods)
 64 SIM_DEBRIEF_CHAT_ENABLED     already tested: api/simulations/tests_debrief_chat_v2.py (class ON, one method OFF)
 65 SIM_DEBRIEF_CHAT_AI_ENABLED  NEW tests below (existing tests only cover ON, with ai_reply mocked)
 66 SIM_ENGINE_V2_ENABLED        already tested: api/simulations/tests_views_v2.py (class ON, one method OFF -> 404)
 67 SIM_PUBLISH_GATE_ENABLED     already tested: api/simulations/tests_publish_gate.py (ON blocks, OFF allows)
 68 SIM_REWIND_ENABLED           already tested: api/simulations/tests_rewind_v2.py (class ON, one method OFF)
 69 SIM_STAKEHOLDER_AI_ENABLED   already tested: api/simulations/tests_stakeholder_run.py (ON with a fake model;
                                 test_ai_off_by_default_never_calls_the_model for OFF)
 70 SIM_V3_KINDS_ENABLED         already tested: api/simulations/tests_instructor_run.py (OFF and ON loop) and
                                 tests_engine_kinds_v3.py

No DEAD flags in this batch: every flag is read by production code.
"""
from django.test import SimpleTestCase, override_settings

from api.simulations.experience import debrief_chat

CONTEXT = {'ticks_played': 3, 'timeline': [], 'events': [], 'evidence': []}


class _Svc:
    def __init__(self):
        self.calls = 0

    def _call_model(self, task, system, user, max_tokens):
        self.calls += 1
        return ' At tick 1 spend was low. '


class DebriefChatAiFlagTests(SimpleTestCase):
    def run_ai(self):
        from unittest import mock
        svc = _Svc()
        with mock.patch('services.simulation_ai_service.get_simulation_ai_service', return_value=svc):
            return svc, debrief_chat.ai_reply(CONTEXT, 'why?', 'en', 1)

    @override_settings(SIM_DEBRIEF_CHAT_AI_ENABLED=False)
    def test_off_returns_none_and_never_calls_the_model(self):
        svc, text = self.run_ai()
        self.assertIsNone(text)
        self.assertEqual(svc.calls, 0)

    @override_settings(SIM_DEBRIEF_CHAT_AI_ENABLED=True)
    def test_on_calls_the_model_and_returns_its_text(self):
        svc, text = self.run_ai()
        self.assertEqual(text, 'At tick 1 spend was low.')
        self.assertEqual(svc.calls, 1)

    def test_default_setting_is_off(self):
        from django.conf import settings
        self.assertIs(settings.SIM_DEBRIEF_CHAT_AI_ENABLED, False)
