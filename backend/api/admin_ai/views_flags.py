"""P06 task 5: read-only evaluated flags for the signed-in caller."""

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .flags import evaluate_all


class MyFlagsView(APIView):
    """GET /api/v1/flags/ -> {key: bool}. No reasons, no admin data."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(evaluate_all(request.user, client_only=True))
