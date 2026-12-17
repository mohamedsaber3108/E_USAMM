"""H5 (P25 A3): instructor-led run. Sits under sim/v2/instructor/.

GET  teaching-notes/<scenario>/   educator-only note (instructor)
POST runs/                        make a run {scenario, title?}; returns the join code (instructor)
GET  runs/                        my runs (instructor)
GET  runs/<id>/dashboard/         class dashboard: counts and buckets, no names (instructor, owner)
POST runs/<id>/rounds/open/       open the next round (instructor, owner)
POST runs/<id>/rounds/close/      close the open round (instructor, owner)
POST runs/<id>/close/             end the run (instructor, owner)
POST join/                        {code, session_id}: link my own stakeholder run (any signed-in user)
POST runs/<id>/leave/             H5b: leave a run I joined (any signed-in user, own membership only)
POST runs/<id>/members/<mid>/remove/  H5b: remove one member (instructor, owner)

Order: sign-in, then role (403), then 404 when SIM_ENGINE_V2_ENABLED or SIM_V3_KINDS_ENABLED is not
exactly True. Another instructor's run is a 404. The round state is recorded and shown; it does not
block a learner's turns (live control is H6, shortcut: advisory only).
"""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.http import Http404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from api.core.permissions import IsInGroup

from .engine.actions.levers import ActionError
from .experience import instructor as ins
from .experience import stakeholder_run as sr
from .experience.briefing import pick_language
from .flags import v3_kinds_enabled
from .models import SimulationSession
from .models_instructor import InstructorRun, InstructorRunMember
from .views_v2 import SimV2Throttle, V2Base, _body
from .views_v2_stakeholders import SLUG_PREFIX

JOIN_CODE_TRIES = 5


class InstructorBase(V2Base):
    permission_classes = [IsAuthenticated, IsInGroup('Instructor')]

    def initial(self, request, *args, **kwargs):
        APIView.initial(self, request, *args, **kwargs)  # sign-in, role, throttle first
        if getattr(settings, 'SIM_ENGINE_V2_ENABLED', False) is not True or not v3_kinds_enabled():
            raise Http404

    def run_for(self, request, pk, lock=False):
        qs = InstructorRun.objects.filter(instructor=request.user)
        if lock:
            qs = qs.select_for_update()
        try:
            return qs.get(pk=pk)
        except InstructorRun.DoesNotExist:
            raise Http404 from None


def _public(run):
    return {'run_id': run.pk, 'scenario': run.scenario, 'title': run.title, 'status': run.status,
            'join_code': run.join_code, 'round_number': run.round_number, 'round_state': run.round_state}


class TeachingNoteView(InstructorBase):
    def get(self, request, scenario):
        return Response(ins.teaching_note(scenario, pick_language(request)))


