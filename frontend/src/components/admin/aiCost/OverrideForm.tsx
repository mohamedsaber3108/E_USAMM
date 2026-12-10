import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { BulkOverrideInput, LimitAction, LimitMetric, LimitPeriod, LimitRow } from '@/api/aiCost';
import { parseThresholds, toIso, toLocal } from './LimitForm';
import { inputClass, primaryClass } from './useGuarded';

export type OverrideBody = Omit<BulkOverrideInput, 'user_ids' | 'reason'>;

/** raise / lower / block / unlimited for one or many users. Nothing is pre-filled. */
export default function OverrideForm({
  idPrefix, allowUnlimited, submitLabel, onSubmit, initial,
}: {
  idPrefix: string;
  allowUnlimited: boolean;
  submitLabel: string;
  onSubmit: (b: OverrideBody) => void;
  /** Edit mode: start from an existing override row. Without it nothing is pre-filled. */
  initial?: LimitRow;
}) {
  const { t } = useTranslation();
  const [type, setType] = useState<'' | OverrideBody['override_type']>(initial?.override_type ?? '');
  const [amount, setAmount] = useState(initial ? String(initial.amount) : '');
  const [metric, setMetric] = useState<LimitMetric | ''>(initial?.metric ?? '');
  const [period, setPeriod] = useState<LimitPeriod | ''>(initial?.period ?? '');
  const [pStart, setPStart] = useState(toLocal(initial?.period_start ?? null));
  const [pEnd, setPEnd] = useState(toLocal(initial?.period_end ?? null));
  const [action, setAction] = useState<LimitAction | ''>(initial?.action_at_100 ?? '');
  const [thresholds, setThresholds] = useState(initial ? initial.thresholds.join(', ') : '');
  const [err, setErr] = useState('');
  const id = (n: string) => `${idPrefix}-${n}`;
  const needsNumbers = type === 'raise' || type === 'lower';

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!type) return setErr(t('aiCost.formIncomplete'));
    if (!needsNumbers) {
      setErr('');
      return onSubmit({ override_type: type });
    }
    const th = parseThresholds(thresholds);
    if (!metric || !period || !action) return setErr(t('aiCost.formIncomplete'));
    if (!/^\d+(\.\d{1,4})?$/.test(amount.trim())) return setErr(t('aiCost.amountInvalid'));
    if (th === null) return setErr(t('aiCost.thresholdsInvalid'));
    if (period === 'custom' && (!pStart || !pEnd)) return setErr(t('aiCost.customDatesRequired'));
    setErr('');
    onSubmit({
      override_type: type, amount: amount.trim(), metric, period: period as LimitPeriod,
      ...(period === 'custom' ? { period_start: toIso(pStart), period_end: toIso(pEnd) } : {}),
      action_at_100: action, thresholds: th,
    });
  };

  return (
    <form onSubmit={submit} className="space-y-3 max-w-xl" noValidate data-testid={`${idPrefix}-form`}>
      <div>
        <label htmlFor={id('type')} className="block text-sm font-medium text-start">{t('aiCost.overrideType')}</label>
        <select id={id('type')} className={inputClass} value={type} onChange={(e) => setType(e.target.value as typeof type)}>
          <option value="">{t('aiCost.choose')}</option>
          <option value="raise">{t('aiCost.overrides.raise')}</option>
          <option value="lower">{t('aiCost.overrides.lower')}</option>
          <option value="block">{t('aiCost.overrides.block')}</option>
          {allowUnlimited && <option value="unlimited">{t('aiCost.overrides.unlimited')}</option>}
        </select>
      </div>
      {needsNumbers && (
        <>
          <div>
            <label htmlFor={id('metric')} className="block text-sm font-medium text-start">{t('aiCost.metric')}</label>
            <select id={id('metric')} className={inputClass} value={metric} onChange={(e) => setMetric(e.target.value as LimitMetric | '')}>
              <option value="">{t('aiCost.choose')}</option>
              {(['cost_usd', 'tokens', 'messages'] as const).map((m) => <option key={m} value={m}>{t(`aiCost.metrics.${m}`)}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor={id('amount')} className="block text-sm font-medium text-start">{t('aiCost.amount')}</label>
            <input id={id('amount')} type="text" inputMode="decimal" dir="ltr" className={inputClass} value={amount} onChange={(e) => setAmount(e.target.value)} />
          </div>
          <div>
            <label htmlFor={id('period')} className="block text-sm font-medium text-start">{t('aiCost.period')}</label>
            <select id={id('period')} className={inputClass} value={period} onChange={(e) => setPeriod(e.target.value as LimitPeriod | '')}>
              <option value="">{t('aiCost.choose')}</option>
              {(['day', 'month', 'custom'] as const).map((p) => <option key={p} value={p}>{t(`aiCost.periods.${p}`)}</option>)}
            </select>
          </div>
          {period === 'custom' && (
            <>
              <div>
                <label htmlFor={id('pstart')} className="block text-sm font-medium text-start">{t('aiCost.periodStart')}</label>
                <input id={id('pstart')} type="datetime-local" dir="ltr" className={inputClass} value={pStart} onChange={(e) => setPStart(e.target.value)} />
              </div>
              <div>
                <label htmlFor={id('pend')} className="block text-sm font-medium text-start">{t('aiCost.periodEnd')}</label>
                <input id={id('pend')} type="datetime-local" dir="ltr" className={inputClass} value={pEnd} onChange={(e) => setPEnd(e.target.value)} />
              </div>
            </>
          )}
          <div>
            <label htmlFor={id('thresholds')} className="block text-sm font-medium text-start">{t('aiCost.thresholds')}</label>
            <input id={id('thresholds')} type="text" dir="ltr" className={inputClass} value={thresholds} onChange={(e) => setThresholds(e.target.value)} />
            <p className="text-xs text-gray-500 dark:text-gray-400 text-start">{t('aiCost.thresholdsHelp')}</p>
          </div>
          <div>
            <label htmlFor={id('action')} className="block text-sm font-medium text-start">{t('aiCost.actionAt100')}</label>
            <select id={id('action')} className={inputClass} value={action} onChange={(e) => setAction(e.target.value as LimitAction | '')}>
              <option value="">{t('aiCost.choose')}</option>
              {(['hard_stop', 'fallback_cheaper', 'alert_only'] as const).map((a) => <option key={a} value={a}>{t(`aiCost.actions.${a}`)}</option>)}
            </select>
          </div>
        </>
      )}
      {err && <p role="alert" className="text-sm text-red-600 text-start">{err}</p>}
      <button type="submit" className={primaryClass}>{submitLabel}</button>
    </form>
  );
}
