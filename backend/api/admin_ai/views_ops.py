"""
Admin Operations Views — Audit Log, System Health, Leaderboard Analytics.

Lightweight endpoints for the React admin panel, reusing existing models
and query patterns rather than building parallel infrastructure.
"""

import logging
import os
import re
from datetime import timedelta

from django.core.cache import cache
from django.db import connection, transaction
from django.db.models import Sum, Count, Q, F
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from django.conf import settings
from django.utils.dateparse import parse_date, parse_datetime

from api.core.decorators import client_ip
from api.core.models import AdminAuditLog
from api.core.permission_classes import HasPermission

from . import staff_codes
from .models import BackupRecord

logger = logging.getLogger(__name__)


# ============================================================================
# 1. AUDIT LOG API
# ============================================================================

class AdminAuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source='user.email', read_only=True, default='')
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = AdminAuditLog
        fields = [
            'id', 'user', 'user_email', 'user_name',
            'action', 'model_name', 'object_id', 'object_repr',
            'changes', 'ip_address', 'created_at',
        ]

    def get_user_name(self, obj):
        if obj.user:
            return obj.user.get_full_name() or obj.user.username
        return ''


DB_INT_MAX = 2**31 - 1  # largest value a DB integer column accepts


def _int_param(params, name, default, minimum, maximum=None):
    raw = params.get(name)
    if raw in (None, ''):
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise serializers.ValidationError({name: 'Must be a whole number.'})
    if value > DB_INT_MAX:
        raise serializers.ValidationError({name: 'Number is too large.'})
    value = max(value, minimum)
    return min(value, maximum) if maximum is not None else value


def _date_param(params, name):
    raw = params.get(name)
    if not raw:
        return None
    try:
        value = parse_date(raw)
    except ValueError:
        value = None
    if value is None:
        raise serializers.ValidationError({name: 'Use a date like 2026-11-30.'})
    return value


class AdminAuditLogListView(ListAPIView):
    """
    Paginated, filterable audit log list for the React admin.

    Query params:
        action: filter by action type (create, update, delete, bulk_action)
        model: filter by model_name
        user_id: filter by user id
        actor: user id (digits) or part of the email
        date_from, date_to: ISO dates (YYYY-MM-DD), both ends included
        A bad number or date returns 400.
        search: search object_repr
        page: page number (default 1)
    """
    permission_classes = [IsAdminUser]
    serializer_class = AdminAuditLogSerializer

    def get_queryset(self):
        qs = AdminAuditLog.objects.select_related('user').order_by('-created_at', '-id')

        action = self.request.query_params.get('action')
        if action:
            qs = qs.filter(action=action)

        model = self.request.query_params.get('model')
        if model:
            qs = qs.filter(model_name__icontains=model)

        user_id = self.request.query_params.get('user_id')
        if user_id:
            qs = qs.filter(user_id=_int_param(self.request.query_params, 'user_id', 0, 0))

        params = self.request.query_params

        actor = (params.get('actor') or '').strip()
        if actor:
            if actor.isdigit():
                qs = qs.filter(user_id=_int_param(params, 'actor', 0, 0))
            else:
                qs = qs.filter(user__email__icontains=actor)

        date_from = _date_param(params, 'date_from')
        date_to = _date_param(params, 'date_to')
        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError({'date_to': 'Must not be before date_from.'})
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)

        search = params.get('search')
        if search:
            qs = qs.filter(object_repr__icontains=search)

        return qs

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        page_size = _int_param(request.query_params, 'page_size', 25, 1, 100)
        page = _int_param(request.query_params, 'page', 1, 1)
        offset = (page - 1) * page_size
        total = qs.count()

        entries = qs[offset:offset + page_size]
        serializer = self.get_serializer(entries, many=True)

        return Response({
            'results': serializer.data,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
        })


# ============================================================================
# 2. SYSTEM HEALTH
# ============================================================================

MODEL_GAPS_CACHE_KEY = 'admin_health_model_gaps'
MODEL_GAPS_CACHE_SECONDS = 600
_ACCOUNT_ID = re.compile(r'(?<!\d)\d{12}(?!\d)')


def _mask_account_id(text):
    """Hide any 12-digit AWS account id (for example inside an ARN)."""
    return _ACCOUNT_ID.sub('************', text)


