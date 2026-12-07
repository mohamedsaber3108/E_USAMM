"""P08 T6: today's admin agent caps and their state, read only.

GET /api/v1/admin/ai-control/agent-caps/  {day, caps, alert_pct, admins, tools}  (ai_control.view_usage)

The caps come from the environment (AI_AGENT_ADMIN_DAILY_MAX, AI_AGENT_TOOL_DAILY_MAX) and the
warning level from the AIBudget row with scope "agent". There is no write here.
"""

from rest_framework.response import Response

from services import ai_budget

from .views_ai_control import _Base


class AgentCapsView(_Base):
    def get(self, request):
        return Response(ai_budget.agent_usage_today())
