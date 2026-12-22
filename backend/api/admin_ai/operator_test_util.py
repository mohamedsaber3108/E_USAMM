"""Test helper: the AI operator switch fails closed, so chat tests turn it on explicitly."""
import os
from unittest import mock


def _operator_on(testcase):
    patcher = mock.patch.dict(os.environ, {"ADMIN_AI_OPERATOR_ENABLED": "1"})
    patcher.start()
    testcase.addCleanup(patcher.stop)
