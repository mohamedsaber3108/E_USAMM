import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import DrillTab from './DrillTab';
import ItemView from './ItemView';
import type { DrillInstance, DrillTemplate } from '@/api';

const lang = vi.hoisted(() => ({ current: 'en' }));
const api = vi.hoisted(() => ({ daily: vi.fn(), next: vi.fn(), attempt: vi.fn(), hint: vi.fn(), reveal: vi.fn() }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, unknown>) => {
      const dict = lang.current === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      if (typeof v !== 'string') return key;
      return v.replace(/\{\{(\w+)\}\}/g, (_m, k) => String(opts?.[k] ?? ''));
    },
    i18n: { language: lang.current },
  }),
}));
vi.mock('@/api', () => ({ drillApi: api }));

const templates: DrillTemplate[] = [{ code: 'sum', family: 'mcq_param', title: 'Add numbers', estimated_seconds: 60 }];
const day = (over = {}) => ({
  data: {
    date: '2026-12-07', size: 5, completed: 1,
    items: [
      { code: 'a', family: 'numeric_calc', title: 'Rates', reason: 'in_band', done: true, estimated_seconds: 60 },
      { code: 'b', family: 'code_trace', title: 'Loop output', reason: 'needs_practice', done: false },
      { code: 'c', family: 'mcq_param', title: 'Pick one', reason: 'new', done: false },
    ],
    ...over,
  },
});

function renderTab() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <DrillTab templates={templates} />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  lang.current = 'en';
  Object.values(api).forEach((f) => f.mockReset());
});

describe("Today's drill", () => {
  it('shows the picked items with progress, reasons and the done mark', async () => {
    api.daily.mockResolvedValue(day());
    renderTab();
    expect(await screen.findByText("Today's drill")).toBeTruthy();
    expect(screen.getByTestId('daily-progress').textContent).toBe('1 of 3 done');
    expect(screen.getByRole('button', { name: /Rates/ }).textContent).toContain('Done');
    expect(screen.getByRole('button', { name: /Loop output/ }).textContent).toContain('Needs practice');
    expect(screen.getByRole('button', { name: /Pick one/ }).textContent).toContain('New for you');
  });

  it('starts the item through the same next route', async () => {
    api.daily.mockResolvedValue(day());
    api.next.mockResolvedValue({
      data: {
        id: 9, template: 'b', family: 'code_trace', title: 'Loop output', stem: 'What does it print?', attempt_no: 1,
        hints_total: 0, inputs: { type: 'text_output' },
      },
    });
    renderTab();
    fireEvent.click(await screen.findByRole('button', { name: /Loop output/ }));
    await waitFor(() => expect(api.next).toHaveBeenCalledWith('b'));
    expect(await screen.findByTestId('drill-output')).toBeTruthy();
  });

  it('is hidden when the route fails or the list is empty, and the template grid still shows', async () => {
    api.daily.mockRejectedValue({ response: { status: 404 } });
    renderTab();
    expect(await screen.findByRole('button', { name: /Add numbers/ })).toBeTruthy();
    await waitFor(() => expect(api.daily).toHaveBeenCalled());
    expect(screen.queryByTestId('daily-drill')).toBeNull();
  });

  it('renders no section for an empty list', async () => {
    api.daily.mockResolvedValue(day({ items: [], completed: 0 }));
    renderTab();
    await screen.findByRole('button', { name: /Add numbers/ });
    await waitFor(() => expect(api.daily).toHaveBeenCalled());
    expect(screen.queryByTestId('daily-drill')).toBeNull();
  });

  it('renders in Arabic', async () => {
    lang.current = 'ar';
    api.daily.mockResolvedValue(day());
    renderTab();
    expect(await screen.findByText(ar.practice.drill.today)).toBeTruthy();
    expect(screen.getByTestId('daily-progress').textContent).toBe('أنجزت 1 من 3');
  });
});

describe('code_trace item', () => {
  const trace: DrillInstance = {
    id: 4, template: 't', family: 'code_trace', title: 'Trace', stem: 'print(1)', attempt_no: 1, hints_total: 0,
    inputs: { type: 'text_output' },
  };

  it('submits the typed output, left to right, and keeps the line breaks', async () => {
    api.attempt.mockResolvedValue({
      data: { correct: true, score: 100, feedback_key: 'correct', message: 'Correct.', hints_used: 0, revealed: false, xp_awarded: 10 },
    });
    render(<ItemView instance={trace} onNext={() => {}} />);
    const box = screen.getByTestId('drill-output') as HTMLTextAreaElement;
    expect(box.getAttribute('dir')).toBe('ltr');
    expect((screen.getByRole('button', { name: 'Submit' }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.change(box, { target: { value: '1\n2' } });
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(api.attempt).toHaveBeenCalled());
    expect(api.attempt.mock.calls[0][1].submission).toEqual({ output: '1\n2' });
  });
});

describe('EN and AR keys match', () => {
  const keys = (o: unknown, p = ''): string[] =>
    Object.entries(o as Record<string, unknown>).flatMap(([k, v]) =>
      v && typeof v === 'object' ? keys(v, `${p}${k}.`) : [`${p}${k}`],
    );
  // Arabic has extra plural forms for minutes; compare the rest.
  const strip = (list: string[]) => list.filter((k) => !k.includes('minutes_'));

  it('practice.drill has the same keys', () => {
    expect(strip(keys(ar.practice.drill)).sort()).toEqual(strip(keys(en.practice.drill)).sort());
  });
});
