/**
 * Text description of a block for screen readers (P27-07a). A polite live region, visually hidden,
 * so the description is announced when the beat changes. Plain text only: React escapes it.
 * Renders nothing when there is no description. `lang` sets the direction of the text.
 */
export function DescriptionRegion({ text, lang }: { text: string; lang: 'en' | 'ar' }) {
  if (!text) return null;
  return (
    <p data-testid="a11y-description" aria-live="polite" lang={lang} dir={lang === 'ar' ? 'rtl' : 'ltr'} className="sr-only">
      {text}
    </p>
  );
}
