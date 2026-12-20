import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { adminApi } from '@/api/admin';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Loader2,
  Activity,
  Database,
  Server,
  Bot,
  AlertTriangle,
  CheckCircle2,
  XCircle,
} from 'lucide-react';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { fmtNumber } from '@/lib/formatAdmin';

// Shape of GET /admin/health/ (admin_ai AdminSystemHealthView). Every field may be missing.
interface Check {
  status?: string;
  detail?: string;
  latency_ms?: number;
  queued_jobs?: number;
  failed_jobs?: number;
  workers?: number;
}
interface HealthData {
  status?: string;
  timestamp?: string;
  database?: Check;
  cache?: Check;
  queue?: Check;
  ai_probe?: Check;
  model_gaps?: { status?: string; gaps?: Record<string, string[]> };
  synthetic?: { last_run_at?: string | null; failing?: string[]; detail?: string };
  host?: {
    status?: string;
    cpu?: Check & { load_1m?: number; cores?: number };
    disk?: Check & { used_percent?: number; free_gb?: number };
    slow_queries?: Check & { count?: number; running_over_seconds?: number };
    tls?: Check & { days_left?: number };
    cron?: Check & { minutes_since_last_run?: number };
    backup_age?: Check & { days_since_ok?: number | null };
  };
}

// The check timer runs every 5 minutes; six missed runs means it has stopped.
const SYNTHETIC_STALE_MINUTES = 30;

const GOOD = new Set(['healthy', 'connected', 'ok']);
const WARN = new Set(['degraded', 'never_run', 'not_checked']);

const BADGE = {
  good: 'bg-green-100 text-green-700 border-green-200',
  warn: 'bg-amber-100 text-amber-700 border-amber-200',
  bad: 'bg-red-100 text-red-700 border-red-200',
  unknown: 'bg-gray-100 text-gray-700 border-gray-200',
};

function level(status?: string): keyof typeof BADGE {
  if (!status) return 'unknown';
  if (GOOD.has(status)) return 'good';
  if (WARN.has(status)) return 'warn';
  return 'bad';
}

function StatusIcon({ status }: { status?: string }) {
  const l = level(status);
  if (l === 'good') return <CheckCircle2 className="w-5 h-5 text-green-500" />;
  if (l === 'bad') return <XCircle className="w-5 h-5 text-red-500" />;
  return <AlertTriangle className="w-5 h-5 text-amber-500" />;
}

const num = (v: unknown, lang?: string) =>
  typeof v === 'number' && Number.isFinite(v) ? fmtNumber(v, lang) : '-';

