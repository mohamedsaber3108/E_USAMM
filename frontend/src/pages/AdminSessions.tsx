import { useState, type FormEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { adminApi, type StaffSessionRow } from '@/api/admin';
import { MonitorSmartphone } from 'lucide-react';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import StaffStepUp from '@/components/admin/StaffStepUp';
import { Bdi } from '@/components/ui/Bdi';
import { fmtDate } from '@/lib/formatAdmin';

const btn = 'px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50';

/** The server answers 403 mfa_step_up_required until a fresh second step; 400 for your own session. */
type ErrShape = { response?: { status?: number; data?: { detail?: string; code?: string } } };

/** The step-up message shows only for the server's step-up code. A plain 403 is a permission problem. */
export function endErrorKey(err: unknown): 'stepUpNeeded' | 'superuserOnly' | 'noPermission' | 'featureOff' | 'notFound' | 'ownSession' | 'endFailed' {
  const res = (err as ErrShape)?.response;
  if (res?.status === 403) {
    if (res.data?.code === 'mfa_step_up_required') return 'stepUpNeeded';
    if (res.data?.code === 'superuser_required') return 'superuserOnly';
    return 'noPermission';
  }
  if (res?.status === 404) return 'notFound';
  if (res?.status === 400 && /own session/i.test(res.data?.detail ?? '')) return 'ownSession';
  return 'endFailed';
}

/** List errors: 404 means the switch is off, 403 means no right. */
export function listErrorKey(err: unknown): 'featureOff' | 'noPermission' | 'loadFailed' {
  const status = (err as ErrShape)?.response?.status;
  return status === 404 ? 'featureOff' : status === 403 ? 'noPermission' : 'loadFailed';
}

export default function AdminSessions() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const [target, setTarget] = useState<StaffSessionRow | null>(null);
  const [reason, setReason] = useState('');
  const [errKey, setErrKey] = useState<string | null>(null);
  const [doneNote, setDoneNote] = useState(false);

  const list = useQuery({
    queryKey: ['admin-staff-sessions'],
    queryFn: async () => (await adminApi.staffSessions.list()).data.results,
    enabled: !!isAdmin,
    retry: false,
  });

  const end = useMutation({
    mutationFn: () => adminApi.staffSessions.end(target!.id, reason.trim()),
    onSuccess: () => {
      setTarget(null);
      setReason('');
      setErrKey(null);
      setDoneNote(true);
      qc.invalidateQueries({ queryKey: ['admin-staff-sessions'] });
    },
    onError: (e) => setErrKey(endErrorKey(e)),
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={1} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const lang = i18n.language ?? 'en';
  const dir = lang.startsWith('ar') ? 'rtl' : 'ltr';
  const rows = list.data ?? [];
  const when = (iso: string) => fmtDate(iso, lang, { withTime: true });
  // Static labels, so no key is built at run time. An unknown code falls back to the generic failure text.
  const errLabels: Record<string, string> = {
    stepUpNeeded: t('adminSessions.stepUpNeeded'),
    superuserOnly: t('adminSessions.superuserOnly'),
    noPermission: t('adminSessions.noPermission'),
    featureOff: t('adminSessions.featureOff'),
    notFound: t('adminSessions.notFound'),
    ownSession: t('adminSessions.ownSession'),
    endFailed: t('adminSessions.endFailed'),
    loadFailed: t('adminSessions.loadFailed'),
  };
  const errText = (k: string) => errLabels[k] ?? errLabels.endFailed;
  const submit = (e: FormEvent) => { e.preventDefault(); setDoneNote(false); end.mutate(); };

  return (
    <div className="container mx-auto px-4 py-8" dir={dir} data-testid="sessions-root">
      <SEO title={t('adminSessions.title')} description={t('adminSessions.subtitle')} url="/admin/security/sessions" />
      <AdminPageHeader icon={MonitorSmartphone} iconColor="text-teal-600" title={t('adminSessions.title')} subtitle={t('adminSessions.subtitle')} />

      <StaffStepUp />

      {list.isError && <p role="alert" className="mb-3 text-sm text-red-600 text-start">{errText(listErrorKey(list.error))}</p>}
      {doneNote && <p role="status" className="mb-3 text-sm text-green-700 dark:text-green-300 text-start" data-testid="sessions-ended">{t('adminSessions.ended')}</p>}

      {target && (
        <form onSubmit={submit} className="mb-4 space-y-2 rounded-md border border-gray-300 p-4 dark:border-gray-600" data-testid="sessions-confirm">
          <h2 className="text-base font-semibold text-start">{t('adminSessions.confirmTitle', { email: target.email })}</h2>
          <p className="text-sm font-medium text-start" data-testid="sessions-signout-now">{t('adminSessions.signOutNow', { email: target.email })}</p>
          <label htmlFor="sessions-reason" className="block text-sm font-medium text-start">{t('adminSessions.reasonLabel')}</label>
          <input
            id="sessions-reason"
            maxLength={500}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            className="w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm"
          />
          {errKey && <p role="alert" className="text-sm text-red-600 text-start">{errText(errKey)}</p>}
          <div className="flex gap-3">
            <button type="submit" className={btn} disabled={!reason.trim() || end.isPending}>{t('adminSessions.confirm')}</button>
            <button type="button" className="text-sm underline" onClick={() => { setTarget(null); setReason(''); setErrKey(null); }}>
              {t('adminSessions.cancel')}
            </button>
          </div>
        </form>
      )}

      {list.isLoading ? (
        <AdminLoadingSkeleton statCards={1} />
      ) : rows.length === 0 && !list.isError ? (
        <p className="text-sm text-gray-500 dark:text-gray-400 text-start">{t('adminSessions.empty')}</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-start">
            <thead>
              <tr className="border-b border-gray-200 dark:border-gray-700">
                <th scope="col" className="py-2 text-start">{t('adminSessions.person')}</th>
                <th scope="col" className="py-2 text-start">{t('adminSessions.started')}</th>
                <th scope="col" className="py-2 text-start">{t('adminSessions.lastSeen')}</th>
                <th scope="col" className="py-2 text-start">{t('adminSessions.address')}</th>
                <th scope="col" className="py-2 text-start">{t('adminSessions.device')}</th>
                <th scope="col" className="py-2"><span className="sr-only">{t('adminSessions.end')}</span></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className="border-b border-gray-100 dark:border-gray-800" data-testid="session-row">
                  <td className="py-2"><bdi dir="ltr">{r.email}</bdi></td>
                  <td className="py-2"><Bdi>{when(r.created_at)}</Bdi></td>
                  <td className="py-2"><Bdi>{when(r.last_seen_at)}</Bdi></td>
                  <td className="py-2"><bdi dir="ltr">{r.ip_address ?? '-'}</bdi></td>
                  <td className="py-2 max-w-[16rem] truncate" title={r.user_agent}><bdi dir="ltr">{r.user_agent || '-'}</bdi></td>
                  <td className="py-2 text-end">
                    {r.current ? (
                      <span className="text-xs text-gray-500">{t('adminSessions.yours')}</span>
                    ) : (
                      <button type="button" aria-label={t('ar9b.sessions.endFor', { email: r.email })} className="text-teal-700 underline dark:text-teal-300" onClick={() => { setTarget(r); setErrKey(null); setDoneNote(false); }}>
                        {t('adminSessions.end')}
                      </button>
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
