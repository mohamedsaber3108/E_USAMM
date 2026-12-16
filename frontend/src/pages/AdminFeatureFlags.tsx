import { useEffect, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { adminApi, type FeatureFlagModule, type FeatureFlagsResponse } from '@/api/admin';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Loader2, ToggleRight, AlertTriangle, TriangleAlert } from 'lucide-react';
import LaunchStateCard from '@/components/admin/LaunchStateCard';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { Bdi } from '@/components/ui/Bdi';
import { fmtDate } from '@/lib/formatAdmin';

// Known groups, in page order. A module in any other group is shown under "other".
const GROUPS = ['learn', 'practice', 'guidance', 'progress', 'discover'] as const;
const SHOWN_GROUPS = [...GROUPS, 'other'] as const;
const groupOf = (g: string): string => ((GROUPS as readonly string[]).includes(g) ? g : 'other');
const REASON_MAX = 200;

function errorInfo(err: unknown): { status?: number; detail?: string } {
  const r = (err as { response?: { status?: number; data?: { detail?: unknown } } })?.response;
  return { status: r?.status, detail: typeof r?.data?.detail === 'string' ? r.data.detail : undefined };
}

export default function AdminFeatureFlags() {
  const { t, i18n } = useTranslation();
  const { user, isLoading: authLoading, isAdmin } = useAdminGuard();
  const queryClient = useQueryClient();
  const [forbidden, setForbidden] = useState(false);
  const canEdit = !!user?.is_superuser && !forbidden;

  const [editing, setEditing] = useState<string | null>(null);
  const [killMode, setKillMode] = useState(false);
  const [reason, setReason] = useState('');
  const [reasonMissing, setReasonMissing] = useState(false);
  const [errorText, setErrorText] = useState('');
  const [savedKey, setSavedKey] = useState<string | null>(null);
  // Row whose toggle gets focus back once its form closes.
  const [focusKey, setFocusKey] = useState<string | null>(null);

  const closeForm = (key: string) => {
    setFocusKey(key);
    setEditing(null);
  };

  const { data, isLoading, isError, refetch, isFetching } = useQuery<FeatureFlagsResponse>({
    queryKey: ['admin-feature-flags'],
    queryFn: async () => (await adminApi.featureFlags.list()).data,
    enabled: !!isAdmin,
  });

  const save = useMutation({
    mutationFn: (v: { key: string; enabled?: boolean; kill_switch?: boolean; reason: string }) =>
      adminApi.featureFlags.set(v),
    onMutate: () => {
      setErrorText('');
      setSavedKey(null);
    },
    onSuccess: (res, v) => {
      queryClient.setQueryData(['admin-feature-flags'], res.data);
      setSavedKey(v.key);
      setReason('');
      closeForm(v.key);
    },
    onError: (err, v) => {
      const { status, detail } = errorInfo(err);
      if (status === 403) {
        // The status line above the list says it once; close the form.
        setForbidden(true);
        closeForm(v.key);
        return;
      }
      // A 400 detail is the server's English text; it is shown as is (default taken).
      setErrorText(detail || t('adminFeatureFlags.saveError'));
    },
  });

  useEffect(() => {
    // Wait until the save settles, so the toggle is enabled again.
    if (editing || !focusKey || save.isPending) return;
    const btn = document.getElementById(`ff-toggle-${focusKey}`) as HTMLButtonElement | null;
    if (btn && !btn.disabled) btn.focus();
    else document.getElementById('ff-edit-status')?.focus();
    setFocusKey(null);
  }, [editing, focusKey, save.isPending]);

  if (authLoading) return <AdminLoadingSkeleton statCards={3} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const rows: FeatureFlagModule[] = data?.modules ?? [];
  const offCount = rows.filter((r) => !r.enabled).length;
  const fmt = (iso: string) => fmtDate(iso, i18n.language, { withTime: true });
  const groupLabels: Record<(typeof SHOWN_GROUPS)[number], string> = {
    learn: t('adminFeatureFlags.groups.learn'),
    practice: t('adminFeatureFlags.groups.practice'),
    guidance: t('adminFeatureFlags.groups.guidance'),
    progress: t('adminFeatureFlags.groups.progress'),
    discover: t('adminFeatureFlags.groups.discover'),
    other: t('adminFeatureFlags.groups.other'),
  };
  const inputClass =
    'w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm text-start';

  const startEdit = (key: string, kill = false) => {
    setKillMode(kill);
    setEditing(key);
    setReason('');
    setReasonMissing(false);
    setErrorText('');
    setSavedKey(null);
  };

  const confirm = (row: FeatureFlagModule) => {
    const text = reason.trim();
    if (!text) {
      setReasonMissing(true);
      return;
    }
    setReasonMissing(false);
    if (killMode) save.mutate({ key: row.key, kill_switch: !row.kill_switch, reason: text });
    else save.mutate({ key: row.key, enabled: !row.enabled, reason: text });
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('adminFeatureFlags.title')} description={t('adminFeatureFlags.subtitle')} url="/admin/feature-flags" />

      <AdminPageHeader
        icon={ToggleRight}
        iconColor="text-indigo-600"
        title={t('adminFeatureFlags.title')}
        subtitle={t('adminFeatureFlags.subtitle')}
        actions={
          <button
            type="button"
            onClick={() => refetch()}
            disabled={isFetching}
            className="px-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors flex items-center gap-2 disabled:opacity-50"
          >
            {isFetching && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}
            {t('adminFeatureFlags.refresh')}
          </button>
        }
      />

      <div
        role="note"
        className="mb-6 flex items-start gap-3 rounded-lg border-2 border-amber-400 bg-amber-50 p-4 text-sm font-medium text-amber-900 dark:border-amber-600 dark:bg-amber-950/40 dark:text-amber-200 text-start"
      >
        <TriangleAlert className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
        <div>
          <p className="font-bold">{t('adminFeatureFlags.notEnforced')}</p>
          {data?.note && i18n.language?.startsWith('en') && <p className="mt-1 font-normal">{data.note}</p>}
        </div>
      </div>

      {user?.is_superuser && <LaunchStateCard />}

      {!canEdit && !isLoading && (
        <p id="ff-edit-status" tabIndex={-1} role="status" className="mb-4 text-sm text-gray-600 dark:text-gray-300 text-start">
          {forbidden ? t('adminFeatureFlags.forbidden') : t('adminFeatureFlags.superuserOnly')}
        </p>
      )}

      {/* Always in the page, so screen readers announce the text when it appears. */}
      <p role="status" aria-live="polite" className="mb-4 min-h-[1.25rem] text-sm text-green-700 dark:text-green-300 text-start">
        {savedKey ? t('adminFeatureFlags.saved', { key: savedKey }) : ''}
      </p>

      {errorText && !editing && (
        <p role="alert" className="mb-4 text-sm text-red-600 text-start">
          {errorText}
        </p>
      )}

      {isLoading ? (
        <div className="flex justify-center py-20" role="status" aria-label={t('adminFeatureFlags.loading')}>
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
        </div>
      ) : isError ? (
        <Card>
          <CardContent className="py-16 text-center" role="alert">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" aria-hidden="true" />
            <p className="text-gray-500 dark:text-gray-400">{t('adminFeatureFlags.loadFailed')}</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-8">
          {rows.length === 0 ? (
            <p className="text-sm text-gray-500 dark:text-gray-400 text-start">{t('adminFeatureFlags.empty')}</p>
          ) : (
            <p className="text-sm text-gray-600 dark:text-gray-300 text-start" data-testid="off-count">
              {t('adminFeatureFlags.offCount', { count: offCount })}
            </p>
          )}
          {SHOWN_GROUPS.map((group) => {
            const items = rows.filter((r) => groupOf(r.group) === group);
            if (items.length === 0) return null;
            return (
              <section key={group} aria-labelledby={`ff-group-${group}`}>
                <h2 id={`ff-group-${group}`} className="mb-3 text-xl font-semibold text-gray-900 dark:text-white text-start">
                  {groupLabels[group]}
                </h2>
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  {items.map((row) => {
                    const isEditing = editing === row.key;
                    return (
                      <Card key={row.key} data-testid={`flag-${row.key}`}>
                        <CardHeader className="pb-3">
                          <div className="flex items-center justify-between gap-2">
                            <CardTitle className="text-base text-start">
                              <bdi dir="ltr" className="font-mono text-sm">{row.key}</bdi>
                            </CardTitle>
                            <Badge
                              className={`shrink-0 ${
                                row.enabled
                                  ? 'bg-green-100 text-green-700 border-green-200 dark:bg-green-900/30 dark:text-green-300'
                                  : 'bg-gray-100 text-gray-700 border-gray-200 dark:bg-gray-800 dark:text-gray-300'
                              }`}
                            >
                              {row.enabled ? t('adminFeatureFlags.on') : t('adminFeatureFlags.off')}
                            </Badge>
                          </div>
                        </CardHeader>
                        <CardContent className="space-y-2 text-sm text-start">
                          <p className="text-gray-500 dark:text-gray-400">
                            {t('adminFeatureFlags.default')}: {row.default ? t('adminFeatureFlags.on') : t('adminFeatureFlags.off')}
                          </p>
                          {row.updated_at && (
                            <p className="text-xs text-gray-500 dark:text-gray-400">
                              {t('adminFeatureFlags.lastChange')}: <bdi>{fmt(row.updated_at)}</bdi>
                              {row.reason && <> — <Bdi className="break-words">{row.reason}</Bdi></>}
                            </p>
                          )}
                          {!row.wired && (
                            <Badge
                              data-testid={`not-wired-${row.key}`}
                              className="bg-amber-100 text-amber-900 border-amber-300 dark:bg-amber-900/30 dark:text-amber-200"
                            >
                              {t('adminFeatureFlags.notWired')}
                            </Badge>
                          )}

                          {row.kill_switch && (
                            <Badge
                              data-testid={`kill-active-${row.key}`}
                              className="bg-red-100 text-red-800 border-red-300 dark:bg-red-900/30 dark:text-red-200"
                            >
                              {t('adminFeatureFlags.killActive')}
                            </Badge>
                          )}

                          {!isEditing ? (
                            <div className="flex flex-wrap gap-2">
                            <button
                              type="button"
                              id={`ff-toggle-${row.key}`}
                              data-testid={`toggle-${row.key}`}
                              aria-label={row.enabled ? t('adminFeatureFlags.turnOffKey', { key: row.key }) : t('adminFeatureFlags.turnOnKey', { key: row.key })}
                              disabled={!canEdit || save.isPending || editing !== null}
                              onClick={() => startEdit(row.key)}
                              className="px-3 py-1.5 text-sm rounded-md bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 disabled:opacity-50"
                            >
                              {row.enabled ? t('adminFeatureFlags.turnOff') : t('adminFeatureFlags.turnOn')}
                            </button>
                            <button
                              type="button"
                              data-testid={`kill-${row.key}`}
                              aria-label={row.kill_switch ? t('adminFeatureFlags.killReleaseKey', { key: row.key }) : t('adminFeatureFlags.killOnKey', { key: row.key })}
                              disabled={!canEdit || save.isPending || editing !== null}
                              onClick={() => startEdit(row.key, true)}
                              className="px-3 py-1.5 text-sm rounded-md bg-red-50 text-red-800 dark:bg-red-900/30 dark:text-red-200 hover:bg-red-100 dark:hover:bg-red-900/50 disabled:opacity-50"
                            >
                              {row.kill_switch ? t('adminFeatureFlags.killRelease') : t('adminFeatureFlags.killOn')}
                            </button>
                            </div>
                          ) : (
                            <form
                              className="space-y-2"
                              onSubmit={(e) => {
                                e.preventDefault();
                                confirm(row);
                              }}
                            >
                              <label htmlFor={`ff-reason-${row.key}`} className="block text-sm font-medium">
                                {t('adminFeatureFlags.reasonLabel')}
                              </label>
                              <input
                                id={`ff-reason-${row.key}`}
                                type="text"
                                maxLength={REASON_MAX}
                                autoComplete="off"
                                autoFocus
                                className={inputClass}
                                value={reason}
                                onChange={(e) => setReason(e.target.value)}
                                aria-required="true"
                                aria-invalid={reasonMissing}
                                aria-describedby={reasonMissing ? `ff-reason-err-${row.key}` : undefined}
                              />
                              {errorText && (
                                <p role="alert" className="text-xs text-red-600">
                                  {errorText}
                                </p>
                              )}
                              {reasonMissing && (
                                <p id={`ff-reason-err-${row.key}`} role="alert" className="text-xs text-red-600">
                                  {t('adminFeatureFlags.reasonRequired')}
                                </p>
                              )}
                              <div className="flex gap-2">
                                <button
                                  type="submit"
                                  disabled={save.isPending}
                                  className="px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50 flex items-center gap-2"
                                >
                                  {save.isPending && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}
                                  {killMode
                                    ? row.kill_switch ? t('adminFeatureFlags.confirmKillRelease') : t('adminFeatureFlags.confirmKillOn')
                                    : row.enabled ? t('adminFeatureFlags.confirmOff') : t('adminFeatureFlags.confirmOn')}
                                </button>
                                <button
                                  type="button"
                                  disabled={save.isPending}
                                  onClick={() => closeForm(row.key)}
                                  className="px-3 py-1.5 text-sm rounded-md bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 disabled:opacity-50"
                                >
                                  {t('adminFeatureFlags.cancel')}
                                </button>
                              </div>
                            </form>
                          )}
                        </CardContent>
                      </Card>
                    );
                  })}
                </div>
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}
