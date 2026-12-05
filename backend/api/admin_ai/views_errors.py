"""P09 A3: staff-only list of captured server errors."""

from rest_framework.generics import ListAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAdminUser
from rest_framework import serializers

from .models import ServerError


class ServerErrorSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServerError
        fields = [
            "id", "route", "method", "status_code", "exception_type",
            "traceback_hash", "count", "first_seen", "last_seen",
        ]
        read_only_fields = fields


class _Page(PageNumberPagination):
    page_size = 50
    max_page_size = 200
    page_size_query_param = "page_size"


class AdminServerErrorListView(ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = ServerErrorSerializer
    pagination_class = _Page
    queryset = ServerError.objects.all()
