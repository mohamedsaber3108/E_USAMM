import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Loader2 } from 'lucide-react';
import {
  pricingAdminApi,
  type FeatureValue,
  type PriceInterval,
  type PricingFeatureDef,
  type PricingPrice,
  type PricingVersion,
} from '@/api';
import ApiError, { readApiError, type ApiErrorInfo } from './ApiError';
import { minorToPounds, poundsToMinor } from './money';

export const INTERVALS: PriceInterval[] = ['monthly', 'quarterly', 'annual', 'one_time'];

const inputClass =
  'w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-2 py-1 text-sm';

type Cell = boolean | string;

function initialCells(version: PricingVersion, defs: PricingFeatureDef[]): Record<string, Cell> {
  const have = new Map(version.features.map((f) => [f.key, f.value]));
  const cells: Record<string, Cell> = {};
  for (const d of defs) {
    const v = have.get(d.key);
    cells[d.key] = d.value_type === 'bool' ? v === true : v === undefined ? '' : String(v);
  }
  return cells;
}

function initialPrices(version: PricingVersion) {
  const rows: Record<string, { amount: string; student: string }> = {};
  for (const i of INTERVALS) {
    // Newest row per interval (the API sends newest first).
    const p = version.prices.find((x) => x.interval === i);
    rows[i] = {
      amount: p ? minorToPounds(p.amount_minor) : '',
      student: p && p.student_amount_minor != null ? minorToPounds(p.student_amount_minor) : '',
    };
  }
  return rows;
}

interface Props {
  version: PricingVersion;
  defs: PricingFeatureDef[];
  onSaved: (v: PricingVersion) => void;
  onCloned: (v: PricingVersion) => void;
  // Called after a publish request or a decision, so the page reloads the versions.
  onPublishChanged?: () => void;
  currentUser?: { id?: number; is_superuser?: boolean } | null;
}