class AdminSystemHealthView(APIView):
    """
    Admin system health: DB, Redis, django_rq queue depth + failed jobs.
    """
    permission_classes = [IsAdminUser]

    def get(self, request):
        health = {
            'timestamp': timezone.now().isoformat(),
            'database': self._check_db(),
            'cache': self._check_cache(),
            'queue': self._check_rq(),
            'ai_probe': self._check_ai_probe(),
            'ai_usage': self._check_ai_usage(),
            'model_gaps': self._check_model_gaps(),
            'synthetic': self._check_synthetic(),
            'host': self._check_host(),
        }
        # model_gaps is informational: it is not read for the overall status below.
        overall = 'healthy'
        if health['database']['status'] != 'connected':
            overall = 'unhealthy'
        elif health['cache']['status'] != 'connected':
            overall = 'degraded'
        elif health['queue'].get('status') == 'error':
            overall = 'degraded'

        health['status'] = overall
        return Response(health)

    def _check_db(self):
        try:
            connection.ensure_connection()
            return {'status': 'connected'}
        except Exception:
            # EDU-SEC-15: the error text can carry the host, user or driver detail; keep it in the log.
            logger.warning("health check: database unavailable", exc_info=True)
            return {'status': 'error', 'detail': 'database unavailable'}

    def _check_cache(self):
        try:
            cache.set('admin_health_check', 'ok', 10)
            if cache.get('admin_health_check') == 'ok':
                return {'status': 'connected'}
            return {'status': 'error', 'detail': 'read/write mismatch'}
        except Exception:
            logger.warning("health check: cache unavailable", exc_info=True)
            return {'status': 'error', 'detail': 'cache unavailable'}

    def _check_ai_probe(self):
        """Last AI probe result. Informational: it does not change the overall status."""
        try:
            from services.ai_probe import get_last_probe, get_last_skip
            last = get_last_probe()
            skip = get_last_skip()
            if not last:
                out = {'status': 'never_run'}
            else:
                out = {
                    'status': last['status'],
                    'ok': last['ok'],
                    'latency_ms': last['latency_ms'],
                    'last_run_at': last['at'],
                    'detail': last['detail'],
                }
            if skip:
                out['last_skip'] = {'status': skip['status'], 'at': skip['at'], 'detail': skip['detail']}
            return out
        except Exception:
            logger.warning("health check: AI probe status unavailable", exc_info=True)
            return {'status': 'error', 'detail': 'AI probe status unavailable'}

    def _check_synthetic(self):
        """Last synthetic run time and the checks that failed last time. Informational."""
        try:
            from .views_synthetic import synthetic_summary
            last_run_at, failing, _ = synthetic_summary()
            return {'last_run_at': last_run_at.isoformat() if last_run_at else None, 'failing': failing}
        except Exception:
            logger.warning("health check: synthetic status unavailable", exc_info=True)
            return {'last_run_at': None, 'failing': [], 'detail': 'synthetic status unavailable'}

    def _check_host(self):
        """CPU, disk, slow queries, TLS, cron, backup age (P09-S2-T11). Informational."""
        try:
            from . import host_health
            return host_health.build()
        except Exception:
            logger.warning("health check: host health unavailable", exc_info=True)
            return {'status': 'error', 'detail': 'host health unavailable'}

    def _check_ai_usage(self):
        """Today's real AI call count and caps (T-05c). Informational."""
        try:
            from services.ai_budget import usage_today
            return usage_today()
        except Exception:
            return {'status': 'error', 'detail': 'usage unavailable'}

    def _check_model_gaps(self):
        """Models in the routing chains that the account does not offer (P09 T8).

        Informational. Names only. Makes no network call unless AI_VAULT_ENABLED is on
        and AWS credentials exist. Cached 10 minutes.
        """
        not_checked = {'status': 'not_checked', 'gaps': {}}
        try:
            from services.ai_probe import ai_configured
            flag = getattr(settings, 'AI_VAULT_ENABLED', None)
            if flag is None:
                flag = os.environ.get('AI_VAULT_ENABLED', '')
            if str(flag).strip().lower() not in ('1', 'true', 'yes', 'on') or not ai_configured():
                return not_checked
            cached = cache.get(MODEL_GAPS_CACHE_KEY)
            if cached is not None:
                return cached
        except Exception:
            logger.warning("health check: model gaps precheck failed", exc_info=True)
            return not_checked

        try:
            from services.ai_service import ModelRouter
            gaps = ModelRouter.validate_chains()
            # validate_chains returns {} both for "no gaps" and "discovery failed".
            if not gaps and not ModelRouter._available_model_ids:
                result = not_checked
            else:
                clean = {
                    str(task): [_mask_account_id(str(m)) for m in models]
                    for task, models in gaps.items()
                }
                result = {'status': 'gaps' if clean else 'ok', 'gaps': clean}
        except Exception:
            logger.warning("health check: model gaps unavailable", exc_info=True)
            result = not_checked
        try:
            cache.set(MODEL_GAPS_CACHE_KEY, result, MODEL_GAPS_CACHE_SECONDS)
        except Exception:
            logger.warning("health check: model gaps cache write failed", exc_info=True)
        return result

    def _check_rq(self):
        try:
            import django_rq
            queue = django_rq.get_queue('default')
            failed_registry = queue.failed_job_registry

            return {
                'status': 'ok',
                'queued_jobs': len(queue),
                'failed_jobs': len(failed_registry),
                'workers': len(django_rq.get_workers(queue)),
            }
        except Exception:
            logger.warning("health check: queue unavailable", exc_info=True)
            return {'status': 'error', 'detail': 'queue unavailable'}


