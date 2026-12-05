import { describe, it, expect, vi } from 'vitest';
import { render, fireEvent } from '@testing-library/react';
import { CardModal, completeErrorMessage } from './CoursePlayer';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import type { CardType } from '@/api';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));

const quiz = {
  id: 1, card_id: 'q1', card_type: 'quiz', title: 'Q', content: 'c', points: 5, order: 1,
  is_preview: false, details: { options: ['A', 'B', 'C'] },
} as unknown as CardType;

const show = (completionResult?: unknown, quizAnswer: number | null = 0) =>
  render(
    <CardModal
      card={quiz} onClose={() => {}} quizAnswer={quizAnswer} setQuizAnswer={() => {}}
      actionText="" setActionText={() => {}} onComplete={() => {}} isCompleting={false}
      completionResult={completionResult}
    />,
  );

const opt = (c: HTMLElement, text: string) =>
  Array.from(c.querySelectorAll('div.border')).find(d => d.textContent === text) as HTMLElement;

describe('CoursePlayer 409 card_not_revealed message', () => {
  const t = (k: string) => `T:${k}`;
  it('gives a translated message for 409 card_not_revealed only', () => {
    const err = { response: { status: 409, data: { code: 'card_not_revealed' } } };
    expect(completeErrorMessage(err, t)).toBe('T:player.cardNotRevealed');
    expect(completeErrorMessage({ response: { status: 409, data: { code: 'other' } } }, t)).toBeNull();
    expect(completeErrorMessage({ response: { status: 400, data: {} } }, t)).toBeNull();
    expect(completeErrorMessage(new Error('x'), t)).toBeNull();
  });
  it('has the key in English and Arabic', () => {
    expect((en as any).player.cardNotRevealed).toBeTruthy();
    expect((ar as any).player.cardNotRevealed).toBeTruthy();
  });
});

describe('CoursePlayer quiz answer colours', () => {
  it('shows no right or wrong colour before answering', () => {
    const { container } = show(undefined, 0);
    expect(container.innerHTML).not.toContain('bg-green-50');
    expect(container.innerHTML).not.toContain('bg-red-50');
  });

  it('colours the right and wrong options from the complete response', () => {
    const { container } = show(
      { is_correct: false, correct: false, correct_answer: 2, explanation: 'Because C', points_awarded: 0 }, 0,
    );
    expect(opt(container, 'C')!.className).toContain('bg-green-50');
    expect(opt(container, 'A')!.className).toContain('bg-red-50');
    expect(opt(container, 'B')!.className).not.toMatch(/bg-(green|red|blue)-50/);
    expect(container.textContent).toContain('Because C');
  });

  it('locks the options after completion', () => {
    const setQuizAnswer = vi.fn();
    const { container } = render(
      <CardModal
        card={quiz} onClose={() => {}} quizAnswer={0} setQuizAnswer={setQuizAnswer}
        actionText="" setActionText={() => {}} onComplete={() => {}} isCompleting={false}
        completionResult={{ is_correct: false, correct_answer: 2, points_awarded: 0 }}
      />,
    );
    fireEvent.click(opt(container, 'B'));
    expect(setQuizAnswer).not.toHaveBeenCalled();
    expect(opt(container, 'B').getAttribute('aria-disabled')).toBe('true');
  });
});
