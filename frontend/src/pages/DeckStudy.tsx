import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { decksApi, type DeckStudy as DeckStudyData } from '@/api/decks';
import DeckCardStage, { cardTitle } from '@/components/decks/DeckCardStage';
import { clampIndex } from '@/components/decks/useDeckPosition';

const btn = 'min-h-11 min-w-11 px-3 border rounded-md text-sm disabled:opacity-50';

/**
 * /decks/:deckId (P21-A4-T4): a published deck as a guided sequence with Next.
 * It uses the learner read, which has no speaker notes and no answer keys. Quiz cards are self-checks.
 */
export default function DeckStudy() {
  const { deckId } = useParams();
  const { t, i18n } = useTranslation();
  const lang = i18n.language === 'ar' ? 'ar' : 'en';
  const [deck, setDeck] = useState<DeckStudyData | null>(null);
  const [failed, setFailed] = useState(false);
  const [index, setIndex] = useState(0);

  useEffect(() => {
    let live = true;
    const id = Number(deckId);
    setDeck(null);
    setFailed(false);
    setIndex(0);
    if (!Number.isInteger(id) || id <= 0) { setFailed(true); return; }
    decksApi.study(id).then(
      res => { if (live) setDeck(res.data); },
      () => { if (live) setFailed(true); },
    );
    return () => { live = false; };
  }, [deckId]);

  if (failed) return <main className="p-6"><p role="alert">{t('decks.failed')}</p></main>;
  if (!deck) return <main className="p-6"><p role="status">{t('decks.loading')}</p></main>;

  const total = deck.cards.length;
  const i = clampIndex(index, total);
  const card = deck.cards[i];
  const title = lang === 'ar' && deck.title_ar ? deck.title_ar : deck.title;
  if (!card) return <main className="p-6"><p role="status">{t('decks.empty')}</p></main>;
  const done = i === total - 1;

  return (
    <main className="max-w-3xl mx-auto p-6 space-y-4" aria-label={title}>
      <SEO title={title} />
      <p className="text-sm font-bold uppercase tracking-wider">{t('decks.study.title')}: {title}</p>
      <p role="status" aria-live="polite" className="text-sm" data-testid="study-status">{t('decks.cardOf', { n: i + 1, total })}</p>
      <section aria-labelledby="study-card-title" className="space-y-4">
        <h1 id="study-card-title" className="text-2xl font-semibold">{cardTitle(card, lang)}</h1>
        {card.type === 'quiz' && <p className="text-sm">{t('decks.study.selfCheck')}</p>}
        <DeckCardStage key={card.id} card={card} lang={lang} />
      </section>
      {done && <p role="status">{t('decks.study.done')}</p>}
      <nav aria-label={t('decks.navigation')} className="flex items-center justify-between gap-2">
        <button type="button" className={btn} disabled={i === 0} onClick={() => setIndex(i - 1)}>{t('decks.prev')}</button>
        <button type="button" className={btn} disabled={done} onClick={() => setIndex(i + 1)}>{t('decks.next')}</button>
      </nav>
    </main>
  );
}
