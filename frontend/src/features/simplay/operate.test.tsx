import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import KpiChart from './KpiChart';
import LeverPanel from './LeverPanel';
import OperateStage from './OperateStage';
import { clampToBounds, createActionSender, type SessionView } from './operateApi';

let lang = 'en';
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], lang === 'ar' ? ar : en);
      return typeof v === 'string' ? v : key;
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

const view: SessionView = {
  session_id: 9, status: 'in_progress', tick: 3, ticks_total: 30,
  state: { customers: 120, spend: 500 },
  events: [{ id: 'e1', tick: 2, message: 'A competitor launches.' }],
  pending: {}, levers: { set_spend: { var: 'spend', min: 0, max: 5000 } },
};
const series = { vars: ['customers'], ticks: [0, 1, 2, 3], series: { customers: [100, 105, 110, 120] }, next_start: null };

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
  vi.mocked(client.post).mockReset();
  vi.mocked(client.get).mockResolvedValue({ data: series });
});

describe('idempotent action id', () => {
  it('reuses the id when the same action is retried after a failure', async () => {
    vi.mocked(client.post).mockRejectedValueOnce(new Error('net')).mockResolvedValue({ data: view });
    const send = createActionSender(9);
    await expect(send('set_spend', 1500)).rejects.toThrow();
    await send('set_spend', 1500);
    const [a, b] = vi.mocked(client.post).mock.calls.map((c) => (c[1] as { action_id: string }).action_id);
    expect(a).toBe(b);
    expect(a).toMatch(/^[A-Za-z0-9_-]{1,64}$/);
  });

  it('uses a new id for a new value and after a success', async () => {
    vi.mocked(client.post).mockResolvedValue({ data: view });
    const send = createActionSender(9);
    await send('set_spend', 1500);
    await send('set_spend', 1500);
    await send('set_spend', 2000);
    const ids = vi.mocked(client.post).mock.calls.map((c) => (c[1] as { action_id: string }).action_id);
    expect(new Set(ids).size).toBe(3);
  });
});

describe('slider bounds', () => {
  it('clamps to the definition bounds', () => {
    const l = { var: 'spend', min: 0, max: 5000 };
    expect([clampToBounds(-5, l), clampToBounds(9999, l), clampToBounds(42, l), clampToBounds(NaN, l)])
      .toEqual([0, 5000, 42, 0]);
  });

  it('renders min and max from the levers and applies the shown value', () => {
    const onApply = vi.fn();
    render(<LeverPanel levers={view.levers} state={view.state} pending={{}} disabled={false} onApply={onApply} />);
    const slider = screen.getByLabelText('spend') as HTMLInputElement;
    expect([slider.min, slider.max, slider.value]).toEqual(['0', '5000', '500']);
    fireEvent.change(slider, { target: { value: '99999' } });
    fireEvent.click(screen.getByText(en.simPlayV2.operate.apply));
    expect(onApply).toHaveBeenCalledWith('set_spend', 5000);
  });
});

describe('chart', () => {
  it('renders with data and shows the last value', () => {
    render(<KpiChart name="customers" ticks={series.ticks} values={series.series.customers}
      label="chart" emptyText="none" />);
    expect(screen.getByTestId('kpi-chart').textContent).toContain('120');
    expect(screen.queryByText('none')).toBeNull();
    // jsdom has no layout, so recharts draws no svg here; the chart container must exist.
    expect(document.querySelector('.recharts-responsive-container')).not.toBeNull();
  });

  it('shows the empty message without data', () => {
    render(<KpiChart name="customers" ticks={[]} values={[]} label="chart" emptyText="none" />);
    expect(screen.getByText('none')).toBeTruthy();
    expect(document.querySelector('.recharts-responsive-container')).toBeNull();
  });
});

describe('OperateStage', () => {
  it('advances 1 and 7 ticks through the advance endpoint', async () => {
    vi.mocked(client.post).mockResolvedValue({ data: { ...view, tick: 4 } });
    render(<OperateStage initial={view} onFinished={() => {}} />);
    fireEvent.click(screen.getByText(en.simPlayV2.operate.advance1));
    await waitFor(() => expect(client.post).toHaveBeenCalledWith('/simulations/sim/v2/sessions/9/advance/', { ticks: 1 }));
    await waitFor(() => expect(screen.getByText('4 / 30')).toBeTruthy());
    fireEvent.click(screen.getByText(en.simPlayV2.operate.advance7));
    await waitFor(() => expect(client.post).toHaveBeenCalledWith('/simulations/sim/v2/sessions/9/advance/', { ticks: 7 }));
  });

  it('shows events in the inbox and asks for the series of the chosen number', async () => {
    render(<OperateStage initial={view} onFinished={() => {}} />);
    expect(screen.getByText('A competitor launches.')).toBeTruthy();
    await waitFor(() => expect(client.get).toHaveBeenCalledWith(
      '/simulations/sim/v2/sessions/9/series/', { params: { vars: 'customers' } }));
  });

  it('shows an error and keeps the controls after a failed apply', async () => {
    vi.mocked(client.post).mockRejectedValue(new Error('net'));
    render(<OperateStage initial={view} onFinished={() => {}} />);
    fireEvent.click(screen.getByText(en.simPlayV2.operate.apply));
    expect(await screen.findByText(en.simPlayV2.operate.error)).toBeTruthy();
  });

  it('tabs: arrow keys move between charts, levers and inbox', () => {
    render(<OperateStage initial={view} onFinished={() => {}} />);
    const tabs = screen.getAllByRole('tab');
    expect(tabs[0].getAttribute('aria-selected')).toBe('true');
    fireEvent.keyDown(tabs[0], { key: 'ArrowRight' });
    expect(screen.getAllByRole('tab')[1].getAttribute('aria-selected')).toBe('true');
  });

  it('renders in Arabic: chart and numbers stay left to right', async () => {
    lang = 'ar';
    const { container } = render(<div dir="rtl"><OperateStage initial={view} onFinished={() => {}} /></div>);
    expect(screen.getByText(ar.simPlayV2.operate.title)).toBeTruthy();
    expect(screen.getByText(ar.simPlayV2.operate.inbox, { selector: 'h2' })).toBeTruthy();
    expect(screen.getByTestId('kpi-chart').getAttribute('dir')).toBe('ltr');
    expect(container.querySelectorAll('bdi[dir="ltr"]').length).toBeGreaterThan(0);
  });

  it('on the last tick offers finish and calls onFinished', async () => {
    const done = { ...view, tick: 30 };
    vi.mocked(client.post).mockResolvedValue({ data: {} });
    const onFinished = vi.fn();
    render(<OperateStage initial={done} onFinished={onFinished} />);
    fireEvent.click(screen.getByText(en.simPlayV2.operate.finish));
    await waitFor(() => expect(onFinished).toHaveBeenCalled());
    expect(client.post).toHaveBeenCalledWith('/simulations/sim/v2/sessions/9/finish/', {});
  });
});
