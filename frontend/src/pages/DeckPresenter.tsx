import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { decksApi, type DeckPresent } from '@/api/decks';
import DeckOfflineControl from '@/components/decks/DeckOfflineControl';
import DeckCardStage, { cardTitle, type DeckLang } from '@/components/decks/DeckCardStage';
import { formatClock, useDeckPosition, useElapsed } from '@/components/decks/useDeckPosition';

type Load = { state: 'loading' } | { state: 'forbidden' } | { state: 'failed' } | { state: 'ready'; deck: DeckPresent };

function useDeck(deckId: number): Load {
  const [load, setLoad] = useState<Load>({ state: 'loading' });
  useEffect(() => {
    let live = true;
    setLoad({ state: 'loading' });
    decksApi.present(deckId).then(
      res => { if (live) setLoad({ state: 'ready', deck: res.data }); },
      err => {
        if (!live) return;
        const code = err?.response?.status;
        setLoad({ state: code === 403 || code === 401 || code === 404 ? 'forbidden' : 'failed' });
      },
    );
    return () => { live = false; };
  }, [deckId]);
  return load;
}

/** Keys: Right/Space/PageDown next, Left/PageUp back (swapped in Arabic), Home, End, B black screen, T timer, F full screen. */
function useDeckKeys(opts: { rtl: boolean; next: () => void; back: () => void; first: () => void; last: () => void; onB?: () => void; onT?: () => void; onF?: () => void }) {
  const { rtl, next, back, first, last, onB, onT, onF } = opts;
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return; // the card scene took the key
      const el = e.target as HTMLElement | null;
      if (el && (el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName))) return;
      if (e.key === ' ' && el && ['BUTTON', 'A'].includes(el.tagName)) return; // Space presses the focused button
      const forward = rtl ? 'ArrowLeft' : 'ArrowRight';
      const backward = rtl ? 'ArrowRight' : 'ArrowLeft';
      if (e.key === forward || e.key === ' ' || e.key === 'PageDown') next();
      else if (e.key === backward || e.key === 'PageUp') back();
      else if (e.key === 'Home') first();
      else if (e.key === 'End') last();
      else if ((e.key === 'b' || e.key === 'B') && onB) onB();
      else if ((e.key === 't' || e.key === 'T') && onT) onT();
      else if ((e.key === 'f' || e.key === 'F') && onF) onF();
      else return;
      e.preventDefault();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [rtl, next, back, first, last, onB, onT, onF]);
}

function Status({ load }: { load: Load }) {
  const { t } = useTranslation();
  if (load.state === 'loading') return <p role="status" className="p-6">{t('decks.loading')}</p>;
  if (load.state === 'forbidden') return <p role="alert" className="p-6">{t('decks.forbidden')}</p>;
  return <p role="alert" className="p-6">{t('decks.failed')}</p>;
}

const btn = 'min-h-11 min-w-11 px-3 border rounded-md text-sm disabled:opacity-50';

/** /present/:deckId and /present/:deckId/console (P21-A4). Deck owner or staff only; the server answers 403 to anyone else. */
export default function DeckPresenter({ mode }: { mode: 'screen' | 'console' }) {
  const { deckId } = useParams();
  const id = Number(deckId);
  const load = useDeck(Number.isInteger(id) && id > 0 ? id : 0);
  if (load.state !== 'ready') return <main><Status load={load} /></main>;
  return mode === 'screen' ? <ScreenView id={id} deck={load.deck} /> : <ConsoleView id={id} deck={load.deck} />;
}

function langOf(language: string): DeckLang { return language === 'ar' ? 'ar' : 'en'; }

function ScreenView({ id, deck }: { id: number; deck: DeckPresent }) {
  const { t, i18n } = useTranslation();
  const lang = langOf(i18n.language);
  const total = deck.cards.length;
  const { index, go } = useDeckPosition(id, total);
  const [black, setBlack] = useState(false);
  const [showTimer, setShowTimer] = useState(false);
  const { seconds } = useElapsed();
  const next = useCallback(() => go(index + 1), [go, index]);
  const back = useCallback(() => go(index - 1), [go, index]);
  const first = useCallback(() => go(0), [go]);
  const last = useCallback(() => go(total - 1), [go, total]);
  const fullscreen = useCallback(() => {
    if (document.fullscreenElement) void document.exitFullscreen?.();
    else void document.documentElement.requestFullscreen?.();
  }, []);
  useDeckKeys({ rtl: lang === 'ar', next, back, first, last, onB: () => setBlack(b => !b), onT: () => setShowTimer(s => !s), onF: fullscreen });

  const title = lang === 'ar' && deck.title_ar ? deck.title_ar : deck.title;
  const card = deck.cards[index];
  if (!card) return <main className="p-6"><p role="status">{t('decks.empty')}</p></main>;

  return (
    <main className="min-h-screen p-6 space-y-6" aria-label={title}>
      <SEO title={title} />
      {black && (
        <div
          role="status"
          data-testid="black-screen"
          className="fixed inset-0 z-50 bg-black text-white flex items-end justify-center p-4 text-xs"
          onClick={() => setBlack(false)}
        >
          {t('decks.blackOn')}
        </div>
      )}
      <header className="flex items-center justify-between gap-2 text-sm">
        <span role="status" aria-live="polite" data-testid="card-status">{t('decks.cardOf', { n: index + 1, total })}</span>
        {showTimer && <span data-testid="screen-timer">{formatClock(seconds)}</span>}
        <DeckOfflineControl deck={deck} />
        <Link className="underline min-h-11 inline-flex items-center" to={`/present/${id}/console`}>{t('decks.openConsole')}</Link>
      </header>
      <section aria-labelledby="deck-card-title" className="space-y-4 max-w-4xl mx-auto text-lg">
        <h1 id="deck-card-title" className="text-3xl font-semibold">{cardTitle(card, lang)}</h1>
        <DeckCardStage key={card.id} card={card} lang={lang} />
      </section>
      <nav aria-label={t('decks.navigation')} className="flex items-center justify-between gap-2 max-w-4xl mx-auto">
        <button type="button" className={btn} disabled={index === 0} onClick={back}>{t('decks.prev')}</button>
        <button type="button" className={btn} onClick={() => setBlack(b => !b)} aria-pressed={black}>{t('decks.black')}</button>
        <button type="button" className={btn} onClick={fullscreen}>{t('decks.fullscreen')}</button>
        <button type="button" className={btn} disabled={index >= total - 1} onClick={next}>{t('decks.next')}</button>
      </nav>
      <p className="text-xs text-muted-foreground text-center">{t('decks.keysHelp')}</p>
    </main>
  );
}

