import { describe, it, expect } from 'vitest';
import type { JourneyAttemptResult, JourneyNextCard, JourneyOutline } from '@/api';
import { failureFromStatus, initialLearnState, learnReducer } from './learnReducer';

const outline = { course: { id: 1, slug: 'c', title: 'C' }, modules: [] } as unknown as JourneyOutline;
const card: JourneyNextCard = { id: 5, card_id: 'k5', title: 'T', card_type: 'quiz', phase: null, lesson_id: 2 };
const result = { card_id: 5, is_correct: true, score: 1, feedback: 'ok', attempts: 1, lesson: null, next_card_id: null } as JourneyAttemptResult;

describe('learnReducer', () => {
  it('starts loading and becomes ready on loaded', () => {
    expect(initialLearnState.phase).toBe('loading');
    const s = learnReducer(initialLearnState, { type: 'loaded', outline, card, detail: null });
    expect(s.phase).toBe('ready');
    expect(s.card).toBe(card);
  });

  it('keeps a failure kind', () => {
    const s = learnReducer(initialLearnState, { type: 'failed', failure: 'notAvailable' });
    expect(s.phase).toBe('failed');
    expect(s.failure).toBe('notAvailable');
  });

  it('submit then submitted stores the result', () => {
    const ready = learnReducer(initialLearnState, { type: 'loaded', outline, card, detail: null });
    const sending = learnReducer(ready, { type: 'submit' });
    expect(sending.submitting).toBe(true);
    const done = learnReducer(sending, { type: 'submitted', result });
    expect(done.submitting).toBe(false);
    expect(done.result).toBe(result);
  });

  it('locked keeps the reason, including null for the generic message', () => {
    const s = learnReducer(learnReducer(initialLearnState, { type: 'submit' }), { type: 'locked', reason: null });
    expect(s.lockedReason).toBeNull();
    expect(s.submitting).toBe(false);
    const again = learnReducer(s, { type: 'submit' });
    expect(again.lockedReason).toBeUndefined();
  });

  it('submitError keeps the page ready', () => {
    const ready = learnReducer(initialLearnState, { type: 'loaded', outline, card, detail: null });
    const s = learnReducer(ready, { type: 'submitError', error: 'badAnswer' });
    expect(s.phase).toBe('ready');
    expect(s.submitError).toBe('badAnswer');
  });

  it('load resets to the initial state', () => {
    const s = learnReducer({ ...initialLearnState, phase: 'failed', failure: 'error' }, { type: 'load' });
    expect(s).toEqual(initialLearnState);
  });

  it('maps statuses to failures', () => {
    expect(failureFromStatus(404)).toBe('notAvailable');
    expect(failureFromStatus(403)).toBe('notEnrolled');
    expect(failureFromStatus(500)).toBe('error');
    expect(failureFromStatus(undefined)).toBe('error');
  });
});
