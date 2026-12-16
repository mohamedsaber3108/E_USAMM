import { useQuery } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { adminApi, type AdminIntegration, type IntegrationRotation, type IntegrationState, type RotationState } from '@/api/admin';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Loader2, Plug, AlertTriangle, CheckCircle2, CircleDashed, CircleAlert, Info } from 'lucide-react';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { Bdi } from '@/components/ui/Bdi';

// A group the page does not list is not shown; add it here when the API adds one.
const GROUPS = ['payments', 'sign_in', 'api'] as const;

const STATE_BADGE: Record<IntegrationState, string> = {
  set: 'bg-green-100 text-green-700 border-green-200 dark:bg-green-900/30 dark:text-green-300',
  partial: 'bg-amber-100 text-amber-700 border-amber-200 dark:bg-amber-900/30 dark:text-amber-300',
  not_set: 'bg-gray-100 text-gray-700 border-gray-200 dark:bg-gray-800 dark:text-gray-300',
};

const STATE_ICON = {
  set: CheckCircle2,
  partial: CircleAlert,
  not_set: CircleDashed,
};

const ROTATION_BADGE: Record<RotationState, string> = {
  ok: STATE_BADGE.set,
  stale: STATE_BADGE.partial,
  unknown: STATE_BADGE.not_set,
  not_set: STATE_BADGE.not_set,
};

function RotationRow({ label, state, ageDays, hasDate }: { label: string; state: RotationState; ageDays: number | null; hasDate: boolean }) {
  const { t } = useTranslation();
  const stateLabels: Record<RotationState, string> = {
    ok: t('adminIntegrations.rotation.state.ok'),
    stale: t('adminIntegrations.rotation.state.stale'),
    unknown: t('adminIntegrations.rotation.state.unknown'),
    not_set: t('adminIntegrations.rotation.state.not_set'),
  };
  return (
    <li className="flex items-center justify-between gap-2 text-sm" data-testid="rotation-row">
      <span className="text-start"><Bdi>{label}</Bdi></span>
      <span className="flex shrink-0 items-center gap-2">
        <span className="text-xs text-gray-500 dark:text-gray-400">
          {hasDate && ageDays !== null ? t('adminIntegrations.rotation.ageDays', { count: ageDays }) : t('adminIntegrations.rotation.neverRecorded')}
        </span>
        <Badge className={ROTATION_BADGE[state] ?? ROTATION_BADGE.unknown}>{stateLabels[state] ?? <Bdi>{state}</Bdi>}</Badge>
      </span>
    </li>
  );
}

/** P06-S2-T12: when each stored secret last changed. Never shows a value. */
function RotationSection({ rotation }: { rotation: IntegrationRotation }) {
  const { t } = useTranslation();
  const mk = rotation.master_key;
  return (
    <section aria-labelledby="int-rotation" className="mt-8" data-testid="rotation-section">
      <h2 id="int-rotation" className="mb-1 text-xl font-semibold text-gray-900 dark:text-white text-start">
        {t('adminIntegrations.rotation.title')}
      </h2>
      <p className="mb-3 text-sm text-gray-500 dark:text-gray-400 text-start">
        {t('adminIntegrations.rotation.note', { days: rotation.stale_after_days })}
      </p>
      <Card>
        <CardContent className="space-y-4 pt-6">
          <div className="flex items-center justify-between gap-2 text-sm">
            <span className="text-start">{t('adminIntegrations.rotation.masterKey')}</span>
            <span data-testid="rotation-master" className="text-xs font-medium">
              {mk.set ? t('adminIntegrations.rotation.masterKeySet', { count: mk.key_count }) : t('adminIntegrations.rotation.masterKeyNotSet')}
            </span>
          </div>
          {mk.key_count > 1 && <p className="text-xs text-amber-700 dark:text-amber-300 text-start">{t('adminIntegrations.rotation.masterKeyRotating')}</p>}
          <div>
            <h3 className="mb-2 text-sm font-semibold text-start">{t('adminIntegrations.rotation.mailboxes')}</h3>
            {rotation.mailboxes.length === 0 ? (
              <p className="text-xs text-gray-500 text-start">{t('adminIntegrations.rotation.none')}</p>
            ) : (
              <ul className="space-y-1">
                {rotation.mailboxes.map((m) => (
                  <RotationRow key={m.id} label={m.name} state={m.state} ageDays={m.age_days} hasDate={m.rotated_at !== null} />
                ))}
              </ul>
            )}
          </div>
          <div>
            <h3 className="mb-2 text-sm font-semibold text-start">{t('adminIntegrations.rotation.vault')}</h3>
            {rotation.ai_vault.length === 0 ? (
              <p className="text-xs text-gray-500 text-start">{t('adminIntegrations.rotation.none')}</p>
            ) : (
              <ul className="space-y-1">
                {rotation.ai_vault.map((c) => (
                  <RotationRow key={c.id} label={`${c.provider} / ${c.label}`} state={c.state} ageDays={c.age_days} hasDate={c.rotated_at !== null} />
                ))}
              </ul>
            )}
          </div>
        </CardContent>
      </Card>
    </section>
  );
}

