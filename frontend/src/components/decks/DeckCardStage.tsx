import { useState } from 'react';
import type { JourneyCardPublic } from '@/api';
import { getCardRenderer } from '@/components/cards/registry';

export type DeckLang = 'en' | 'ar';

export const cardTitle = (c: JourneyCardPublic, lang: DeckLang) => (lang === 'ar' && c.title_ar ? c.title_ar : c.title);

/**
 * One deck card, drawn by the same renderer as a course card (one card engine, ADR-P21-001).
 * No slug, so a scene records no progress. Quiz answers stay on screen only (the learner payload has no key).
 */
export default function DeckCardStage({ card, lang }: { card: JourneyCardPublic; lang: DeckLang }) {
  const Renderer = getCardRenderer(card.type, card.variant, !!card.experience);
  const [choice, setChoice] = useState<number | null>(null);
  const [text, setText] = useState('');
  const [answer, setAnswer] = useState<unknown>(null);
  return (
    <div dir={lang === 'ar' ? 'rtl' : 'ltr'} lang={lang} data-testid="deck-card">
      <Renderer
        slug=""
        title={cardTitle(card, lang)}
        cardType={card.type}
        detail={card}
        choice={choice}
        onChoice={setChoice}
        text={text}
        onText={setText}
        answer={answer}
        onAnswer={setAnswer}
        disabled={false}
        result={null}
      />
    </div>
  );
}
