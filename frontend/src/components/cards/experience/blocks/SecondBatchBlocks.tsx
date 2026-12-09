import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { BlockProps } from '../types';
import { beatData, clamp, pair, recs, txt } from './elementData';
import { ElementFrame } from './ElementFrame';

/**
 * Second batch of Element Kit v2 blocks (RQ-029): scale_stepper, failure_injector, decision_tree,
 * framework_builder, self_explanation, confidence_slider, code_trace_stepper.
 * Buttons, a range input and a textarea only. No new package. All text comes from beat.data and React escapes it.
 */

const btn = 'px-3 py-1 border rounded-md text-sm disabled:opacity-50';

export function ScaleStepper(props: BlockProps) {
  const { t } = useTranslation();
  const { lang, reducedMotion } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const levels = recs(d.levels).map(l => ({ label: pair(l.label, lang), text: pair(l.text, lang) }));
  const [at, setAt] = useState(0);
  const i = clamp(at, 0, levels.length - 1);
  return (
    <ElementFrame {...props} ready={levels.length >= 2 && levels.every(l => l.label && l.text)}>
      <div className="flex items-center gap-1" aria-hidden="true">
        {levels.map((_, k) => (
          <span key={k} data-testid={`scale-bar-${k}`} data-on={k <= i ? 'true' : 'false'}
            className={`h-3 flex-1 rounded ${k <= i ? 'bg-primary' : 'bg-muted'} ${reducedMotion ? '' : 'transition-colors duration-200'}`} />
        ))}
      </div>
      <p data-testid="scale-text" aria-live="polite" className="border rounded-md p-3 text-sm">
        <strong className="me-2">{levels[i]?.label}</strong>{levels[i]?.text}
      </p>
      <div className="flex gap-2">
        <button type="button" data-testid="scale-down" disabled={i <= 0} onClick={() => setAt(i - 1)} className={btn}>{t('learn.experience.el.smaller')}</button>
        <button type="button" data-testid="scale-up" disabled={i >= levels.length - 1} onClick={() => setAt(i + 1)} className={btn}>{t('learn.experience.el.bigger')}</button>
      </div>
    </ElementFrame>
  );
}

export function FailureInjector(props: BlockProps) {
  const { t } = useTranslation();
  const { lang } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const comps = recs(d.components).map(c => ({ label: pair(c.label, lang), effect: pair(c.effect, lang) }));
  const [failed, setFailed] = useState<number | null>(null);
  return (
    <ElementFrame {...props} ready={comps.length >= 2 && comps.every(c => c.label && c.effect)}>
      <ul aria-label={t('learn.experience.el.parts')} className="flex flex-wrap gap-2">
        {comps.map((c, i) => (
          <li key={i}>
            <button type="button" data-testid={`part-${i}`} data-failed={failed === i ? 'true' : 'false'} aria-pressed={failed === i}
              onClick={() => setFailed(failed === i ? null : i)}
              className={`px-3 py-1 border rounded-md text-sm ${failed === i ? 'bg-destructive text-destructive-foreground' : ''}`}>
              {c.label}
            </button>
          </li>
        ))}
      </ul>
      <p data-testid="failure-effect" role="status" className="border rounded-md p-3 text-sm">
        {failed === null ? t('learn.experience.el.pickPart') : comps[failed]?.effect}
      </p>
    </ElementFrame>
  );
}

interface TreeNode { id: string; text: string; yes: string; no: string }

