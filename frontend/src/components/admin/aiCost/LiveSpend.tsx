import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Loader2 } from 'lucide-react';
import { aiCostApi, apiErrorText, DIMENSIONS, type Cap, type Dimension, type Money as MoneyT } from '@/api/aiCost';
import { Card, CardContent } from '@/components/ui/card';
import { btnClass, inputClass } from './useGuarded';

export function Bar({ pct, label }: { pct: number | null; label: string }) {
  const v = pct == null ? 0 : Math.max(0, Math.min(100, pct));
  const color = pct != null && pct >= 100 ? 'bg-red-600' : pct != null && pct >= 80 ? 'bg-amber-500' : 'bg-teal-600';
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(v)}
      className="h-2 w-full rounded bg-gray-200 dark:bg-gray-700"
    >
      <div className={`h-2 rounded ${color}`} style={{ width: `${v}%` }} />
    </div>
  );
}

/** USD always, EGP when the API gives it. */
export function MoneyText({ usd, egp }: { usd: number; egp: string | null }) {
  return (
    <bdi dir="ltr">
      ${usd.toFixed(2)}
      {egp != null ? ` / ${egp} EGP` : ''}
    </bdi>
  );
}

export function limitLabel(c: Pick<Cap, 'level' | 'target' | 'metric' | 'period' | 'feature_group'>): string {
  const who = c.target ? `${c.level}:${c.target}` : c.level;
  return `${who}${c.feature_group ? ` [${c.feature_group}]` : ''} ${c.metric}/${c.period}`;
}

function Loading({ label }: { label: string }) {
  return (
    <div className="flex justify-center py-6" role="status" aria-label={label}>
      <Loader2 className="w-6 h-6 animate-spin text-gray-400" aria-hidden="true" />
    </div>
  );
}

function LimitLinks({ ids }: { ids: number[] }) {
  const { t } = useTranslation();
  if (!ids.length) return <span className="text-gray-400">-</span>;
  return (
    <span className="flex flex-wrap gap-1">
      {ids.map((id) => (
        <a key={id} href={`#aic-limit-${id}`} className="text-teal-700 underline dark:text-teal-300" aria-label={t('aiCost.goToLimit', { id })}>
          #{id}
        </a>
      ))}
    </span>
  );
}

function periodText(m: MoneyT) {
  return <MoneyText usd={m.usd} egp={m.egp} />;
}

