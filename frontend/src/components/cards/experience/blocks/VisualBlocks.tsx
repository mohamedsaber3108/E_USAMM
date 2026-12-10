import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { BlockProps, SceneElement } from '../types';
import { byPosition, connectionsUpTo, focusIds, notYetAdded } from './sceneUtils';

const GRID_W = 12;
const GRID_H = 8;
const GRID_MID = 6;

/** Elements to draw at this beat: not added later, and not arrows or groups (those carry no label of their own). */
function visible(spec: BlockProps['spec'], beatIndex: number): SceneElement[] {
  const hidden = notYetAdded(spec, beatIndex);
  return spec.elements.filter(e => !hidden.has(e.id) && e.kind !== 'arrow' && e.kind !== 'group');
}

const frame = (testid: string, block: string, reducedMotion: boolean) => ({
  'data-testid': testid,
  'data-block': block,
  'data-reduced-motion': reducedMotion ? 'true' : 'false',
});

/**
 * timeline (P17-S2-T06). Events in reading order, left to right in English and right to left in Arabic.
 * Point elements (not text) are events, ordered by grid column. The beat's highlight is the current event.
 */
export function Timeline({ spec, beatIndex, lang, reducedMotion }: BlockProps) {
  const { t } = useTranslation();
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const focus = focusIds(beat);
  const shown = visible(spec, beatIndex);
  const events = shown.filter(e => e.kind !== 'text').sort((a, b) => a.x - b.x || a.y - b.y);
  const notes = shown.filter(e => e.kind === 'text').sort(byPosition);
  const anim = reducedMotion ? '' : 'transition-all duration-300';
  return (
    <div {...frame('timeline', beat.block, reducedMotion)} className="space-y-3">
      <p className="text-base leading-relaxed">{beat.text[lang]}</p>
      <ol aria-label={t('learn.experience.timeline.label')} className="flex gap-2 overflow-x-auto border-t-2 pt-3">
        {events.map(e => {
          const on = focus.has(e.id);
          return (
            <li
              key={e.id}
              data-testid={`event-${e.id}`}
              data-focus={on ? 'true' : 'false'}
              aria-current={on ? 'step' : undefined}
              className={`flex-1 min-w-[5rem] text-center text-sm break-words ${anim}`}
            >
              <span aria-hidden="true" className={`block mx-auto mb-1 h-3 w-3 rounded-full bg-primary ${on ? 'ring-4 ring-primary/30' : 'opacity-60'}`} />
              <span className={on ? 'font-semibold' : ''}>{e.label[lang]}</span>
            </li>
          );
        })}
      </ol>
      {notes.length > 0 && (
        <ul className="text-sm space-y-1 ps-4 list-disc">
          {notes.map(n => <li key={n.id} data-testid={`note-${n.id}`}>{n.label[lang]}</li>)}
        </ul>
      )}
    </div>
  );
}

/**
 * hotspot_image (P17-S2-T07). Buttons placed on the scene grid, each opens an explanation.
 * Point elements are hotspots. Text elements are the explanations: the first text goes with the first hotspot
 * in reading order, the second with the second, and so on. A hotspot with no text shows its own label.
 * Positions use logical start, so the layout mirrors in Arabic.
 * shortcut: the stage is the scene grid, there is no image upload. Upgrade when the owner approves image assets.
 */