export function DecisionTree(props: BlockProps) {
  const { t } = useTranslation();
  const { lang } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const nodes: TreeNode[] = recs(d.nodes).map(n => ({ id: txt(n.id), text: pair(n.text, lang), yes: txt(n.yes), no: txt(n.no) }));
  const [path, setPath] = useState<string[]>([]);
  const byId = (id: string) => nodes.find(n => n.id === id);
  // Walk the answers from the first node. A bad link ends the walk, so bad data cannot loop.
  const trail: TreeNode[] = [];
  let cur: TreeNode | undefined = nodes[0];
  for (let step = 0; cur && step <= path.length && trail.length <= nodes.length; step += 1) {
    trail.push(cur);
    const answer = path[step];
    cur = answer === 'yes' ? byId(cur.yes) : answer === 'no' ? byId(cur.no) : undefined;
  }
  const last = trail[trail.length - 1];
  const leaf = !!last && !last.yes && !last.no;
  return (
    <ElementFrame {...props} ready={nodes.length >= 3 && nodes.every(n => n.id && n.text)}>
      <ol aria-label={t('learn.experience.el.decisions')} className="space-y-1">
        {trail.map((n, i) => (
          <li key={i} data-testid={`tree-step-${i}`} className="border rounded-md p-2 text-sm">
            {n.text}
            {i < path.length && <span className="ms-2 text-xs font-semibold">{path[i] === 'yes' ? t('learn.experience.el.yes') : t('learn.experience.el.no')}</span>}
          </li>
        ))}
      </ol>
      {last && !leaf && (
        <div className="flex gap-2">
          <button type="button" data-testid="tree-yes" onClick={() => setPath([...path, 'yes'])} className={btn}>{t('learn.experience.el.yes')}</button>
          <button type="button" data-testid="tree-no" onClick={() => setPath([...path, 'no'])} className={btn}>{t('learn.experience.el.no')}</button>
        </div>
      )}
      {path.length > 0 && <button type="button" data-testid="tree-restart" onClick={() => setPath([])} className={btn}>{t('learn.experience.el.restart')}</button>}
    </ElementFrame>
  );
}

export function FrameworkBuilder(props: BlockProps) {
  const { t } = useTranslation();
  const { lang } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const pieces = recs(d.pieces).map(p => ({ label: pair(p.label, lang), text: pair(p.text, lang) }));
  // The data lists the pieces in the right order. The learner starts from the reverse order.
  const [order, setOrder] = useState<number[] | null>(null);
  const [checked, setChecked] = useState(false);
  const cur = order ?? pieces.map((_, i) => i).reverse();
  const move = (pos: number, by: number) => {
    const to = pos + by;
    if (to < 0 || to >= cur.length) return;
    const next = [...cur];
    [next[pos], next[to]] = [next[to], next[pos]];
    setOrder(next);
    setChecked(false);
  };
  const right = cur.every((p, pos) => p === pos);
  return (
    <ElementFrame {...props} ready={pieces.length >= 3 && pieces.every(p => p.label && p.text)}>
      <ol aria-label={t('learn.experience.el.pieces')} className="space-y-1">
        {cur.map((p, pos) => (
          <li key={p} data-testid={`piece-${pos}`} data-piece={p} className="border rounded-md p-2 text-sm flex items-center gap-2">
            <span className="flex-1"><strong className="me-2">{pieces[p]?.label}</strong>{pieces[p]?.text}</span>
            <button type="button" data-testid={`piece-up-${pos}`} disabled={pos === 0} aria-label={t('learn.experience.el.moveUp', { name: pieces[p]?.label })} onClick={() => move(pos, -1)} className={btn}>↑</button>
            <button type="button" data-testid={`piece-down-${pos}`} disabled={pos === cur.length - 1} aria-label={t('learn.experience.el.moveDown', { name: pieces[p]?.label })} onClick={() => move(pos, 1)} className={btn}>↓</button>
          </li>
        ))}
      </ol>
      <button type="button" data-testid="piece-check" onClick={() => setChecked(true)} className={btn}>{t('learn.experience.el.checkOrder')}</button>
      {checked && <p data-testid="piece-result" role="status" className="text-sm">{right ? t('learn.experience.el.orderRight') : t('learn.experience.el.orderWrong')}</p>}
    </ElementFrame>
  );
}

