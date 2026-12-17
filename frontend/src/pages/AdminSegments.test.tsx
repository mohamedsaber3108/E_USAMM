import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import i18n from '@/i18n';

const get = vi.fn();
vi.mock('@/api/client', () => ({ default: { get: (...a: unknown[]) => get(...a) } }));
vi.mock('@/components/SEO', () => ({ default: () => null }));

import AdminSegments from './AdminSegments';

const segments = {
  min_group: 5,
  results: [
    { id: 1, name: 'Never activated', is_system: true, kind: 'never_activated', count: 12, suppressed: false, invalid: false },
    { id: 2, name: 'Tiny group', is_system: false, kind: 'inactive', count: null, suppressed: true, invalid: false },
  ],
  not_available: [{ kind: 'stuck_on_lesson', reason: 'x' }],
};
const funnel = {
  from: '2026-11-17', to: '2026-12-16',
  steps: [
    { step: 'signup', count: 40, rate_of_signup: 1, suppressed: false },
    { step: 'activation', count: 20, rate_of_signup: 0.5, suppressed: false },
    { step: 'first_card', count: null, rate_of_signup: null, suppressed: true },
  ],
};
const heat = { from: '2026-11-17', to: '2026-12-16', grid: Array.from({ length: 7 }, () => Array(24).fill(0)), suppressed_cells: 3 };

function answer(map: Record<string, unknown>) {
  get.mockImplementation(async (url: string) => {
    const v = map[url];
    if (v instanceof Error) throw v;
    return { data: v };
  });
}

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AdminSegments />
    </QueryClientProvider>,
  );
}

const ok = {
  '/analytics/admin/segments/': segments,
  '/analytics/admin/funnel/': funnel,
  '/analytics/admin/heatmap/': heat,
};

describe('AdminSegments', () => {
  beforeEach(async () => {
    get.mockReset();
    await i18n.changeLanguage('en');
  });

  it('shows segments, funnel steps and hidden small groups', async () => {
    answer(ok);
    renderPage();
    expect(await screen.findByText('Never activated')).toBeTruthy();
    expect(screen.getByText('12')).toBeTruthy();
    expect(screen.getByText('Tiny group')).toBeTruthy();
    expect(screen.getByText('Became active')).toBeTruthy();
    expect(screen.getByText('50%')).toBeTruthy();
    expect(screen.getAllByTitle('Hidden when fewer than 5 learners, to protect privacy.').length).toBeGreaterThanOrEqual(3);
    expect(await screen.findByText('3 hours are hidden because too few learners were active.')).toBeTruthy();
    expect(screen.getByText(/stuck on a lesson/)).toBeTruthy();
    expect(get).toHaveBeenCalledWith('/analytics/admin/segments/');
  });

  it('says segments are off on 404', async () => {
    const off = Object.assign(new Error('off'), { response: { status: 404 } });
    answer({ ...ok, '/analytics/admin/segments/': off });
    renderPage();
    expect(await screen.findByText('Segments are not turned on yet.')).toBeTruthy();
  });

  it('says staff only on 403', async () => {
    const no = Object.assign(new Error('no'), { response: { status: 403 } });
    answer({ ...ok, '/analytics/admin/segments/': no });
    renderPage();
    expect(await screen.findByText('This page is for staff only.')).toBeTruthy();
  });

  it('renders Arabic labels and rtl', async () => {
    await i18n.changeLanguage('ar');
    answer(ok);
    const { container } = renderPage();
    expect(await screen.findByText('الشرائح المحفوظة')).toBeTruthy();
    expect(screen.getByText('أصبح نشطًا')).toBeTruthy();
    expect(container.firstElementChild?.getAttribute('dir')).toBe('rtl');
  });
});
