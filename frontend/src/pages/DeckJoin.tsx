import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { liveApi, type LiveState } from '@/api/decks';
import DeckCardStage, { cardTitle } from '@/components/decks/DeckCardStage';

const btn = 'min-h-11 min-w-11 px-3 border rounded-md text-sm disabled:opacity-50';
const CODE_LENGTH = 8;
const MAX_TEXT = 280;
const statusOf = (e: unknown): number | undefined => (e as { response?: { status?: number } })?.response?.status;
const codeOf = (e: unknown): string | undefined => (e as { response?: { data?: { code?: string } } })?.response?.data?.code;

/**
 * /join/:code (RQ-065, P21-A4-T3): the audience view of a live class.
 * Joining needs a signed-in account and the code. The screen then polls every poll_ms (2 s) for the server state,
 * so it works with no websocket. The payload has no speaker notes, no answer key and no names.
 */
export default function DeckJoin() {
  const { code: routeCode } = useParams();
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const lang = i18n.language === 'ar' ? 'ar' : 'en';
  const [code, setCode] = useState(routeCode ?? '');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sid, setSid] = useState<number | null>(null);
  const [view, setView] = useState<LiveState | null>(null);
  const [lost, setLost] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [text, setText] = useState('');
  const version = useRef<number | undefined>(undefined);

  // A new card starts clean: no old notice, no half-typed answer.
  const cardId = view?.card?.id;
  useEffect(() => { setNotice(n => (n === 'stale' ? n : null)); setText(''); }, [cardId]); // keep the "presenter moved on" notice

  const join = useCallback(async (raw: string) => {
    const value = raw.replace(/[^A-Za-z0-9]/g, '').toUpperCase();
    if (value.length !== CODE_LENGTH) { setError('notFound'); return; }
    setBusy(true);
    setError(null);
    try {
      const res = await liveApi.join(value);
      version.current = undefined;
      setView(null);
      setSid(res.data.session);
    } catch (e) {
      const s = statusOf(e);
      setError(s === 429 ? 'tooMany' : s === 409 && codeOf(e) === 'full' ? 'full' : s === 404 ? (codeOf(e) ? 'notFound' : 'unavailable') : 'failed');
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    if (routeCode) void join(routeCode);
  }, [routeCode, join]);

  useEffect(() => {
    if (sid === null) return;
    let alive = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const tick = async () => {
      let wait = 2000;
      try {
        const res = await liveApi.poll(sid, version.current);
        if (!alive) return;
        wait = res.data.poll_ms || 2000;
        setLost(false);
        version.current = res.data.version;
        if (res.data.changed) setView(res.data);
        else setView(v => (v ? { ...v, status: res.data.status, index: res.data.index } : v));
        if (res.data.status === 'ended') return; // stop polling
      } catch (e) {
        if (!alive) return;
        if (statusOf(e) === 404) { setSid(null); setView(null); setError('gone'); return; }
        setLost(true);
        wait = statusOf(e) === 429 ? 10000 : 4000;
      }
      timer = setTimeout(tick, wait);
    };
    void tick();
    return () => { alive = false; if (timer) clearTimeout(timer); };
  }, [sid]);

  const send = async (body: Parameters<typeof liveApi.respond>[1]) => {
    if (sid === null) return;
    setNotice(null);
    try {
      await liveApi.respond(sid, body);
      if (body.kind === 'choice') setView(v => (v ? { ...v, my_choice: body.choice } : v));
      else setText('');
      setNotice(body.kind === 'choice' ? 'choiceSaved' : 'textSent');
    } catch (e) {
      const c = codeOf(e);
      setNotice(c === 'stale_card' ? 'stale' : c === 'closed' ? 'closed' : c === 'too_many' ? 'textLimit' : 'failed');
      version.current = undefined; // resync from the server on the next tick
    }
  };

  const leave = () => { setSid(null); setView(null); navigate('/join'); };

  if (sid === null) {
    return (
      <main className="max-w-md mx-auto p-6 space-y-4" dir={lang === 'ar' ? 'rtl' : 'ltr'}>
        <SEO title={t('liveJoin.title')} />
        <h1 className="text-2xl font-semibold">{t('liveJoin.title')}</h1>
        <form onSubmit={e => { e.preventDefault(); void join(code); }} className="space-y-3">
          <label htmlFor="live-code" className="block font-medium">{t('liveJoin.codeLabel')}</label>
          <input
            id="live-code" value={code} onChange={e => setCode(e.target.value)} maxLength={CODE_LENGTH + 4}
            autoComplete="off" autoCapitalize="characters" dir="ltr" aria-describedby="live-code-hint"
            className="w-full min-h-11 border rounded-md px-3 tracking-widest uppercase"
          />
          <p id="live-code-hint" className="text-sm">{t('liveJoin.codeHint')}</p>
          <button type="submit" className={btn} disabled={busy}>{busy ? t('liveJoin.joining') : t('liveJoin.join')}</button>
        </form>
        {error && <p role="alert">{t(`liveJoin.${error}`)}</p>}
      </main>
    );
  }

  if (!view) {
    return <main className="p-6"><p role="status">{t('liveJoin.waiting')}</p>{lost && <p role="alert">{t('liveJoin.lost')}</p>}</main>;
  }

  const card = view.card;
  const title = lang === 'ar' && view.title_ar ? view.title_ar : view.title;
  const detail = (card?.details ?? {}) as Record<string, unknown>;
  const detailAr = (card?.details_ar ?? {}) as Record<string, unknown>;
  const rawOptions = lang === 'ar' && Array.isArray(detailAr.options) && detailAr.options.length ? detailAr.options : detail.options;
  const options = Array.isArray(rawOptions) ? (rawOptions as unknown[]) : [];
  const optionLabel = (o: unknown, n: number) => {
    const v = typeof o === 'string' ? o : (o as { text?: unknown; label?: unknown } | null)?.text ?? (o as { label?: unknown } | null)?.label;
    return typeof v === 'string' && v.trim() ? v : t('liveJoin.option', { n: n + 1 });
  };
  const open = view.status === 'open';

  return (
    <main className="max-w-3xl mx-auto p-6 space-y-4" aria-label={title} dir={lang === 'ar' ? 'rtl' : 'ltr'}>
      <SEO title={title ?? t('liveJoin.title')} />
      <p className="text-sm">{t('liveJoin.you', { n: view.number ?? 0 })}</p>
      <p role="status" aria-live="polite" className="text-sm" data-testid="live-status">
        {view.status === 'ended' ? t('liveJoin.ended') : view.status === 'paused' ? t('liveJoin.paused') : t('decks.cardOf', { n: view.index + 1, total: view.total })}
      </p>
      {lost && <p role="alert">{t('liveJoin.lost')}</p>}
      {card && view.status !== 'ended' && (
        <section aria-labelledby="live-card-title" className="space-y-4">
          <h1 id="live-card-title" className="text-2xl font-semibold">{cardTitle(card, lang)}</h1>
          <DeckCardStage key={card.id} card={card} lang={lang} />
          {options.length > 0 && (
            <fieldset className="space-y-2" disabled={!open}>
              <legend className="font-medium">{t('liveJoin.choiceTitle')}</legend>
              {options.map((o, n) => (
                <button
                  key={n} type="button" className={btn} aria-pressed={view.my_choice === n}
                  onClick={() => void send({ card: card.id, kind: 'choice', choice: n })}
                >
                  {optionLabel(o, n)}
                </button>
              ))}
            </fieldset>
          )}
          <form onSubmit={e => { e.preventDefault(); if (text.trim()) void send({ card: card.id, kind: 'text', text: text.trim() }); }} className="space-y-2">
            <label htmlFor="live-text" className="block font-medium">{t('liveJoin.textLabel')}</label>
            <textarea
              id="live-text" value={text} onChange={e => setText(e.target.value)} maxLength={MAX_TEXT} disabled={!open}
              className="w-full min-h-20 border rounded-md p-2"
            />
            <button type="submit" className={btn} disabled={!open || !text.trim()}>{t('liveJoin.textSend')}</button>
          </form>
          {notice && <p role="status">{t(`liveJoin.${notice}`)}</p>}
          {(view.approved_texts?.length ?? 0) > 0 && (
            <section aria-label={t('liveJoin.shared')}>
              <h2 className="font-medium">{t('liveJoin.shared')}</h2>
              <ul className="list-disc ps-5">{view.approved_texts!.map(a => <li key={a.id}>{a.text}</li>)}</ul>
            </section>
          )}
        </section>
      )}
      <button type="button" className={btn} onClick={leave}>{t('liveJoin.leave')}</button>
    </main>
  );
}
