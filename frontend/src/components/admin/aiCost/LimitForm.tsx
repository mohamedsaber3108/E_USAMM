import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { FeatureGroup, LimitAction, LimitInput, LimitLevel, LimitMetric, LimitPeriod, LimitRow } from '@/api/aiCost';
import { LEVELS } from '@/api/aiCost';
import { btnClass, inputClass, primaryClass } from './useGuarded';

export interface FormState {
  level: LimitLevel | '';
  target: string;
  metric: LimitMetric | '';
  amount: string;
  period: LimitPeriod | '';
  period_start: string;
  period_end: string;
  thresholds: string;
  action: LimitAction | '';
  active_from: string;
  active_to: string;
  enabled: boolean;
}

// Nothing is pre-filled: every choice is the owner's.
export const emptyForm: FormState = {
  level: '', target: '', metric: '', amount: '', period: '', period_start: '', period_end: '',
  thresholds: '', action: '', active_from: '', active_to: '', enabled: true,
};

export const toLocal = (iso: string | null): string => {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const p = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
};
export const toIso = (v: string): string | null => (v ? new Date(v).toISOString() : null);

export function formFromRow(r: LimitRow): FormState {
  return {
    level: r.level, target: r.target, metric: r.metric, amount: r.amount, period: r.period,
    period_start: toLocal(r.period_start), period_end: toLocal(r.period_end),
    thresholds: r.thresholds.join(', '), action: r.action_at_100,
    active_from: toLocal(r.active_from), active_to: toLocal(r.active_to), enabled: r.enabled,
  };
}

/** Whole numbers 1-99 split by comma or space. Returns null when something is not valid. */
export function parseThresholds(v: string): number[] | null {
  const parts = v.split(/[\s,]+/).filter(Boolean);
  const out: number[] = [];
  for (const p of parts) {
    if (!/^\d{1,2}$/.test(p)) return null;
    const n = Number(p);
    if (n < 1 || n > 99) return null;
    out.push(n);
  }
  return out;
}

/** The body for the API (without reason), or an error key. */
export function buildBody(f: FormState): { body: Omit<LimitInput, 'reason'> } | { error: string } {
  if (!f.level || !f.metric || !f.period || !f.action) return { error: 'aiCost.formIncomplete' };
  if (f.level !== 'global' && !f.target.trim()) return { error: 'aiCost.targetRequired' };
  if (!/^\d+(\.\d{1,4})?$/.test(f.amount.trim())) return { error: 'aiCost.amountInvalid' };
  const thresholds = parseThresholds(f.thresholds);
  if (thresholds === null) return { error: 'aiCost.thresholdsInvalid' };
  if (f.period === 'custom' && (!f.period_start || !f.period_end)) return { error: 'aiCost.customDatesRequired' };
  return {
    body: {
      level: f.level, target: f.level === 'global' ? '' : f.target.trim(), metric: f.metric,
      amount: f.amount.trim(), period: f.period, thresholds, action_at_100: f.action,
      period_start: f.period === 'custom' ? toIso(f.period_start) : null,
      period_end: f.period === 'custom' ? toIso(f.period_end) : null,
      active_from: toIso(f.active_from), active_to: toIso(f.active_to), enabled: f.enabled,
    },
  };
}

interface Props {
  idPrefix: string;
  initial: FormState;
  groups: FeatureGroup[];
  /** Global cap card: the level is fixed. */
  fixedGlobal?: boolean;
  submitLabel: string;
  onSubmit: (body: Omit<LimitInput, 'reason'>) => void;
  onCancel?: () => void;
}

