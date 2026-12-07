"""P09-S2-T11: host health numbers for the Super Admin System Health page.

CPU load, disk, slow queries, TLS expiry, cron (newest synthetic run) and backup age.
Read only. Informational: none of this changes the overall health status.
Kill switch: HOST_HEALTH_ENABLED=0 (env or setting) turns every check off.
Output holds numbers and state words only: no host names, paths, SQL text or errors.
"""
import logging
import os
import shutil
import socket
import ssl
from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.utils import timezone

logger = logging.getLogger(__name__)

TLS_CACHE_KEY = 'admin_health_tls'
TLS_CACHE_SECONDS = 3600
SLOW_QUERY_SECONDS = 5


def enabled():
    flag = getattr(settings, 'HOST_HEALTH_ENABLED', None)
    if flag is None:
        flag = os.environ.get('HOST_HEALTH_ENABLED', '1')
    return str(flag).strip().lower() not in ('0', 'false', 'no', 'off')


def _by_threshold(value, warn, bad):
    return 'error' if value >= bad else 'degraded' if value >= warn else 'ok'


def check_cpu():
    try:
        load1 = os.getloadavg()[0]
        cores = os.cpu_count() or 1
    except (OSError, AttributeError):
        return {'status': 'not_checked'}
    per_core = load1 / cores
    return {'status': _by_threshold(per_core, 1.0, 2.0), 'load_1m': round(load1, 2), 'cores': cores}


def check_disk():
    try:
        usage = shutil.disk_usage(settings.BASE_DIR)
    except OSError:
        return {'status': 'not_checked'}
    used_pct = round(usage.used * 100 / usage.total, 1) if usage.total else 0
    return {'status': _by_threshold(used_pct, 80, 90), 'used_percent': used_pct,
            'free_gb': round(usage.free / 1024 ** 3, 1)}


def check_slow_queries():
    """Count of queries running longer than SLOW_QUERY_SECONDS (PostgreSQL only)."""
    if connection.vendor != 'postgresql':
        return {'status': 'not_checked'}
    try:
        with connection.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM pg_stat_activity WHERE state = 'active' AND pid <> pg_backend_pid() "
                "AND datname = current_database() AND now() - query_start > make_interval(secs => %s)",
                [SLOW_QUERY_SECONDS],
            )
            count = cur.fetchone()[0]
    except Exception:
        logger.warning('host health: slow query check failed', exc_info=True)
        return {'status': 'not_checked'}
    return {'status': 'ok' if count == 0 else 'degraded', 'running_over_seconds': SLOW_QUERY_SECONDS, 'count': count}


def _tls_days_left(host):
    ctx = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=3) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as tls:
            not_after = tls.getpeercert()['notAfter']
    expiry = datetime.fromtimestamp(ssl.cert_time_to_seconds(not_after), tz=dt_timezone.utc)
    return (expiry - timezone.now()).days


def check_tls():
    """Days until the site certificate expires. Runs only when TLS_CHECK_HOST is set. Cached one hour."""
    host = (getattr(settings, 'TLS_CHECK_HOST', '') or os.environ.get('TLS_CHECK_HOST', '')).strip()
    if not host:
        return {'status': 'not_checked'}
    cached = cache.get(TLS_CACHE_KEY)
    if cached is not None:
        return cached
    try:
        days = _tls_days_left(host)
        result = {'status': 'error' if days < 7 else 'degraded' if days < 21 else 'ok', 'days_left': days}
    except Exception:
        logger.warning('host health: TLS check failed', exc_info=True)
        result = {'status': 'error', 'detail': 'certificate check failed'}
    try:
        cache.set(TLS_CACHE_KEY, result, TLS_CACHE_SECONDS)
    except Exception:
        logger.warning('host health: TLS cache write failed', exc_info=True)
    return result


def check_cron():
    """Scheduled jobs ran lately: age of the newest synthetic check run."""
    try:
        from .views_synthetic import synthetic_summary
        last, _, _ = synthetic_summary()
    except Exception:
        logger.warning('host health: cron check failed', exc_info=True)
        return {'status': 'not_checked'}
    if last is None:
        return {'status': 'not_checked', 'detail': 'no synthetic run yet'}
    max_minutes = getattr(settings, 'SYNTHETIC_MAX_AGE_MINUTES', 90)
    age = int((timezone.now() - last).total_seconds() // 60)
    return {'status': 'ok' if age <= max_minutes else 'degraded', 'minutes_since_last_run': age,
            'max_minutes': max_minutes}


def check_backup_age():
    try:
        from .views_ops import AdminBackupStatusView
        s = AdminBackupStatusView._summary('backup', getattr(settings, 'BACKUP_MAX_AGE_DAYS', 2))
    except Exception:
        logger.warning('host health: backup age check failed', exc_info=True)
        return {'status': 'not_checked'}
    status = {'ok': 'ok', 'never': 'not_checked', 'stale': 'error', 'last_failed': 'degraded'}.get(s['state'], 'not_checked')
    return {'status': status, 'days_since_ok': s['days_since_ok'], 'max_age_days': s['max_age_days']}


def build():
    if not enabled():
        return {'status': 'disabled'}
    return {
        'status': 'enabled',
        'cpu': check_cpu(),
        'disk': check_disk(),
        'slow_queries': check_slow_queries(),
        'tls': check_tls(),
        'cron': check_cron(),
        'backup_age': check_backup_age(),
    }