export function SelfExplanation(props: BlockProps) {
  const { t } = useTranslation();
  const { lang } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const prompt = pair(d.prompt, lang);
  const [text, setText] = useState('');
  const [done, setDone] = useState(false);
  const words = text.trim() === '' ? 0 : text.trim().split(/\s+/).length;
  return (
    <ElementFrame {...props} ready={prompt !== ''}>
      <label className="block text-sm font-medium" htmlFor="self-explain">{prompt}</label>
      <textarea id="self-explain" data-testid="self-text" rows={4} maxLength={1000} value={text}
        onChange={e => { setText(e.target.value); setDone(false); }} className="w-full border rounded-md p-2 text-sm" />
      <p data-testid="self-words" className="text-xs">{t('learn.experience.el.words', { n: String(words) })}</p>
      <button type="button" data-testid="self-done" disabled={words < 5} onClick={() => setDone(true)} className={btn}>{t('learn.experience.el.explained')}</button>
      {done && <p data-testid="self-result" role="status" className="text-sm">{t('learn.experience.el.explainedNote')}</p>}
    </ElementFrame>
  );
}

const LEVELS = ['guess', 'unsure', 'fairly', 'sure', 'certain'] as const;

export function ConfidenceSlider(props: BlockProps) {
  const { t } = useTranslation();
  const { lang } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const prompt = pair(d.prompt, lang);
  const [v, setV] = useState(2);
  const [locked, setLocked] = useState(false);
  const i = clamp(v, 0, LEVELS.length - 1);
  return (
    <ElementFrame {...props} ready={prompt !== ''}>
      <label className="block text-sm font-medium" htmlFor="confidence">{prompt}</label>
      <input id="confidence" type="range" min={0} max={LEVELS.length - 1} step={1} value={i} disabled={locked}
        aria-valuetext={t(`learn.experience.el.conf.${LEVELS[i]}`)}
        onChange={e => setV(Number(e.target.value))} className="w-full" />
      <p data-testid="confidence-level" aria-live="polite" className="text-sm">{t(`learn.experience.el.conf.${LEVELS[i]}`)}</p>
      <button type="button" data-testid="confidence-lock" disabled={locked} onClick={() => setLocked(true)} className={btn}>{t('learn.experience.el.lockIn')}</button>
      {locked && <p data-testid="confidence-result" role="status" className="text-sm">{t('learn.experience.el.locked', { level: t(`learn.experience.el.conf.${LEVELS[i]}`) })}</p>}
    </ElementFrame>
  );
}

export function CodeTraceStepper(props: BlockProps) {
  const { t } = useTranslation();
  const { lang } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const steps = recs(d.steps).map(s => ({ code: txt(s.code), note: pair(s.note, lang) }));
  const [at, setAt] = useState(0);
  const i = clamp(at, 0, steps.length - 1);
  return (
    <ElementFrame {...props} ready={steps.length >= 2 && steps.every(s => s.code && s.note)}>
      {/* Code is always left to right, even in an Arabic card. */}
      <ol dir="ltr" aria-label={t('learn.experience.el.code')} className="font-mono text-xs border rounded-md p-2">
        {steps.map((s, k) => (
          <li key={k} data-testid={`code-line-${k}`} aria-current={k === i ? 'step' : undefined}
            className={`px-1 whitespace-pre ${k === i ? 'bg-primary/20 font-bold' : ''}`}>{s.code}</li>
        ))}
      </ol>
      <p data-testid="code-note" aria-live="polite" className="border rounded-md p-3 text-sm">{steps[i]?.note}</p>
      <div className="flex gap-2">
        <button type="button" data-testid="code-prev" disabled={i <= 0} onClick={() => setAt(i - 1)} className={btn}>{t('learn.experience.el.prev')}</button>
        <button type="button" data-testid="code-next" disabled={i >= steps.length - 1} onClick={() => setAt(i + 1)} className={btn}>{t('learn.experience.el.nextStep')}</button>
      </div>
    </ElementFrame>
  );
}
