"""P18-S2-T28: GET /api/v1/admin/launch-state/ (super admin only, read only)."""

from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .launch_state import build_launch_state
from .views_ops import _IsSuperuser


class AdminLaunchStateView(APIView):
    permission_classes = [IsAdminUser, _IsSuperuser]

    def get(self, request):
        return Response(build_launch_state())
