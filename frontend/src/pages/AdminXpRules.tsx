import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { adminApi, type XpRule, type XpRulesResponse } from '@/api/admin';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Loader2, Zap, AlertTriangle, TriangleAlert } from 'lucide-react';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';

const REASON_MAX = 200;

function detailOf(err: unknown): string | undefined {
  const d = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
  return typeof d === 'string' ? d : undefined;
}

export default function AdminXpRules() {
  const { t, i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState<number | null>(null);
  const [xp, setXp] = useState('');
  const [active, setActive] = useState(true);
  const [reason, setReason] = useState('');
  const [problem, setProblem] = useState('');
  const [errorText, setErrorText] = useState('');
  const [savedId, setSavedId] = useState<number | null>(null);

  const { data, isLoading, isError, refetch, isFetching } = useQuery<XpRulesResponse>({
    queryKey: ['admin-xp-rules'],
    queryFn: async () => (await adminApi.xpRules.list()).data,
    enabled: !!isAdmin,
  });

  const save = useMutation({
    mutationFn: (v: { id: number; xp: number; active: boolean; reason: string }) =>
      adminApi.xpRules.update(v.id, { xp: v.xp, active: v.active, reason: v.reason }),
    onSuccess: (_res, v) => {
      setSavedId(v.id);
      setEditing(null);
      queryClient.invalidateQueries({ queryKey: ['admin-xp-rules'] });
    },
    onError: (err) => setErrorText(detailOf(err) || t('adminXpRules.saveError')),
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={3} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const min = data?.min ?? 0;
  const max = data?.max ?? 1000;
  const rows: XpRule[] = data?.results ?? [];
  const fmt = (iso: string) => new Date(iso).toLocaleString(i18n.language?.startsWith('ar') ? 'ar-EG' : 'en-US');
  const inputClass =
    'w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm text-start';

  const startEdit = (r: XpRule) => {
    setEditing(r.id);
    setXp(String(r.xp));
    setActive(r.active);
    setReason('');
    setProblem('');
    setErrorText('');
    setSavedId(null);
  };

  const submit = (r: XpRule) => {
    const n = Number(xp);
    if (xp.trim() === '' || !Number.isInteger(n) || n < min || n > max) {
      setProblem(t('adminXpRules.rangeError', { min, max }));
      return;
    }
    if (!reason.trim()) {
      setProblem(t('adminXpRules.reasonRequired'));
      return;
    }
    setProblem('');
    setErrorText('');
    save.mutate({ id: r.id, xp: n, active, reason: reason.trim() });
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('adminXpRules.title')} description={t('adminXpRules.subtitle')} url="/admin/xp-rules" />
      <AdminPageHeader
        icon={Zap}
        iconColor="text-amber-600"
        title={t('adminXpRules.title')}
        subtitle={t('adminXpRules.subtitle')}
        actions={
          <button
            type="button"
            onClick={() => refetch()}
            disabled={isFetching}
            className="px-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 flex items-center gap-2 disabled:opacity-50"
          >
            {isFetching && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}
            {t('adminXpRules.refresh')}
          </button>
        }
      />

      <div
        role="note"
        className="mb-6 flex items-start gap-3 rounded-lg border-2 border-amber-400 bg-amber-50 p-4 text-sm font-medium text-amber-900 dark:border-amber-600 dark:bg-amber-950/40 dark:text-amber-200 text-start"
      >
        <TriangleAlert className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
        <p>{t('adminXpRules.notRead')}</p>
      </div>

      <p role="status" aria-live="polite" className="mb-4 min-h-[1.25rem] text-sm text-green-700 dark:text-green-300 text-start">
        {savedId !== null ? t('adminXpRules.saved') : ''}
      </p>

      {isLoading ? (
        <div className="flex justify-center py-20" role="status" aria-label={t('adminXpRules.loading')}>
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
        </div>
      ) : isError ? (
        <Card>
          <CardContent className="py-16 text-center" role="alert">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" aria-hidden="true" />
            <p className="text-gray-500 dark:text-gray-400">{t('adminXpRules.loadFailed')}</p>
          </CardContent>
        </Card>
      ) : rows.length === 0 ? (
        <p className="text-sm text-gray-500 dark:text-gray-400 text-start">{t('adminXpRules.empty')}</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-start">
            <thead>
              <tr className="border-b border-gray-200 dark:border-gray-700">
                <th scope="col" className="py-2 pe-4 text-start">{t('adminXpRules.verb')}</th>
                <th scope="col" className="py-2 pe-4 text-start">{t('adminXpRules.conditions')}</th>
                <th scope="col" className="py-2 pe-4 text-start">{t('adminXpRules.xp')}</th>
                <th scope="col" className="py-2 pe-4 text-start">{t('adminXpRules.state')}</th>
                <th scope="col" className="py-2 text-start">{t('adminXpRules.actions')}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} data-testid={`xp-${r.id}`} className="border-b border-gray-100 dark:border-gray-800 align-top">
                  <td className="py-2 pe-4"><bdi dir="ltr" className="font-mono">{r.verb}</bdi></td>
                  <td className="py-2 pe-4">
                    <bdi dir="ltr" className="font-mono text-xs">{Object.keys(r.conditions ?? {}).length ? JSON.stringify(r.conditions) : '-'}</bdi>
                  </td>
                  <td className="py-2 pe-4 font-semibold">{r.xp}</td>
                  <td className="py-2 pe-4">
                    <Badge>{t(r.active ? 'adminXpRules.active' : 'adminXpRules.inactive')}</Badge>
                    <div className="mt-1 text-xs text-gray-500 dark:text-gray-400"><bdi>{fmt(r.updated_at)}</bdi></div>
                  </td>
                  <td className="py-2">
                    {editing !== r.id ? (
                      <button
                        type="button"
                        data-testid={`edit-${r.id}`}
                        disabled={editing !== null || save.isPending}
                        onClick={() => startEdit(r)}
                        className="px-3 py-1.5 text-sm rounded-md bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 disabled:opacity-50"
                      >
                        {t('adminXpRules.edit')}
                      </button>
                    ) : (
                      <form
                        noValidate
                        className="space-y-2 min-w-[14rem]"
                        onSubmit={(e) => {
                          e.preventDefault();
                          submit(r);
                        }}
                      >
                        <label htmlFor={`xp-value-${r.id}`} className="block font-medium">{t('adminXpRules.xpLabel', { min, max })}</label>
                        <input
                          id={`xp-value-${r.id}`}
                          type="number"
                          inputMode="numeric"
                          min={min}
                          max={max}
                          step={1}
                          autoFocus
                          value={xp}
                          onChange={(e) => setXp(e.target.value)}
                          className={inputClass}
                        />
                        <label className="flex items-center gap-2">
                          <input type="checkbox" checked={active} onChange={(e) => setActive(e.target.checked)} />
                          {t('adminXpRules.activeLabel')}
                        </label>
                        <label htmlFor={`xp-reason-${r.id}`} className="block font-medium">{t('adminXpRules.reasonLabel')}</label>
                        <input
                          id={`xp-reason-${r.id}`}
                          type="text"
                          maxLength={REASON_MAX}
                          autoComplete="off"
                          value={reason}
                          onChange={(e) => setReason(e.target.value)}
                          className={inputClass}
                        />
                        {(problem || errorText) && (
                          <p role="alert" className="text-xs text-red-600">{problem || errorText}</p>
                        )}
                        <div className="flex gap-2">
                          <button
                            type="submit"
                            disabled={save.isPending}
                            className="px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50"
                          >
                            {t('adminXpRules.save')}
                          </button>
                          <button
                            type="button"
                            disabled={save.isPending}
                            onClick={() => setEditing(null)}
                            className="px-3 py-1.5 text-sm rounded-md bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 disabled:opacity-50"
                          >
                            {t('adminXpRules.cancel')}
                          </button>
                        </div>
                      </form>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
