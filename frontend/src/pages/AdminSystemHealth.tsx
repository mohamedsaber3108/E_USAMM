import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Loader2,
  Activity,
  Database,
  Server,
  AlertTriangle,
  CheckCircle2,
  XCircle,
} from 'lucide-react';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';

interface HealthData {
  status: string;
  checks: {
    database: { status: string; latency_ms?: number };
    cache: { status: string; latency_ms?: number };
    queue: {
      status: string;
      queued_jobs: number;
      failed_jobs: number;
      workers: number;
    };
  };
  timestamp: string;
}

const STATUS_ICON = {
  healthy: <CheckCircle2 className="w-5 h-5 text-green-500" />,
  degraded: <AlertTriangle className="w-5 h-5 text-amber-500" />,
  unhealthy: <XCircle className="w-5 h-5 text-red-500" />,
};

const STATUS_BADGE = {
  healthy: 'bg-green-100 text-green-700 border-green-200',
  degraded: 'bg-amber-100 text-amber-700 border-amber-200',
  unhealthy: 'bg-red-100 text-red-700 border-red-200',
};

function getStatusIcon(status: string) {
  return STATUS_ICON[status as keyof typeof STATUS_ICON] || STATUS_ICON.unhealthy;
}

function getStatusBadge(status: string) {
  return STATUS_BADGE[status as keyof typeof STATUS_BADGE] || STATUS_BADGE.unhealthy;
}

export default function AdminSystemHealth() {
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const isAr = i18n.language === 'ar';

  const { data: health, isLoading, refetch, isFetching } = useQuery<HealthData>({
    queryKey: ['admin-system-health'],
    queryFn: async () => {
      const res = await client.get<HealthData>('/admin/health/');
      return res.data;
    },
    enabled: !!isAdmin,
    refetchInterval: 30000,
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={3} />;

  if (!isAdmin) {
    navigate('/');
    return null;
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title={isAr ? 'صحة النظام' : 'System Health'}
        description={isAr ? 'مراقبة صحة النظام' : 'Monitor system health'}
        url="/admin/system-health"
      />

      <AdminPageHeader
        icon={Activity}
        iconColor="text-green-500"
        title={isAr ? 'صحة النظام' : 'System Health'}
        subtitle={isAr ? 'مراقبة حالة قاعدة البيانات والتخزين المؤقت وقائمة المهام' : 'Monitor database, cache, and job queue status'}
        actions={
          <button
            onClick={() => refetch()}
            disabled={isFetching}
            className="px-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors flex items-center gap-2 disabled:opacity-50"
          >
            {isFetching ? <Loader2 className="w-4 h-4 animate-spin" /> : <Activity className="w-4 h-4" />}
            {isAr ? 'تحديث' : 'Refresh'}
          </button>
        }
      />

      {isLoading ? (
        <div className="flex justify-center py-20">
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
        </div>
      ) : health ? (
        <div className="space-y-6">
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    {getStatusIcon(health.status)}
                    <div>
                      <p className="font-semibold text-lg text-gray-900 dark:text-white">
                        {isAr ? 'الحالة العامة' : 'Overall Status'}
                      </p>
                      <p className="text-sm text-gray-500 dark:text-gray-400">
                        {new Date(health.timestamp).toLocaleString(isAr ? 'ar-EG' : 'en-US')}
                      </p>
                    </div>
                  </div>
                  <Badge className={getStatusBadge(health.status)}>
                    {health.status.toUpperCase()}
                  </Badge>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Database className="w-5 h-5 text-blue-500" />
                    {isAr ? 'قاعدة البيانات' : 'Database'}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center justify-between">
                    <Badge className={getStatusBadge(health.checks.database.status)}>
                      {health.checks.database.status}
                    </Badge>
                    {health.checks.database.latency_ms !== undefined && (
                      <span className="text-sm text-gray-500 dark:text-gray-400">
                        {health.checks.database.latency_ms.toFixed(1)}ms
                      </span>
                    )}
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}>
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Server className="w-5 h-5 text-purple-500" />
                    {isAr ? 'التخزين المؤقت (Redis)' : 'Cache (Redis)'}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center justify-between">
                    <Badge className={getStatusBadge(health.checks.cache.status)}>
                      {health.checks.cache.status}
                    </Badge>
                    {health.checks.cache.latency_ms !== undefined && (
                      <span className="text-sm text-gray-500 dark:text-gray-400">
                        {health.checks.cache.latency_ms.toFixed(1)}ms
                      </span>
                    )}
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}>
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Activity className="w-5 h-5 text-green-500" />
                    {isAr ? 'قائمة المهام (RQ)' : 'Job Queue (RQ)'}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <Badge className={getStatusBadge(health.checks.queue.status)}>
                        {health.checks.queue.status}
                      </Badge>
                    </div>
                    <div className="grid grid-cols-3 gap-2 text-center text-xs">
                      <div>
                        <p className="text-gray-500 dark:text-gray-400">{isAr ? 'في الانتظار' : 'Queued'}</p>
                        <p className="font-semibold text-gray-900 dark:text-white">{health.checks.queue.queued_jobs}</p>
                      </div>
                      <div>
                        <p className="text-gray-500 dark:text-gray-400">{isAr ? 'فاشلة' : 'Failed'}</p>
                        <p className={`font-semibold ${health.checks.queue.failed_jobs > 0 ? 'text-red-600' : 'text-gray-900 dark:text-white'}`}>
                          {health.checks.queue.failed_jobs}
                        </p>
                      </div>
                      <div>
                        <p className="text-gray-500 dark:text-gray-400">{isAr ? 'عمال' : 'Workers'}</p>
                        <p className="font-semibold text-gray-900 dark:text-white">{health.checks.queue.workers}</p>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          </div>
        </div>
      ) : (
        <Card>
          <CardContent className="py-16 text-center">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" />
            <p className="text-gray-500 dark:text-gray-400">
              {isAr ? 'تعذر تحميل بيانات صحة النظام' : 'Failed to load system health data'}
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
