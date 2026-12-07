import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import WhatIfPanel from './WhatIfPanel';
import type { ForecastResult } from './operateApi';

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

const levers = { set_spend: { var: 'spend', min: 0, max: 5000 } };
const result: ForecastResult = {
  from_tick: 3, to_tick: 30, runs: 20, used: 1, remaining: 4,
  plans: [
    { name: 'Plan A', final: { cash: { median: 100.126, low: 50, high: 150 } } },
    { name: 'Plan B', final: { cash: { median: 900, low: 800, high: 1000 } } },
  ],
};

const mount = (disabled = false) =>
  render(<WhatIfPanel sessionId={9} levers={levers} state={{ spend: 500 }} disabled={disabled} />);

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
  vi.mocked(client.post).mockReset();
});

describe('WhatIfPanel', () => {
  it('opens on the button and starts both plans at the current lever value', () => {
    mount();
    expect(screen.queryByText(en.simPlayV2.whatIf.run)).toBeNull();
    fireEvent.click(screen.getByText(en.simPlayV2.whatIf.button));
    expect((screen.getByLabelText(/spend/, { selector: '#whatif-A-set_spend' }) as HTMLInputElement).value).toBe('500');
    expect((screen.getByLabelText(/spend/, { selector: '#whatif-B-set_spend' }) as HTMLInputElement).value).toBe('500');
    expect(client.post).not.toHaveBeenCalled();
  });

  it('sends two plans to the forecast API with bounded values and shows the result', async () => {
    vi.mocked(client.post).mockResolvedValue({ data: result });
    mount();
    fireEvent.click(screen.getByText(en.simPlayV2.whatIf.button));
    fireEvent.change(document.getElementById('whatif-B-set_spend')!, { target: { value: '99999' } });
    fireEvent.click(screen.getByText(en.simPlayV2.whatIf.run));
    await waitFor(() => expect(client.post).toHaveBeenCalledTimes(1));
    const [url, body] = vi.mocked(client.post).mock.calls[0] as [string, { plans: { actions: Record<string, number> }[] }];
    expect(url).toBe('/simulations/sim/v2/sessions/9/forecast/');
    expect(body.plans.map((p) => p.actions.set_spend)).toEqual([500, 5000]);
    expect(await screen.findByText(en.simPlayV2.whatIf.unchanged, { exact: false })).toBeTruthy();
    expect(screen.getByText('100.13 (50 - 150)')).toBeTruthy();
    expect(screen.getByText('900 (800 - 1000)')).toBeTruthy();
    expect(screen.getByText(en.simPlayV2.whatIf.remaining, { exact: false }).textContent).toContain('4');
  });

  it('does not call any other endpoint (no action, no advance): the game state is not changed', async () => {
    vi.mocked(client.post).mockResolvedValue({ data: result });
    mount();
    fireEvent.click(screen.getByText(en.simPlayV2.whatIf.button));
    fireEvent.click(screen.getByText(en.simPlayV2.whatIf.run));
    await screen.findByText(en.simPlayV2.whatIf.band);
    const urls = vi.mocked(client.post).mock.calls.map((c) => c[0]);
    expect(urls).toEqual(['/simulations/sim/v2/sessions/9/forecast/']);
  });

  it('shows the denied and the failed messages', async () => {
    vi.mocked(client.post).mockRejectedValueOnce({ response: { status: 403 } })
      .mockRejectedValueOnce({ response: { status: 500 } });
    mount();
    fireEvent.click(screen.getByText(en.simPlayV2.whatIf.button));
    fireEvent.click(screen.getByText(en.simPlayV2.whatIf.run));
    expect(await screen.findByText(en.simPlayV2.whatIf.denied)).toBeTruthy();
    fireEvent.click(screen.getByText(en.simPlayV2.whatIf.run));
    expect(await screen.findByText(en.simPlayV2.whatIf.error)).toBeTruthy();
  });

  it('is hidden without levers and disabled while busy', () => {
    const { container } = render(<WhatIfPanel sessionId={9} levers={{}} state={{}} />);
    expect(container.querySelector('[data-testid="whatif"]')).toBeNull();
    mount(true);
    expect((screen.getByText(en.simPlayV2.whatIf.button) as HTMLButtonElement).disabled).toBe(true);
  });

  it('renders Arabic with numbers left to right', async () => {
    lang = 'ar';
    vi.mocked(client.post).mockResolvedValue({ data: { ...result, remaining: null } });
    const { container } = render(<div dir="rtl"><WhatIfPanel sessionId={9} levers={levers} state={{ spend: 500 }} /></div>);
    fireEvent.click(screen.getByText(ar.simPlayV2.whatIf.button));
    fireEvent.click(screen.getByText(ar.simPlayV2.whatIf.run));
    expect(await screen.findByText(ar.simPlayV2.whatIf.unlimited)).toBeTruthy();
    expect(container.querySelectorAll('bdi[dir="ltr"]').length).toBeGreaterThan(0);
  });

  it('en and ar have the same simPlayV2 keys', () => {
    const keys = (o: unknown, p = ''): string[] =>
      typeof o === 'object' && o !== null ? Object.entries(o).flatMap(([k, v]) => keys(v, `${p}.${k}`)) : [p];
    expect(keys(ar.simPlayV2).sort()).toEqual(keys(en.simPlayV2).sort());
  });
});
