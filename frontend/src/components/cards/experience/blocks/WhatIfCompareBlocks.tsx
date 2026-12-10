import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { BlockProps } from '../types';
import { byPosition, focusIds, notYetAdded } from './sceneUtils';

const GRID_H = 8;
const GRID_MID = 6;

const clamp = (n: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, n));

/**
 * what_if_slider (P17-S2-T04). One slider moves every bar by a fixed rule, so the learner sees cause and effect.
 * Bar height at slider 50 comes from the grid row (row 0 is the tallest, as in data_story).
 * A 'success' element grows with the slider, a 'danger' element shrinks with it, any other element stays.
 * shortcut: a fixed linear rule on scene data, no forecast API and no formula engine. Upgrade when P04/P05 land on main.
 */
export function WhatIfSlider({ spec, beatIndex, lang, reducedMotion }: BlockProps) {
  const { t } = useTranslation();
  const [value, setValue] = useState(50);
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const hidden = notYetAdded(spec, beatIndex);
  const focus = focusIds(beat);
  const shown = spec.elements.filter(e => !hidden.has(e.id) && e.kind !== 'arrow' && e.kind !== 'group');
  const bars = shown.filter(e => e.kind !== 'text').sort((a, b) => a.x - b.x);
  const notes = shown.filter(e => e.kind === 'text').sort(byPosition);
  const anim = reducedMotion ? '' : 'transition-all duration-300';
  const heightOf = (style: string, y: number) => {
    const base = ((GRID_H - y) / GRID_H) * 100;
    const k = style === 'success' ? 0.5 + value / 100 : style === 'danger' ? 1.5 - value / 100 : 1;
    return Math.round(clamp(base * k, 4, 100));
  };
  const sliderLabel = t('learn.experience.whatIf.label');
  return (
    <div data-testid="what-if" data-block={beat.block} data-reduced-motion={reducedMotion ? 'true' : 'false'} className="space-y-3">
      <p className="text-base leading-relaxed">{beat.text[lang]}</p>
      <div className="flex items-center gap-3">
        <label htmlFor={`whatif-${beat.id}`} className="text-sm font-medium">{sliderLabel}</label>
        <input
          id={`whatif-${beat.id}`}
          data-testid="what-if-input"
          type="range"
          min={0}
          max={100}
          step={5}
          value={value}
          aria-valuetext={t('learn.experience.whatIf.value', { value })}
          onChange={e => setValue(Number(e.target.value))}
          className="flex-1"
        />
        <output data-testid="what-if-value" aria-live="polite" className="text-sm tabular-nums w-12 text-end">{value}%</output>
      </div>
      <ul aria-label={t('learn.experience.whatIf.bars')} className="flex items-end gap-3 h-40 border-b">
        {bars.map(b => {
          const on = focus.has(b.id);
          const pct = heightOf(b.style, b.y);
          return (
            <li key={b.id} data-testid={`whatif-bar-${b.id}`} data-focus={on ? 'true' : 'false'} className="flex-1 flex flex-col items-center justify-end h-full min-w-0">
              <div aria-hidden="true" data-height={pct} style={{ height: `${pct}%` }} className={`w-full rounded-t-md bg-primary ${on ? 'ring-2 ring-primary' : 'opacity-80'} ${anim}`} />
              <span className={`mt-1 text-xs text-center break-words ${on ? 'font-semibold' : ''}`}>
                {b.label[lang]}
                <span className="sr-only"> {pct}%</span>
              </span>
            </li>
          );
        })}
      </ul>
      {notes.length > 0 && (
        <ul className="text-sm space-y-1 ps-4 list-disc">
          {notes.map(n => <li key={n.id} data-testid={`whatif-note-${n.id}`}>{n.label[lang]}</li>)}
        </ul>
      )}
    </div>
  );
}

/**
 * compare_split (P17-S2-T05). Before and after side by side with a divider.
 * Elements in the left half of the scene grid (x below 6) are the first side, the rest the second side.
 * The divider is a range input, so keyboard and screen readers work. Sides follow the reading direction.
 */
export function CompareSplit({ spec, beatIndex, lang, reducedMotion }: BlockProps) {
  const { t } = useTranslation();
  const [split, setSplit] = useState(50);
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const hidden = notYetAdded(spec, beatIndex);
  const focus = focusIds(beat);
  const shown = spec.elements.filter(e => !hidden.has(e.id) && e.kind !== 'arrow' && e.kind !== 'group').sort(byPosition);
  const sides = [
    { key: 'a', title: t('learn.experience.compare.a'), items: shown.filter(e => e.x < GRID_MID) },
    { key: 'b', title: t('learn.experience.compare.b'), items: shown.filter(e => e.x >= GRID_MID) },
  ];
  const anim = reducedMotion ? '' : 'transition-all duration-200';
  return (
    <div data-testid="compare-split" data-block={beat.block} data-reduced-motion={reducedMotion ? 'true' : 'false'} className="space-y-3">
      <p className="text-base leading-relaxed">{beat.text[lang]}</p>
      <div className="flex border rounded-md overflow-hidden min-h-[8rem]">
        {sides.map((s, i) => (
          <section
            key={s.key}
            data-testid={`compare-${s.key}`}
            aria-label={s.title}
            style={{ width: `${i === 0 ? split : 100 - split}%` }}
            className={`overflow-hidden p-3 ${i === 0 ? 'border-e bg-muted/40' : ''} ${anim}`}
          >
            <h4 className="text-xs font-semibold uppercase mb-1">{s.title}</h4>
            <ul className="space-y-1 text-sm">
              {s.items.map(e => (
                <li key={e.id} data-testid={`compare-el-${e.id}`} data-focus={focus.has(e.id) ? 'true' : 'false'} className={`break-words ${focus.has(e.id) ? 'font-semibold' : ''}`}>
                  {e.label[lang]}
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <input
        data-testid="compare-divider"
        type="range"
        min={10}
        max={90}
        step={5}
        value={split}
        aria-label={t('learn.experience.compare.divider')}
        aria-valuetext={t('learn.experience.compare.value', { value: split })}
        onChange={e => setSplit(Number(e.target.value))}
        className="w-full"
      />
    </div>
  );
}
