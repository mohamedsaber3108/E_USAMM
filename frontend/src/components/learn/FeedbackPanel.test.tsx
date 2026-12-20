import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { expectNoAxeViolations } from '@/test/axe';
import type { JourneyAttemptResult } from '@/api';

const env = vi.hoisted(() => ({ lang: 'en' }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((x, k) => (x as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v.replace(/\{\{(\w+)\}\}/g, (_m, k) => String(o?.[k] ?? '')) : key;
    },
    i18n: { language: env.lang },
  }),
}));

import FeedbackPanel from './FeedbackPanel';

const wrong = {
  card_id: 11, is_correct: false, score: 0, feedback: 'because', attempts: 1, lesson: null, next_card_id: null,
  review_card_id: 7, next_step: { type: 'retry', target_id: 7, hint: 'Read it again.' },
  mastery_delta: { concept_id: 1, p_before: 0.5, p_after: 0.3, delta: -0.2, mastered: false, misconception: false, attempts: 2 },
} as unknown as JourneyAttemptResult;

const panel = (hintsUsed?: number, hintsAffectCredit?: boolean) => (
  <MemoryRouter><FeedbackPanel slug="js" result={wrong} hintsUsed={hintsUsed} hintsAffectCredit={hintsAffectCredit} /></MemoryRouter>
);

beforeEach(() => { env.lang = 'en'; });

describe('FeedbackPanel hints note', () => {
  it('no hints used: no note, the panel is as before', () => {
    render(panel());
    expect(screen.getByTestId('feedback-panel').textContent).toContain('Read it again.');
    expect(screen.queryByTestId('hints-used-note')).toBeNull();
  });

  it('hints used, mode off or shadow: shows the count and never says it counts less', () => {
    render(panel(2));
    expect(screen.getByTestId('hints-used-note').textContent).toBe('Hints used: 2.');
    expect(screen.queryByText(/count a little less/)).toBeNull();
  });

  it('hints used, live mode: also says answers with hints count a little less', () => {
    render(panel(2, true));
    expect(screen.getByTestId('hints-used-note').textContent).toBe('Hints used: 2. Answers with hints count a little less toward mastery.');
  });

  it('Arabic note, with and without the credit sentence', () => {
    env.lang = 'ar';
    const { unmount } = render(panel(1));
    expect(screen.getByTestId('hints-used-note').textContent).toBe('عدد التلميحات التي استخدمتها: 1.');
    unmount();
    render(panel(1, true));
    expect(screen.getByTestId('hints-used-note').textContent).toContain(ar.p27Hints.creditNote);
  });

  it('AR labels read as natural Arabic (worked example)', () => {
    expect(ar.p27Hints.worked).toBe('خطوة من المثال المحلول');
    expect(en.p27Hints.worked).toBe('Worked step');
  });

  it('axe: no violations with the note', async () => {
    const { container } = render(panel(3));
    await expectNoAxeViolations(container);
  });
});
