import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import SEO from '@/components/SEO';
import { Gift } from 'lucide-react';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import PartnerRewardsManage from '@/components/admin/PartnerRewardsManage';
import { httpStatus } from '@/hooks/useProgramsEnabled';
import { partnerRewardsApi, type ClaimFilters } from '@/features/partnerRewards/partnerRewardsApi';

/** Staff list of partner reward claims with filters (reward, learner, dates). Notice while the flag is off (404). */
export default function AdminPartnerRewards() {
  const { t, i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const [draft, setDraft] = useState<ClaimFilters>({});
  const [filters, setFilters] = useState<ClaimFilters>({});

  const list = useQuery({
    queryKey: ['admin-partner-claims', filters],
    queryFn: async () => (await partnerRewardsApi.adminClaims(filters)).data.results,
    enabled: !!isAdmin,
    retry: (count, err) => httpStatus(err) !== 404 && count < 2,
  });

  if (authLoading) return <AdminLoadingSkeleton />;
  if (!isAdmin) return null;

  if (httpStatus(list.error) === 404) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center px-4">
        <div className="text-center max-w-md" role="status">
          <h1 className="text-xl font-semibold">{t('adminPartnerRewards.unavailableTitle')}</h1>
          <p className="text-sm text-muted-foreground mt-2">{t('adminPartnerRewards.unavailableBody')}</p>
        </div>
      </div>
    );
  }

  const field = (key: keyof ClaimFilters, label: string, type = 'text') => (
    <div>
      <label htmlFor={`pr-${key}`} className="text-sm font-medium block">{label}</label>
      <input id={`pr-${key}`} type={type} className="w-full rounded-md border bg-background p-2" value={draft[key] ?? ''}
        onChange={(e) => setDraft({ ...draft, [key]: e.target.value })} />
    </div>
  );

  return (
    <div className="mx-auto max-w-4xl px-4 py-6 space-y-6 text-start">
      <SEO title={t('adminPartnerRewards.title')} />
      <AdminPageHeader icon={Gift} title={t('adminPartnerRewards.title')} subtitle={t('adminPartnerRewards.subtitle')} />

      <form
        className="grid grid-cols-1 gap-3 sm:grid-cols-4 items-end"
        onSubmit={(e) => {
          e.preventDefault();
          setFilters(draft);
        }}
      >
        {field('reward', t('adminPartnerRewards.filters.reward'))}
        {field('user', t('adminPartnerRewards.filters.user'))}
        {field('date_from', t('adminPartnerRewards.filters.dateFrom'), 'date')}
        {field('date_to', t('adminPartnerRewards.filters.dateTo'), 'date')}
        <button type="submit" className="rounded-md bg-primary px-4 py-2 text-primary-foreground sm:col-span-4 sm:w-fit">
          {t('adminPartnerRewards.filters.apply')}
        </button>
      </form>

      {list.isLoading ? (
        <AdminLoadingSkeleton />
      ) : list.error ? (
        <p role="alert" className="text-sm text-destructive">{t('adminPartnerRewards.loadError')}</p>
      ) : (list.data ?? []).length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('adminPartnerRewards.empty')}</p>
      ) : (
        <div className="overflow-x-auto rounded-md border">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-start text-muted-foreground">
                <th className="p-2 text-start">{t('adminPartnerRewards.columns.reward')}</th>
                <th className="p-2 text-start">{t('adminPartnerRewards.columns.user')}</th>
                <th className="p-2 text-start">{t('adminPartnerRewards.columns.partner')}</th>
                <th className="p-2 text-start">{t('adminPartnerRewards.columns.code')}</th>
                <th className="p-2 text-start">{t('adminPartnerRewards.columns.claimedAt')}</th>
              </tr>
            </thead>
            <tbody>
              {(list.data ?? []).map((c) => (
                <tr key={c.id} className="border-t">
                  <td className="p-2">{c.id}</td>
                  <td className="p-2" dir="ltr">{c.user_email}</td>
                  <td className="p-2">{c.partner}</td>
                  <td className="p-2 font-mono" dir="ltr">{c.voucher_code}</td>
                  <td className="p-2">{new Date(c.claimed_at).toLocaleString(i18n.language)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <PartnerRewardsManage />
    </div>
  );
}
