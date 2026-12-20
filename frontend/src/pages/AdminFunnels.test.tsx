import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import i18n from '@/i18n';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { expectNoAxeViolations } from '@/test/axe';

const get = vi.fn();
vi.mock('@/api/client', () => ({ default: { get: (...a: unknown[]) => get(...a) } }));
vi.mock('@/components/SEO', () => ({ default: () => null }));

import AdminFunnels from './AdminFunnels';

const funnel = {
  from: '2026-11-17', to: '2026-12-16', timezone: 'Africa/Cairo', min_group: 5,
  steps: [
    { step: 'signup', count: 40, rate_of_signup: 1, suppressed: false },
    { step: 'activation', count: 20, rate_of_signup: 0.5, suppressed: false },
    { step: 'first_card', count: null, rate_of_signup: null, suppressed: true },
    { step: 'first_lesson', count: null, rate_of_signup: null, suppressed: true },
    { step: 'course_complete', count: null, rate_of_signup: null, suppressed: true },
  ],
};
const grid = Array.from({ length: 7 }, () => Array<number | null>(24).fill(0));
grid[0][9] = 42;
grid[2][14] = null;
const heat = {
  from: '2026-11-17', to: '2026-12-16', timezone: 'Africa/Cairo', min_group: 5,
  weekdays: ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'], grid, suppressed_cells: 1,
};

type Answer = unknown | Error;
function answer(map: Record<string, Answer>) {
  get.mockImplementation(async (url: string) => {
    const v = map[url];
    if (v instanceof Error) throw v;
    return { data: v };
  });
}
const httpError = (status: number) => Object.assign(new Error(`http ${status}`), { response: { status } });

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AdminFunnels />
    </QueryClientProvider>,
  );
}

const ok = { '/analytics/admin/funnel/': funnel, '/analytics/admin/heatmap/': heat };

