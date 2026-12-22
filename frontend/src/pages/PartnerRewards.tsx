import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import SEO from '@/components/SEO';
import { Skeleton } from '@/components/LoadingSpinner';
import { httpStatus } from '@/hooks/useProgramsEnabled';
import { claimErrorCode, partnerRewardsApi, type MyReward } from '@/features/partnerRewards/partnerRewardsApi';

/** A learner sees own partner rewards, claims one at its goal, and reads the code. Plain notice while the flag is off (404). */
export default function PartnerRewards() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  const list = useQuery({
    queryKey: ['partner-rewards'],
    queryFn: async () => (await partnerRewardsApi.mine()).data.results,
    retry: (count, err) => httpStatus(err) !== 404 && count < 2,
  });

  const claim = useMutation({
    mutationFn: (id: number) => partnerRewardsApi.claim(id),
    onSuccess: () => {
      setMessage({ ok: true, text: t('partnerRewards.claimed') });
      qc.invalidateQueries({ queryKey: ['partner-rewards'] });
    },
    onError: (err) => {
      const code = claimErrorCode(err);
      setMessage({ ok: false, text: code ? t(`partnerRewards.errors.${code}`) : t('partnerRewards.error') });
      qc.invalidateQueries({ queryKey: ['partner-rewards'] });
    },
  });

  const date = (iso: string) => new Date(iso).toLocaleDateString(i18n.language);
  const goalKey = (r: MyReward) => (r.qualifier_type === 'course_completed' || r.qualifier_type === 'certificate' ? r.qualifier_type : 'other');

  if (list.isLoading) {
    return <div className="p-6" role="status" aria-label={t('partnerRewards.loading')}><Skeleton className="h-40 w-full" /></div>;
  }
  if (list.error) {
    const off = httpStatus(list.error) === 404;
    return (
      <div className="min-h-[60vh] flex items-center justify-center px-4">
        <div className="text-center max-w-md" role="status">
          <h1 className="text-xl font-semibold">{t('partnerRewards.unavailableTitle')}</h1>
          <p className="text-sm text-muted-foreground mt-2">{t(off ? 'partnerRewards.unavailableBody' : 'partnerRewards.loadError')}</p>
        </div>
      </div>
    );
  }

  const rows = list.data ?? [];
  return (
    <div className="mx-auto max-w-2xl px-4 py-6 space-y-4 text-start">
      <SEO title={t('partnerRewards.title')} />
      <h1 className="text-2xl font-semibold">{t('partnerRewards.title')}</h1>
      <p className="text-sm text-muted-foreground">{t('partnerRewards.subtitle')}</p>
      {message && (
        <p role={message.ok ? 'status' : 'alert'} className={message.ok ? 'text-sm' : 'text-sm text-destructive'}>{message.text}</p>
      )}
      {rows.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('partnerRewards.empty')}</p>
      ) : (
        <ul className="space-y-3">
          {rows.map((r) => (
            <li key={r.id} className="rounded-md border p-4 space-y-2" data-testid="partner-reward">
              <div className="flex items-center justify-between gap-3">
                <span className="font-medium">{t(`partnerRewards.partners.${r.partner}`, { defaultValue: r.partner })}</span>
                <span className="text-sm text-muted-foreground">{t(`partnerRewards.status.${r.status}`)}</span>
              </div>
              {r.status === 'pending' && !r.milestone_met && (
                <p className="text-sm text-muted-foreground">{t(`partnerRewards.goal.${goalKey(r)}`)}</p>
              )}
              {r.expires_at && r.status === 'pending' && (
                <p className="text-xs text-muted-foreground">{t('partnerRewards.expires', { date: date(r.expires_at) })}</p>
              )}
              {r.status === 'pending' && (
                <button type="button" className="rounded-md bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50"
                  disabled={!r.milestone_met || claim.isPending} onClick={() => claim.mutate(r.id)}>
                  {t('partnerRewards.claim')}
                </button>
              )}
              {r.status === 'claimed' && (
                <div>
                  {r.claimed_at && <p className="text-xs text-muted-foreground">{t('partnerRewards.claimedOn', { date: date(r.claimed_at) })}</p>}
                  <p className="text-sm">{t('partnerRewards.codeLabel')}</p>
                  <code dir="ltr" className="inline-block rounded-md bg-muted px-3 py-1 font-mono">{r.voucher_code}</code>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