export default function AdminIntegrations() {
  const { t } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();

  const { data, isLoading, isError, refetch, isFetching } = useQuery({
    queryKey: ['admin-integrations'],
    queryFn: async () => (await adminApi.integrations()).data,
    enabled: !!isAdmin,
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={3} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const rows: AdminIntegration[] = data?.integrations ?? [];
  const groupLabels: Record<(typeof GROUPS)[number], string> = {
    payments: t('adminIntegrations.groups.payments'),
    sign_in: t('adminIntegrations.groups.sign_in'),
    api: t('adminIntegrations.groups.api'),
  };
  const stateLabels: Record<IntegrationState, string> = {
    set: t('adminIntegrations.state.set'),
    partial: t('adminIntegrations.state.partial'),
    not_set: t('adminIntegrations.state.not_set'),
  };
  const serviceLabels: Record<string, string> = {
    stripe: t('adminIntegrations.services.stripe'),
    paymob: t('adminIntegrations.services.paymob'),
    fawry: t('adminIntegrations.services.fawry'),
    bank_of_alexandria: t('adminIntegrations.services.bank_of_alexandria'),
    cognito: t('adminIntegrations.services.cognito'),
    google_oauth: t('adminIntegrations.services.google_oauth'),
    github_oauth: t('adminIntegrations.services.github_oauth'),
    career_api: t('adminIntegrations.services.career_api'),
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('adminIntegrations.title')} description={t('adminIntegrations.subtitle')} url="/admin/integrations" />

      <AdminPageHeader
        icon={Plug}
        iconColor="text-teal-600"
        title={t('adminIntegrations.title')}
        subtitle={t('adminIntegrations.subtitle')}
        actions={
          <button
            type="button"
            onClick={() => refetch()}
            disabled={isFetching}
            className="px-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors flex items-center gap-2 disabled:opacity-50"
          >
            {isFetching && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}
            {t('adminIntegrations.refresh')}
          </button>
        }
      />

      <div
        role="note"
        className="mb-6 flex items-start gap-2 rounded-md border border-blue-200 bg-blue-50 p-3 text-sm text-blue-900 dark:border-blue-900 dark:bg-blue-950/40 dark:text-blue-200 text-start"
      >
        <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <p>{t('adminIntegrations.notice')}</p>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-20" role="status" aria-label={t('adminIntegrations.loading')}>
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
        </div>
      ) : isError ? (
        <Card>
          <CardContent className="py-16 text-center" role="alert">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" aria-hidden="true" />
            <p className="text-gray-500 dark:text-gray-400">{t('adminIntegrations.loadFailed')}</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-8">
          {rows.length === 0 && (
            <p className="text-sm text-gray-500 dark:text-gray-400 text-start">{t('adminIntegrations.empty')}</p>
          )}
          {GROUPS.map((group) => {
            const items = rows.filter((r) => r.group === group);
            if (items.length === 0) return null;
            return (
              <section key={group} aria-labelledby={`int-group-${group}`}>
                <h2 id={`int-group-${group}`} className="mb-3 text-xl font-semibold text-gray-900 dark:text-white text-start">
                  {groupLabels[group]}
                </h2>
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                  {items.map((row) => {
                    const Icon = STATE_ICON[row.state] ?? CircleDashed;
                    return (
                      <Card key={row.key} data-testid={`integration-${row.key}`}>
                        <CardHeader className="pb-3">
                          <div className="flex items-center justify-between gap-2">
                            <CardTitle className="text-base text-start">
                              {serviceLabels[row.key] ?? <Bdi>{row.key}</Bdi>}
                            </CardTitle>
                            <Badge className={`shrink-0 gap-1 ${STATE_BADGE[row.state] ?? STATE_BADGE.not_set}`}>
                              <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                              {stateLabels[row.state] ?? <Bdi>{row.state}</Bdi>}
                            </Badge>
                          </div>
                        </CardHeader>
                        <CardContent>
                          <p className="mb-2 text-xs text-gray-500 dark:text-gray-400 text-start">
                            {t('adminIntegrations.settings')}
                          </p>
                          <ul className="space-y-1">
                            {row.vars.map((v) => (
                              <li key={v.name} className="flex items-center justify-between gap-2 text-sm">
                                <bdi dir="ltr" className="font-mono text-xs break-all text-gray-800 dark:text-gray-200">
                                  {v.name}
                                </bdi>
                                <span
                                  className={`shrink-0 text-xs font-medium ${
                                    v.set ? 'text-green-700 dark:text-green-300' : 'text-amber-700 dark:text-amber-300'
                                  }`}
                                >
                                  {v.set ? t('adminIntegrations.set') : t('adminIntegrations.missing')}
                                </span>
                              </li>
                            ))}
                          </ul>
                        </CardContent>
                      </Card>
                    );
                  })}
                </div>
              </section>
            );
          })}
          {data?.rotation && <RotationSection rotation={data.rotation} />}
        </div>
      )}
    </div>
  );
}
