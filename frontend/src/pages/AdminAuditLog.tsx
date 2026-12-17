import { useQuery } from '@tanstack/react-query';
import { Navigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton, AdminEmptyState } from '@/components/admin/AdminShared';
import SEO from '@/components/SEO';
import { fmtNumber } from '@/lib/formatAdmin';
import client from '@/api/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Loader2, FileText, ChevronLeft, ChevronRight, AlertTriangle } from 'lucide-react';

interface AuditEntry {
  id: number;
  user_email: string;
  user_name: string;
  action: string;
  model_name: string;
  object_id: string;
  object_repr: string;
  changes: Record<string, unknown>;
  ip_address: string;
  created_at: string;
}

interface AuditResponse {
  results: AuditEntry[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// URL name -> API name. Kept in the URL so a filtered view can be shared and survives reload.
const FILTERS = { actor: 'actor', action: 'action', model: 'model', from: 'date_from', to: 'date_to', q: 'search' } as const;
type FilterKey = keyof typeof FILTERS;
const ACTIONS = ['create', 'update', 'delete', 'bulk_action'];
const PAGE_SIZE = 20;

const ACTION_COLORS: Record<string, string> = {
  create: 'bg-green-100 text-green-700 border-green-200',
  update: 'bg-blue-100 text-blue-700 border-blue-200',
  delete: 'bg-red-100 text-red-700 border-red-200',
  bulk_action: 'bg-amber-100 text-amber-800 border-amber-200',
};

export default function AdminAuditLog() {
  const { t, i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const lang = i18n.language?.startsWith('ar') ? 'ar-EG' : 'en-US';
  const [params, setParams] = useSearchParams();

  const values = Object.fromEntries(
    (Object.keys(FILTERS) as FilterKey[]).map((k) => [k, params.get(k) ?? '']),
  ) as Record<FilterKey, string>;
  const page = Math.max(1, parseInt(params.get('page') ?? '1', 10) || 1);
  const hasFilters = (Object.keys(FILTERS) as FilterKey[]).some((k) => values[k]);

  // shortcut: one request per keystroke in the text boxes, no debounce. Add one if the log gets large.
  const setFilter = (key: FilterKey, value: string) =>
    setParams(
      (prev) => {
        const next = new URLSearchParams(prev);
        if (value) next.set(key, value);
        else next.delete(key);
        next.delete('page');
        return next;
      },
      { replace: true },
    );

  const setPage = (n: number) =>
    setParams((prev) => {
      const next = new URLSearchParams(prev);
      next.set('page', String(n));
      return next;
    });

  const { data, isLoading, isError, error, refetch } = useQuery<AuditResponse>({
    queryKey: ['admin-audit-log', page, values],
    queryFn: async () => {
      const qs = new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE) });
      (Object.keys(FILTERS) as FilterKey[]).forEach((k) => {
        const v = values[k].trim();
        if (v) qs.set(FILTERS[k], v);
      });
      const res = await client.get<AuditResponse>(`/admin/audit-log/?${qs}`);
      return res.data;
    },
    enabled: isAdmin,
    retry: false,
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={0} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const badFilter = (error as { response?: { status?: number } } | null)?.response?.status === 400;
  // Browser time zone, as before AR9d.
  const fmt = (iso: string) =>
    new Date(iso).toLocaleString(lang, { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  // Static map: no run-time t() key. An unknown action shows raw.
  const actionLabel = (a: string) => {
    if (a === 'create') return t('adminAudit.actions.create');
    if (a === 'update') return t('adminAudit.actions.update');
    if (a === 'delete') return t('adminAudit.actions.delete');
    if (a === 'bulk_action') return t('adminAudit.actions.bulk_action');
    return <bdi>{a}</bdi>;
  };
  const field = 'flex flex-col gap-1 text-xs font-medium text-gray-600 dark:text-gray-300';

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('adminAudit.title')} description={t('adminAudit.seoDescription')} url="/admin/audit-log" />
      <AdminPageHeader icon={FileText} iconColor="text-indigo-500" title={t('adminAudit.title')} subtitle={t('adminAudit.subtitle')} />

      <Card className="mb-6">
        <CardContent className="pt-6">
          <form role="search" aria-label={t('adminAudit.filters')} onSubmit={(e) => e.preventDefault()}
            className="grid grid-cols-1 gap-3 md:grid-cols-3 lg:grid-cols-6">
            <label className={field}>
              {t('adminAudit.actor')}
              <Input value={values.actor} placeholder={t('adminAudit.actorHint')} onChange={(e) => setFilter('actor', e.target.value)} />
            </label>
            <label className={field}>
              {t('adminAudit.action')}
              <Input list="audit-actions" value={values.action} onChange={(e) => setFilter('action', e.target.value)} />
              <datalist id="audit-actions">{ACTIONS.map((a) => <option key={a} value={a} />)}</datalist>
            </label>
            <label className={field}>
              {t('adminAudit.model')}
              <Input value={values.model} onChange={(e) => setFilter('model', e.target.value)} />
            </label>
            <label className={field}>
              {t('adminAudit.from')}
              <Input type="date" dir="ltr" value={values.from} onChange={(e) => setFilter('from', e.target.value)} />
            </label>
            <label className={field}>
              {t('adminAudit.to')}
              <Input type="date" dir="ltr" value={values.to} onChange={(e) => setFilter('to', e.target.value)} />
            </label>
            <label className={field}>
              {t('adminAudit.search')}
              <Input value={values.q} onChange={(e) => setFilter('q', e.target.value)} />
            </label>
          </form>
          <button type="button" disabled={!hasFilters} onClick={() => setParams(new URLSearchParams(), { replace: true })}
            className="mt-3 text-sm text-indigo-600 underline disabled:text-gray-400 disabled:no-underline">
            {t('adminAudit.clear')}
          </button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            <span>{t('adminAudit.tableTitle')}</span>
            {data && <span className="text-sm font-normal text-gray-500 dark:text-gray-400">{t('adminAudit.total', { total: fmtNumber(data.total, i18n.language, { useGrouping: false }) })}</span>}
          </CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-gray-400" /></div>
          ) : isError ? (
            <div role="alert" className="flex flex-col items-center gap-3 py-12 text-center text-red-700">
              <AlertTriangle className="h-6 w-6" />
              <p>{badFilter ? t('adminAudit.badFilter') : t('adminAudit.error')}</p>
              <button type="button" onClick={() => refetch()} className="text-sm underline">{t('adminAudit.retry')}</button>
            </div>
          ) : !data || data.results.length === 0 ? (
            <AdminEmptyState icon={FileText} message={t('adminAudit.empty')} />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-gray-200 dark:border-gray-700">
                      {(['time', 'user', 'action', 'model', 'object', 'ip'] as const).map((c) => (
                        <th key={c} className="px-2 py-3 text-start font-medium text-gray-500 dark:text-gray-400">{t(`adminAudit.columns.${c}`)}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {data.results.map((e) => (
                      <tr key={e.id} className="border-b border-gray-100 hover:bg-gray-50 dark:border-gray-800 dark:hover:bg-gray-800/50">
                        <td className="whitespace-nowrap px-2 py-3 text-gray-500 dark:text-gray-400"><bdi>{fmt(e.created_at)}</bdi></td>
                        <td className="px-2 py-3 text-xs">
                          <p className="font-medium text-gray-900 dark:text-white"><bdi>{e.user_name || e.user_email || '—'}</bdi></p>
                          {e.user_name && <p className="text-gray-400"><bdi>{e.user_email}</bdi></p>}
                        </td>
                        <td className="px-2 py-3"><Badge className={`text-xs ${ACTION_COLORS[e.action] || 'bg-gray-100 text-gray-700'}`}>{actionLabel(e.action)}</Badge></td>
                        <td className="px-2 py-3 text-xs text-gray-600 dark:text-gray-300"><bdi>{e.model_name}</bdi></td>
                        <td className="px-2 py-3 text-xs text-gray-700 dark:text-gray-300"><p className="max-w-48 truncate" title={e.object_repr}><bdi>{e.object_repr}</bdi></p></td>
                        <td className="px-2 py-3 font-mono text-xs text-gray-400" dir="ltr">{e.ip_address || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {data.total_pages > 1 && (
                <div className="mt-4 flex items-center justify-between border-t border-gray-200 pt-4 dark:border-gray-700">
                  <p className="text-sm text-gray-500 dark:text-gray-400">{t('adminAudit.pageOf', { page: fmtNumber(data.page, i18n.language, { useGrouping: false }), pages: fmtNumber(data.total_pages, i18n.language, { useGrouping: false }) })}</p>
                  <div className="flex gap-2">
                    <button type="button" aria-label={t('adminAudit.prev')} onClick={() => setPage(page - 1)} disabled={page <= 1}
                      className="rounded-md p-2 transition-colors hover:bg-gray-100 disabled:opacity-30 dark:hover:bg-gray-700">
                      <ChevronLeft className="h-4 w-4 rtl:rotate-180" />
                    </button>
                    <button type="button" aria-label={t('adminAudit.next')} onClick={() => setPage(page + 1)} disabled={page >= data.total_pages}
                      className="rounded-md p-2 transition-colors hover:bg-gray-100 disabled:opacity-30 dark:hover:bg-gray-700">
                      <ChevronRight className="h-4 w-4 rtl:rotate-180" />
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
