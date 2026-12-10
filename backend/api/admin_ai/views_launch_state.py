"""P18-S2-T28: GET /api/v1/admin/launch-state/ (super admin only, read only)."""

from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.permission_classes import HasPermission

from .launch_state import build_launch_state


class AdminLaunchStateView(APIView):
    permission_classes = [IsAdminUser, HasPermission.for_code("ops.launch_state.view")]

    def get(self, request):
        return Response(build_launch_state())
