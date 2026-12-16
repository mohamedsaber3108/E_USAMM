import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { adminApi, type BackupKind, type BackupStatus, type BackupSummary } from '@/api/admin';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Loader2, DatabaseBackup, AlertTriangle, Info } from 'lucide-react';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { fmtDate } from '@/lib/formatAdmin';

const STATE_BADGE: Record<string, string> = {
  ok: 'bg-green-100 text-green-700 border-green-200',
  stale: 'bg-amber-100 text-amber-700 border-amber-200',
  last_failed: 'bg-red-100 text-red-700 border-red-200',
  never: 'bg-gray-100 text-gray-700 border-gray-200',
};

function SummaryCard({ title, data, lang }: { title: string; data: BackupSummary; lang: string }) {
  const { t } = useTranslation();
  const fmt = (iso: string) => fmtDate(iso, lang, { withTime: true });
  const stateLabels: Record<string, string> = {
    ok: t('adminBackup.state.ok'),
    stale: t('adminBackup.state.stale'),
    last_failed: t('adminBackup.state.last_failed'),
    never: t('adminBackup.state.never'),
  };
  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base flex items-center justify-between gap-2">
          <span>{title}</span>
          <Badge className={STATE_BADGE[data.state] ?? STATE_BADGE.never}>
            {stateLabels[data.state] ?? data.state}
          </Badge>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-2 text-sm text-start">
        <p className="text-gray-500 dark:text-gray-400">
          {t('adminBackup.maxAge', { count: data.max_age_days })}
        </p>
        <p>
          <span className="font-semibold">{t('adminBackup.lastEntry')}: </span>
          {data.last ? <bdi>{fmt(data.last.at)}</bdi> : t('adminBackup.noEntry')}
        </p>
        {data.last && (
          <>
            <p>
              <span className="font-semibold">{t('adminBackup.result')}: </span>
              {data.last.ok ? t('adminBackup.resultOk') : t('adminBackup.resultFailed')}
            </p>
            <p className="break-words">{data.last.note ? <bdi>{data.last.note}</bdi> : t('adminBackup.noNote')}</p>
          </>
        )}
        <p>
          <span className="font-semibold">{t('adminBackup.lastGood')}: </span>
          {data.last_ok ? <bdi>{fmt(data.last_ok.at)}</bdi> : t('adminBackup.noEntry')}
          {data.days_since_ok !== null && (
            <span className="ms-2 text-gray-500 dark:text-gray-400">
              ({t('adminBackup.daysSince', { count: data.days_since_ok })})
            </span>
          )}
        </p>
      </CardContent>
    </Card>
  );
}

