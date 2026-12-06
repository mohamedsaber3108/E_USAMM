import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { ResultView } from './Practice';
import type { PracticeAttempt } from '@/api';

vi.mock('react-i18next', async (importOriginal) => ({
  ...(await importOriginal<typeof import('react-i18next')>()),
  useTranslation: () => ({ t: (k: string) => k }),
}));

const base: PracticeAttempt = {
  id: 1, problem: 1, submission: 'x', output: '', score: 0, passed: false, feedback: '',
  evaluation: { score: 0, passed: false, strengths: [], improvements: [], feedback: 'Practice only.', next_steps: [] },
  xp_awarded: 0, created_at: '', graded_by: 'server',
};

describe('Practice result (server grading)', () => {
  it('an ungraded coding result shows "practice only" and no score or pass state', () => {
    render(<ResultView result={{ ...base, evaluation: { ...base.evaluation, ungraded: true } }} onRetry={() => {}} />);
    const box = screen.getByTestId('practice-ungraded');
    expect(box.textContent).toContain('practice.result.ungraded');
    expect(box.textContent).not.toContain('/100');
    expect(box.textContent).not.toContain('practice.result.passed');
  });

  it('a graded result shows the server score', () => {
    render(<ResultView result={{ ...base, score: 100, passed: true }} onRetry={() => {}} />);
    expect(screen.getByText(/100\/100/)).toBeTruthy();
  });

  it('has the ungraded text in English and Arabic', () => {
    expect((en as { practice: { result: { ungraded: string } } }).practice.result.ungraded).toBeTruthy();
    expect((ar as { practice: { result: { ungraded: string } } }).practice.result.ungraded).toBeTruthy();
  });
});
