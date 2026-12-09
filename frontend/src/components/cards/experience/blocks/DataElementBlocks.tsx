import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { BlockProps } from '../types';
import { beatData, clamp, num, nums, pair, recs, strs, txt } from './elementData';
import { ElementFrame } from './ElementFrame';

/** metric_panel, annotated_chart and tradeoff_matrix. Plain markup and CSS, no chart library. */

export function MetricPanel(props: BlockProps) {
  const { lang, beatIndex } = props;
  const d = beatData(props.spec.beats[beatIndex]);
  const metrics = recs(d.metrics)
    .map(m => ({ label: pair(m.label, lang), values: strs(m.values), unit: txt(m.unit) }))
    .filter(m => m.label && m.values.length > 0);
  return (
    <ElementFrame {...props} ready={metrics.length > 0}>
      <dl className="grid grid-cols-2 gap-2 sm:grid-cols-3">
        {metrics.map((m, i) => (
          <div key={i} className="border rounded-md p-2 text-center">
            <dt className="text-xs">{m.label}</dt>
            <dd data-testid={`metric-${i}`} className="text-lg font-semibold">
              {m.values[Math.min(beatIndex, m.values.length - 1)]}
              {m.unit && <span className="text-xs ms-1">{m.unit}</span>}
            </dd>
          </div>
        ))}
      </dl>
    </ElementFrame>
  );
}

export function AnnotatedChart(props: BlockProps) {
  const { lang, beatIndex, reducedMotion } = props;
  const d = beatData(props.spec.beats[beatIndex]);
  const data = recs(d.data).map(r => ({ label: pair(r.label, lang), value: num(r.value) }));
  const notes = recs(d.annotations).map(a => ({ at: num(a.at), text: pair(a.text, lang) }));
  // The note for the current step shows from the beat that matches its position; earlier notes stay.
  const shown = notes.filter((_, i) => i <= beatIndex);
  const max = Math.max(1, ...data.map(r => Math.abs(r.value)));
  const marked = new Set(shown.map(n => n.at));
  return (
    <ElementFrame {...props} ready={data.length > 0}>
      <ul className="flex items-end gap-3 h-40 border-b">
        {data.map((r, i) => (
          <li key={i} data-testid={`chart-bar-${i}`} data-marked={marked.has(i) ? 'true' : 'false'} className="flex-1 flex flex-col items-center justify-end h-full min-w-0">
            <div
              aria-hidden="true"
              data-height={Math.round((Math.abs(r.value) / max) * 100)}
              style={{ height: `${(Math.abs(r.value) / max) * 100}%` }}
              className={`w-full rounded-t-md bg-primary ${marked.has(i) ? 'ring-2 ring-primary' : 'opacity-70'} ${reducedMotion ? '' : 'transition-all duration-300'}`}
            />
            <span className="mt-1 text-xs text-center break-words">{r.label}</span>
            <span className="text-xs font-semibold">{r.value}</span>
          </li>
        ))}
      </ul>
      <ol data-testid="chart-notes" className="text-sm space-y-1 ps-5 list-decimal">
        {shown.map((n, i) => <li key={i}>{n.text}</li>)}
      </ol>
    </ElementFrame>
  );
}

export function TradeoffMatrix(props: BlockProps) {
  const { t } = useTranslation();
  const { lang } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const criteria = recs(d.criteria).map(c => ({ label: pair(c.label, lang), weight: clamp(num(c.weight), 0, 5) }));
  const options = recs(d.options).map(o => ({ label: pair(o.label, lang), scores: nums(o.scores) }));
  const [picked, setPicked] = useState<Record<number, number>>({});
  const weight = (i: number) => picked[i] ?? criteria[i]?.weight ?? 0;
  const ready = criteria.length > 0 && options.length > 0 && options.every(o => o.scores.length === criteria.length);
  const total = (scores: number[]) => scores.reduce((sum, s, i) => sum + s * weight(i), 0);
  return (
    <ElementFrame {...props} ready={ready}>
      <div className="space-y-2">
        {criteria.map((c, i) => (
          <label key={i} className="flex items-center gap-2 text-sm">
            <span className="min-w-24">{c.label}</span>
            <input
              type="range" min={0} max={5} step={1} value={weight(i)}
              aria-label={t('learn.experience.el.weightFor', { name: c.label })}
              onChange={e => setPicked(p => ({ ...p, [i]: Number(e.target.value) }))}
            />
            <span data-testid={`weight-${i}`}>{weight(i)}</span>
          </label>
        ))}
        <ul className="space-y-1">
          {options.map((o, i) => (
            <li key={i} className="flex justify-between border rounded-md px-3 py-1 text-sm">
              <span>{o.label}</span>
              <span data-testid={`total-${i}`} aria-label={t('learn.experience.el.total')}>{total(o.scores)}</span>
            </li>
          ))}
        </ul>
      </div>
    </ElementFrame>
  );
}