export function HotspotImage({ spec, beatIndex, lang, reducedMotion }: BlockProps) {
  const { t } = useTranslation();
  // A pick belongs to the beat it was made in, so a new beat starts from that beat's own highlight.
  const [pick, setPick] = useState<{ beatId: string; id: string } | null>(null);
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const picked = pick && pick.beatId === beat.id ? pick.id : null;
  const focus = focusIds(beat);
  const shown = visible(spec, beatIndex);
  const spots = shown.filter(e => e.kind !== 'text').sort(byPosition);
  const texts = shown.filter(e => e.kind === 'text').sort(byPosition);
  const activeId = picked && spots.some(s => s.id === picked) ? picked : spots.find(s => focus.has(s.id))?.id ?? null;
  const idx = spots.findIndex(s => s.id === activeId);
  const explain = idx >= 0 ? (texts[idx] ?? spots[idx]).label[lang] : '';
  const anim = reducedMotion ? '' : 'transition-all duration-200';
  return (
    <div {...frame('hotspot-image', beat.block, reducedMotion)} className="space-y-3">
      <p className="text-base leading-relaxed">{beat.text[lang]}</p>
      <div role="group" aria-label={t('learn.experience.hotspot.label')} className="relative w-full max-w-xl aspect-[3/2] border rounded-md bg-muted/30">
        {spots.map(s => {
          const on = s.id === activeId;
          return (
            <button
              key={s.id}
              type="button"
              data-testid={`spot-${s.id}`}
              data-focus={on ? 'true' : 'false'}
              aria-pressed={on}
              onClick={() => setPick({ beatId: beat.id, id: s.id })}
              style={{ insetInlineStart: `${(s.x / GRID_W) * 100}%`, top: `${(s.y / GRID_H) * 100}%` }}
              className={`absolute min-h-[2.75rem] min-w-[2.75rem] px-2 rounded-full border-2 border-primary bg-background text-xs focus-visible:outline focus-visible:outline-2 ${on ? 'bg-primary text-primary-foreground' : ''} ${anim}`}
            >
              {s.label[lang]}
            </button>
          );
        })}
      </div>
      <p data-testid="hotspot-explain" role="status" className="text-sm min-h-[1.5rem]">
        {explain || t('learn.experience.hotspot.hint')}
      </p>
    </div>
  );
}

/**
 * analogy_bridge (P17-S2-T08). Everyday idea on one side, technical concept on the other.
 * Elements in the left half of the grid (x below 6) are the analogy side; the rest are the concept side.
 * Each connect op up to this beat adds a link line to the list under the two sides.
 */
