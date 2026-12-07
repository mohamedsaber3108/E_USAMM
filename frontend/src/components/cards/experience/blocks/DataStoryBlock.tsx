import { useTranslation } from 'react-i18next';
import type { BlockProps } from '../types';
import { focusIds, notYetAdded } from './sceneUtils';

const GRID_H = 8;

/**
 * data_story (P17-S2-T03). Bars revealed one beat at a time.
 * Each point element (not text) is a bar. Bar height comes from its grid row: row 0 is the tallest, row 7 the shortest.
 * Bars follow the reading direction (right to left in Arabic). An element a later beat adds is hidden until that beat.
 * Text elements are shown as notes under the bars.
 */
export default function DataStoryBlock({ spec, beatIndex, lang, reducedMotion }: BlockProps) {
  const { t } = useTranslation();
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const hidden = notYetAdded(spec, beatIndex);
  const focus = focusIds(beat);
  const shown = spec.elements.filter(e => !hidden.has(e.id) && e.kind !== 'arrow' && e.kind !== 'group');
  const bars = shown.filter(e => e.kind !== 'text').sort((a, b) => a.x - b.x);
  const notes = shown.filter(e => e.kind === 'text').sort((a, b) => a.y - b.y || a.x - b.x);
  const anim = reducedMotion ? '' : 'transition-all duration-300';
  return (
    <div data-testid="data-story" data-block={beat.block} data-reduced-motion={reducedMotion ? 'true' : 'false'} className="space-y-3">
      <p className="text-base leading-relaxed">{beat.text[lang]}</p>
      <ul aria-label={t('learn.experience.story.label')} className="flex items-end gap-3 h-40 border-b">
        {bars.map(b => {
          const on = focus.has(b.id);
          const pct = Math.round(((GRID_H - b.y) / GRID_H) * 100);
          return (
            <li key={b.id} data-testid={`bar-${b.id}`} data-focus={on ? 'true' : 'false'} className="flex-1 flex flex-col items-center justify-end h-full min-w-0">
              <div
                aria-hidden="true"
                data-height={pct}
                style={{ height: `${pct}%` }}
                className={`w-full rounded-t-md bg-primary ${on ? 'opacity-100 ring-2 ring-primary' : focus.size > 0 ? 'opacity-40' : 'opacity-80'} ${anim}`}
              />
              <span className={`mt-1 text-xs text-center break-words ${on ? 'font-semibold' : ''}`}>{b.label[lang]}</span>
            </li>
          );
        })}
      </ul>
      {notes.length > 0 && (
        <ul className="text-sm space-y-1 ps-4 list-disc">
          {notes.map(n => (
            <li key={n.id} data-testid={`note-${n.id}`}>{n.label[lang]}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
