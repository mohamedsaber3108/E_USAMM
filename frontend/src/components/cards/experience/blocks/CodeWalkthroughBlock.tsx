import { useTranslation } from 'react-i18next';
import type { BlockProps } from '../types';
import { byPosition, focusIds, notYetAdded } from './sceneUtils';

/**
 * code_walkthrough (P17-S2-T01). Elements of kind "text" are the code lines, top to bottom.
 * The beat's highlight and pulse ops mark the lines it talks about. Code stays left-to-right in Arabic.
 * shortcut: no syntax colours (no shiki yet), upgrade when the owner approves that dependency.
 */
export default function CodeWalkthroughBlock({ spec, beatIndex, lang, reducedMotion }: BlockProps) {
  const { t } = useTranslation();
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const hidden = notYetAdded(spec, beatIndex);
  const focus = focusIds(beat);
  const lines = spec.elements.filter(e => e.kind === 'text' && !hidden.has(e.id)).sort(byPosition);
  return (
    <div data-testid="code-walkthrough" data-block={beat.block} data-reduced-motion={reducedMotion ? 'true' : 'false'} className="space-y-3">
      <p className="text-base leading-relaxed">{beat.text[lang]}</p>
      <ol
        dir="ltr"
        aria-label={t('learn.experience.code.label')}
        className="rounded-md border font-mono text-sm overflow-x-auto text-start"
      >
        {lines.map((l, i) => {
          const on = focus.has(l.id);
          return (
            <li
              key={l.id}
              data-testid={`code-line-${l.id}`}
              data-focus={on ? 'true' : 'false'}
              aria-current={on ? 'true' : undefined}
              className={`flex gap-3 px-3 py-1 ${on ? 'bg-primary/15 font-semibold' : focus.size > 0 ? 'opacity-60' : ''} ${reducedMotion ? '' : 'transition-colors'}`}
            >
              <span aria-hidden="true" className="select-none text-muted-foreground w-5 text-end">{i + 1}</span>
              <code className="whitespace-pre">{l.label[lang]}</code>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