export default function AdminSystemHealth() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const lang = i18n.language;
  const pageDir = lang?.startsWith('ar') ? 'rtl' : 'ltr';
  const n = (v: number | null | undefined) => fmtNumber(v, lang);

  const { data: health, isLoading, refetch, isFetching } = useQuery<HealthData>({
    queryKey: ['admin-system-health'],
    queryFn: async () => {
      const res = await adminApi.systemHealth<HealthData>();
      return res.data;
    },
    enabled: !!isAdmin,
    refetchInterval: 30000,
    refetchIntervalInBackground: false, // no polling while the tab is hidden
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={3} />;

  if (!isAdmin) {
    navigate('/');
    return null;
  }

  const stateText = (status?: string) => {
    if (!status) return t('adminSystemHealth.unknown');
    const labels: Record<string, string> = {
      healthy: t('adminSystemHealth.state.healthy'),
      degraded: t('adminSystemHealth.state.degraded'),
      unhealthy: t('adminSystemHealth.state.unhealthy'),
      connected: t('adminSystemHealth.state.connected'),
      ok: t('adminSystemHealth.state.ok'),
      error: t('adminSystemHealth.state.error'),
      never_run: t('adminSystemHealth.state.never_run'),
      not_checked: t('adminSystemHealth.state.not_checked'),
      disabled: t('adminSystemHealth.state.disabled'),
      enabled: t('adminSystemHealth.state.enabled'),
    };
    return labels[status] ?? status;
  };

  const StatusBadge = ({ status }: { status?: string }) => (
    <Badge className={BADGE[level(status)]}>{stateText(status)}</Badge>
  );

  const latency = (c?: Check) =>
    typeof c?.latency_ms === 'number' && Number.isFinite(c.latency_ms) ? (
      <span className="text-sm text-gray-500 dark:text-gray-400"><bdi>{fmtNumber(c.latency_ms, lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 })}ms</bdi></span>
    ) : null;

  const when = health?.timestamp ? new Date(health.timestamp) : null;
  const whenText = when && !Number.isNaN(when.getTime()) ? when.toLocaleString(lang?.startsWith('ar') ? 'ar-EG' : 'en-US') : '';
  const queue = health?.queue;
  const gapStatus = health?.model_gaps?.status;
  const gapEntries =
    gapStatus === 'gaps' && health?.model_gaps?.gaps && typeof health.model_gaps.gaps === 'object'
      ? Object.entries(health.model_gaps.gaps).filter(([, models]) => Array.isArray(models))
      : [];

  const syn = health?.synthetic;
  const synFailing = Array.isArray(syn?.failing) ? syn.failing.filter((n) => typeof n === 'string') : [];
  const synRun = syn?.last_run_at ? new Date(syn.last_run_at) : null;
  const synRunValid = !!synRun && !Number.isNaN(synRun.getTime());
  const synStale = synRunValid && Date.now() - synRun.getTime() > SYNTHETIC_STALE_MINUTES * 60000;

  const host = health?.host;
  const hostRows: { key: string; label: string; check?: Check; value: string }[] = host
    ? [
        {
          key: 'cpu',
          label: t('adminSystemHealth.host.cpu'),
          check: host.cpu,
          value: typeof host.cpu?.load_1m === 'number'
            ? t('adminSystemHealth.host.cpuValue', { load: n(host.cpu.load_1m), cores: num(host.cpu.cores, lang) })
            : '',
        },
        {
          key: 'disk',
          label: t('adminSystemHealth.host.disk'),
          check: host.disk,
          value: typeof host.disk?.used_percent === 'number'
            ? t('adminSystemHealth.host.diskValue', { used: n(host.disk.used_percent), free: num(host.disk.free_gb, lang) })
            : '',
        },
        {
          key: 'slow_queries',
          label: t('adminSystemHealth.host.slowQueries'),
          check: host.slow_queries,
          value: typeof host.slow_queries?.count === 'number'
            ? t('adminSystemHealth.host.slowQueriesValue', {
                count: host.slow_queries.count,
                seconds: num(host.slow_queries.running_over_seconds, lang),
              })
            : '',
        },
        {
          key: 'tls',
          label: t('adminSystemHealth.host.tls'),
          check: host.tls,
          value: typeof host.tls?.days_left === 'number'
            ? t('adminSystemHealth.host.tlsValue', { days: n(host.tls.days_left) })
            : '',
        },
        {
          key: 'cron',
          label: t('adminSystemHealth.host.cron'),
          check: host.cron,
          value: typeof host.cron?.minutes_since_last_run === 'number'
            ? t('adminSystemHealth.host.cronValue', { minutes: n(host.cron.minutes_since_last_run) })
            : '',
        },
        {
          key: 'backup_age',
          label: t('adminSystemHealth.host.backupAge'),
          check: host.backup_age,
          value: typeof host.backup_age?.days_since_ok === 'number'
            ? t('adminSystemHealth.host.backupAgeValue', { days: n(host.backup_age.days_since_ok) })
            : '',
        },
      ]
    : [];

  return (
    <div className="container mx-auto px-4 py-8" dir={pageDir}>
      <SEO title={t('adminSystemHealth.title')} description={t('adminSystemHealth.description')} url="/admin/system-health" />

      <AdminPageHeader
        icon={Activity}
        iconColor="text-green-500"
        title={t('adminSystemHealth.title')}
        subtitle={t('adminSystemHealth.subtitle')}
        actions={
          <button
            onClick={() => refetch()}
            disabled={isFetching}
            className="px-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors flex items-center gap-2 disabled:opacity-50"
          >
            {isFetching ? <Loader2 className="w-4 h-4 animate-spin" /> : <Activity className="w-4 h-4" />}
            {t('adminSystemHealth.refresh')}
          </button>
        }
      />

      {isLoading ? (
        <div className="flex justify-center py-20">
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
        </div>
      ) : health && typeof health === 'object' ? (
        <div className="space-y-6">
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <StatusIcon status={health.status} />
                  <div>
                    <p className="font-semibold text-lg text-gray-900 dark:text-white">{t('adminSystemHealth.overall')}</p>
                    {whenText && <p className="text-sm text-gray-500 dark:text-gray-400">{whenText}</p>}
                  </div>
                </div>
                <StatusBadge status={health.status} />
              </div>
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-base flex items-center gap-2">
                  <Database className="w-5 h-5 text-blue-500" />
                  {t('adminSystemHealth.database')}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-between">
                  <StatusBadge status={health.database?.status} />
                  {latency(health.database)}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-base flex items-center gap-2">
                  <Server className="w-5 h-5 text-purple-500" />
                  {t('adminSystemHealth.cache')}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-between">
                  <StatusBadge status={health.cache?.status} />
                  {latency(health.cache)}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-base flex items-center gap-2">
                  <Activity className="w-5 h-5 text-green-500" />
                  {t('adminSystemHealth.queue')}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  <StatusBadge status={queue?.status} />
                  <div className="grid grid-cols-3 gap-2 text-center text-xs">
                    <div>
                      <p className="text-gray-500 dark:text-gray-400">{t('adminSystemHealth.queued')}</p>
                      <p className="font-semibold text-gray-900 dark:text-white">{num(queue?.queued_jobs, lang)}</p>
                    </div>
                    <div>
                      <p className="text-gray-500 dark:text-gray-400">{t('adminSystemHealth.failed')}</p>
                      <p className={`font-semibold ${(queue?.failed_jobs ?? 0) > 0 ? 'text-red-600' : 'text-gray-900 dark:text-white'}`}>
                        {num(queue?.failed_jobs, lang)}
                      </p>
                    </div>
                    <div>
                      <p className="text-gray-500 dark:text-gray-400">{t('adminSystemHealth.workers')}</p>
                      <p className="font-semibold text-gray-900 dark:text-white">{num(queue?.workers, lang)}</p>
                    </div>
                  </div>
                  {queue?.workers === 0 && (
                    <p role="alert" data-testid="workers-zero" className="text-xs text-red-600">
                      {t('adminSystemHealth.workersZero')}
                    </p>
                  )}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-base flex items-center gap-2">
                  <Bot className="w-5 h-5 text-pink-500" />
                  {t('adminSystemHealth.ai')}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-between">
                  <StatusBadge status={health.ai_probe?.status} />
                  {latency(health.ai_probe)}
                </div>
              </CardContent>
            </Card>
          </div>

          <Card data-testid="synthetic-card">
            <CardHeader className="pb-3">
              <CardTitle className="text-base flex items-center gap-2">
                <Activity className="w-5 h-5 text-teal-500" />
                {t('adminSystemHealth.synthetic.title')}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              {syn?.detail ? (
                <p className="text-amber-700">{t('adminSystemHealth.synthetic.unavailable')}</p>
              ) : !synRunValid ? (
                <p className="text-gray-500 dark:text-gray-400">{t('adminSystemHealth.synthetic.neverRun')}</p>
              ) : (
                <>
                  <p className="text-gray-700 dark:text-gray-300">
                    {t('adminSystemHealth.synthetic.lastRun', { time: synRun.toLocaleString(lang?.startsWith('ar') ? 'ar-EG' : 'en-US') })}
                  </p>
                  {synStale && (
                    <p role="alert" data-testid="synthetic-stale" className="text-amber-700">
                      {t('adminSystemHealth.synthetic.stale', { minutes: SYNTHETIC_STALE_MINUTES })}
                    </p>
                  )}
                  {synFailing.length === 0 ? (
                    <p className="text-green-700">{t('adminSystemHealth.synthetic.allOk')}</p>
                  ) : (
                    <div role="alert" data-testid="synthetic-failing" className="space-y-1">
                      <p className="font-semibold text-red-700">
                        {t('adminSystemHealth.synthetic.failing', { count: synFailing.length })}
                      </p>
                      <ul className="list-disc ps-5">
                        {synFailing.map((name) => (
                          <li key={name} className="text-gray-900 dark:text-white">
                            <bdi dir="ltr">{name}</bdi>
                          </li>
                        ))}
                      </ul>
                      <p className="text-gray-700 dark:text-gray-300">{t('adminSystemHealth.synthetic.failingHelp')}</p>
                    </div>
                  )}
                </>
              )}
              <p className="text-xs text-gray-500 dark:text-gray-400">{t('adminSystemHealth.synthetic.info')}</p>
            </CardContent>
          </Card>

          {host && (
            <Card data-testid="host-health-card">
              <CardHeader className="pb-3">
                <CardTitle className="text-base flex items-center gap-2">
                  <Server className="w-5 h-5 text-slate-500" />
                  {t('adminSystemHealth.host.title')}
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm">
                {host.status === 'disabled' ? (
                  <p className="text-gray-500 dark:text-gray-400">{t('adminSystemHealth.host.disabledText')}</p>
                ) : (
                  <ul className="space-y-2">
                    {hostRows.map((row) => (
                      <li key={row.key} className="flex items-center justify-between gap-3" data-testid={`host-${row.key}`}>
                        <span className="text-gray-900 dark:text-white">{row.label}</span>
                        <span className="flex items-center gap-2">
                          {row.value && <span className="text-gray-500 dark:text-gray-400">{row.value}</span>}
                          <StatusBadge status={row.check?.status} />
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
                <p className="text-xs text-gray-500 dark:text-gray-400">{t('adminSystemHealth.host.info')}</p>
              </CardContent>
            </Card>
          )}

          <Card data-testid="model-gaps-card">
            <CardHeader className="pb-3">
              <CardTitle className="text-base flex items-center gap-2">
                <Bot className="w-5 h-5 text-amber-500" />
                {t('adminSystemHealth.modelGaps.title')}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              {gapStatus === 'ok' && (
                <p className="text-gray-700 dark:text-gray-300">{t('adminSystemHealth.modelGaps.none')}</p>
              )}
              {gapStatus === 'gaps' && (
                <>
                  <p className="text-gray-700 dark:text-gray-300">{t('adminSystemHealth.modelGaps.found')}</p>
                  <ul className="space-y-1">
                    {gapEntries.map(([task, models]) => (
                      <li key={task} className="text-gray-900 dark:text-white">
                        <bdi dir="ltr" className="font-semibold">{task}</bdi>
                        {': '}
                        <bdi dir="ltr">{models.join(', ')}</bdi>
                      </li>
                    ))}
                  </ul>
                </>
              )}
              {gapStatus !== 'ok' && gapStatus !== 'gaps' && (
                <p className="text-gray-500 dark:text-gray-400">{t('adminSystemHealth.modelGaps.notChecked')}</p>
              )}
              <p className="text-xs text-gray-500 dark:text-gray-400">{t('adminSystemHealth.modelGaps.info')}</p>
            </CardContent>
          </Card>
        </div>
      ) : (
        <Card>
          <CardContent className="py-16 text-center">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" />
            <p className="text-gray-500 dark:text-gray-400">{t('adminSystemHealth.loadFailed')}</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
