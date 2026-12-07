import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { clampToBounds, type Lever } from './operateApi';
import { formatNumber } from './KpiChart';

interface Props {
  levers: Record<string, Lever>;
  state: Record<string, number>;
  pending: Record<string, number>;
  disabled: boolean;
  lang?: string;
  onApply: (lever: string, value: number) => void;
}

const stepOf = (l: Lever) => (l.max - l.min >= 100 ? 1 : (l.max - l.min) / 100 || 1);

/** One slider per lever. Bounds come from the definition (server), never from the page. */
export default function LeverPanel({ levers, state, pending, disabled, lang = 'en', onApply }: Props) {
  const { t } = useTranslation();
  const [draft, setDraft] = useState<Record<string, number>>({});
  return (
    <section aria-labelledby="sim-levers-h">
      <h2 id="sim-levers-h" className="text-lg font-semibold">{t('simPlayV2.operate.levers')}</h2>
      {Object.entries(levers).map(([id, lever]) => {
        const value = clampToBounds(draft[id] ?? state[lever.var] ?? lever.min, lever);
        const queued = pending[lever.var];
        return (
          <div key={id} className="mt-3">
            <label htmlFor={`lever-${id}`} className="block">{lever.var}</label>
            <input
              id={`lever-${id}`}
              type="range"
              className="w-full"
              min={lever.min}
              max={lever.max}
              step={stepOf(lever)}
              value={value}
              disabled={disabled}
              aria-valuetext={formatNumber(value, lang)}
              onChange={(e) => setDraft({ ...draft, [id]: clampToBounds(Number(e.target.value), lever) })}
            />
            <div className="flex items-center justify-between text-sm" dir="ltr">
              <span>{formatNumber(lever.min, lang)}</span>
              <output htmlFor={`lever-${id}`} className="font-semibold">{formatNumber(value, lang)}</output>
              <span>{formatNumber(lever.max, lang)}</span>
            </div>
            {queued !== undefined && (
              <p role="status" className="text-sm">
                {t('simPlayV2.operate.queued')} <bdi dir="ltr">{formatNumber(queued, lang)}</bdi>
              </p>
            )}
            <button type="button" className="mt-1 rounded border px-3 py-1" disabled={disabled}
              onClick={() => onApply(id, value)}>
              {t('simPlayV2.operate.apply')}
            </button>
          </div>
        );
      })}
    </section>
  );
}
