import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { BulkOverrideInput, LimitAction, LimitMetric, LimitPeriod } from '@/api/aiCost';
import { parseThresholds } from './LimitForm';
import { inputClass, primaryClass } from './useGuarded';

export type OverrideBody = Omit<BulkOverrideInput, 'user_ids' | 'reason'>;

/** raise / lower / block / unlimited for one or many users. Nothing is pre-filled. */
export default function OverrideForm({
  idPrefix, allowUnlimited, submitLabel, onSubmit,
}: {
  idPrefix: string;
  allowUnlimited: boolean;
  submitLabel: string;
  onSubmit: (b: OverrideBody) => void;
}) {
  const { t } = useTranslation();
  const [type, setType] = useState<'' | OverrideBody['override_type']>('');
  const [amount, setAmount] = useState('');
  const [metric, setMetric] = useState<LimitMetric | ''>('');
  const [period, setPeriod] = useState<LimitPeriod | ''>('');
  const [action, setAction] = useState<LimitAction | ''>('');
  const [thresholds, setThresholds] = useState('');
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
    setErr('');
    onSubmit({
      override_type: type, amount: amount.trim(), metric, period: period as LimitPeriod,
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
              {(['day', 'month'] as const).map((p) => <option key={p} value={p}>{t(`aiCost.periods.${p}`)}</option>)}
            </select>
          </div>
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
