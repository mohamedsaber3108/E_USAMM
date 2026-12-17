import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Loader2, Package as PackageIcon } from 'lucide-react';
import SEO from '@/components/SEO';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { pricingAdminApi, type PackageVersionStatus, type PricingVersion } from '@/api';
import ApiError, { readApiError } from '@/admin/packages/ApiError';
import VersionEditor from '@/admin/packages/VersionEditor';
import ComparePanel from '@/admin/packages/ComparePanel';
import { Bdi } from '@/components/ui/Bdi';

const BADGE: Record<PackageVersionStatus, string> = {
  active: 'bg-green-100 text-green-700 border-green-200 dark:bg-green-900/30 dark:text-green-300',
  draft: 'bg-amber-100 text-amber-800 border-amber-200 dark:bg-amber-900/30 dark:text-amber-300',
  archived: 'bg-gray-100 text-gray-700 border-gray-200 dark:bg-gray-800 dark:text-gray-300',
};

export default function AdminPackages() {
  const { t, i18n } = useTranslation();
  const isAr = !!i18n.language?.startsWith('ar');
  const { user, isLoading: authLoading, isAdmin } = useAdminGuard();
  const qc = useQueryClient();
  const [code, setCode] = useState<string | null>(null);
  const [versionNo, setVersionNo] = useState<number | null>(null);

  const pkgs = useQuery({
    queryKey: ['pricing-packages'],
    queryFn: async () => (await pricingAdminApi.packages()).data,
    enabled: !!isAdmin,
    retry: false,
  });
  const defs = useQuery({
    queryKey: ['pricing-features'],
    queryFn: async () => (await pricingAdminApi.features()).data.filter((f) => f.is_active),
    enabled: !!isAdmin,
    retry: false,
  });
  const versions = useQuery({
    queryKey: ['pricing-versions', code],
    queryFn: async () => (await pricingAdminApi.versions(code as string)).data,
    enabled: !!isAdmin && !!code,
    retry: false,
  });

  // Static map: no run-time t() key. An unknown status from the server shows raw.
  const statusLabel = (s: string) => {
    if (s === 'active') return t('adminPackages.status.active');
    if (s === 'draft') return t('adminPackages.status.draft');
    if (s === 'archived') return t('adminPackages.status.archived');
    return <Bdi>{s}</Bdi>;
  };

  if (authLoading) return <AdminLoadingSkeleton statCards={3} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const list = versions.data ?? [];
  const current = list.find((v) => v.version === versionNo) ?? null;
  const loadErr = pkgs.isError ? readApiError(pkgs.error) : null;

  const refreshAll = () => {
    qc.invalidateQueries({ queryKey: ['pricing-packages'] });
    qc.invalidateQueries({ queryKey: ['pricing-versions', code] });
  };
  const onSaved = (v: PricingVersion) => {
    qc.setQueryData<PricingVersion[]>(['pricing-versions', code], (old) =>
      (old ?? []).map((x) => (x.version === v.version ? v : x)),
    );
    qc.invalidateQueries({ queryKey: ['pricing-packages'] });
  };
  const onCloned = (v: PricingVersion) => {
    refreshAll();
    setVersionNo(v.version);
  };

  return (
    <div className="container mx-auto px-4 py-8" dir={isAr ? 'rtl' : 'ltr'} data-testid="admin-packages">
      <SEO title={t('adminPackages.title')} description={t('adminPackages.subtitle')} url="/admin/packages" />
      <AdminPageHeader
        icon={PackageIcon}
        iconColor="text-teal-600"
        title={t('adminPackages.title')}
        subtitle={t('adminPackages.subtitle')}
      />

      {pkgs.isLoading ? (
        <div className="flex justify-center py-20" role="status" aria-label={t('adminPackages.loading')}>
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
        </div>
      ) : loadErr ? (
        <ApiError
          error={loadErr}
          fallback={loadErr.status === 403 ? t('adminPackages.forbidden') : t('adminPackages.loadFailed')}
        />
      ) : (
        <div className="space-y-8">
          <section aria-label={t('adminPackages.packages')}>
            <h2 className="mb-3 text-xl font-semibold text-start">{t('adminPackages.packages')}</h2>
            {(pkgs.data ?? []).length === 0 ? (
              <p className="text-sm text-gray-500 text-start">{t('adminPackages.empty')}</p>
            ) : (
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
                {(pkgs.data ?? []).map((p) => (
                  <Card key={p.code} data-testid={`pkg-${p.code}`} className={code === p.code ? 'ring-2 ring-teal-600' : ''}>
                    <CardContent className="space-y-1 py-4 text-start">
                      <p className="font-semibold"><Bdi>{isAr && p.name_ar ? p.name_ar : p.name}</Bdi></p>
                      <bdi dir="ltr" className="block font-mono text-xs text-gray-500">{p.code}</bdi>
                      <p className="text-xs text-gray-600 dark:text-gray-300">
                        {t('adminPackages.versionsCount', { count: p.versions })}
                        {p.active_version != null && (
                          <> · {t('adminPackages.activeVersion')} <bdi dir="ltr">v{p.active_version}</bdi></>
                        )}
                      </p>
                      <button
                        type="button"
                        data-testid={`open-${p.code}`}
                        onClick={() => {
                          setCode(p.code);
                          setVersionNo(null);
                        }}
                        className="mt-2 px-3 py-1.5 text-sm rounded-md bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700"
                      >
                        {t('adminPackages.open')}
                      </button>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </section>

          {code && (
            <section aria-label={t('adminPackages.versions')} className="space-y-4">
              <h2 className="text-xl font-semibold text-start">
                {t('adminPackages.versions')}: <bdi dir="ltr" className="font-mono">{code}</bdi>
              </h2>
              {versions.isLoading && <Loader2 className="w-6 h-6 animate-spin text-gray-400" aria-hidden="true" />}
              {versions.isError && <ApiError error={readApiError(versions.error)} fallback={t('adminPackages.loadFailed')} />}
              <ul className="flex flex-wrap gap-2">
                {list.map((v) => (
                  <li key={v.id}>
                    <button
                      type="button"
                      data-testid={`ver-${v.version}`}
                      aria-pressed={versionNo === v.version}
                      onClick={() => setVersionNo(v.version)}
                      className={`flex items-center gap-2 rounded-md border px-3 py-1.5 text-sm ${
                        versionNo === v.version ? 'border-teal-600 bg-teal-50 dark:bg-teal-950/30' : 'border-gray-300 dark:border-gray-600'
                      }`}
                    >
                      <bdi dir="ltr">v{v.version}</bdi>
                      <Badge className={BADGE[v.status]} data-testid={`status-${v.version}`}>
                        {statusLabel(v.status)}
                      </Badge>
                    </button>
                  </li>
                ))}
              </ul>

              {current && defs.data && (
                <VersionEditor
                  key={`${current.code}-${current.version}-${current.id}`}
                  version={current}
                  defs={defs.data}
                  onSaved={onSaved}
                  onCloned={onCloned}
                  onPublishChanged={refreshAll}
                  currentUser={user}
                />
              )}
              {defs.isError && <ApiError error={readApiError(defs.error)} fallback={t('adminPackages.loadFailed')} />}

              {list.length > 0 && <ComparePanel key={`${code}-${list.length}`} code={code} versions={list} />}
            </section>
          )}
        </div>
      )}
    </div>
  );
}
