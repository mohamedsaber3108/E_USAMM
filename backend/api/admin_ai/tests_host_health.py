"""P09-S2-T11: host health block in the admin health response."""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIRequestFactory, force_authenticate

from api.admin_ai import host_health
from api.admin_ai.models import BackupRecord
from api.admin_ai.views_ops import AdminSystemHealthView
from api.core.models import SyntheticCheckRun

User = get_user_model()


class HostHealthTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_build_has_every_part(self):
        out = host_health.build()
        self.assertEqual(out['status'], 'enabled')
        for key in ('cpu', 'disk', 'slow_queries', 'tls', 'cron', 'backup_age'):
            self.assertIn('status', out[key])

    @override_settings(HOST_HEALTH_ENABLED='0')
    def test_kill_switch(self):
        self.assertEqual(host_health.build(), {'status': 'disabled'})

    def test_cpu_levels(self):
        with mock.patch('os.getloadavg', return_value=(3.0, 0, 0)), mock.patch('os.cpu_count', return_value=1):
            self.assertEqual(host_health.check_cpu()['status'], 'error')
        with mock.patch('os.getloadavg', return_value=(0.1, 0, 0)), mock.patch('os.cpu_count', return_value=4):
            self.assertEqual(host_health.check_cpu()['status'], 'ok')

    def test_disk_levels(self):
        usage = mock.Mock(total=100, used=85, free=15)
        with mock.patch('shutil.disk_usage', return_value=usage):
            self.assertEqual(host_health.check_disk()['status'], 'degraded')

    def test_tls_not_checked_without_host(self):
        self.assertEqual(host_health.check_tls(), {'status': 'not_checked'})

    @override_settings(TLS_CHECK_HOST='example.test')
    def test_tls_days_and_cache(self):
        with mock.patch.object(host_health, '_tls_days_left', return_value=10) as m:
            self.assertEqual(host_health.check_tls()['status'], 'degraded')
            host_health.check_tls()
        self.assertEqual(m.call_count, 1)

    @override_settings(TLS_CHECK_HOST='example.test')
    def test_tls_failure_hides_error_text(self):
        with mock.patch.object(host_health, '_tls_days_left', side_effect=OSError('secret-host-detail')):
            out = host_health.check_tls()
        self.assertEqual(out, {'status': 'error', 'detail': 'certificate check failed'})

    def test_cron_age(self):
        self.assertEqual(host_health.check_cron()['status'], 'not_checked')
        SyntheticCheckRun.objects.create(check_name='home', ok=True)
        self.assertEqual(host_health.check_cron()['status'], 'ok')
        with mock.patch('django.utils.timezone.now', return_value=timezone.now() + timedelta(hours=5)):
            self.assertEqual(host_health.check_cron()['status'], 'degraded')

    def test_backup_age(self):
        self.assertEqual(host_health.check_backup_age()['status'], 'not_checked')
        BackupRecord.objects.create(kind='backup', happened_at=timezone.now() - timedelta(days=10), ok=True)
        self.assertEqual(host_health.check_backup_age()['status'], 'error')
        BackupRecord.objects.create(kind='backup', happened_at=timezone.now(), ok=True)
        self.assertEqual(host_health.check_backup_age()['status'], 'ok')

    def test_slow_queries_not_checked_off_postgres(self):
        with mock.patch.object(host_health.connection, 'vendor', 'sqlite'):
            self.assertEqual(host_health.check_slow_queries(), {'status': 'not_checked'})

    def test_health_endpoint_has_host_and_overall_unchanged(self):
        staff = User.objects.create_user(email='s@t.com', password='pw12345!', is_staff=True)
        request = APIRequestFactory().get('/api/v1/admin/health/')
        force_authenticate(request, user=staff)
        with mock.patch.object(host_health, 'build', return_value={'status': 'enabled', 'cpu': {'status': 'error'}}):
            response = AdminSystemHealthView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['host']['cpu']['status'], 'error')
        self.assertNotEqual(response.data['status'], 'unhealthy')

    def test_endpoint_survives_host_failure(self):
        staff = User.objects.create_user(email='s2@t.com', password='pw12345!', is_staff=True)
        request = APIRequestFactory().get('/api/v1/admin/health/')
        force_authenticate(request, user=staff)
        with mock.patch.object(host_health, 'build', side_effect=RuntimeError('boom')):
            response = AdminSystemHealthView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['host']['detail'], 'host health unavailable')