# ============================================================================
# 2b. MONTHLY REPORT (T-21b): staff only, numbers only
# ============================================================================

class AdminMonthlyReportView(APIView):
    """GET /api/v1/admin/monthly-report/?year=2026&month=11 (defaults: this month)."""
    permission_classes = [IsAdminUser]

    def get(self, request):
        from .monthly_report import build_report

        now = timezone.localtime()  # site time zone, same as the report months
        try:
            year = int(request.query_params.get('year', now.year))
            month = int(request.query_params.get('month', now.month))
        except (TypeError, ValueError):
            return Response(staff_codes.with_code({'detail': 'year and month must be numbers.'}), status=status.HTTP_400_BAD_REQUEST)
        if not (1 <= month <= 12 and 2000 <= year <= 2100):
            return Response(staff_codes.with_code({'detail': 'month must be 1-12 and year 2000-2100.'}), status=status.HTTP_400_BAD_REQUEST)
        return Response(build_report(year, month))


# ============================================================================
# 2c. BACKUP STATUS (T-11a): last backup and restore-test date
# ============================================================================

class AdminBackupStatusView(APIView):
    """
    GET  /api/v1/admin/backup-status/  staff: last backup and last restore test.
    POST /api/v1/admin/backup-status/  superuser: record one (kind, happened_at, ok, note).
    The page shows dates the owner entered. It does not run or check any backup tool.
    """

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser(), HasPermission.for_code('ops.backup.record')()]
        return [IsAdminUser()]

    @staticmethod
    def _summary(kind, max_age_days):
        last = BackupRecord.objects.filter(kind=kind).order_by('-happened_at', '-id').first()
        last_ok = BackupRecord.objects.filter(kind=kind, ok=True).order_by('-happened_at', '-id').first()
        if not last:
            return {'state': 'never', 'last': None, 'last_ok': None, 'days_since_ok': None, 'max_age_days': max_age_days}
        days = (timezone.now() - last_ok.happened_at).days if last_ok else None
        if last_ok is None or days > max_age_days:
            state = 'stale'
        elif not last.ok:
            state = 'last_failed'
        else:
            state = 'ok'
        return {
            'state': state,
            'last': {'at': last.happened_at.isoformat(), 'ok': last.ok, 'note': last.note},
            'last_ok': {'at': last_ok.happened_at.isoformat()} if last_ok else None,
            'days_since_ok': days,
            'max_age_days': max_age_days,
        }

    def _summary_all(self):
        return {
            'backup': self._summary(BackupRecord.KIND_BACKUP, getattr(settings, 'BACKUP_MAX_AGE_DAYS', 2)),
            'restore_test': self._summary(
                BackupRecord.KIND_RESTORE_TEST, getattr(settings, 'RESTORE_TEST_MAX_AGE_DAYS', 90)
            ),
        }

    def get(self, request):
        return Response(self._summary_all())

    def post(self, request):
        data = request.data
        if not hasattr(data, 'get'):
            return Response(staff_codes.with_code({'detail': 'Send a JSON object.'}), status=status.HTTP_400_BAD_REQUEST)
        kind = data.get('kind')
        if kind not in (BackupRecord.KIND_BACKUP, BackupRecord.KIND_RESTORE_TEST):
            return Response(staff_codes.with_code({'detail': 'kind must be backup or restore_test.'}), status=status.HTTP_400_BAD_REQUEST)
        raw_at = data.get('happened_at')
        if raw_at in (None, ''):
            happened_at = timezone.now()
        else:
            try:
                happened_at = parse_datetime(raw_at) if isinstance(raw_at, str) else None
            except ValueError:  # well-formed but impossible, e.g. 2026-02-30
                happened_at = None
            if happened_at is None:
                return Response(staff_codes.with_code({'detail': 'happened_at must be an ISO date and time.'}), status=status.HTTP_400_BAD_REQUEST)
            if timezone.is_naive(happened_at):
                happened_at = timezone.make_aware(happened_at)
            if happened_at > timezone.now():
                return Response(staff_codes.with_code({'detail': 'happened_at cannot be in the future.'}), status=status.HTTP_400_BAD_REQUEST)
        ok = data.get('ok', True)
        if not isinstance(ok, bool):
            return Response(staff_codes.with_code({'detail': 'ok must be true or false.'}), status=status.HTTP_400_BAD_REQUEST)
        note = data.get('note', '')
        if not isinstance(note, str) or len(note) > 200:
            return Response(staff_codes.with_code({'detail': 'note must be text of 200 characters or fewer.'}), status=status.HTTP_400_BAD_REQUEST)

        rec = BackupRecord.objects.create(
            kind=kind, happened_at=happened_at, ok=ok, note=note.strip(), recorded_by=request.user
        )
        AdminAuditLog.objects.create(
            user=request.user,
            action='create',
            model_name='BackupRecord',
            object_id=str(rec.pk),
            object_repr=str(rec)[:200],
            changes={'kind': kind, 'ok': ok, 'happened_at': happened_at.isoformat()},
            ip_address=client_ip(request) or None,
        )
        return Response(self._summary_all(), status=status.HTTP_201_CREATED)