class RunsView(InstructorBase):
    def get(self, request):
        return Response({'runs': [_public(r) for r in InstructorRun.objects.filter(instructor=request.user)[:50]]})

    def post(self, request):
        body = _body(request)
        scenario = body.get('scenario')
        sr.load_scenario(scenario)  # allow-list: unknown name is a 400
        title = body.get('title', '')
        if not isinstance(title, str) or len(title) > 120 or any(ord(c) < 32 or c in '<>' for c in title):
            raise ActionError('title must be plain text of at most 120 characters')
        with transaction.atomic():
            # H5b: lock this instructor's row so two creates at once cannot both pass the cap.
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            if InstructorRun.objects.filter(
                    instructor=request.user, status='open').count() >= ins.MAX_OPEN_RUNS:
                return Response({'detail': 'too many open runs'}, status=status.HTTP_409_CONFLICT)
            run = None
            for _ in range(JOIN_CODE_TRIES):
                try:
                    with transaction.atomic():  # savepoint: a code clash must not poison the outer one
                        run = InstructorRun.objects.create(
                            instructor=request.user, scenario=scenario, title=title.strip(),
                            join_code=ins.new_join_code())
                    break
                except IntegrityError:
                    continue
        if run is None:
            return Response({'detail': 'could not make a join code, try again'},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(_public(run), status=status.HTTP_201_CREATED)


class DashboardView(InstructorBase):
    def get(self, request, pk):
        return Response(ins.dashboard(self.run_for(request, pk)))


class RoundOpenView(InstructorBase):
    def post(self, request, pk):
        with transaction.atomic():
            run = self.run_for(request, pk, lock=True)
            if run.status != 'open':
                return Response({'detail': 'the run is closed'}, status=status.HTTP_409_CONFLICT)
            if run.round_state == 'open':
                return Response(_public(run))  # idempotent
            if run.round_number >= sr.total_rounds(sr.load_scenario(run.scenario)):
                return Response({'detail': 'no more rounds'}, status=status.HTTP_409_CONFLICT)
            run.round_number += 1
            run.round_state = 'open'
            run.save(update_fields=['round_number', 'round_state'])
        return Response(_public(run))


class RoundCloseView(InstructorBase):
    def post(self, request, pk):
        with transaction.atomic():
            run = self.run_for(request, pk, lock=True)
            if run.round_state == 'open':
                run.round_state = 'closed'
                run.save(update_fields=['round_state'])
        return Response(_public(run))


class RunCloseView(InstructorBase):
    def post(self, request, pk):
        with transaction.atomic():
            run = self.run_for(request, pk, lock=True)
            if run.status == 'open':
                run.status = 'closed'
                run.round_state = 'closed' if run.round_state == 'open' else run.round_state
                run.closed_at = timezone.now()
                run.save(update_fields=['status', 'round_state', 'closed_at'])
        return Response(_public(run))


class MemberRemoveView(InstructorBase):
    """H5b: the run's instructor removes one member (by the opaque member_id the dashboard shows)."""

    def post(self, request, pk, member_id):
        with transaction.atomic():
            run = self.run_for(request, pk, lock=True)
            deleted, _ = run.members.filter(pk=member_id).delete()
        if not deleted:
            raise Http404
        return Response(status=status.HTTP_204_NO_CONTENT)


class SimInstructorJoinThrottle(SimpleRateThrottle):
    """H5b: stricter per-user limit on join, so a join code cannot be guessed fast."""
    scope = 'sim_instructor_join'

    def get_rate(self):
        return getattr(settings, 'SIM_INSTRUCTOR_JOIN_THROTTLE_RATE', '10/min')

    def get_cache_key(self, request, view):
        return self.cache_format % {'scope': self.scope, 'ident': request.user.pk}


class LearnerBase(V2Base):
    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        APIView.initial(self, request, *args, **kwargs)
        if getattr(settings, 'SIM_ENGINE_V2_ENABLED', False) is not True or not v3_kinds_enabled():
            raise Http404


class LeaveView(LearnerBase):
    """H5b: a learner leaves a run. Only their own membership; anything else is a 404."""

    def post(self, request, pk):
        deleted, _ = InstructorRunMember.objects.filter(run_id=pk, user=request.user).delete()
        if not deleted:
            raise Http404
        return Response(status=status.HTTP_204_NO_CONTENT)


class JoinView(LearnerBase):
    """Any signed-in learner. The code finds the run; the learner's own run is the link."""

    throttle_classes = [SimV2Throttle, SimInstructorJoinThrottle]

    def post(self, request):
        body = _body(request)
        code, sid = body.get('code'), body.get('session_id')
        if not isinstance(code, str) or not 4 <= len(code) <= 12:
            raise ActionError('code is required')
        if isinstance(sid, bool) or not isinstance(sid, int):
            raise ActionError('session_id must be a whole number')
        try:
            run = InstructorRun.objects.get(join_code=code.strip().upper(), status='open')
            session = SimulationSession.objects.get(
                pk=sid, user=request.user, engine_version=2, template__slug__startswith=SLUG_PREFIX)
        except (InstructorRun.DoesNotExist, SimulationSession.DoesNotExist):
            raise Http404 from None
        if session.environment_state.get('scenario') != run.scenario:
            raise ActionError('this run is for a different scenario')
        try:
            with transaction.atomic():
                if run.members.count() >= ins.MAX_MEMBERS and not run.members.filter(user=request.user).exists():
                    return Response({'detail': 'the class is full'}, status=status.HTTP_409_CONFLICT)
                member, created = InstructorRunMember.objects.get_or_create(
                    run=run, user=request.user, defaults={'session': session})
        except IntegrityError:
            member, created = InstructorRunMember.objects.get(run=run, user=request.user), False
        if not created and member.session_id != session.pk:
            # H5b: no silent swap. A learner could otherwise replace a weak run with a better one.
            return Response({'detail': 'you already joined this run with a different session; leave it first'},
                            status=status.HTTP_409_CONFLICT)
        return Response({'run_id': run.pk, 'title': run.title, 'scenario': run.scenario,
                         'round_number': run.round_number, 'round_state': run.round_state},
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
