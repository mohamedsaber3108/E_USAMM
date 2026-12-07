import type { JourneyCardPublic, JourneyAttemptResult, JourneyNextCard, JourneyOutline } from '@/api';

export type LearnFailure = 'notAvailable' | 'notEnrolled' | 'error';

export interface LearnState {
  phase: 'loading' | 'ready' | 'failed';
  failure: LearnFailure | null;
  outline: JourneyOutline | null;
  /** Summary from /journey/next/; null with phase ready means every card is done. */
  card: JourneyNextCard | null;
  /** Card body from the journey card endpoint (no answer keys), when it could be read. */
  detail: JourneyCardPublic | null;
  result: JourneyAttemptResult | null;
  submitting: boolean;
  /** Reason code from a 423 answer (or null for the generic message). */
  lockedReason: string | null | undefined;
  submitError: 'failed' | 'badAnswer' | null;
}

export type LearnAction =
  | { type: 'load' }
  | { type: 'loaded'; outline: JourneyOutline; card: JourneyNextCard | null; detail: JourneyCardPublic | null; lockedReason?: string | null }
  | { type: 'failed'; failure: LearnFailure }
  | { type: 'submit' }
  | { type: 'submitted'; result: JourneyAttemptResult }
  | { type: 'locked'; reason: string | null }
  | { type: 'submitError'; error: 'failed' | 'badAnswer' };

export const initialLearnState: LearnState = {
  phase: 'loading',
  failure: null,
  outline: null,
  card: null,
  detail: null,
  result: null,
  submitting: false,
  lockedReason: undefined,
  submitError: null,
};

export function learnReducer(state: LearnState, action: LearnAction): LearnState {
  switch (action.type) {
    case 'load':
      return { ...initialLearnState };
    case 'loaded':
      return {
        ...initialLearnState,
        phase: 'ready',
        outline: action.outline,
        card: action.card,
        detail: action.detail,
        lockedReason: action.lockedReason,
      };
    case 'failed':
      return { ...state, phase: 'failed', failure: action.failure, submitting: false };
    case 'submit':
      return { ...state, submitting: true, submitError: null, lockedReason: undefined };
    case 'submitted':
      return { ...state, submitting: false, result: action.result, submitError: null };
    case 'locked':
      return { ...state, submitting: false, lockedReason: action.reason };
    case 'submitError':
      return { ...state, submitting: false, submitError: action.error };
    default:
      return state;
  }
}

/** Map an HTTP status from the journey API to a page failure. */
export function failureFromStatus(status: number | undefined): LearnFailure {
  if (status === 404) return 'notAvailable';
  if (status === 403) return 'notEnrolled';
  return 'error';
}