export default function LiveSpend() {
  const { t, i18n } = useTranslation();
  const [by, setBy] = useState<Dimension>('feature');
  const [csvErr, setCsvErr] = useState('');
  const loadingLabel = t('aiCost.loading');

  const summary = useQuery({ queryKey: ['aic-summary'], queryFn: async () => (await aiCostApi.summary()).data });
  const breakdown = useQuery({ queryKey: ['aic-breakdown'], queryFn: async () => (await aiCostApi.breakdown({ top: 10 })).data });
  const projection = useQuery({ queryKey: ['aic-projection'], queryFn: async () => (await aiCostApi.projection()).data });
  const alerts = useQuery({ queryKey: ['aic-alerts'], queryFn: async () => (await aiCostApi.alerts()).data });

  const fmt = (iso: string) => new Date(iso).toLocaleString(i18n.language?.startsWith('ar') ? 'ar-EG' : 'en-US');

  const download = async () => {
    setCsvErr('');
    try {
      const r = await aiCostApi.breakdownCsv({ by });
      const url = window.URL.createObjectURL?.(r.data as Blob);
      if (!url) return;
      const a = document.createElement('a');
      a.href = url;
      a.download = `ai-cost-${by}.csv`;
      a.click();
      window.URL.revokeObjectURL?.(url);
    } catch (e) {
      setCsvErr(apiErrorText(e, t('aiCost.loadFailed')));
    }
  };

  return (
    <section className="space-y-6" aria-labelledby="aic-live-h" data-testid="aic-live">
      <h2 id="aic-live-h" className="text-lg font-semibold text-start">{t('aiCost.liveTitle')}</h2>

      {summary.isLoading ? <Loading label={loadingLabel} /> : summary.isError || !summary.data ? (
        <p role="alert" className="text-sm text-red-600 text-start">{apiErrorText(summary.error, t('aiCost.loadFailed'))}</p>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <Card><CardContent className="pt-4 text-sm text-start" data-testid="aic-today">
              <p className="text-gray-500 dark:text-gray-400">{t('aiCost.today')}</p>
              <p className="text-xl font-bold">{periodText(summary.data.today)}</p>
              <p><bdi dir="ltr">{summary.data.today.calls}</bdi> {t('aiCost.calls')} / <bdi dir="ltr">{summary.data.today.tokens}</bdi> {t('aiCost.tokens')}</p>
            </CardContent></Card>
            <Card><CardContent className="pt-4 text-sm text-start" data-testid="aic-month">
              <p className="text-gray-500 dark:text-gray-400">{t('aiCost.month')}</p>
              <p className="text-xl font-bold">{periodText(summary.data.month)}</p>
              <p><bdi dir="ltr">{summary.data.month.calls}</bdi> {t('aiCost.calls')} / <bdi dir="ltr">{summary.data.month.tokens}</bdi> {t('aiCost.tokens')}</p>
            </CardContent></Card>
          </div>

          <div>
            <h3 className="mb-2 font-medium text-start">{t('aiCost.capsTitle')}</h3>
            {summary.data.caps.length === 0 ? (
              <p className="text-sm text-gray-500 dark:text-gray-400 text-start" data-testid="aic-caps-empty">{t('aiCost.capsEmpty')}</p>
            ) : (
              <ul className="space-y-3" data-testid="aic-caps">
                {summary.data.caps.map((c) => (
                  <li key={c.limit_id} className="text-sm text-start" data-testid={`aic-cap-${c.limit_id}`}>
                    <div className="flex items-center justify-between gap-2">
                      <a href={`#aic-limit-${c.limit_id}`} className="text-teal-700 underline dark:text-teal-300">
                        <bdi dir="ltr">{limitLabel(c)}</bdi>
                      </a>
                      <span>
                        {c.pct == null ? t('aiCost.perUser') : <bdi dir="ltr">{Math.round(c.pct)}%</bdi>}
                        {' '}
                        <bdi dir="ltr">({c.used ?? '-'} / {c.amount})</bdi>
                      </span>
                    </div>
                    <Bar pct={c.pct} label={limitLabel(c)} />
                  </li>
                ))}
              </ul>
            )}
            {summary.data.caps_truncated && <p className="text-xs text-gray-500 text-start">{t('aiCost.capsTruncated')}</p>}
          </div>
        </>
      )}

      {projection.isLoading ? <Loading label={loadingLabel} /> : projection.isError || !projection.data ? (
        <p role="alert" className="text-sm text-red-600 text-start">{apiErrorText(projection.error, t('aiCost.loadFailed'))}</p>
      ) : (
        <div className="text-sm text-start" data-testid="aic-projection">
          <h3 className="mb-1 font-medium">{t('aiCost.projectionTitle')}</h3>
          <p>{t('aiCost.projectedMonthEnd')}: <MoneyText usd={projection.data.projected_month_end.usd} egp={projection.data.projected_month_end.egp} /></p>
          {projection.data.low_confidence && <p className="text-amber-700 dark:text-amber-300">{t('aiCost.lowConfidence')}</p>}
          {projection.data.against_global_month_caps.filter((x) => x.will_exceed).map((x) => (
            <p key={x.limit_id} role="alert" className="text-red-600">
              {t('aiCost.willExceed', { pct: Math.round(x.projected_pct) })} <a href={`#aic-limit-${x.limit_id}`} className="underline">#{x.limit_id}</a>
            </p>
          ))}
        </div>
      )}

      <div>
        <div className="mb-2 flex flex-wrap items-end justify-between gap-2">
          <h3 className="font-medium text-start">{t('aiCost.breakdownTitle')}</h3>
          <div className="flex items-end gap-2">
            <div>
              <label htmlFor="aic-csv-by" className="block text-xs text-start">{t('aiCost.csvBy')}</label>
              <select id="aic-csv-by" className={inputClass} value={by} onChange={(e) => setBy(e.target.value as Dimension)}>
                {DIMENSIONS.map((d) => <option key={d} value={d}>{t(`aiCost.dims.${d}`)}</option>)}
              </select>
            </div>
            <button type="button" className={btnClass} onClick={download} data-testid="aic-csv">{t('aiCost.csvExport')}</button>
          </div>
        </div>
        {csvErr && <p role="alert" className="text-sm text-red-600 text-start">{csvErr}</p>}
        {breakdown.isLoading ? <Loading label={loadingLabel} /> : breakdown.isError || !breakdown.data ? (
          <p role="alert" className="text-sm text-red-600 text-start">{apiErrorText(breakdown.error, t('aiCost.loadFailed'))}</p>
        ) : (
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {DIMENSIONS.map((d) => {
              const part = breakdown.data.breakdown[d];
              const rows = part?.rows ?? [];
              return (
                <div key={d} data-testid={`aic-dim-${d}`}>
                  <h4 className="text-sm font-semibold text-start">{d === 'user' ? t('aiCost.topSpenders') : t(`aiCost.dims.${d}`)}</h4>
                  {rows.length === 0 ? (
                    <p className="text-sm text-gray-500 dark:text-gray-400 text-start">{t('aiCost.noSpend')}</p>
                  ) : (
                    <table className="w-full text-sm text-start">
                      <tbody>
                        {rows.map((r, i) => (
                          <tr key={`${r.key ?? 'none'}-${i}`} className="border-t border-gray-200 dark:border-gray-700">
                            <td className="px-2 py-1"><bdi dir="ltr">{r.label ?? r.key ?? t('aiCost.none')}</bdi></td>
                            <td className="px-2 py-1"><MoneyText usd={r.usd} egp={r.egp} /></td>
                            <td className="px-2 py-1"><LimitLinks ids={r.limit_ids} /></td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                  {part?.truncated && <p className="text-xs text-gray-500 text-start">{t('aiCost.truncated')}</p>}
                </div>
              );
            })}
          </div>
        )}
      </div>

      <div>
        <h3 className="mb-1 font-medium text-start">{t('aiCost.alertsTitle')}</h3>
        {alerts.isLoading ? <Loading label={loadingLabel} /> : alerts.isError || !alerts.data ? (
          <p role="alert" className="text-sm text-red-600 text-start">{apiErrorText(alerts.error, t('aiCost.loadFailed'))}</p>
        ) : alerts.data.results.length === 0 ? (
          <p className="text-sm text-gray-500 dark:text-gray-400 text-start" data-testid="aic-alerts-empty">{t('aiCost.alertsEmpty')}</p>
        ) : (
          <ul className="space-y-1 text-sm text-start" data-testid="aic-alerts">
            {alerts.data.results.map((a) => (
              <li key={a.id}>
                <bdi>{fmt(a.fired_at)}</bdi>{' '}
                {a.limit_id != null ? (
                  <a href={`#aic-limit-${a.limit_id}`} className="text-teal-700 underline dark:text-teal-300">
                    <bdi dir="ltr">{a.limit ? limitLabel({ ...a.limit, level: a.limit.level as Cap['level'], metric: a.limit.metric as Cap['metric'], period: a.limit.period as Cap['period'] }) : `#${a.limit_id}`}</bdi>
                  </a>
                ) : (
                  <bdi dir="ltr">{a.floor}</bdi>
                )}{' '}
                <bdi dir="ltr">{a.threshold}%</bdi>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
