import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import ItemView from './ItemView';
import type { DrillInstance } from '@/api';

const api = vi.hoisted(() => ({ attempt: vi.fn(), hint: vi.fn(), reveal: vi.fn() }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: 'en' },
  }),
}));
vi.mock('@/api', () => ({ drillApi: api }));

const base = { id: 7, template: 't', title: 'T', stem: 'Do it.', attempt_no: 1, hints_total: 0 };
const ok = {
  data: { correct: true, score: 100, feedback_key: 'correct', message: 'Correct.', hints_used: 0, revealed: false, xp_awarded: 10 },
};

beforeEach(() => Object.values(api).forEach((f) => f.mockReset()));

describe('sql_query and expression drills', () => {
  it('sql_query shows the tables left to right and submits the typed SQL', async () => {
    api.attempt.mockResolvedValue(ok);
    const inst: DrillInstance = {
      ...base, family: 'sql_query', inputs: { type: 'sql_query', schema: 'emp(id, name)' },
    };
    render(<ItemView instance={inst} onNext={() => {}} />);
    expect(screen.getByTestId('drill-sql-schema').getAttribute('dir')).toBe('ltr');
    expect(screen.getByTestId('drill-sql').getAttribute('dir')).toBe('ltr');
    expect(screen.getByRole('button', { name: 'Submit' }).hasAttribute('disabled')).toBe(true);
    fireEvent.change(screen.getByTestId('drill-sql'), { target: { value: 'SELECT name FROM emp' } });
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(api.attempt).toHaveBeenCalled());
    expect(api.attempt.mock.calls[0][1].submission).toEqual({ sql: 'SELECT name FROM emp' });
  });

  it('expression names the allowed letters and submits the typed text', async () => {
    api.attempt.mockResolvedValue(ok);
    const inst: DrillInstance = {
      ...base, family: 'expression', inputs: { type: 'expression', variables: ['x', 'y'] },
    };
    render(<ItemView instance={inst} onNext={() => {}} />);
    expect(screen.getByText('x, y')).toBeTruthy();
    fireEvent.change(screen.getByTestId('drill-expression'), { target: { value: '3*x+4' } });
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(api.attempt).toHaveBeenCalled());
    expect(api.attempt.mock.calls[0][1].submission).toEqual({ expression: '3*x+4' });
  });

  it('has Arabic text for every new string', () => {
    const keys = ['sqlSchema', 'sqlLabel', 'sqlHelp', 'expressionLabel', 'expressionHelp'] as const;
    for (const k of keys) {
      expect(en.practice.drill[k]).toBeTruthy();
      expect(ar.practice.drill[k]).toBeTruthy();
    }
    expect(ar.practice.drill.family.sql_query).toBeTruthy();
    expect(ar.practice.drill.family.expression).toBeTruthy();
  });
});