# ============================================================================
# 2d. INTEGRATIONS (T-11b): which outside services have settings, names only
# ============================================================================

class AdminIntegrationsView(APIView):
    """GET /api/v1/admin/integrations/ (staff). States and setting names only, never values."""
    permission_classes = [IsAdminUser]
    http_method_names = ['get', 'head', 'options']

    def get(self, request):
        from .integrations import build_rotation, build_status, rotation_enabled

        body = {'integrations': build_status()}
        if rotation_enabled(request.user):  # P06-S2-T12, flag off by default: body is unchanged
            body['rotation'] = build_rotation()
        return Response(body)


# ============================================================================
# 2e. FEATURE FLAGS AND MODULE REGISTRY (T-11c)
# ============================================================================

FLAGS_NOTE = 'Switches are recorded only. They do not change the site yet.'


class AdminFeatureFlagsView(APIView):
    """
    GET  /api/v1/admin/feature-flags/  staff: every module with its state.
    POST /api/v1/admin/feature-flags/  superuser: set one (key, enabled, reason). Audited.
    Switches are recorded only; no feature reads them yet (see flags.py).
    """

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser(), HasPermission.for_code('ops.flag.toggle')()]
        return [IsAdminUser()]

    def get(self, request):
        from .flags import build_status

        return Response({'modules': build_status(), 'note': FLAGS_NOTE})

    def post(self, request):
        from .flags import DEFAULTS, build_status
        from .models import FeatureFlag

        data = request.data
        if not hasattr(data, 'get'):
            return Response(staff_codes.with_code({'detail': 'Send a JSON object.'}), status=status.HTTP_400_BAD_REQUEST)
        key = data.get('key')
        if not isinstance(key, str) or key not in DEFAULTS:
            return Response(staff_codes.with_code({'detail': 'key is not a known module.'}), status=status.HTTP_400_BAD_REQUEST)
        enabled = data.get('enabled')
        kill = data.get('kill_switch')
        if (enabled is None) == (kill is None):
            return Response(staff_codes.with_code({'detail': 'Send exactly one of enabled or kill_switch.'}), status=status.HTTP_400_BAD_REQUEST)
        if enabled is not None and not isinstance(enabled, bool):
            return Response(staff_codes.with_code({'detail': 'enabled must be true or false.'}), status=status.HTTP_400_BAD_REQUEST)
        if kill is not None and not isinstance(kill, bool):
            return Response(staff_codes.with_code({'detail': 'kill_switch must be true or false.'}), status=status.HTTP_400_BAD_REQUEST)
        reason = data.get('reason')
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 200:
            return Response(staff_codes.with_code({'detail': 'reason is required, 200 characters or fewer.'}), status=status.HTTP_400_BAD_REQUEST)

        # Lock, save and audit in one transaction: if the audit write fails, the
        # switch does not change, and two admins cannot log the same `before`.
        with transaction.atomic():
            # get_or_create runs the insert in its own savepoint. If another
            # writer inserted the key first, it catches IntegrityError and
            # re-reads that row, so the second writer never gets a 500.
            # A new row starts at the default, so `before` is the default.
            row, _created = FeatureFlag.objects.get_or_create(
                key=key, defaults={'enabled': DEFAULTS[key], 'reason': ''},
            )
            row = FeatureFlag.objects.select_for_update().get(pk=row.pk)
            before = row.enabled
            before_kill = row.kill_switch
            before_reason = row.reason
            if enabled is not None:
                row.enabled = enabled
            if kill is not None:
                row.kill_switch = kill
            row.reason = reason.strip()
            row.updated_by = request.user
            row.save()
            AdminAuditLog.objects.create(
                user=request.user,
                action='update',
                model_name='FeatureFlag',
                object_id=str(row.pk),
                object_repr=str(row)[:200],
                changes={
                    'key': key, 'before': before, 'after': row.enabled,
                    'before_kill_switch': before_kill, 'kill_switch': row.kill_switch,
                    'before_reason': before_reason, 'reason': row.reason,
                },
                ip_address=client_ip(request) or None,
            )
            if kill is not None and kill != before_kill:
                from .admin_notifications import notify_admins

                notify_admins(
                    'critical' if kill else 'info', 'kill_switch',
                    f'Kill switch {"ON" if kill else "released"}: {key}',
                    f'By {request.user.email or request.user.pk}. Reason: {row.reason}',
                    dedup_key=f'kill_switch:{key}:{"on" if kill else "off"}',
                )
        return Response({'modules': build_status(), 'note': FLAGS_NOTE})


