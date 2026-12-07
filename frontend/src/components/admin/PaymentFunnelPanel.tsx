import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import adminApi from '@/api/admin';

/**
 * Payment funnel on the Finance page (P07-S2-T14). Shows nothing while the server
 * flag PAYMENT_FUNNEL_ENABLED is off (404) or the admin lacks the finance permission (403).
 */

interface Stage { stage: string; events: number; people: number; of_previous_pct: number | null }

export default function PaymentFunnelPanel() {
  const { t, i18n } = useTranslation();
  const [stages, setStages] = useState<Stage[] | null>(null);
  const [days, setDays] = useState(30);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await adminApi.finance.funnel<{ stages: Stage[] }>({ days });
        if (!cancelled) setStages(res.data.stages);
      } catch {
        if (!cancelled) setStages(null);
      }
    })();
    return () => { cancelled = true; };
  }, [days]);

  if (!stages) return null;
  const nf = new Intl.NumberFormat(i18n.language === 'ar' ? 'ar-EG' : 'en-US', { maximumFractionDigits: 1 });

  return (
    <section className="rounded-2xl border border-border bg-card p-5" aria-labelledby="funnel-title" data-testid="funnel-panel">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h3 id="funnel-title" className="text-sm font-semibold text-foreground">{t('adminFinance.funnel.title')}</h3>
        <select
          aria-label={t('adminFinance.funnel.period')}
          className="rounded-md border border-border bg-background px-2 py-1 text-xs"
          value={days}
          onChange={(e) => setDays(Number(e.target.value))}
        >
          {[7, 30, 90].map((d) => (
            <option key={d} value={d}>{t('adminFinance.funnel.lastDays', { count: d })}</option>
          ))}
        </select>
      </div>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-start text-muted-foreground">
            <th className="py-1 text-start font-medium">{t('adminFinance.funnel.step')}</th>
            <th className="py-1 text-start font-medium">{t('adminFinance.funnel.people')}</th>
            <th className="py-1 text-start font-medium">{t('adminFinance.funnel.share')}</th>
          </tr>
        </thead>
        <tbody>
          {stages.map((s) => (
            <tr key={s.stage} className="border-t border-border/60">
              <td className="py-1.5">{t(`adminFinance.funnel.stages.${s.stage}`)}</td>
              <td className="py-1.5">{nf.format(s.people)}</td>
              <td className="py-1.5 text-muted-foreground">
                {s.of_previous_pct == null ? '—' : `${nf.format(s.of_previous_pct)}%`}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
