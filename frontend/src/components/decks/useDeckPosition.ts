import { useCallback, useEffect, useRef, useState } from 'react';

export const clampIndex = (i: number, total: number) => Math.max(0, Math.min(i, Math.max(total - 1, 0)));

/**
 * Current card of a deck. The presenter window and the console of the same browser stay in step through a
 * BroadcastChannel (shortcut: same browser only, a console on another device needs the live session in RQ-065).
 */
export function useDeckPosition(deckId: number, total: number) {
  const [index, setIndex] = useState(0);
  const channel = useRef<BroadcastChannel | null>(null);

  useEffect(() => {
    if (typeof BroadcastChannel === 'undefined') return;
    const ch = new BroadcastChannel(`deck-position-${deckId}`);
    channel.current = ch;
    ch.onmessage = (e: MessageEvent<{ index?: unknown }>) => {
      if (typeof e.data?.index === 'number') setIndex(clampIndex(e.data.index, total));
    };
    return () => { ch.close(); channel.current = null; };
  }, [deckId, total]);

  const go = useCallback((i: number) => {
    const next = clampIndex(i, total);
    setIndex(next);
    channel.current?.postMessage({ index: next });
  }, [total]);

  return { index: clampIndex(index, total), go };
}

/** Elapsed seconds since mount; can be paused and reset. */
export function useElapsed() {
  const [seconds, setSeconds] = useState(0);
  const [running, setRunning] = useState(true);
  useEffect(() => {
    if (!running) return;
    const id = window.setInterval(() => setSeconds(s => s + 1), 1000);
    return () => window.clearInterval(id);
  }, [running]);
  return { seconds, running, toggle: () => setRunning(r => !r), reset: () => setSeconds(0) };
}

export function formatClock(total: number) {
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}
