import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { pricingAdminApi, type FeatureValue, type PricingVersion } from '@/api';
import ApiError, { readApiError } from './ApiError';
import { minorToPounds } from './money';

const show = (v: FeatureValue) => String(v);
const money = (m: number | null) => (m == null ? '-' : minorToPounds(m));

export default function ComparePanel({ code, versions }: { code: string; versions: PricingVersion[] }) {
  const { t } = useTranslation();
  const nums = versions.map((v) => v.version);
  const [a, setA] = useState(nums[1] ?? nums[0]);
  const [b, setB] = useState(nums[0]);

  const q = useQuery({
    queryKey: ['pricing-compare', code, a, b],
    queryFn: async () => (await pricingAdminApi.compare(code, a, b)).data,
    enabled: nums.length > 1 && a !== b,
    retry: false,
  });
  const d = q.data;
  const none =
    d &&
    !d.features.added.length && !d.features.removed.length && !d.features.changed.length &&
    !d.prices.added.length && !d.prices.removed.length && !d.prices.changed.length;
  const sel = 'rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-2 py-1 text-sm';

  return (
    <section aria-label={t('adminPackages.compare')} className="space-y-3" data-testid="compare-panel">
      <h3 className="text-lg font-semibold text-start">{t('adminPackages.compare')}</h3>
      {nums.length < 2 ? (
        <p className="text-sm text-gray-500 text-start">{t('adminPackages.compareNeedTwo')}</p>
      ) : (
        <div className="flex flex-wrap items-center gap-3">
          <label className="text-sm">
            {t('adminPackages.from')}{' '}
            <select data-testid="compare-a" className={sel} value={a} onChange={(e) => setA(Number(e.target.value))}>
              {nums.map((n) => <option key={n} value={n}>v{n}</option>)}
            </select>
          </label>
          <label className="text-sm">
            {t('adminPackages.to')}{' '}
            <select data-testid="compare-b" className={sel} value={b} onChange={(e) => setB(Number(e.target.value))}>
              {nums.map((n) => <option key={n} value={n}>v{n}</option>)}
            </select>
          </label>
        </div>
      )}
      {a === b && nums.length > 1 && <p className="text-sm text-gray-500 text-start">{t('adminPackages.pickTwo')}</p>}
      {q.isError && <ApiError error={readApiError(q.error)} fallback={t('adminPackages.compareFailed')} />}
      {d && (
        <div className="space-y-2 text-sm text-start" data-testid="compare-result">
          {none && <p>{t('adminPackages.noDifferences')}</p>}
          {d.features.added.map((f) => (
            <p key={`fa-${f.key}`}>+ <bdi dir="ltr" className="font-mono">{f.key} = {show(f.value)}</bdi></p>
          ))}
          {d.features.removed.map((f) => (
            <p key={`fr-${f.key}`}>- <bdi dir="ltr" className="font-mono">{f.key} = {show(f.value)}</bdi></p>
          ))}
          {d.features.changed.map((f) => (
            <p key={`fc-${f.key}`}>~ <bdi dir="ltr" className="font-mono">{f.key}: {show(f.from)} → {show(f.to)}</bdi></p>
          ))}
          {d.prices.added.map((p) => (
            <p key={`pa-${p.interval}`}>+ {t(`adminPackages.intervals.${p.interval}`)}: <bdi dir="ltr">{money(p.amount_minor)} EGP</bdi></p>
          ))}
          {d.prices.removed.map((p) => (
            <p key={`pr-${p.interval}`}>- {t(`adminPackages.intervals.${p.interval}`)}: <bdi dir="ltr">{money(p.amount_minor)} EGP</bdi></p>
          ))}
          {d.prices.changed.map((p) => (
            <p key={`pc-${p.interval}`}>
              ~ {t(`adminPackages.intervals.${p.interval}`)}:{' '}
              <bdi dir="ltr">
                {money(p.from.amount_minor)} → {money(p.to.amount_minor)} EGP
                {p.from.student_amount_minor !== p.to.student_amount_minor
                  ? ` (${money(p.from.student_amount_minor)} → ${money(p.to.student_amount_minor)})`
                  : ''}
              </bdi>
            </p>
          ))}
        </div>
      )}
    </section>
  );
}
