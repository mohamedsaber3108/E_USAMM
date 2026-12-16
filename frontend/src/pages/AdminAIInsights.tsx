import { useQuery } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { aiInsightsApi, type CourseHealthRow } from '@/api';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Loader2, SearchCheck } from 'lucide-react';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';

const noteClass = 'text-sm text-gray-600 dark:text-gray-300 text-start';

function Spinner({ label }: { label: string }) {
  return (
    <div className="flex justify-center py-8" role="status" aria-label={label}>
      <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
    </div>
  );
}

function SearchSection() {
  const { t } = useTranslation();
  const { data, isLoading, isError } = useQuery({
    queryKey: ['ai-insights-search'],
    queryFn: async () => (await aiInsightsApi.searchQueries()).data,
  });
  return (
    <section aria-labelledby="aii-search" className="space-y-3">
      <h2 id="aii-search" className="text-lg font-semibold text-start">{t('adminAIInsights.searchTitle')}</h2>
      {isLoading ? (
        <Spinner label={t('adminAIInsights.loading')} />
      ) : isError || !data ? (
        <p role="alert" className="text-sm text-red-600 text-start">{t('adminAIInsights.loadFailed')}</p>
      ) : (
        <>
          {!data.enabled && <p role="note" className={noteClass}>{t('adminAIInsights.searchOff')}</p>}
          {data.results.length === 0 ? (
            <p className={noteClass}>{t('adminAIInsights.searchEmpty')}</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr>
                  <th scope="col" className="text-start py-2">{t('adminAIInsights.query')}</th>
                  <th scope="col" className="text-end py-2">{t('adminAIInsights.count')}</th>
                </tr>
              </thead>
              <tbody>
                {data.results.map((r) => (
                  <tr key={r.query} className="border-t border-gray-200 dark:border-gray-700">
                    <td className="py-2 text-start">{r.query}</td>
                    <td className="py-2 text-end" dir="ltr">{r.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </section>
  );
}

function HealthCard({ row, ar }: { row: CourseHealthRow; ar: boolean }) {
  const { t } = useTranslation();
  return (
    <Card>
      <CardContent className="p-4 space-y-2">
        <p className="font-medium text-start">{ar && row.title_ar ? row.title_ar : row.title}</p>
        <div className="flex flex-wrap gap-2">
          {row.issues.map((i) => (
            <Badge key={i} variant="secondary">{t(`adminAIInsights.issue.${i}`)}</Badge>
          ))}
          {row.doer_low && <Badge variant="secondary">{t('p27Doer.low')}</Badge>}
        </div>
        {row.doer_ratio != null && (
          <p className="text-sm text-gray-600 dark:text-gray-300 text-start" data-testid="p27-doer-ratio">
            {t('p27Doer.ratio', { percent: Math.round(row.doer_ratio * 100) })}
            {!!row.doer_self_reported_n && ` (${t('p27Doer.selfReported', { count: row.doer_self_reported_n })})`}
          </p>
        )}
        <ul className="text-sm text-gray-600 dark:text-gray-300 text-start">
          {row.issues.includes('stale') && <li>{t('adminAIInsights.staleDays', { days: row.stale_days })}</li>}
          {row.issues.includes('weak_completion') && (
            <li>{t('adminAIInsights.enrolledCompleted', { completed: row.completed, enrolled: row.enrolled })}</li>
          )}
          {row.issues.includes('bad_questions') && (
            <li>{t('adminAIInsights.badCards', { ids: row.bad_card_ids.join(', ') })}</li>
          )}
        </ul>
      </CardContent>
    </Card>
  );
}

function HealthSection({ ar }: { ar: boolean }) {
  const { t } = useTranslation();
  const { data, isLoading, isError } = useQuery({
    queryKey: ['ai-insights-health'],
    queryFn: async () => (await aiInsightsApi.courseHealth()).data,
  });
  return (
    <section aria-labelledby="aii-health" className="space-y-3">
      <h2 id="aii-health" className="text-lg font-semibold text-start">{t('adminAIInsights.healthTitle')}</h2>
      {isLoading ? (
        <Spinner label={t('adminAIInsights.loading')} />
      ) : isError || !data ? (
        <p role="alert" className="text-sm text-red-600 text-start">{t('adminAIInsights.loadFailed')}</p>
      ) : (
        <>
          {!data.enabled && <p role="note" className={noteClass}>{t('adminAIInsights.healthOff')}</p>}
          {data.results.length === 0 ? (
            <p className={noteClass}>{t('adminAIInsights.healthEmpty')}</p>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              {data.results.map((r) => (
                <HealthCard key={r.course_id} row={r} ar={ar} />
              ))}
            </div>
          )}
        </>
      )}
    </section>
  );
}

export default function AdminAIInsights() {
  const { t, i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();

  if (authLoading) return <AdminLoadingSkeleton statCards={2} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const ar = !!i18n.language?.startsWith('ar');

  return (
    <div className="container mx-auto px-4 py-8 space-y-8" dir={ar ? 'rtl' : 'ltr'} data-testid="aii-root">
      <SEO title={t('adminAIInsights.title')} description={t('adminAIInsights.subtitle')} url="/admin/ai-control/insights" />
      <AdminPageHeader
        icon={SearchCheck}
        iconColor="text-indigo-600"
        title={t('adminAIInsights.title')}
        subtitle={t('adminAIInsights.subtitle')}
      />
      <SearchSection />
      <HealthSection ar={ar} />
    </div>
  );
}