export default function AdminBackup() {
  const { t, i18n } = useTranslation();
  const { user, isLoading: authLoading, isAdmin } = useAdminGuard();
  const queryClient = useQueryClient();
  const isSuperuser = !!user?.is_superuser;

  const [kind, setKind] = useState<BackupKind>('backup');
  const [when, setWhen] = useState('');
  const [ok, setOk] = useState(true);
  const [note, setNote] = useState('');
  const [saved, setSaved] = useState(false);

  const { data, isLoading, isError, refetch, isFetching } = useQuery<BackupStatus>({
    queryKey: ['admin-backup-status'],
    queryFn: async () => (await adminApi.backupStatus.get()).data,
    enabled: !!isAdmin,
  });

  const save = useMutation({
    mutationFn: () => {
      const body: { kind: BackupKind; ok: boolean; note?: string; happened_at?: string } = { kind, ok };
      if (note.trim()) body.note = note.trim();
      if (when) body.happened_at = new Date(when).toISOString();
      return adminApi.backupStatus.record(body);
    },
    onSuccess: (res) => {
      queryClient.setQueryData(['admin-backup-status'], res.data);
      setNote('');
      setWhen('');
      setSaved(true);
    },
    onMutate: () => setSaved(false),
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={2} />;
  if (!isAdmin) return null;

  const inputClass =
    'w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm text-start';

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('adminBackup.title')} description={t('adminBackup.subtitle')} url="/admin/backup" />

      <AdminPageHeader
        icon={DatabaseBackup}
        iconColor="text-blue-500"
        title={t('adminBackup.title')}
        subtitle={t('adminBackup.subtitle')}
        actions={
          <button
            type="button"
            onClick={() => refetch()}
            disabled={isFetching}
            className="px-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 flex items-center gap-2 disabled:opacity-50"
          >
            {isFetching && <Loader2 className="w-4 h-4 animate-spin" />}
            {t('adminBackup.refresh')}
          </button>
        }
      />

      <div className="mb-6 flex items-start gap-3 rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 text-start">
        <Info className="w-5 h-5 shrink-0" aria-hidden="true" />
        <p>{t('adminBackup.handTyped')}</p>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-20">
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
        </div>
      ) : isError || !data ? (
        <div role="alert" className="flex items-center gap-2 text-red-600 text-start">
          <AlertTriangle className="w-5 h-5" aria-hidden="true" />
          {t('adminBackup.loadError')}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-8">
          <SummaryCard title={t('adminBackup.backupTitle')} data={data.backup} lang={i18n.language} />
          <SummaryCard title={t('adminBackup.restoreTitle')} data={data.restore_test} lang={i18n.language} />
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">{t('adminBackup.formTitle')}</CardTitle>
        </CardHeader>
        <CardContent className="text-start">
          {!isSuperuser ? (
            <p className="text-sm text-gray-500 dark:text-gray-400">{t('adminBackup.superuserOnly')}</p>
          ) : (
            <form
              className="space-y-4 max-w-xl"
              onSubmit={(e) => {
                e.preventDefault();
                save.mutate();
              }}
            >
              <div>
                <label htmlFor="backup-kind" className="block text-sm font-medium mb-1">
                  {t('adminBackup.kind')}
                </label>
                <select
                  id="backup-kind"
                  className={inputClass}
                  value={kind}
                  onChange={(e) => setKind(e.target.value as BackupKind)}
                >
                  <option value="backup">{t('adminBackup.kindBackup')}</option>
                  <option value="restore_test">{t('adminBackup.kindRestoreTest')}</option>
                </select>
              </div>
              <div>
                <label htmlFor="backup-when" className="block text-sm font-medium mb-1">
                  {t('adminBackup.when')}
                </label>
                <input
                  id="backup-when"
                  type="datetime-local"
                  className={inputClass}
                  value={when}
                  onChange={(e) => setWhen(e.target.value)}
                />
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{t('adminBackup.whenHelp')}</p>
              </div>
              <div>
                <label htmlFor="backup-result" className="block text-sm font-medium mb-1">
                  {t('adminBackup.result')}
                </label>
                <select
                  id="backup-result"
                  className={inputClass}
                  value={ok ? 'ok' : 'failed'}
                  onChange={(e) => setOk(e.target.value === 'ok')}
                >
                  <option value="ok">{t('adminBackup.resultOk')}</option>
                  <option value="failed">{t('adminBackup.resultFailed')}</option>
                </select>
              </div>
              <div>
                <label htmlFor="backup-note" className="block text-sm font-medium mb-1">
                  {t('adminBackup.noteLabel')}
                </label>
                <input
                  id="backup-note"
                  type="text"
                  maxLength={200}
                  autoComplete="off"
                  className={inputClass}
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  aria-describedby="backup-note-warn"
                />
                <p id="backup-note-warn" className="text-xs font-semibold text-red-600 mt-1">
                  {t('adminBackup.noteWarn')}
                </p>
              </div>
              <button
                type="submit"
                disabled={save.isPending}
                className="px-4 py-2 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50 flex items-center gap-2"
              >
                {save.isPending && <Loader2 className="w-4 h-4 animate-spin" />}
                {save.isPending ? t('adminBackup.saving') : t('adminBackup.save')}
              </button>
              {save.isError && (
                <p role="alert" className="text-sm text-red-600">
                  {t('adminBackup.saveError')}
                </p>
              )}
              {/* Always in the page, so screen readers announce the text when it appears. */}
              <p role="status" className="text-sm text-green-700 min-h-[1.25rem]">
                {saved && !save.isError ? t('adminBackup.saved') : ''}
              </p>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
