import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import ItemView from './ItemView';
import { cleanNumberText } from './NumericInput';
import type { DrillInstance } from '@/api';

const lang = vi.hoisted(() => ({ current: 'en' }));
const api = vi.hoisted(() => ({ attempt: vi.fn(), hint: vi.fn(), reveal: vi.fn() }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const dict = lang.current === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: lang.current },
  }),
}));
vi.mock('@/api', () => ({ drillApi: api }));

beforeEach(() => {
  lang.current = 'en';
  document.dir = 'ltr';
  api.attempt.mockReset();
  api.hint.mockReset();
  api.reveal.mockReset();
});

const base = { id: 7, template: 't', title: 'Drill title', stem: 'What is 2 + 2?', attempt_no: 1, hints_total: 2 };
const mcq: DrillInstance = {
  ...base, family: 'mcq_param',
  inputs: { type: 'single_choice', options: [{ id: 'a', text: 'Three' }, { id: 'b', text: 'Four' }] },
};
const multi: DrillInstance = {
  ...base, family: 'multi_select',
  inputs: { type: 'multi_choice', options: [{ id: 'x', text: 'Even' }, { id: 'y', text: 'Odd' }, { id: 'z', text: 'Prime' }] },
};
const num: DrillInstance = { ...base, family: 'numeric_calc', inputs: { type: 'number', has_unit: true } };

const ok = (extra = {}) => ({
  data: { correct: true, score: 100, feedback_key: 'correct', message: 'Correct.', hints_used: 0, revealed: false, xp_awarded: 10, ...extra },
});

describe('Drill item screen', () => {
  it('renders a single-choice item and submits the choice with an Idempotency-Key', async () => {
    api.attempt.mockResolvedValue(ok());
    render(<ItemView instance={mcq} onNext={() => {}} />);
    expect(screen.getByText('What is 2 + 2?')).toBeTruthy();
    expect((screen.getByRole('button', { name: 'Submit' }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByLabelText('Four'));
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(api.attempt).toHaveBeenCalled());
    const [id, body, key] = api.attempt.mock.calls[0];
    expect(id).toBe(7);
    expect(body.submission).toEqual({ choice: 'b' });
    expect(key).toMatch(/^[A-Za-z0-9_.-]{1,64}$/);
    expect(await screen.findByTestId('drill-feedback')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Next' })).toBeTruthy();
  });

  it('renders a multi-select item and submits every ticked id', async () => {
    api.attempt.mockResolvedValue(ok());
    render(<ItemView instance={multi} onNext={() => {}} />);
    fireEvent.click(screen.getByLabelText('Even'));
    fireEvent.click(screen.getByLabelText('Prime'));
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(api.attempt).toHaveBeenCalled());
    expect(api.attempt.mock.calls[0][1].submission).toEqual({ selected: ['x', 'z'] });
  });

  it('renders a numeric item with a unit, keeps Arabic-Indic digits and the decimal comma, and drops letters', async () => {
    api.attempt.mockResolvedValue(ok());
    render(<ItemView instance={num} onNext={() => {}} />);
    fireEvent.change(screen.getByTestId('drill-number'), { target: { value: '١٢٫٥ab' } });
    fireEvent.change(screen.getByTestId('drill-unit'), { target: { value: 'kg' } });
    expect((screen.getByTestId('drill-number') as HTMLInputElement).value).toBe('١٢٫٥');
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(api.attempt).toHaveBeenCalled());
    expect(api.attempt.mock.calls[0][1].submission).toEqual({ value: '١٢٫٥', unit: 'kg' });
    expect(cleanNumberText('3,5')).toBe('3,5');
    expect(cleanNumberText('-1.5e3 x')).toBe('-1.5e3 ');
  });

  it('answers from the keyboard: Enter in the number box submits the form', async () => {
    api.attempt.mockResolvedValue(ok());
    render(<ItemView instance={{ ...num, inputs: { type: 'number', has_unit: false } }} onNext={() => {}} />);
    const box = screen.getByTestId('drill-number');
    fireEvent.change(box, { target: { value: '4' } });
    fireEvent.submit(box.closest('form') as HTMLFormElement);
    await waitFor(() => expect(api.attempt).toHaveBeenCalledTimes(1));
    expect(api.attempt.mock.calls[0][1].submission).toEqual({ value: '4' });
  });

  it('shows hints and the worked solution, and never puts an answer key in the DOM', async () => {
    api.hint.mockResolvedValue({ data: { hint: 'Count on your fingers', hint_no: 1, hints_left: 1 } });
    api.attempt.mockResolvedValue(ok({ worked_solution: 'Two plus two is four.' }));
    const { container } = render(<ItemView instance={mcq} onNext={() => {}} />);
    fireEvent.click(screen.getByRole('button', { name: 'Hint' }));
    expect(await screen.findByText('Count on your fingers')).toBeTruthy();
    fireEvent.click(screen.getByLabelText('Four'));
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    expect(await screen.findByTestId('drill-worked')).toBeTruthy();
    const html = container.innerHTML.toLowerCase();
    expect(html).not.toContain('answer_key');
    expect(html).not.toContain('is_correct');
    expect(html).not.toContain('seed');
  });

  it('reveal shows the worked solution and offers Next', async () => {
    api.reveal.mockResolvedValue({ data: { revealed: true, worked_solution: 'It is four.' } });
    const onNext = vi.fn();
    render(<ItemView instance={mcq} onNext={onNext} />);
    fireEvent.click(screen.getByRole('button', { name: 'Show solution' }));
    expect(await screen.findByText('It is four.')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(onNext).toHaveBeenCalled();
  });

  it('a wrong answer offers Try again and keeps the item open', async () => {
    api.attempt.mockResolvedValue(ok({ correct: false, score: 0, message: 'Not correct. Try again.', xp_awarded: 0 }));
    render(<ItemView instance={mcq} onNext={() => {}} />);
    fireEvent.click(screen.getByLabelText('Three'));
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    expect(await screen.findByText('Not correct. Try again.')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Next' })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(screen.getByRole('button', { name: 'Submit' })).toBeTruthy();
  });

  it('reuses the same Idempotency-Key when a send fails and is retried', async () => {
    api.attempt.mockRejectedValueOnce(new Error('network')).mockResolvedValueOnce(ok());
    render(<ItemView instance={mcq} onNext={() => {}} />);
    fireEvent.click(screen.getByLabelText('Four'));
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    expect(await screen.findByRole('alert')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(api.attempt).toHaveBeenCalledTimes(2));
    expect(api.attempt.mock.calls[1][2]).toBe(api.attempt.mock.calls[0][2]);
  });

  it('renders in Arabic with right-to-left direction', () => {
    lang.current = 'ar';
    document.dir = 'rtl';
    render(
      <div dir="rtl">
        <ItemView instance={mcq} onNext={() => {}} />
      </div>,
    );
    expect(screen.getByRole('button', { name: ar.practice.drill.hint })).toBeTruthy();
    expect(screen.getByRole('button', { name: ar.practice.drill.reveal })).toBeTruthy();
    expect(document.dir).toBe('rtl');
    expect(screen.getByTestId('drill-item').closest('[dir="rtl"]')).toBeTruthy();
  });
});