export default function VersionEditor({ version, defs, onSaved, onCloned, onPublishChanged, currentUser }: Props) {
  const { t, i18n } = useTranslation();
  const isAr = !!i18n.language?.startsWith('ar');
  const editable = version.status === 'draft';
  const [cells, setCells] = useState(() => initialCells(version, defs));
  const [prices, setPrices] = useState(() => initialPrices(version));
  const [error, setError] = useState<ApiErrorInfo | null>(null);
  const [formError, setFormError] = useState<string[]>([]);
  const [saved, setSaved] = useState(false);

  const save = useMutation({
    mutationFn: async () => {
      const orig = initialCells(version, defs);
      const values: Record<string, FeatureValue | null> = {};
      for (const d of defs) {
        const now = cells[d.key];
        if (now === orig[d.key]) continue;
        if (d.value_type === 'bool') values[d.key] = now === true;
        else if (typeof now === 'string' && now.trim() === '') values[d.key] = null;
        else if (d.value_type === 'int') values[d.key] = parseInt(String(now), 10);
        else values[d.key] = String(now).trim();
      }
      let latest = version;
      if (Object.keys(values).length) {
        latest = (await pricingAdminApi.saveMatrix(version.code, version.version, values)).data;
      }
      const list: PricingPrice[] = [];
      for (const i of INTERVALS) {
        const row = prices[i];
        if (!row.amount.trim()) continue;
        const existing = version.prices.find((x) => x.interval === i);
        list.push({
          interval: i,
          amount_minor: poundsToMinor(row.amount) as number,
          student_amount_minor: row.student.trim() ? (poundsToMinor(row.student) as number) : null,
          ...(existing?.valid_from ? { valid_from: existing.valid_from } : {}),
        });
      }
      return (await pricingAdminApi.savePrices(version.code, version.version, list)).data ?? latest;
    },
    onSuccess: (v) => {
      setError(null);
      setSaved(true);
      onSaved(v);
    },
    onError: (err) => {
      setSaved(false);
      setError(readApiError(err));
    },
  });

  const clone = useMutation({
    mutationFn: () => pricingAdminApi.clone(version.code, version.version),
    onSuccess: (res) => {
      setError(null);
      onCloned(res.data);
    },
    onError: (err) => setError(readApiError(err)),
  });

  const validate = (): string[] => {
    const bad: string[] = [];
    for (const d of defs) {
      const c = cells[d.key];
      if (d.value_type === 'int' && typeof c === 'string' && c.trim() !== '' && !/^-?\d+$/.test(c.trim())) {
        bad.push(t('adminPackages.badInt', { key: d.key }));
      }
    }
    for (const i of INTERVALS) {
      const { amount, student } = prices[i];
      if (amount.trim() && poundsToMinor(amount) === null) bad.push(t('adminPackages.badAmount', { interval: i }));
      if (student.trim() && poundsToMinor(student) === null) bad.push(t('adminPackages.badAmount', { interval: i }));
      if (student.trim() && !amount.trim()) bad.push(t('adminPackages.studentNeedsPrice', { interval: i }));
    }
    return bad;
  };

  const onSave = () => {
    setSaved(false);
    const bad = validate();
    setFormError(bad);
    if (bad.length) return;
    save.mutate();
  };

  const [reason, setReason] = useState('');
  const [notice, setNotice] = useState('');
  const open = version.publish_request ?? null;
  const isSuper = !!currentUser?.is_superuser;
  const isRequester = !!open && currentUser?.id === open.requested_by;

  const requestPublish = useMutation({
    mutationFn: () => pricingAdminApi.publish(version.code, version.version, reason.trim()),
    onSuccess: () => {
      setError(null);
      setNotice(t('adminPackages.publishSent'));
      onPublishChanged?.();
    },
    onError: (err) => {
      setNotice('');
      setError(readApiError(err));
    },
  });

  const decide = useMutation({
    mutationFn: (approve: boolean) => pricingAdminApi.decide((open as { id: number }).id, approve),
    onSuccess: (_res, approve) => {
      setError(null);
      setNotice(t(approve ? 'adminPackages.approvedDone' : 'adminPackages.rejectedDone'));
      onPublishChanged?.();
    },
    onError: (err) => {
      setNotice('');
      setError(readApiError(err));
      onPublishChanged?.();
    },
  });

  const name = (d: PricingFeatureDef) => (isAr && d.name_ar ? d.name_ar : d.name);

  return (
    <section aria-label={t('adminPackages.editorTitle')} className="space-y-6" data-testid="version-editor">
      {!editable && (
        <div role="note" className="rounded-md border border-amber-400 bg-amber-50 p-3 text-sm text-amber-900 dark:bg-amber-950/30 dark:text-amber-200 text-start">
          <p>{t('adminPackages.cloneHint', { status: t(`adminPackages.status.${version.status}`) })}</p>
          <button
            type="button"
            data-testid="clone-btn"
            onClick={() => clone.mutate()}
            disabled={clone.isPending}
            className="mt-2 px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50 flex items-center gap-2"
          >
            {clone.isPending && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}
            {t('adminPackages.clone')}
          </button>
        </div>
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-sm" data-testid="matrix-table">
          <caption className="mb-2 text-start font-semibold">{t('adminPackages.matrix')}</caption>
          <thead>
            <tr className="text-start text-gray-500">
              <th scope="col" className="py-1 text-start">{t('adminPackages.feature')}</th>
              <th scope="col" className="py-1 text-start">{t('adminPackages.value')}</th>
            </tr>
          </thead>
          <tbody>
            {defs.map((d) => (
              <tr key={d.key} className="border-t border-gray-200 dark:border-gray-700">
                <td className="py-2 pe-3 text-start">
                  <span>{name(d)}</span>
                  <bdi dir="ltr" className="block font-mono text-xs text-gray-500">{d.key}</bdi>
                </td>
                <td className="py-2 text-start">
                  {d.value_type === 'bool' ? (
                    <input
                      type="checkbox"
                      data-testid={`cell-${d.key}`}
                      aria-label={name(d)}
                      checked={cells[d.key] === true}
                      disabled={!editable}
                      onChange={(e) => setCells({ ...cells, [d.key]: e.target.checked })}
                    />
                  ) : (
                    <input
                      type="text"
                      dir="ltr"
                      inputMode={d.value_type === 'int' ? 'numeric' : 'text'}
                      data-testid={`cell-${d.key}`}
                      aria-label={name(d)}
                      className={`${inputClass} max-w-[12rem] text-start`}
                      value={String(cells[d.key] ?? '')}
                      placeholder={d.value_type === 'int' ? t('adminPackages.intHint') : t('adminPackages.enumHint')}
                      disabled={!editable}
                      onChange={(e) => setCells({ ...cells, [d.key]: e.target.value })}
                    />
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm" data-testid="prices-table">
          <caption className="mb-2 text-start font-semibold">{t('adminPackages.prices')}</caption>
          <thead>
            <tr className="text-start text-gray-500">
              <th scope="col" className="py-1 text-start">{t('adminPackages.interval')}</th>
              <th scope="col" className="py-1 text-start">{t('adminPackages.priceEgp')}</th>
              <th scope="col" className="py-1 text-start">{t('adminPackages.studentPriceEgp')}</th>
            </tr>
          </thead>
          <tbody>
            {INTERVALS.map((i) => (
              <tr key={i} className="border-t border-gray-200 dark:border-gray-700">
                <th scope="row" className="py-2 pe-3 text-start font-normal">{t(`adminPackages.intervals.${i}`)}</th>
                <td className="py-2 pe-3">
                  <input
                    type="text"
                    dir="ltr"
                    inputMode="decimal"
                    data-testid={`price-${i}`}
                    aria-label={`${t(`adminPackages.intervals.${i}`)} ${t('adminPackages.priceEgp')}`}
                    className={`${inputClass} max-w-[9rem] text-start`}
                    value={prices[i].amount}
                    disabled={!editable}
                    onChange={(e) => setPrices({ ...prices, [i]: { ...prices[i], amount: e.target.value } })}
                  />
                </td>
                <td className="py-2">
                  <input
                    type="text"
                    dir="ltr"
                    inputMode="decimal"
                    data-testid={`student-${i}`}
                    aria-label={`${t(`adminPackages.intervals.${i}`)} ${t('adminPackages.studentPriceEgp')}`}
                    className={`${inputClass} max-w-[9rem] text-start`}
                    value={prices[i].student}
                    disabled={!editable}
                    onChange={(e) => setPrices({ ...prices, [i]: { ...prices[i], student: e.target.value } })}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {formError.length > 0 && (
        <div role="alert" data-testid="form-error" className="rounded-md border border-red-300 bg-red-50 p-3 text-sm text-red-700 text-start">
          {formError.map((l, i) => (
            <p key={i}>{l}</p>
          ))}
        </div>
      )}
      <ApiError error={error} fallback={t('adminPackages.saveFailed')} />
      <p role="status" aria-live="polite" className="min-h-[1.25rem] text-sm text-green-700 dark:text-green-300 text-start">
        {saved ? t('adminPackages.saved') : ''}
      </p>

      <div className="flex flex-wrap items-center gap-3">
        {editable && (
          <button
            type="button"
            data-testid="save-btn"
            onClick={onSave}
            disabled={save.isPending}
            className="px-4 py-2 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50 flex items-center gap-2"
          >
            {save.isPending && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}
            {t('adminPackages.saveDraft')}
          </button>
        )}
        {editable && !open && (
          <input
            type="text"
            data-testid="publish-reason"
            aria-label={t('adminPackages.publishReason')}
            placeholder={t('adminPackages.publishReasonHint')}
            className={`${inputClass} max-w-xs text-start`}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
          />
        )}
        <button
          type="button"
          data-testid="publish-btn"
          disabled={!editable || !!open || !reason.trim() || requestPublish.isPending}
          aria-describedby="publish-note"
          onClick={() => requestPublish.mutate()}
          className="px-4 py-2 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:bg-gray-200 disabled:text-gray-500 disabled:cursor-not-allowed flex items-center gap-2"
        >
          {requestPublish.isPending && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}
          {open ? t('adminPackages.awaitingApproval') : t('adminPackages.publish')}
        </button>
        {open && isSuper && !isRequester && (
          <>
            <button
              type="button"
              data-testid="approve-btn"
              onClick={() => decide.mutate(true)}
              disabled={decide.isPending}
              className="px-4 py-2 text-sm rounded-md bg-green-700 text-white hover:bg-green-800 disabled:opacity-50"
            >
              {t('adminPackages.approve')}
            </button>
            <button
              type="button"
              data-testid="reject-btn"
              onClick={() => decide.mutate(false)}
              disabled={decide.isPending}
              className="px-4 py-2 text-sm rounded-md bg-red-700 text-white hover:bg-red-800 disabled:opacity-50"
            >
              {t('adminPackages.reject')}
            </button>
          </>
        )}
        <span id="publish-note" data-testid="publish-note" className="text-xs text-gray-500">
          {!editable
            ? t('adminPackages.publishDraftOnly')
            : open && isSuper && isRequester
              ? t('adminPackages.selfDecide')
              : open && !isSuper
                ? t('adminPackages.decideNeedsSuper')
                : ''}
        </span>
      </div>
      <p role="status" aria-live="polite" data-testid="publish-notice" className="min-h-[1.25rem] text-sm text-green-700 dark:text-green-300 text-start">
        {notice}
      </p>
    </section>
  );
}
