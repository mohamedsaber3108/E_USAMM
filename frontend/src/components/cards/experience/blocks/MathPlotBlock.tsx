import { useTranslation } from 'react-i18next';
import type { BlockProps } from '../types';
import { connectionsUpTo, focusIds, notYetAdded } from './sceneUtils';

const CELL = 10;
const W = 12 * CELL;
const H = 8 * CELL;

/**
 * math_plot (P17-S2-T02). Plain SVG on the scene grid: same cells as the scene grid (row 0 is the top).
 * Point elements (box, circle, token, icon) are dots, text elements are labels, connect ops draw lines.
 * The plot stays left-to-right in Arabic, as maths axes do. Labels use the learner's language.
 * shortcut: SVG only, no function graphing. Upgrade when the owner approves Mafs.
 */
export default function MathPlotBlock({ spec, beatIndex, lang, reducedMotion }: BlockProps) {
  const { t } = useTranslation();
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const hidden = notYetAdded(spec, beatIndex);
  const focus = focusIds(beat);
  const els = spec.elements.filter(e => !hidden.has(e.id) && e.kind !== 'arrow' && e.kind !== 'group');
  const byId = new Map(els.map(e => [e.id, e]));
  const px = (v: number) => v * CELL + CELL / 2;
  const lines = connectionsUpTo(spec, beatIndex).flatMap(c => {
    const a = byId.get(c.from);
    const b = byId.get(c.to);
    return a && b ? [{ key: `${c.from}-${c.to}`, a, b, on: focus.has(c.from) || focus.has(c.to) }] : [];
  });
  const anim = reducedMotion ? '' : 'transition-all duration-200';
  return (
    <div data-testid="math-plot" data-block={beat.block} data-reduced-motion={reducedMotion ? 'true' : 'false'} className="space-y-3">
      <p className="text-base leading-relaxed">{beat.text[lang]}</p>
      <div dir="ltr" data-testid="plot-frame">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`${t('learn.experience.plot.label')}: ${beat.text[lang]}`}
        className="w-full max-w-xl border rounded-md text-foreground"
      >
        <line x1={0} y1={H - 0.5} x2={W} y2={H - 0.5} stroke="currentColor" strokeOpacity={0.5} />
        <line x1={0.5} y1={0} x2={0.5} y2={H} stroke="currentColor" strokeOpacity={0.5} />
        {lines.map(l => (
          <line
            key={l.key}
            data-testid={`plot-line-${l.key}`}
            x1={px(l.a.x)} y1={px(l.a.y)} x2={px(l.b.x)} y2={px(l.b.y)}
            stroke="currentColor" strokeWidth={l.on ? 2 : 1} strokeOpacity={l.on ? 1 : 0.6}
          />
        ))}
        {els.map(e => {
          const on = focus.has(e.id);
          return e.kind === 'text' ? (
            <text key={e.id} data-testid={`plot-el-${e.id}`} data-focus={on ? 'true' : 'false'} x={px(e.x)} y={px(e.y)} fontSize={4} fontWeight={on ? 700 : 400} fill="currentColor">
              {e.label[lang]}
            </text>
          ) : (
            <g key={e.id} data-testid={`plot-el-${e.id}`} data-focus={on ? 'true' : 'false'}>
              <circle className={anim} cx={px(e.x)} cy={px(e.y)} r={on ? 3.5 : 2.5} fill="currentColor" fillOpacity={on ? 1 : 0.6} />
              <text x={px(e.x) + 4} y={px(e.y) - 4} fontSize={3.5} fill="currentColor">{e.label[lang]}</text>
            </g>
          );
        })}
      </svg>
      </div>
    </div>
  );
}
