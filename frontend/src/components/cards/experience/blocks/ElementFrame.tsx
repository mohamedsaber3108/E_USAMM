import type { ReactNode } from 'react';
import type { BlockProps } from '../types';
import { DescriptionRegion } from '../a11y';
import { beatData, pair } from './elementData';

interface FrameProps extends BlockProps {
  /** False when the data did not have the shape the block needs. The fallback frame shows instead. */
  ready: boolean;
  children: ReactNode;
}

/**
 * Shared frame of the Element Kit v2 blocks: beat text, then the figure (alt text for screen readers)
 * or the static fallback caption. Direction follows the scene language. React escapes all text.
 */
export function ElementFrame({ spec, beatIndex, lang, reducedMotion, ready, children }: FrameProps) {
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const data = beatData(beat);
  const alt = pair(data.alt, lang);
  return (
    <div
      data-testid={`element-${beat.block}`}
      data-block={beat.block}
      data-reduced-motion={reducedMotion ? 'true' : 'false'}
      dir={lang === 'ar' ? 'rtl' : 'ltr'}
      className="space-y-3"
    >
      <p className="text-base leading-relaxed">{beat.text[lang]}</p>
      {ready ? (
        <>
          <DescriptionRegion text={alt} lang={lang} />
          <figure aria-label={alt || undefined} className="space-y-2">{children}</figure>
        </>
      ) : (
        <p data-testid="element-fallback" role="note" className="text-sm border rounded-md p-3">{pair(data.fallback, lang) || alt}</p>
      )}
    </div>
  );
}
