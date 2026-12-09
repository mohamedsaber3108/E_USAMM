import { useEffect, useState } from 'react';
import { isRec, num, txt } from './elementData';

/**
 * State of a live block (RQ-063, P21-A3). The live layer (RQ-064/065) fills it. The block only draws it.
 * Nothing here comes from the scene spec. Answer keys and names are server decisions:
 * `correct` arrives only after the presenter reveals, and `by` arrives only when the deck allows names.
 */
export type LiveStatus = 'idle' | 'open' | 'closed' | 'revealed';
export type LiveTransport = 'socket' | 'poll';

export interface LiveWord { text: string; count: number; by?: string }
export interface LiveQuestion { id: string; text: string; votes: number; by?: string }

export interface LiveState {
  status: LiveStatus;
  transport?: LiveTransport;
  participants?: number;
  joinCode?: string;
  /** Votes per option, same order as the options in the beat. */
  counts?: number[];
  /** Index of the right option. Set by the server only after reveal. */
  correct?: number;
  /** This device's own pick. */
  mine?: number;
  words?: LiveWord[];
  questions?: LiveQuestion[];
  /** True only when the deck allows names next to answers. Default: anonymous. */
  showNames?: boolean;
}

export interface LiveHandlers {
  onVote?: (option: number) => void;
  onWord?: (word: string) => void;
  onAsk?: (question: string) => void;
  onUpvote?: (id: string) => void;
}

export interface LiveProps { live?: LiveState; handlers?: LiveHandlers }

const STATUSES: LiveStatus[] = ['idle', 'open', 'closed', 'revealed'];

/** Reads an untrusted payload (a poll response) into a LiveState. Bad shapes give undefined, never throw. */
export function parseLiveState(raw: unknown): LiveState | undefined {
  if (!isRec(raw) || !STATUSES.includes(raw.status as LiveStatus)) return undefined;
  const ok = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
  const out: LiveState = { status: raw.status as LiveStatus, transport: 'poll' };
  if (ok(raw.participants)) out.participants = Math.max(0, Math.floor(raw.participants));
  if (typeof raw.joinCode === 'string') out.joinCode = raw.joinCode.slice(0, 12);
  if (Array.isArray(raw.counts)) out.counts = raw.counts.map(n => Math.max(0, num(n)));
  if (ok(raw.correct)) out.correct = raw.correct;
  if (ok(raw.mine)) out.mine = raw.mine;
  out.showNames = raw.showNames === true;
  if (Array.isArray(raw.words)) {
    out.words = raw.words.filter(isRec).map(w => ({ text: txt(w.text), count: num(w.count), by: txt(w.by) || undefined })).filter(w => w.text);
  }
  if (Array.isArray(raw.questions)) {
    out.questions = raw.questions.filter(isRec).map(q => ({ id: txt(q.id), text: txt(q.text), votes: num(q.votes), by: txt(q.by) || undefined })).filter(q => q.id && q.text);
  }
  return out;
}

export const POLL_MS = 2000;

/**
 * Poll fallback stub (A5): when WebSockets fail, ask for the state every 2 seconds.
 * `fetchState` is supplied by the caller (RQ-064/065 will wire the real endpoint). It stops on unmount or when disabled.
 */
export function usePollFallback(fetchState: (() => Promise<unknown>) | undefined, enabled: boolean, intervalMs = POLL_MS): LiveState | undefined {
  const [state, setState] = useState<LiveState | undefined>(undefined);
  useEffect(() => {
    if (!enabled || !fetchState) return undefined;
    let alive = true;
    const tick = () => {
      fetchState().then(raw => { if (alive) setState(parseLiveState(raw) ?? undefined); }).catch(() => { /* keep the last state, try again next tick */ });
    };
    tick();
    const id = setInterval(tick, intervalMs);
    return () => { alive = false; clearInterval(id); };
  }, [fetchState, enabled, intervalMs]);
  return state;
}
