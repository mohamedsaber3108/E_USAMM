import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { adminApi, type LaunchStateResponse } from '@/api/admin';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

/** P18-S2-T29. Super admin only: launch settings with PASS or FAIL. Names and states, never secret values. */
export default function LaunchStateCard() {
  const { t } = useTranslation();
  const { data, isLoading, isError } = useQuery<LaunchStateResponse>({
    queryKey: ['admin-launch-state'],
    queryFn: async () => (await adminApi.launchState.get()).data,
  });

  return (
    <Card className="mb-6" data-testid="launch-state-card">
      <CardHeader className="pb-3">
        <CardTitle className="text-lg text-start">{t('adminLaunchState.title')}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 text-sm text-start">
        {isLoading ? (
          <p role="status">{t('adminLaunchState.loading')}</p>
        ) : isError || !data ? (
          <p role="alert" className="text-red-600">{t('adminLaunchState.loadFailed')}</p>
        ) : (
          <>
            <p>{t('adminLaunchState.summary', { passed: data.passed, total: data.total })}</p>
            <ul className="divide-y divide-gray-200 dark:divide-gray-700">
              {data.flags.map((row) => (
                <li key={row.name} data-testid={`launch-${row.name}`} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <bdi dir="ltr" className="font-mono text-xs">{row.name}</bdi>
                  <span className="text-xs text-gray-600 dark:text-gray-300">
                    {t('adminLaunchState.now')}: <bdi>{row.state}</bdi> · {t('adminLaunchState.target')}: <bdi>{row.target}</bdi>
                  </span>
                  {row.owner_action && !row.ok ? (
                    <span className="text-xs text-amber-700 dark:text-amber-300" data-testid={`launch-oa-${row.name}`}>
                      {t('adminLaunchState.ownerAction')}: <bdi dir="ltr">{row.owner_action}</bdi>
                    </span>
                  ) : null}
                  {row.last_change ? (
                    <span className="text-xs text-gray-500 dark:text-gray-400">
                      {t('adminLaunchState.lastChange')}: <bdi dir="ltr">{row.last_change.slice(0, 10)}</bdi>
                    </span>
                  ) : null}
                  <Badge
                    className={
                      row.ok
                        ? 'bg-green-100 text-green-700 border-green-200 dark:bg-green-900/30 dark:text-green-300'
                        : 'bg-red-100 text-red-700 border-red-200 dark:bg-red-900/30 dark:text-red-300'
                    }
                  >
                    {row.ok ? t('adminLaunchState.pass') : t('adminLaunchState.fail')}
                  </Badge>
                </li>
              ))}
            </ul>
            <p className="text-xs text-gray-500 dark:text-gray-400">{t('adminLaunchState.note')}</p>
          </>
        )}
      </CardContent>
    </Card>
  );
}
