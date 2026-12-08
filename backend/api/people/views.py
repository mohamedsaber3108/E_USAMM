"""POST /api/v1/admin/import/preview/ - parse and normalize. Writes nothing (P24-A1 PR1)."""
from collections.abc import Mapping

from django.conf import settings
from django.http import Http404
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from services import people_import


def enabled():
    return bool(getattr(settings, "PEOPLE_IMPORT_ENABLED", False))


class ImportPreviewView(APIView):
    permission_classes = [IsAdminUser]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def check_permissions(self, request):
        # Anonymous callers get 401/403 first. Flag off: signed-in users get 404, not only staff.
        if not request.user or not request.user.is_authenticated:
            self.permission_denied(request)
        if not enabled():
            raise Http404
        super().check_permissions(request)

    def post(self, request):
        if not isinstance(request.data, Mapping):  # e.g. a JSON list body
            return Response({"detail": "Send a file or some text."}, status=status.HTTP_400_BAD_REQUEST)
        upload = request.FILES.get("file")
        sheet = request.data.get("sheet")
        try:
            if upload is not None:
                if upload.size > people_import.MAX_BYTES:
                    raise people_import.ImportError_("The file is too large.")
                data = upload.read()
                name = (upload.name or "").lower()
                if name.endswith(".xlsx"):
                    kind = "xlsx"
                elif name.endswith((".csv", ".tsv", ".txt")):
                    kind = "csv"
                else:
                    raise people_import.ImportError_("Use a .xlsx or .csv file, or paste the text.")
            else:
                data = request.data.get("text")
                if not isinstance(data, str) or not data.strip():
                    raise people_import.ImportError_("Send a file or some text.")
                kind = "paste"
            result = people_import.preview(kind=kind, data=data, sheet=sheet)
        except people_import.ImportError_ as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result)
