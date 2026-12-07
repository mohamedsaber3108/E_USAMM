"""GET /api/v1/admin/synthetic/ (P12 T7): staff only, read only."""

from django.db.models import Max
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.models import SyntheticCheckRun

RUN_LIMIT = 50
FIELDS = ('id', 'check_name', 'ok', 'http_status', 'duration_ms', 'detail', 'release_sha', 'created_at')


def synthetic_summary():
    """Return (last_run_at, failing check names) from the newest row of each check."""
    newest = SyntheticCheckRun.objects.values('check_name').annotate(last_id=Max('id'))
    latest = list(SyntheticCheckRun.objects.filter(id__in=[n['last_id'] for n in newest]).order_by('check_name'))
    last_run_at = max((r.created_at for r in latest), default=None)
    return last_run_at, [r.check_name for r in latest if not r.ok], latest


class AdminSyntheticView(APIView):
    """Last 50 runs and the last result per check."""
    permission_classes = [IsAdminUser]

    def get(self, request):
        runs = list(SyntheticCheckRun.objects.order_by('-created_at', '-id').values(*FIELDS)[:RUN_LIMIT])
        _, _, latest = synthetic_summary()
        last_per_check = {r.check_name: {f: getattr(r, f) for f in FIELDS} for r in latest}
        return Response({'runs': runs, 'last_per_check': last_per_check})