describe('AdminFunnels', () => {
  beforeEach(async () => {
    get.mockReset();
    await i18n.changeLanguage('en');
  });

  it('shows funnel steps, drop-off, hidden steps and the heatmap table', async () => {
    answer(ok);
    renderPage();
    expect(await screen.findByText('Became active')).toBeTruthy();
    expect(get).toHaveBeenCalledWith('/analytics/admin/funnel/', undefined);
    expect(get).toHaveBeenCalledWith('/analytics/admin/heatmap/', undefined);
    const rows = within(screen.getByRole('table', { name: 'Learner funnel' })).getAllByRole('row');
    expect(within(rows[1]).getByText('40')).toBeTruthy();
    expect(within(rows[2]).getByText('20')).toBeTruthy();
    expect(within(rows[2]).getByText('50%')).toBeTruthy();
    expect(within(rows[2]).getByText('20 (50%)')).toBeTruthy(); // 40 -> 20
    expect(within(rows[3]).getAllByText('hidden').length).toBeGreaterThanOrEqual(2); // count and share, read out for screen readers
    expect(screen.getByText(/^A dash means fewer than 5 learners/)).toBeTruthy();
    const heatTable = screen.getByRole('table', { name: /Learning events by weekday/ });
    expect(within(heatTable).getByText('42')).toBeTruthy();
    expect(within(heatTable).getByRole('rowheader', { name: 'Mon' })).toBeTruthy();
    expect(within(heatTable).getAllByRole('columnheader')).toHaveLength(24);
    expect(screen.getByText('Hours shown as a dash: 1. Fewer than 5 learners were active in each of them.')).toBeTruthy();
    expect(screen.getByText('Hour of day (0 to 23, Cairo time)')).toBeTruthy();
    expect(within(heatTable).getByRole('columnheader', { name: 'Hour 9' })).toBeTruthy();
    expect(screen.getByText(/^Lost = learners at the step before/)).toBeTruthy();
  });

  it('shows a count of 1 to 4 as a dash, and says so when sign-ups are too few', async () => {
    const small = { ...funnel, steps: funnel.steps.map((s, i) => (i === 1 ? { ...s, count: 3, rate_of_signup: 0.075 } : s)) };
    answer({ ...ok, '/analytics/admin/funnel/': small });
    renderPage();
    await screen.findByText('Became active');
    const rows = within(screen.getByRole('table', { name: 'Learner funnel' })).getAllByRole('row');
    expect(within(rows[2]).queryByText('3')).toBeNull();
    expect(within(rows[2]).getAllByText('hidden').length).toBeGreaterThanOrEqual(2);
  });

  it('shows a plain note when fewer than 5 learners joined', async () => {
    const few = { ...funnel, steps: funnel.steps.map((s, i) => (i === 0 ? { ...s, count: 2 } : { ...s, count: null, suppressed: true })) };
    answer({ ...ok, '/analytics/admin/funnel/': few });
    renderPage();
    expect(await screen.findByText(/^Fewer than 5 learners joined in this range/)).toBeTruthy();
  });

  it('shows no learner names or emails', async () => {
    answer(ok);
    const { container } = renderPage();
    await screen.findByText('Became active');
    expect(container.textContent).not.toMatch(/@/);
  });

  it('shows loading first', () => {
    get.mockImplementation(() => new Promise(() => {}));
    renderPage();
    expect(screen.getAllByText('Loading...').length).toBeGreaterThan(0);
  });

  it('shows empty states', async () => {
    const emptyFunnel = { ...funnel, steps: funnel.steps.map((s) => ({ ...s, count: 0, rate_of_signup: 0, suppressed: false })) };
    const emptyHeat = { ...heat, grid: Array.from({ length: 7 }, () => Array<number | null>(24).fill(0)), suppressed_cells: 0 };
    answer({ '/analytics/admin/funnel/': emptyFunnel, '/analytics/admin/heatmap/': emptyHeat });
    renderPage();
    expect(await screen.findByText('No learners joined in this range.')).toBeTruthy();
    expect(screen.getByText('No learning events in this range.')).toBeTruthy();
  });

  it('shows an error when a request fails', async () => {
    answer({ ...ok, '/analytics/admin/heatmap/': httpError(500) });
    renderPage();
    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(screen.getByText('Could not load this. Try again soon.')).toBeTruthy();
    expect(screen.getByText('Became active')).toBeTruthy(); // the funnel still shows
  });

  it('says funnels are off on 404 (flag off)', async () => {
    answer({ '/analytics/admin/funnel/': httpError(404), '/analytics/admin/heatmap/': httpError(404) });
    renderPage();
    expect(await screen.findByText('Funnels are not turned on yet.')).toBeTruthy();
    expect(screen.queryByRole('table')).toBeNull();
  });

  it('says staff only on 403', async () => {
    answer({ '/analytics/admin/funnel/': httpError(403), '/analytics/admin/heatmap/': httpError(403) });
    renderPage();
    expect(await screen.findByText('This page is for staff only.')).toBeTruthy();
  });

  it('sends the chosen range, and refuses a bad one before calling the server', async () => {
    answer(ok);
    renderPage();
    await screen.findByText('Became active');
    get.mockClear();
    const from = screen.getByLabelText('From');
    const to = screen.getByLabelText('To');
    fireEvent.change(from, { target: { value: '2026-12-10' } });
    fireEvent.change(to, { target: { value: '2026-12-01' } });
    fireEvent.click(screen.getByRole('button', { name: 'Show' }));
    expect((await screen.findByRole('alert')).textContent).toBe('The first date must not be after the last date.');
    expect(get).not.toHaveBeenCalled();
    fireEvent.change(from, { target: { value: '2026-01-01' } });
    fireEvent.change(to, { target: { value: '2026-12-01' } });
    fireEvent.click(screen.getByRole('button', { name: 'Show' }));
    expect((await screen.findByRole('alert')).textContent).toBe('The range can be at most 90 days.');
    fireEvent.change(from, { target: { value: '2026-11-01' } });
    fireEvent.change(to, { target: { value: '2026-11-30' } });
    fireEvent.click(screen.getByRole('button', { name: 'Show' }));
    await screen.findByText('Became active');
    expect(get).toHaveBeenCalledWith('/analytics/admin/funnel/', { params: { from: '2026-11-01', to: '2026-11-30' } });
    expect(get).toHaveBeenCalledWith('/analytics/admin/heatmap/', { params: { from: '2026-11-01', to: '2026-11-30' } });
  });

  it('has no axe violations', async () => {
    answer(ok);
    const { container } = renderPage();
    await screen.findByText('Became active');
    await expectNoAxeViolations(container);
  });

  it('works with the keyboard: tab stops are the dates, the button and the scroll area', async () => {
    answer(ok);
    renderPage();
    await screen.findByText('Became active');
    const focusable = [screen.getByLabelText('From'), screen.getByLabelText('To'), screen.getByRole('button', { name: 'Show' }), screen.getByRole('group', { name: 'Activity by weekday and hour' })];
    for (const el of focusable) {
      el.focus();
      expect(document.activeElement).toBe(el);
    }
    // Enter in a date field submits the form (a plain form with a submit button).
    expect(screen.getByRole('button', { name: 'Show' }).getAttribute('type')).toBe('submit');
  });

  it('renders Arabic labels and rtl', async () => {
    await i18n.changeLanguage('ar');
    answer(ok);
    const { container } = renderPage();
    expect(await screen.findByText('المسارات والنشاط')).toBeTruthy();
    expect((await screen.findAllByText(ar.adminFunnels.step.activation)).length).toBeGreaterThan(0);
    expect(container.firstElementChild?.getAttribute('dir')).toBe('rtl');
  });
});

describe('adminFunnels strings', () => {
  const flat = (o: Record<string, unknown>, p = ''): Record<string, string> =>
    Object.entries(o).reduce<Record<string, string>>((acc, [k, v]) => {
      if (v && typeof v === 'object') Object.assign(acc, flat(v as Record<string, unknown>, `${p}${k}.`));
      else acc[`${p}${k}`] = String(v);
      return acc;
    }, {});

  it('has the same keys and the same placeholders in English and Arabic', () => {
    const e = flat(en.adminFunnels as unknown as Record<string, unknown>);
    const a = flat(ar.adminFunnels as unknown as Record<string, unknown>);
    expect(Object.keys(a).sort()).toEqual(Object.keys(e).sort());
    const vars = (s: string) => (s.match(/{{\w+}}/g) ?? []).sort();
    for (const k of Object.keys(e)) {
      expect(a[k].trim()).not.toBe('');
      expect(vars(a[k])).toEqual(vars(e[k]));
    }
    expect((en.adminNav.items as Record<string, string>).opsFunnels).toBeTruthy();
    expect((ar.adminNav.items as Record<string, string>).opsFunnels).toBeTruthy();
  });
});
