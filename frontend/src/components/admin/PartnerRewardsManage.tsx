import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { claimErrorCode, partnerRewardsApi } from '@/features/partnerRewards/partnerRewardsApi';

const PARTNERS = ['cilantro'];
const GOALS = ['course_completed', 'certificate'];
const MAX_CODES = 1000;

/** Staff tools on the partner rewards page: load voucher codes, offer a reward to a learner, cancel a pending one. */
export default function PartnerRewardsManage() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  // Static keys only (the admin i18n gate counts dynamic keys as new debt).
  const labels: Record<string, string> = {
    title: t('adminPartnerRewards.manage.title'),
    partner: t('adminPartnerRewards.manage.partner'),
    'codes.title': t('adminPartnerRewards.manage.codes.title'),
    'codes.free': t('adminPartnerRewards.manage.codes.free'),
    'codes.used': t('adminPartnerRewards.manage.codes.used'),
    'codes.label': t('adminPartnerRewards.manage.codes.label'),
    'codes.submit': t('adminPartnerRewards.manage.codes.submit'),
    'codes.added': t('adminPartnerRewards.manage.codes.added'),
    'codes.skipped': t('adminPartnerRewards.manage.codes.skipped'),
    'offer.title': t('adminPartnerRewards.manage.offer.title'),
    'offer.user': t('adminPartnerRewards.manage.offer.user'),
    'offer.goal': t('adminPartnerRewards.manage.offer.goal'),
    'offer.course': t('adminPartnerRewards.manage.offer.course'),
    'offer.expires': t('adminPartnerRewards.manage.offer.expires'),
    'offer.submit': t('adminPartnerRewards.manage.offer.submit'),
    'offer.created': t('adminPartnerRewards.manage.offer.created'),
    'offers.title': t('adminPartnerRewards.manage.offers.title'),
    'offers.empty': t('adminPartnerRewards.manage.offers.empty'),
    'offers.learner': t('adminPartnerRewards.manage.offers.learner'),
    'offers.status': t('adminPartnerRewards.manage.offers.status'),
    'offers.cancel': t('adminPartnerRewards.manage.offers.cancel'),
    'errors.generic': t('adminPartnerRewards.manage.errors.generic'),
    'errors.forbidden': t('adminPartnerRewards.manage.errors.forbidden'),
    'errors.too_many': t('adminPartnerRewards.manage.errors.too_many'),
    'errors.bad_partner': t('adminPartnerRewards.manage.errors.bad_partner'),
    'errors.bad_qualifier_type': t('adminPartnerRewards.manage.errors.bad_qualifier_type'),
    'errors.bad_qualifier_id': t('adminPartnerRewards.manage.errors.bad_qualifier_id'),
    'errors.course_not_found': t('adminPartnerRewards.manage.errors.course_not_found'),
    'errors.user_not_found': t('adminPartnerRewards.manage.errors.user_not_found'),
    'errors.bad_expires_at': t('adminPartnerRewards.manage.errors.bad_expires_at'),
    'errors.bad_codes': t('adminPartnerRewards.manage.errors.bad_codes'),
    'errors.duplicate': t('adminPartnerRewards.manage.errors.duplicate'),
    'errors.not_pending': t('adminPartnerRewards.manage.errors.not_pending'),
  };
  const tr = (key: string) => labels[key] ?? key;
  const goalNames: Record<string, string> = {
    course_completed: t('partnerRewards.goal.course_completed'),
    certificate: t('partnerRewards.goal.certificate'),
  };
  const statusNames: Record<string, string> = {
    pending: t('partnerRewards.status.pending'),
    claimed: t('partnerRewards.status.claimed'),
    expired: t('partnerRewards.status.expired'),
    cancelled: t('partnerRewards.status.cancelled'),
  };
  const partnerNames: Record<string, string> = { cilantro: t('partnerRewards.partners.cilantro') };
  const errText = (err: unknown) => {
    const code = claimErrorCode(err);
    const status = (err as { response?: { status?: number } })?.response?.status;
    if (status === 403) return tr('errors.forbidden');
    return labels[`errors.${code}`] ?? tr('errors.generic');
  };

  const pools = useQuery({ queryKey: ['admin-partner-pools'], queryFn: async () => (await partnerRewardsApi.codePools()).data.results });
  const offers = useQuery({ queryKey: ['admin-partner-offers'], queryFn: async () => (await partnerRewardsApi.offers()).data.results });

  const [codePartner, setCodePartner] = useState(PARTNERS[0]);
  const [codeText, setCodeText] = useState('');
  const loadCodes = useMutation({
    mutationFn: async () => {
      const codes = codeText.split(/\r?\n/).map((c) => c.trim()).filter(Boolean);
      return (await partnerRewardsApi.loadCodes(codePartner, codes)).data;
    },
    onSuccess: () => {
      setCodeText('');
      qc.invalidateQueries({ queryKey: ['admin-partner-pools'] });
    },
  });
  const tooMany = codeText.split(/\r?\n/).filter((c) => c.trim()).length > MAX_CODES;

  const [offer, setOffer] = useState({ user: '', partner: PARTNERS[0], qualifier_type: GOALS[0], qualifier_id: '', expires_at: '' });
  const createOffer = useMutation({
    mutationFn: async () =>
      (
        await partnerRewardsApi.createOffer({
          user: offer.user.trim(),
          partner: offer.partner,
          qualifier_type: offer.qualifier_type,
          qualifier_id: Number(offer.qualifier_id),
          ...(offer.expires_at ? { expires_at: new Date(offer.expires_at).toISOString() } : {}),
        })
      ).data,
    onSuccess: () => {
      setOffer({ ...offer, user: '', qualifier_id: '', expires_at: '' });
      qc.invalidateQueries({ queryKey: ['admin-partner-offers'] });
    },
  });
  const cancel = useMutation({
    mutationFn: async (id: number) => (await partnerRewardsApi.cancelOffer(id)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin-partner-offers'] }),
  });

  const input = 'w-full rounded-md border bg-background p-2';
  const partnerName = (p: string) => partnerNames[p] ?? p;

  return (
    <section className="space-y-6" aria-labelledby="pr-manage-title">
      <h2 id="pr-manage-title" className="text-lg font-semibold">{tr('title')}</h2>

      <div className="rounded-md border p-4 space-y-3">
        <h3 className="font-medium">{tr('codes.title')}</h3>
        <ul className="text-sm text-muted-foreground">
          {(pools.data ?? []).map((p) => (
            <li key={p.partner}>{partnerName(p.partner)}: {tr('codes.free')} {p.free}, {tr('codes.used')} {p.used}</li>
          ))}
        </ul>
        <form
          className="space-y-2"
          onSubmit={(e) => {
            e.preventDefault();
            loadCodes.mutate();
          }}
        >
          <label htmlFor="pr-code-partner" className="text-sm font-medium block">{tr('partner')}</label>
          <select id="pr-code-partner" className={input} value={codePartner} onChange={(e) => setCodePartner(e.target.value)}>
            {PARTNERS.map((p) => <option key={p} value={p}>{partnerName(p)}</option>)}
          </select>
          <label htmlFor="pr-code-text" className="text-sm font-medium block">{tr('codes.label')}</label>
          <textarea id="pr-code-text" dir="ltr" rows={5} className={`${input} font-mono`} value={codeText} onChange={(e) => setCodeText(e.target.value)} />
          {tooMany && <p role="alert" className="text-sm text-destructive">{tr('errors.too_many')}</p>}
          <button type="submit" disabled={!codeText.trim() || tooMany || loadCodes.isPending} className="rounded-md bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50">
            {tr('codes.submit')}
          </button>
        </form>
        {loadCodes.isSuccess && (
          <p role="status" className="text-sm">{tr('codes.added')} {loadCodes.data.added} · {tr('codes.skipped')} {loadCodes.data.skipped}</p>
        )}
        {loadCodes.isError && <p role="alert" className="text-sm text-destructive">{errText(loadCodes.error)}</p>}
      </div>

      <div className="rounded-md border p-4 space-y-3">
        <h3 className="font-medium">{tr('offer.title')}</h3>
        <form
          className="grid grid-cols-1 gap-3 sm:grid-cols-2"
          onSubmit={(e) => {
            e.preventDefault();
            createOffer.mutate();
          }}
        >
          <div>
            <label htmlFor="pr-offer-user" className="text-sm font-medium block">{tr('offer.user')}</label>
            <input id="pr-offer-user" dir="ltr" className={input} value={offer.user} onChange={(e) => setOffer({ ...offer, user: e.target.value })} />
          </div>
          <div>
            <label htmlFor="pr-offer-partner" className="text-sm font-medium block">{tr('partner')}</label>
            <select id="pr-offer-partner" className={input} value={offer.partner} onChange={(e) => setOffer({ ...offer, partner: e.target.value })}>
              {PARTNERS.map((p) => <option key={p} value={p}>{partnerName(p)}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="pr-offer-goal" className="text-sm font-medium block">{tr('offer.goal')}</label>
            <select id="pr-offer-goal" className={input} value={offer.qualifier_type} onChange={(e) => setOffer({ ...offer, qualifier_type: e.target.value })}>
              {GOALS.map((g) => <option key={g} value={g}>{goalNames[g]}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="pr-offer-course" className="text-sm font-medium block">{tr('offer.course')}</label>
            <input id="pr-offer-course" type="number" min={1} className={input} value={offer.qualifier_id} onChange={(e) => setOffer({ ...offer, qualifier_id: e.target.value })} />
          </div>
          <div>
            <label htmlFor="pr-offer-expires" className="text-sm font-medium block">{tr('offer.expires')}</label>
            <input id="pr-offer-expires" type="datetime-local" className={input} value={offer.expires_at} onChange={(e) => setOffer({ ...offer, expires_at: e.target.value })} />
          </div>
          <div className="sm:col-span-2">
            <button type="submit" disabled={!offer.user.trim() || !offer.qualifier_id || createOffer.isPending} className="rounded-md bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50">
              {tr('offer.submit')}
            </button>
          </div>
        </form>
        {createOffer.isSuccess && <p role="status" className="text-sm">{tr('offer.created')}</p>}
        {createOffer.isError && <p role="alert" className="text-sm text-destructive">{errText(createOffer.error)}</p>}
      </div>

      <div className="space-y-2">
        <h3 className="font-medium">{tr('offers.title')}</h3>
        {(offers.data ?? []).length === 0 ? (
          <p className="text-sm text-muted-foreground">{tr('offers.empty')}</p>
        ) : (
          <div className="overflow-x-auto rounded-md border">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-muted-foreground">
                  <th className="p-2 text-start">{tr('offers.learner')}</th>
                  <th className="p-2 text-start">{tr('partner')}</th>
                  <th className="p-2 text-start">{tr('offer.goal')}</th>
                  <th className="p-2 text-start">{tr('offers.status')}</th>
                  <th className="p-2 text-start">{tr('offer.expires')}</th>
                  <th className="p-2" />
                </tr>
              </thead>
              <tbody>
                {(offers.data ?? []).map((o) => (
                  <tr key={o.id} className="border-t">
                    <td className="p-2" dir="ltr">{o.user_email}</td>
                    <td className="p-2">{partnerName(o.partner)}</td>
                    <td className="p-2">{goalNames[o.qualifier_type] ?? o.qualifier_type} #{o.qualifier_id}</td>
                    <td className="p-2">{statusNames[o.status] ?? o.status}</td>
                    <td className="p-2">{o.expires_at ? new Date(o.expires_at).toLocaleString(i18n.language) : '-'}</td>
                    <td className="p-2">
                      {o.status === 'pending' && (
                        <button type="button" className="text-destructive underline" disabled={cancel.isPending} onClick={() => cancel.mutate(o.id)}>
                          {tr('offers.cancel')}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {cancel.isError && <p role="alert" className="text-sm text-destructive">{errText(cancel.error)}</p>}
      </div>
    </section>
  );
}
