import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import type { AdminPricingRates } from '@/api/admin';
import { formatMoney, toMinor } from '@/lib/money';
import { formatQuote, usableQuote } from '@/lib/pricing';
import { controlClass } from './shared';

/** Same rule the server enforces: 0–1000 USD, at most 2 decimals. */
export function surchargeError(value: string): 'format' | 'max' | null {
  const s = value.trim();
  if (!/^\d+(\.\d{1,2})?$/.test(s)) return 'format';
  if (Number(s) > 1000) return 'max';
  return null;
}

type Draft = Record<string, { rate: string; note: string }>;

interface Props {
  rates: AdminPricingRates | null;
  draft: Draft;
  setDraft: (d: Draft) => void;
  onSave: (currency: string) => void;
  onSaveSurcharge: (value: string) => void;
  onSync: () => void;
  busy: string | number | null;
  lang: string;
}

export function RatesTab({ rates, draft, setDraft, onSave, onSaveSurcharge, onSync, busy, lang }: Props) {
  const { t } = useTranslation();
  const [surcharge, setSurcharge] = useState('');
  useEffect(() => { if (rates) setSurcharge(rates.usd_surcharge); }, [rates]);
  if (!rates) return <p className="text-sm text-muted-foreground">{t('adminPricing.loading', 'Loading…')}</p>;
  const surchargeProblem = surchargeError(surcharge);
  const surchargeChanged = surcharge.trim() !== '' && Number(surcharge) !== Number(rates.usd_surcharge);

  const currencies = rates.rates.map((r) => r.currency);
  const set = (cur: string, patch: Partial<{ rate: string; note: string }>) =>
    setDraft({ ...draft, [cur]: { rate: draft[cur]?.rate ?? '', note: draft[cur]?.note ?? '', ...patch } });

  return (
    <div className="space-y-6">
      <p className="text-sm text-muted-foreground">
        {t('adminPricing.ratesHelp', 'A rate means: 1 EGP = rate × currency. Saving a rate recalculates every derived price automatically. EGP base prices never change. A currency without a current rate simply shows EGP.')}
      </p>
      <Card>
        <CardHeader><CardTitle className="text-base">{t('adminPricing.surchargeTitle', 'Fixed USD surcharge')}</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          <p className="text-sm text-muted-foreground">
            {t('adminPricing.surchargeHelp', 'Added once to every converted price (all courses, all non-EGP currencies), converted with the current rates, then rounded up. EGP prices and the amount charged at checkout are not affected.')}
          </p>
          <div className="flex flex-wrap items-end gap-2">
            <label className="text-sm">
              <span className="block mb-1 font-medium">{t('adminPricing.surchargeLabel', 'Amount (USD)')}</span>
              <input
                className={`${controlClass} w-32`}
                inputMode="decimal"
                value={surcharge}
                aria-invalid={!!surchargeProblem}
                aria-describedby="surcharge-error"
                onChange={(e) => setSurcharge(e.target.value)}
              />
            </label>
            <Button size="sm" onClick={() => onSaveSurcharge(surcharge.trim())}
              disabled={!!surchargeProblem || !surchargeChanged || busy === 'surcharge'}>
              {t('adminPricing.surchargeSave', 'Save surcharge')}
            </Button>
          </div>
          {surchargeProblem && (
            <p id="surcharge-error" role="alert" className="text-xs text-destructive">
              {surchargeProblem === 'max'
                ? t('adminPricing.surchargeTooHigh', 'The surcharge cannot exceed 1000 USD.')
                : t('adminPricing.surchargeInvalid', 'Enter a non-negative amount with at most 2 decimals.')}
            </p>
          )}
          <p className="text-xs text-muted-foreground">
            {t('adminPricing.roundingNote', 'Rounding: always up. USD is shown in whole dollars.')}
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between gap-3 space-y-0">
          <CardTitle className="text-base">{t('adminPricing.tab.rates', 'Exchange rates')}</CardTitle>
          {rates.rate_sync_enabled && (
            <Button size="sm" variant="outline" onClick={onSync} disabled={busy === 'sync'}>
              {t('adminPricing.syncRates', 'Update rates now')}
            </Button>
          )}
        </CardHeader>
        <CardContent className="space-y-4">
          {rates.rates.map((r) => (
            <div key={r.currency} className="grid gap-3 md:grid-cols-[6rem_1fr_auto] items-end border-b border-border/50 pb-4 last:border-0 last:pb-0">
              <div>
                <div className="font-semibold">{r.currency}</div>
                {r.available
                  ? <Badge variant="secondary" className="mt-1">{t('adminPricing.active', 'Active')}</Badge>
                  : <Badge variant="outline" className="mt-1">{r.rate ? t('adminPricing.stale', 'Stale') : t('adminPricing.noRate', 'No rate')}</Badge>}
              </div>
              <div className="text-sm text-muted-foreground">
                {r.rate
                  ? t('adminPricing.currentRate', 'Current: 1 EGP = {{rate}} {{cur}} ({{source}}, {{when}})', {
                      rate: r.rate, cur: r.currency, source: r.source ?? '—',
                      when: r.fetched_at ? new Date(r.fetched_at).toLocaleString(lang) : '—',
                    })
                  : t('adminPricing.noRateYet', 'No rate has been set yet.')}
              </div>
              <div className="flex flex-wrap gap-2">
                <input
                  className={`${controlClass} w-36`}
                  inputMode="decimal"
                  placeholder="0.00000000"
                  aria-label={`${r.currency} ${t('adminPricing.newRate', 'new rate')}`}
                  value={draft[r.currency]?.rate ?? ''}
                  onChange={(e) => set(r.currency, { rate: e.target.value })}
                />
                <Button size="sm" onClick={() => onSave(r.currency)} disabled={!draft[r.currency]?.rate || busy === `rate-${r.currency}`}>
                  {t('adminPricing.saveRate', 'Save rate')}
                </Button>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="text-base">{t('adminPricing.ladder', 'Price ladder preview')}</CardTitle></CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-muted-foreground">
                <th className="py-2 pe-3 text-start font-medium">EGP</th>
                {currencies.map((c) => <th key={c} className="py-2 px-3 text-start font-medium">{c}</th>)}
              </tr>
            </thead>
            <tbody>
              {rates.ladder_preview.map((row) => (
                <tr key={row.price} className="border-b border-border/50">
                  <td className="py-2 pe-3 font-semibold">
                    {formatMoney(toMinor(row.price), 'EGP', lang, { wholeIfInteger: true })}
                  </td>
                  {currencies.map((c) => {
                    const q = usableQuote(row.quotes, c);
                    return (
                      <td key={c} className="py-2 px-3 text-muted-foreground">
                        {q ? formatQuote(q, lang) : '—'}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
          <p className="pt-3 text-xs text-muted-foreground">
            {t('adminPricing.ladderNote', 'Display-only estimates. Customers are always charged in EGP.')}
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
