import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { adminApi, type ApprovalRow } from '@/api/admin';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Loader2, CheckCircle2, AlertTriangle } from 'lucide-react';
import { Bdi } from '@/components/ui/Bdi';
import { useEnabledFlags } from '@/admin/design/useEnabledFlags';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';

type View = 'pending' | 'decided';
const NOTE_MAX = 500;

function detailOf(err: unknown): string | undefined {
  const d = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
  return typeof d === 'string' ? d : undefined;
}

export default function AdminApprovals() {
  const { t, i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const queryClient = useQueryClient();
  const [view, setView] = useState<View>('pending');
  const [notes, setNotes] = useState<Record<number, string>>({});
  const [errorText, setErrorText] = useState('');
  const [doneText, setDoneText] = useState('');

  // The page works only while the ops_approvals_enabled module flag is on (the same flag as the menu item).
  const { loaded: flagsLoaded, isOn } = useEnabledFlags(!!isAdmin);
  const flagOn = isOn('OPS_APPROVALS_ENABLED');

  const { data, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: ['admin-approvals', view],
    queryFn: async () => (await adminApi.approvals.list(view)).data.results,
    enabled: !!isAdmin && flagOn,
    retry: false,
  });

  const decide = useMutation({
    mutationFn: (v: { id: number; approve: boolean }) =>
      adminApi.approvals.decide(v.id, { approve: v.approve, note: (notes[v.id] ?? '').trim() }),
    onMutate: () => {
      setErrorText('');
      setDoneText('');
    },
    onSuccess: (_res, v) => {
      setDoneText(t(v.approve ? 'adminApprovals.approved' : 'adminApprovals.rejected'));
      queryClient.invalidateQueries({ queryKey: ['admin-approvals'] });
    },
    onError: (err) => {
      // The server's English text is shown as is; this is the same default as the feature flags page.
      setErrorText(detailOf(err) || t('adminApprovals.decideError'));
      queryClient.invalidateQueries({ queryKey: ['admin-approvals'] });
    },
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={3} />;
  if (!isAdmin) return <Navigate to="/" replace />;
  if (!flagsLoaded) return <AdminLoadingSkeleton statCards={3} />;
  if (!flagOn) {
    return (
      <div className="container mx-auto px-4 py-8">
        <SEO title={t('adminApprovals.title')} description={t('adminApprovals.subtitle')} url="/admin/approvals" />
        <Card>
          <CardContent className="py-16 text-center" role="status" data-testid="approvals-flag-off">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" aria-hidden="true" />
            <h1 className="text-lg font-semibold mb-2">{t('c7Approvals.flagOffTitle')}</h1>
            <p className="text-gray-500 dark:text-gray-400">{t('c7Approvals.flagOffBody')}</p>
          </CardContent>
        </Card>
      </div>
    );
  }
  if ((error as { response?: { status?: number } } | null)?.response?.status === 403) {
    return (
      <div className="container mx-auto px-4 py-8">
        <SEO title={t('adminApprovals.title')} description={t('adminApprovals.subtitle')} url="/admin/approvals" />
        <Card>
          <CardContent className="py-16 text-center" role="alert" data-testid="approvals-403">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" aria-hidden="true" />
            <h1 className="text-lg font-semibold mb-2">{t('c7Approvals.forbiddenTitle')}</h1>
            <p className="text-gray-500 dark:text-gray-400">{t('c7Approvals.forbiddenBody')}</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  const rows: ApprovalRow[] = data ?? [];
  const fmt = (iso: string) => new Date(iso).toLocaleString(i18n.language?.startsWith('ar') ? 'ar-EG' : 'en-US');
  const kindLabels: Record<string, string> = {
    export: t('adminApprovals.kinds.export'),
    refund: t('adminApprovals.kinds.refund'),
    role_escalation: t('adminApprovals.kinds.role_escalation'),
    other: t('adminApprovals.kinds.other'),
    pricing: t('c7Approvals.pricingKind'),
  };
  const statusLabels: Record<string, string> = {
    pending: t('adminApprovals.statuses.pending'),
    approved: t('adminApprovals.statuses.approved'),
    executed: t('adminApprovals.statuses.executed'),
    rejected: t('adminApprovals.statuses.rejected'),
    expired: t('adminApprovals.statuses.expired'),
    cancelled: t('adminApprovals.statuses.cancelled'),
  };
  // An unknown server value shows as it is.
  const label = (map: Record<string, string>, value: string) =>
    Object.prototype.hasOwnProperty.call(map, value) ? map[value] : value;
  const tabClass = (on: boolean) =>
    `px-4 py-2 text-sm rounded-md ${on ? 'bg-teal-700 text-white' : 'bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700'}`;

  const whyNot = (r: ApprovalRow) => {
    if (r.status !== 'pending') return '';
    if (new Date(r.expires_at).getTime() <= Date.now()) return t('adminApprovals.expired');
    return r.superuser_only ? t('adminApprovals.cannotSuperuser') : t('adminApprovals.cannotDecide');
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('adminApprovals.title')} description={t('adminApprovals.subtitle')} url="/admin/approvals" />
      <AdminPageHeader
        icon={CheckCircle2}
        iconColor="text-teal-600"
        title={t('adminApprovals.title')}
        subtitle={t('adminApprovals.subtitle')}
        actions={
          <button
            type="button"
            onClick={() => refetch()}
            disabled={isFetching}
            className="px-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 flex items-center gap-2 disabled:opacity-50"
          >
            {isFetching && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}
            {t('adminApprovals.refresh')}
          </button>
        }
      />

      <div className="mb-6 flex gap-2" role="group" aria-label={t('adminApprovals.viewLabel')}>
        <button type="button" aria-pressed={view === 'pending'} onClick={() => setView('pending')} className={tabClass(view === 'pending')}>
          {t('adminApprovals.pending')}
        </button>
        <button type="button" aria-pressed={view === 'decided'} onClick={() => setView('decided')} className={tabClass(view === 'decided')}>
          {t('adminApprovals.decided')}
        </button>
      </div>

      <p role="status" aria-live="polite" className="mb-4 min-h-[1.25rem] text-sm text-green-700 dark:text-green-300 text-start">
        {doneText}
      </p>
      {errorText && (
        <p role="alert" className="mb-4 text-sm text-red-600 text-start">
          {errorText}
        </p>
      )}

      {isLoading ? (
        <div className="flex justify-center py-20" role="status" aria-label={t('adminApprovals.loading')}>
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
        </div>
      ) : isError ? (
        <Card>
          <CardContent className="py-16 text-center" role="alert">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" aria-hidden="true" />
            <p className="text-gray-500 dark:text-gray-400">{t('adminApprovals.loadFailed')}</p>
          </CardContent>
        </Card>
      ) : rows.length === 0 ? (
        <p className="text-sm text-gray-500 dark:text-gray-400 text-start">
          {t(view === 'pending' ? 'adminApprovals.emptyPending' : 'adminApprovals.emptyDecided')}
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {rows.map((r) => (
            <Card key={r.id} data-testid={`approval-${r.id}`}>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between gap-2">
                  <CardTitle className="text-base text-start">
                    <Bdi>{label(kindLabels, r.kind)}</Bdi> <bdi dir="ltr" className="font-mono text-sm">#{r.id}</bdi>
                  </CardTitle>
                  <Badge className="shrink-0"><Bdi>{label(statusLabels, r.status)}</Bdi></Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-2 text-sm text-start">
                <p>
                  {t('adminApprovals.requestedBy')}: <bdi>{r.requested_by ?? '-'}</bdi>
                </p>
                <p className="break-words">
                  {t('adminApprovals.reason')}: <Bdi>{r.reason}</Bdi>
                </p>
                <p className="text-xs text-gray-500 dark:text-gray-400">
                  {t('adminApprovals.created')}: <bdi>{fmt(r.created_at)}</bdi> · {t('adminApprovals.expires')}: <bdi>{fmt(r.expires_at)}</bdi>
                </p>
                {Object.keys(r.payload ?? {}).length > 0 && (
                  <pre dir="ltr" className="max-h-32 overflow-auto rounded bg-gray-50 dark:bg-gray-900 p-2 text-xs text-start">
                    {JSON.stringify(r.payload, null, 2)}
                  </pre>
                )}
                {r.status !== 'pending' && (
                  <p>
                    {t('adminApprovals.decidedBy')}: <bdi>{r.decided_by ?? '-'}</bdi>
                    {r.decided_at && <> · <bdi>{fmt(r.decided_at)}</bdi></>}
                    {r.decision_note && <> — <Bdi className="break-words">{r.decision_note}</Bdi></>}
                  </p>
                )}
                {r.status === 'pending' && r.can_decide && (
                  <div className="space-y-2">
                    <label htmlFor={`ap-note-${r.id}`} className="block text-sm font-medium">
                      {t('adminApprovals.note')}
                    </label>
                    <input
                      id={`ap-note-${r.id}`}
                      type="text"
                      maxLength={NOTE_MAX}
                      autoComplete="off"
                      value={notes[r.id] ?? ''}
                      onChange={(e) => setNotes({ ...notes, [r.id]: e.target.value })}
                      className="w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm text-start"
                    />
                    <div className="flex gap-2">
                      <button
                        type="button"
                        data-testid={`approve-${r.id}`}
                        disabled={decide.isPending}
                        onClick={() => decide.mutate({ id: r.id, approve: true })}
                        className="px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50"
                      >
                        {t('adminApprovals.approve')}
                      </button>
                      <button
                        type="button"
                        data-testid={`reject-${r.id}`}
                        disabled={decide.isPending}
                        onClick={() => decide.mutate({ id: r.id, approve: false })}
                        className="px-3 py-1.5 text-sm rounded-md bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 disabled:opacity-50"
                      >
                        {t('adminApprovals.reject')}
                      </button>
                    </div>
                  </div>
                )}
                {r.status === 'pending' && !r.can_decide && (
                  <p data-testid={`cannot-${r.id}`} className="text-xs text-amber-700 dark:text-amber-300">
                    {whyNot(r)}
                  </p>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