function ConsoleView({ id, deck }: { id: number; deck: DeckPresent }) {
  const { t, i18n } = useTranslation();
  const lang = langOf(i18n.language);
  const total = deck.cards.length;
  const { index, go } = useDeckPosition(id, total);
  const { seconds, running, toggle, reset } = useElapsed();
  const next = useCallback(() => go(index + 1), [go, index]);
  const back = useCallback(() => go(index - 1), [go, index]);
  const first = useCallback(() => go(0), [go]);
  const last = useCallback(() => go(total - 1), [go, total]);
  useDeckKeys({ rtl: lang === 'ar', next, back, first, last, onT: toggle });

  const title = lang === 'ar' && deck.title_ar ? deck.title_ar : deck.title;
  const card = deck.cards[index];
  if (!card) return <main className="p-6"><p role="status">{t('decks.empty')}</p></main>;
  const upcoming = deck.cards[index + 1];
  const notes = (lang === 'ar' && card.speaker_notes_ar ? card.speaker_notes_ar : card.speaker_notes).trim();
  const plan = (deck.settings?.target_minutes ?? 0) * 60;
  const over = plan > 0 && seconds > plan;

  return (
    <main className="max-w-5xl mx-auto p-6 space-y-6" aria-label={t('decks.console.title')}>
      <SEO title={`${t('decks.console.title')} - ${title}`} />
      <header className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-xl font-semibold">{title}</h1>
        <span role="status" aria-live="polite" data-testid="card-status">{t('decks.cardOf', { n: index + 1, total })}</span>
        <DeckOfflineControl deck={deck} />
        <Link className="underline min-h-11 inline-flex items-center" to={`/present/${id}`}>{t('decks.openPresenter')}</Link>
      </header>

      <section aria-label={t('decks.console.timer')} className="flex flex-wrap items-center gap-3">
        <span data-testid="console-timer" className={over ? 'font-semibold text-red-700' : 'font-semibold'}>
          {t('decks.console.elapsed', { elapsed: formatClock(seconds), plan: formatClock(plan) })}
        </span>
        {over && <span role="status">{t('decks.console.over')}</span>}
        <button type="button" className={btn} onClick={toggle} aria-pressed={!running}>{running ? t('decks.console.pause') : t('decks.console.resume')}</button>
        <button type="button" className={btn} onClick={reset}>{t('decks.console.reset')}</button>
      </section>

      <div className="grid gap-6 md:grid-cols-2">
        <section aria-labelledby="console-current" className="space-y-3">
          <h2 id="console-current" className="text-sm font-bold uppercase tracking-wider">{t('decks.console.current')}</h2>
          <p className="text-lg font-semibold">{cardTitle(card, lang)}</p>
          <DeckCardStage key={card.id} card={card} lang={lang} />
        </section>
        <div className="space-y-6">
          <section aria-labelledby="console-notes" className="space-y-2">
            <h2 id="console-notes" className="text-sm font-bold uppercase tracking-wider">{t('decks.console.notes')}</h2>
            <p dir={lang === 'ar' ? 'rtl' : 'ltr'} lang={lang} className="whitespace-pre-line leading-relaxed" data-testid="speaker-notes">
              {notes || t('decks.console.noNotes')}
            </p>
          </section>
          <section aria-labelledby="console-next" className="space-y-2">
            <h2 id="console-next" className="text-sm font-bold uppercase tracking-wider">{t('decks.console.next')}</h2>
            <p data-testid="next-card">{upcoming ? cardTitle(upcoming, lang) : t('decks.console.lastCard')}</p>
          </section>
        </div>
      </div>

      <nav aria-label={t('decks.navigation')} className="flex items-center justify-between gap-2">
        <button type="button" className={btn} disabled={index === 0} onClick={back}>{t('decks.prev')}</button>
        <button type="button" className={btn} disabled={index >= total - 1} onClick={next}>{t('decks.next')}</button>
      </nav>
      <p className="text-xs text-muted-foreground">{t('decks.consoleKeysHelp')}</p>
    </main>
  );
}