export function AnalogyBridge({ spec, beatIndex, lang, reducedMotion }: BlockProps) {
  const { t } = useTranslation();
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const focus = focusIds(beat);
  const shown = visible(spec, beatIndex).sort(byPosition);
  const byId = new Map(shown.map(e => [e.id, e]));
  const links = connectionsUpTo(spec, beatIndex).flatMap(c => {
    const a = byId.get(c.from);
    const b = byId.get(c.to);
    return a && b ? [{ key: `${c.from}-${c.to}`, a, b }] : [];
  });
  const sides = [
    { key: 'everyday', title: t('learn.experience.analogy.everyday'), items: shown.filter(e => e.x < GRID_MID) },
    { key: 'concept', title: t('learn.experience.analogy.concept'), items: shown.filter(e => e.x >= GRID_MID) },
  ];
  const anim = reducedMotion ? '' : 'transition-opacity duration-300';
  return (
    <div {...frame('analogy-bridge', beat.block, reducedMotion)} className="space-y-3">
      <p className="text-base leading-relaxed">{beat.text[lang]}</p>
      <div className="grid grid-cols-2 gap-4">
        {sides.map(s => (
          <section key={s.key} data-testid={`side-${s.key}`} aria-label={s.title} className="border rounded-md p-3">
            <h4 className="text-xs font-semibold uppercase mb-1">{s.title}</h4>
            <ul className="space-y-1 text-sm">
              {s.items.map(e => (
                <li key={e.id} data-testid={`analogy-el-${e.id}`} data-focus={focus.has(e.id) ? 'true' : 'false'} className={`break-words ${focus.has(e.id) ? 'font-semibold' : ''}`}>
                  {e.label[lang]}
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      {links.length > 0 && (
        <ul aria-label={t('learn.experience.analogy.links')} className="text-sm space-y-1">
          {links.map(l => (
            <li key={l.key} data-testid={`link-${l.key}`} className={anim}>
              <span>{l.a.label[lang]}</span>
              <span aria-hidden="true" className="mx-2">{'\u2194'}</span>
              <span className="sr-only">{t('learn.experience.analogy.matches')}</span>
              <span>{l.b.label[lang]}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/**
 * character_moment (P17-S2-T09). A small original character says the beat text in a speech bubble.
 * Text elements are extra dialogue lines under the bubble. The character is plain SVG shapes, so it needs no
 * animation runtime and no art from outside. It bounces once the beat shows, unless reduced motion is on.
 * shortcut: one still face, no Rive or Lottie. Upgrade when the owner supplies character art and approves a runtime.
 */
export function CharacterMoment({ spec, beatIndex, lang, reducedMotion }: BlockProps) {
  const { t } = useTranslation();
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const lines = visible(spec, beatIndex).filter(e => e.kind === 'text').sort(byPosition);
  return (
    <div {...frame('character-moment', beat.block, reducedMotion)} className="flex items-start gap-3">
      <svg
        key={beat.id}
        viewBox="0 0 40 40"
        role="img"
        aria-label={t('learn.experience.character.label')}
        className={`h-16 w-16 shrink-0 text-primary ${reducedMotion ? '' : 'animate-[bounce_1s_ease-in-out_1] motion-reduce:animate-none'}`}
      >
        <circle cx="20" cy="20" r="18" fill="currentColor" fillOpacity={0.15} stroke="currentColor" strokeWidth={2} />
        <circle cx="14" cy="16" r="2" fill="currentColor" />
        <circle cx="26" cy="16" r="2" fill="currentColor" />
        <path d="M12 24 Q20 32 28 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" />
      </svg>
      <div data-testid="speech" className="flex-1 rounded-lg border bg-muted/40 p-3 space-y-2">
        <p className="text-base leading-relaxed">{beat.text[lang]}</p>
        {lines.length > 0 && (
          <ul className="text-sm space-y-1">
            {lines.map(l => <li key={l.id} data-testid={`line-${l.id}`}>{l.label[lang]}</li>)}
          </ul>
        )}
      </div>
    </div>
  );
}

/**
 * sketchnote_summary (P17-S2-T10). A summary built from the beats seen so far: one note per beat, with the
 * elements that beat highlights as tags. Plain boxes with dashed borders and no drawing library.
 * shortcut: no rough.js hand-drawn lines. Upgrade when the owner approves that dependency.
 */
export function SketchnoteSummary({ spec, beatIndex, lang, reducedMotion }: BlockProps) {
  const { t } = useTranslation();
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const byId = new Map(spec.elements.map(e => [e.id, e]));
  const seen = spec.beats.slice(0, beatIndex + 1);
  const anim = reducedMotion ? '' : 'transition-opacity duration-300';
  return (
    <div {...frame('sketchnote', beat.block, reducedMotion)} className="space-y-2">
      <h4 className="text-sm font-semibold">{t('learn.experience.sketchnote.label')}</h4>
      <ol className="grid gap-2 sm:grid-cols-2">
        {seen.map((b, i) => {
          const tags = Array.from(focusIds(b)).flatMap(id => (byId.get(id) ? [byId.get(id) as SceneElement] : []));
          return (
            <li
              key={b.id}
              data-testid={`note-${b.id}`}
              aria-current={i === beatIndex ? 'step' : undefined}
              className={`rounded-md border-2 border-dashed p-3 text-sm space-y-1 ${i === beatIndex ? 'border-primary' : ''} ${anim}`}
            >
              <p>{b.text[lang]}</p>
              {tags.length > 0 && (
                <ul className="flex flex-wrap gap-1">
                  {tags.map(g => <li key={g.id} className="rounded-full bg-muted px-2 text-xs">{g.label[lang]}</li>)}
                </ul>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
