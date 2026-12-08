import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import OperateStage from './OperateStage';
import LeverPanel from './LeverPanel';
import CommandDashboard from './CommandDashboard';
import ReportCharts from './ReportCharts';
import { isLeverUnlocked, newlyUnlocked, targetStatus } from './v3';
import type { SessionView } from './operateApi';

let lang = 'en';
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => {
      const v = key.split('.').reduce<unknown>((x, k) => (x as Record<string, unknown>)?.[k], lang === 'ar' ? ar : en);
      return typeof v === 'string' ? v.replace(/\{\{(\w+)\}\}/g, (_, k) => String(o?.[k] ?? '')) : key;
    },
    i18n: { language: lang },
  }),
}));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));
class RO {
  observe() {}
  unobserve() {}
  disconnect() {}
}
(globalThis as unknown as { ResizeObserver: typeof RO }).ResizeObserver = RO;

const base: SessionView = {
  session_id: 9, status: 'in_progress', tick: 3, ticks_total: 30,
  state: { customers: 120, cost: 40 }, events: [], pending: {},
  levers: { set_spend: { var: 'spend', min: 0, max: 100 }, set_price: { var: 'price', min: 0, max: 100 } },
};
const v3 = {
  targets: { customers: { value: 100 }, cost: { value: 30, direction: 'down' as const } },
  alerts: [{ id: 'a1', level: 'warning' as const, message: 'Cost is rising.' }],
  unlock: { set_price: 5 },
  reports: [{ id: 'r1', kind: 'bars' as const, title: 'Funnel', points: [{ label: 'Visit', value: 10 }] }],
};

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
  vi.mocked(client.get).mockResolvedValue({
    data: { vars: [], ticks: [0, 1, 2], series: { customers: [1, 2, 3], cost: [3, 2, 1] }, next_start: null },
  });
});

describe('v3 helpers', () => {
  it('opens a lever only from its unlock step', () => {
    expect(isLeverUnlocked(undefined, 'x', 0)).toBe(true);
    expect(isLeverUnlocked({ x: 5 }, 'x', 4)).toBe(false);
    expect(isLeverUnlocked({ x: 5 }, 'x', 5)).toBe(true);
    expect(newlyUnlocked({ x: 5, y: 0 }, 5)).toEqual(['x']);
    expect(newlyUnlocked({ y: 0 }, 0)).toEqual([]);
  });
  it('reads the target direction', () => {
    expect(targetStatus(120, { value: 100 })).toBe('on');
    expect(targetStatus(40, { value: 30, direction: 'down' })).toBe('off');
    expect(targetStatus(1, undefined)).toBe('none');
    expect(targetStatus(NaN, { value: 1 })).toBe('none');
  });
});

describe('lever unlock', () => {
  it('shows a locked lever as text, then a slider once open', () => {
    const props = { levers: base.levers, state: base.state, pending: {}, disabled: false, onApply: () => {} };
    const { rerender } = render(<LeverPanel {...props} unlock={{ set_price: 5 }} tick={3} />);
    expect(screen.getByTestId('lever-locked-set_price').textContent).toContain('Opens at step 5');
    expect(screen.getAllByRole('slider')).toHaveLength(1);
    rerender(<LeverPanel {...props} unlock={{ set_price: 5 }} tick={5} />);
    expect(screen.getAllByRole('slider')).toHaveLength(2);
  });
});

describe('dashboard', () => {
  it.each(['en', 'ar'])('shows cards, targets as text and alerts (%s)', (l) => {
    lang = l;
    render(<CommandDashboard state={base.state} series={{ customers: [1, 2, 3] }} targets={v3.targets} alerts={v3.alerts} />);
    const card = screen.getByTestId('kpi-card-customers');
    expect(card.querySelector('[data-status="on"]')).not.toBeNull();
    expect(screen.getByTestId('kpi-card-cost').querySelector('[data-status="off"]')).not.toBeNull();
    expect(screen.getByText('Cost is rising.')).toBeTruthy();
  });
  it('says there are no alerts', () => {
    render(<CommandDashboard state={base.state} series={{}} />);
    expect(screen.getByText('No alerts now.')).toBeTruthy();
  });
});

describe('reports', () => {
  it('renders a labelled chart and skips bad points', () => {
    render(<ReportCharts reports={[v3.reports[0], { id: 'r2', kind: 'band', title: 'Forecast', points: [{ label: 'x' }] }]} />);
    expect(screen.getByTestId('report-r1').getAttribute('aria-label')).toBe('Bar chart: Funnel');
    expect(screen.getByTestId('report-r2').textContent).toContain('No data yet.');
  });
});

describe('operate stage', () => {
  it('shows the dashboard only when the server sends v3', async () => {
    const { unmount } = render(<OperateStage initial={base} onFinished={() => {}} />);
    expect(screen.queryByTestId('command-dashboard')).toBeNull();
    unmount();
    render(<OperateStage initial={{ ...base, v3 }} onFinished={() => {}} />);
    await waitFor(() => expect(screen.getByTestId('command-dashboard')).toBeTruthy());
    expect(screen.getByTestId('report-charts')).toBeTruthy();
    expect(screen.getByTestId('lever-locked-set_price')).toBeTruthy();
  });
});

describe('Arabic strings', () => {
  it('has every dash key in both languages', () => {
    const keys = (o: Record<string, unknown>): string[] =>
      Object.entries(o).flatMap(([k, v]) => (typeof v === 'object' ? keys(v as Record<string, unknown>).map((s) => `${k}.${s}`) : [k]));
    const pick = (j: typeof en) => keys(j.simPlayV2.operate.dash as unknown as Record<string, unknown>).sort();
    expect(pick(ar as typeof en)).toEqual(pick(en));
  });
});