# ============================================================================
# 3. LEADERBOARD ADMIN ANALYTICS
# ============================================================================

class AdminLeaderboardAnalyticsView(APIView):
    """
    Leaderboard-specific admin analytics: XP distribution, top movers,
    engagement metrics.  Reuses the same XPTransaction model that powers
    the public leaderboard.
    """
    permission_classes = [IsAdminUser]

    def get(self, request):
        from api.gamification.models import XPTransaction, UserBadge
        from django.contrib.auth import get_user_model
        User = get_user_model()

        period = request.query_params.get('period', 'monthly')
        now = timezone.now()
        if period == 'weekly':
            since = now - timedelta(days=7)
        elif period == 'daily':
            since = now - timedelta(days=1)
        else:
            since = now - timedelta(days=30)

        # XP distribution — bucket users by total XP
        xp_by_user = (
            XPTransaction.objects
            .filter(created_at__gte=since)
            .values('user')
            .annotate(total_xp=Sum('amount'))
            .order_by('-total_xp')
        )

        xp_values = [e['total_xp'] for e in xp_by_user if e['total_xp']]
        total_active = len(xp_values)

        distribution = {'0': 0, '1-100': 0, '101-500': 0, '501-1000': 0, '1001+': 0}
        for xp in xp_values:
            if xp == 0:
                distribution['0'] += 1
            elif xp <= 100:
                distribution['1-100'] += 1
            elif xp <= 500:
                distribution['101-500'] += 1
            elif xp <= 1000:
                distribution['501-1000'] += 1
            else:
                distribution['1001+'] += 1

        # Top movers — users with most XP gain in period
        top_movers_qs = xp_by_user[:10]
        user_ids = [e['user'] for e in top_movers_qs]
        users_map = {u.id: u for u in User.objects.filter(id__in=user_ids)}

        top_movers = []
        for entry in top_movers_qs:
            u = users_map.get(entry['user'])
            if u:
                top_movers.append({
                    'user_id': u.id,
                    'username': u.username,
                    'name': u.get_full_name() or u.username,
                    'xp_gained': entry['total_xp'],
                    'level': max(1, entry['total_xp'] // 100),
                })

        # Engagement summary
        total_xp_awarded = sum(xp_values) if xp_values else 0
        total_transactions = XPTransaction.objects.filter(created_at__gte=since).count()
        total_badges = UserBadge.objects.filter(earned_at__gte=since).count()

        # XP source breakdown
        source_breakdown = list(
            XPTransaction.objects
            .filter(created_at__gte=since)
            .values('source')
            .annotate(total=Sum('amount'), count=Count('id'))
            .order_by('-total')[:10]
        )

        return Response({
            'period': period,
            'since': since.isoformat(),
            'summary': {
                'total_active_users': total_active,
                'total_xp_awarded': total_xp_awarded,
                'total_transactions': total_transactions,
                'total_badges_earned': total_badges,
                'avg_xp_per_user': round(total_xp_awarded / max(total_active, 1), 1),
            },
            'xp_distribution': distribution,
            'top_movers': top_movers,
            'xp_by_source': source_breakdown,
        })