export default function LimitForm({ idPrefix, initial, groups, fixedGlobal, submitLabel, onSubmit, onCancel }: Props) {
  const { t, i18n } = useTranslation();
  const [f, setF] = useState<FormState>(fixedGlobal ? { ...initial, level: 'global' } : initial);
  const [err, setErr] = useState('');
  const set = <K extends keyof FormState>(k: K, v: FormState[K]) => setF((s) => ({ ...s, [k]: v }));
  const isAr = i18n.language?.startsWith('ar');
  const id = (n: string) => `${idPrefix}-${n}`;

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const r = buildBody(f);
    if ('error' in r) {
      setErr(t(r.error));
      return;
    }
    setErr('');
    onSubmit(r.body);
  };

  const field = (name: string, label: string, control: React.ReactNode) => (
    <div>
      <label htmlFor={id(name)} className="block text-sm font-medium text-start">{label}</label>
      {control}
    </div>
  );

  return (
    <form onSubmit={submit} className="space-y-3 max-w-xl" data-testid={`${idPrefix}-form`} noValidate>
      {!fixedGlobal && field('level', t('aiCost.level'),
        <select id={id('level')} className={inputClass} value={f.level} onChange={(e) => set('level', e.target.value as LimitLevel | '')}>
          <option value="">{t('aiCost.choose')}</option>
          {LEVELS.map((l) => <option key={l} value={l}>{t(`aiCost.levels.${l}`)}</option>)}
          <option value="org" disabled>{t('aiCost.levels.org')} ({t('aiCost.comingLater')})</option>
        </select>)}
      {!fixedGlobal && f.level === 'feature' && field('target', t('aiCost.featureGroup'),
        <select id={id('target')} className={inputClass} value={f.target} onChange={(e) => set('target', e.target.value)}>
          <option value="">{t('aiCost.choose')}</option>
          {groups.map((g) => <option key={g.key} value={g.key}>{isAr && g.name_ar ? g.name_ar : g.name_en}</option>)}
          <option value="other">{t('aiCost.otherGroup')}</option>
        </select>)}
      {!fixedGlobal && f.level !== '' && f.level !== 'global' && f.level !== 'feature' && field('target',
        t(`aiCost.targetFor.${f.level}`),
        <input id={id('target')} type="text" dir="ltr" className={inputClass} value={f.target} onChange={(e) => set('target', e.target.value)} />)}
      {field('metric', t('aiCost.metric'),
        <select id={id('metric')} className={inputClass} value={f.metric} onChange={(e) => set('metric', e.target.value as LimitMetric | '')}>
          <option value="">{t('aiCost.choose')}</option>
          {(['cost_usd', 'tokens', 'messages'] as const).map((m) => <option key={m} value={m}>{t(`aiCost.metrics.${m}`)}</option>)}
        </select>)}
      {field('amount', t('aiCost.amount'),
        <input id={id('amount')} type="text" inputMode="decimal" dir="ltr" className={inputClass} value={f.amount} onChange={(e) => set('amount', e.target.value)} />)}
      {field('period', t('aiCost.period'),
        <select id={id('period')} className={inputClass} value={f.period} onChange={(e) => set('period', e.target.value as LimitPeriod | '')}>
          <option value="">{t('aiCost.choose')}</option>
          {(['day', 'month', 'custom'] as const).map((p) => <option key={p} value={p}>{t(`aiCost.periods.${p}`)}</option>)}
        </select>)}
      {f.period === 'custom' && (
        <>
          {field('pstart', t('aiCost.periodStart'),
            <input id={id('pstart')} type="datetime-local" dir="ltr" className={inputClass} value={f.period_start} onChange={(e) => set('period_start', e.target.value)} />)}
          {field('pend', t('aiCost.periodEnd'),
            <input id={id('pend')} type="datetime-local" dir="ltr" className={inputClass} value={f.period_end} onChange={(e) => set('period_end', e.target.value)} />)}
        </>
      )}
      {field('thresholds', t('aiCost.thresholds'),
        <>
          <input id={id('thresholds')} type="text" dir="ltr" className={inputClass} value={f.thresholds} onChange={(e) => set('thresholds', e.target.value)} />
          <p className="text-xs text-gray-500 dark:text-gray-400 text-start">{t('aiCost.thresholdsHelp')}</p>
        </>)}
      {field('action', t('aiCost.actionAt100'),
        <select id={id('action')} className={inputClass} value={f.action} onChange={(e) => set('action', e.target.value as LimitAction | '')}>
          <option value="">{t('aiCost.choose')}</option>
          {(['hard_stop', 'fallback_cheaper', 'alert_only'] as const).map((a) => <option key={a} value={a}>{t(`aiCost.actions.${a}`)}</option>)}
        </select>)}
      {field('from', t('aiCost.activeFrom'),
        <input id={id('from')} type="datetime-local" dir="ltr" className={inputClass} value={f.active_from} onChange={(e) => set('active_from', e.target.value)} />)}
      {field('to', t('aiCost.activeTo'),
        <input id={id('to')} type="datetime-local" dir="ltr" className={inputClass} value={f.active_to} onChange={(e) => set('active_to', e.target.value)} />)}
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={f.enabled} onChange={(e) => set('enabled', e.target.checked)} />
        {t('aiCost.enabled')}
      </label>
      {err && <p role="alert" className="text-sm text-red-600 text-start">{err}</p>}
      <div className="flex gap-2">
        <button type="submit" className={primaryClass}>{submitLabel}</button>
        {onCancel && <button type="button" className={btnClass} onClick={onCancel}>{t('aiCost.cancel')}</button>}
      </div>
    </form>
  );
}
