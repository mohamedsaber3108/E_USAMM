import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { BlockProps } from '../types';
import { groupKeyHandler } from '../a11y';
import { beatData, clamp, pair, recs, txt } from './elementData';
import { ElementFrame } from './ElementFrame';

/** toggle_compare, layered_zoom, timeline_scrub, conversation_sim, document_annotate. Buttons and a range input only. */

export function ToggleCompare(props: BlockProps) {
  const { t } = useTranslation();
  const { lang, reducedMotion } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const variants = recs(d.variants).map(v => ({ label: pair(v.label, lang), text: pair(v.text, lang) }));
  const [on, setOn] = useState(0);
  const cur = variants[clamp(on, 0, variants.length - 1)];
  return (
    <ElementFrame {...props} ready={variants.length >= 2 && variants.every(v => v.label && v.text)}>
      <div
        role="group" aria-label={t('learn.experience.el.compare')} className="flex gap-2"
        onKeyDown={groupKeyHandler({ current: on, count: variants.length, rtl: lang === 'ar', pick: setOn })}
      >
        {variants.map((v, i) => (
          <button key={i} type="button" aria-pressed={i === on} data-testid={`variant-${i}`} onClick={() => setOn(i)}
            className={`px-3 py-1 rounded-md border text-sm ${i === on ? 'bg-primary text-primary-foreground' : ''}`}>
            {v.label}
          </button>
        ))}
      </div>
      <p data-testid="variant-text" aria-live="polite" className={`border rounded-md p-3 text-sm ${reducedMotion ? '' : 'transition-opacity duration-200'}`}>{cur?.text}</p>
    </ElementFrame>
  );
}

export function LayeredZoom(props: BlockProps) {
  const { t } = useTranslation();
  const { lang, beatIndex } = props;
  const d = beatData(props.spec.beats[beatIndex]);
  const levels = recs(d.levels).map(l => ({ title: pair(l.title, lang), text: pair(l.text, lang) }));
  const [picked, setPicked] = useState<number | null>(null);
  const at = clamp(picked ?? beatIndex, 0, levels.length - 1);
  return (
    <ElementFrame {...props} ready={levels.length > 0 && levels.every(l => l.title && l.text)}>
      <nav aria-label={t('learn.experience.el.path')}>
        <ol className="flex flex-wrap items-center gap-1 text-xs">
          {levels.slice(0, at + 1).map((l, i) => (
            <li key={i} className="flex items-center gap-1">
              {i > 0 && <span aria-hidden="true">/</span>}
              <button type="button" data-testid={`crumb-${i}`} aria-current={i === at ? 'step' : undefined} onClick={() => setPicked(i)} className="underline">
                {l.title}
              </button>
            </li>
          ))}
        </ol>
      </nav>
      <p data-testid="zoom-text" className="border rounded-md p-3 text-sm">{levels[at]?.text}</p>
      <div className="flex gap-2">
        <button type="button" data-testid="zoom-out" disabled={at <= 0} onClick={() => setPicked(at - 1)} className="px-3 py-1 border rounded-md text-sm disabled:opacity-50">{t('learn.experience.el.zoomOut')}</button>
        <button type="button" data-testid="zoom-in" disabled={at >= levels.length - 1} onClick={() => setPicked(at + 1)} className="px-3 py-1 border rounded-md text-sm disabled:opacity-50">{t('learn.experience.el.zoomIn')}</button>
      </div>
    </ElementFrame>
  );
}

export function TimelineScrub(props: BlockProps) {
  const { t } = useTranslation();
  const { lang } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const events = recs(d.events).map(e => ({ when: txt(e.when), title: pair(e.title, lang) }));
  const [at, setAt] = useState(0);
  const i = clamp(at, 0, events.length - 1);
  return (
    <ElementFrame {...props} ready={events.length > 0 && events.every(e => e.when && e.title)}>
      <input
        type="range" min={0} max={Math.max(0, events.length - 1)} step={1} value={i}
        aria-label={t('learn.experience.el.position')}
        onChange={e => setAt(Number(e.target.value))}
        className="w-full"
      />
      <p data-testid="timeline-current" aria-live="polite" className="border rounded-md p-3 text-sm">
        <strong className="me-2">{events[i]?.when}</strong>{events[i]?.title}
      </p>
    </ElementFrame>
  );
}

export function ConversationSim(props: BlockProps) {
  const { t } = useTranslation();
  const { lang } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const turns = recs(d.turns).map(r => ({ you: r.who === 'you', text: pair(r.text, lang) }));
  const [count, setCount] = useState(1);
  const shown = turns.slice(0, clamp(count, 1, turns.length));
  return (
    <ElementFrame {...props} ready={turns.length > 0 && turns.every(x => x.text)}>
      <ol aria-label={t('learn.experience.el.chat')} className="space-y-2">
        {shown.map((x, i) => (
          <li key={i} data-testid={`turn-${i}`} data-who={x.you ? 'you' : 'them'} className={`max-w-[85%] rounded-lg px-3 py-2 text-sm border ${x.you ? 'ms-auto bg-primary/10' : ''}`}>
            <span className="block text-xs font-semibold">{x.you ? t('learn.experience.el.you') : t('learn.experience.el.them')}</span>
            {x.text}
          </li>
        ))}
      </ol>
      {shown.length < turns.length && (
        <button type="button" data-testid="next-turn" onClick={() => setCount(shown.length + 1)} className="px-3 py-1 border rounded-md text-sm">{t('learn.experience.el.nextMessage')}</button>
      )}
    </ElementFrame>
  );
}

export function DocumentAnnotate(props: BlockProps) {
  const { t } = useTranslation();
  const { lang } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const doc = pair(d.document, lang);
  const notes = recs(d.notes).map(n => ({ mark: pair(n.mark, lang), text: pair(n.text, lang) }));
  const [open, setOpen] = useState<number | null>(null);
  const cur = open === null ? undefined : notes[open];
  // Split the document around the open note's phrase. Plain strings only, so nothing is parsed as markup.
  const at = cur && cur.mark ? doc.indexOf(cur.mark) : -1;
  return (
    <ElementFrame {...props} ready={doc !== '' && notes.length > 0}>
      <p data-testid="document-text" className="border rounded-md p-3 text-sm leading-relaxed">
        {at >= 0 && cur ? (
          <>
            {doc.slice(0, at)}
            <mark data-testid="document-mark">{cur.mark}</mark>
            {doc.slice(at + cur.mark.length)}
          </>
        ) : doc}
      </p>
      <ul aria-label={t('learn.experience.el.notes')} className="flex flex-wrap gap-2">
        {notes.map((n, i) => (
          <li key={i}>
            <button type="button" data-testid={`note-btn-${i}`} aria-pressed={open === i} onClick={() => setOpen(open === i ? null : i)} className="px-2 py-1 border rounded-md text-xs">
              {n.mark}
            </button>
          </li>
        ))}
      </ul>
      {cur && <p data-testid="note-text" role="status" className="text-sm border-s-4 ps-3">{cur.text}</p>}
    </ElementFrame>
  );
}
