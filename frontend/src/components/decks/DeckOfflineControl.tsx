import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { DeckPresent } from '@/api/decks';
import { clearDeckOffline, deckOfflineSupported, isDeckOfflineEnabled, isDeckSaved, saveDeckOffline } from './deckOffline';

type State = 'idle' | 'saving' | 'saved' | 'failed';

/** Save this deck for use without a network (A5-T6). Renders nothing unless VITE_DECK_OFFLINE is "true". */
export default function DeckOfflineControl({ deck }: { deck: DeckPresent }) {
  const { t } = useTranslation();
  const on = isDeckOfflineEnabled() && deckOfflineSupported();
  const [state, setState] = useState<State>('idle');

  useEffect(() => {
    if (!on) return;
    let live = true;
    isDeckSaved(deck.id).then(saved => { if (live && saved) setState('saved'); }, () => undefined);
    return () => { live = false; };
  }, [on, deck.id]);

  if (!on) return null;

  const save = async () => {
    setState('saving');
    try { await saveDeckOffline(deck); setState('saved'); } catch { setState('failed'); }
  };
  const remove = async () => {
    try { await clearDeckOffline(); } finally { setState('idle'); }
  };
  const btn = 'min-h-11 min-w-11 px-3 border rounded-md text-sm disabled:opacity-50';

  return (
    <div className="inline-flex flex-wrap items-center gap-2" data-testid="deck-offline">
      {state === 'saved' ? (
        <button type="button" className={btn} onClick={remove}>{t('decks.offline.remove')}</button>
      ) : (
        <button type="button" className={btn} onClick={save} disabled={state === 'saving'}>
          {state === 'saving' ? t('decks.offline.saving') : t('decks.offline.save')}
        </button>
      )}
      <span role="status" aria-live="polite" className="text-xs">
        {state === 'saved' && t('decks.offline.saved')}
        {state === 'failed' && t('decks.offline.failed')}
      </span>
    </div>
  );
}
