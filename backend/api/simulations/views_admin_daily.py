"""P05 T15: staff page API for the Daily Challenge pick.

GET  /api/v1/simulations/admin/daily/   today and the next 6 days, plus the choices.
POST /api/v1/simulations/admin/daily/   {date, scenario, difficulty, seed?, reason} override one day.

Staff only (IsAdminUser, tier ADMIN). Today and later dates only: a past day is never
changed, so its board stays true. Every override writes an AdminAuditLog row in the same
transaction. The learner side stays behind SIM_DAILY_ENABLED; this page works before it is on.
"""
import datetime

from django.db import transaction
from django.utils import timezone
from rest_framework import status as http
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from . import flags
from .experience import daily, ranking

DAYS_AHEAD = 6
MAX_AHEAD = 30
MAX_SEED = 2 ** 31 - 1


def _bad(field):
    return Response({'code': 'invalid_field', 'detail': field}, status=http.HTTP_400_BAD_REQUEST)


class AdminDailyView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        today = timezone.now().date()
        days = [daily.preview(today + datetime.timedelta(days=i)) for i in range(DAYS_AHEAD + 1)]
        return Response({'enabled': flags.daily_enabled(), 'days': days,
                         'scenarios': sorted(ranking.known_scenarios()),
                         'difficulties': list(ranking.DIFFICULTIES)})

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}
        try:
            day = datetime.date.fromisoformat(str(body.get('date', '')))
        except ValueError:
            return _bad('date')
        today = timezone.now().date()
        if day < today or day > today + datetime.timedelta(days=MAX_AHEAD):
            return _bad('date')
        scenario, difficulty = body.get('scenario'), body.get('difficulty')
        if not isinstance(scenario, str) or scenario not in ranking.known_scenarios():
            return _bad('scenario')
        if difficulty not in ranking.DIFFICULTIES:
            return _bad('difficulty')
        seed = body.get('seed')
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= MAX_SEED):
            return _bad('seed')
        reason = body.get('reason')
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 300:
            return _bad('reason')
        with transaction.atomic():
            obj, before = daily.override(day, scenario, difficulty, seed)
            record(request.user, 'override', 'DailyChallenge', object_id=obj.pk,
                   object_repr=f'{day.isoformat()} {scenario}',
                   changes={'before': before, 'after': {'scenario': obj.scenario, 'seed': obj.seed,
                                                        'difficulty': obj.difficulty}},
                   request=request, reason=reason.strip())
        return Response({'date': obj.date, 'scenario': obj.scenario, 'seed': obj.seed,
                         'difficulty': obj.difficulty, 'stored': True})
