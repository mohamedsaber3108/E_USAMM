import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import AdvisorsPanel from './AdvisorsPanel';
import type { AdvisorsInfo } from './operateApi';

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

const info: AdvisorsInfo = {
  advisors: [{ key: 'cfo', name: 'The CFO', viewpoint: 'Watch the cash.', limits: 'Money only.', cost: { ticks: 2 } }],
  used: 0, limit: 3, remaining: 3, history: [],
};
const after: AdvisorsInfo = {
  ...info, used: 1, remaining: 2,
  history: [{ id: 'c1', advisor: 'cfo', tick: 5, cost: { ticks: 2 }, source: 'template', text: 'Hold the budget.' }],
};
const stage = { session_id: 9, status: 'in_progress', tick: 7, ticks_total: 30, state: {}, events: [], levers: {}, pending: {} };

const mount = (props: Partial<React.ComponentProps<typeof AdvisorsPanel>> = {}) =>
  render(<AdvisorsPanel sessionId={9} lang="en" ticksLeft={25} onView={() => {}} {...props} />);

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
  vi.mocked(client.post).mockReset();
  vi.mocked(client.get).mockResolvedValue({ data: info });
});

describe('AdvisorsPanel', () => {
  it('shows cost and remaining consults before any click', async () => {
    mount();
    expect(await screen.findByRole('heading', { name: 'The CFO' })).toBeTruthy();
    expect(screen.getByText(/Cost/).textContent).toContain('2');
    expect(screen.getByText(en.simPlayV2.advisors.remaining, { exact: false }).textContent).toContain('3');
    expect(client.post).not.toHaveBeenCalled();
  });

  it('needs a confirm, then sends the consult and shows the advice and new remaining count', async () => {
    vi.mocked(client.post).mockResolvedValue({ data: { ...stage, consult: after.history[0] } });
    const onView = vi.fn();
    mount({ onView });
    fireEvent.click(await screen.findByText(en.simPlayV2.advisors.ask));
    expect(client.post).not.toHaveBeenCalled();
    vi.mocked(client.get).mockResolvedValue({ data: after });
    fireEvent.click(screen.getByText(en.simPlayV2.advisors.confirm));
    await waitFor(() => expect(onView).toHaveBeenCalled());
    const call = vi.mocked(client.post).mock.calls[0];
    expect(call[0]).toBe('/simulations/sim/v2/sessions/9/consult/');
    expect(call[1]).toMatchObject({ advisor: 'cfo' });
    expect(String((call[1] as { consult_id: string }).consult_id)).toMatch(/^[A-Za-z0-9_-]{1,64}$/);
    expect(await screen.findByText('Hold the budget.')).toBeTruthy();
    expect(screen.getByText(en.simPlayV2.advisors.remaining, { exact: false }).textContent).toContain('2');
  });

  it('cancel sends nothing', async () => {
    mount();
    fireEvent.click(await screen.findByText(en.simPlayV2.advisors.ask));
    fireEvent.click(screen.getByText(en.simPlayV2.advisors.cancel));
    expect(client.post).not.toHaveBeenCalled();
  });

  it('retries a failed consult with the same id', async () => {
    vi.mocked(client.post).mockRejectedValueOnce({ response: { status: 500 } })
      .mockResolvedValue({ data: { ...stage, consult: after.history[0] } });
    mount();
    fireEvent.click(await screen.findByText(en.simPlayV2.advisors.ask));
    fireEvent.click(screen.getByText(en.simPlayV2.advisors.confirm));
    expect(await screen.findByText(en.simPlayV2.advisors.error)).toBeTruthy();
    fireEvent.click(screen.getByText(en.simPlayV2.advisors.confirm));
    await waitFor(() => expect(client.post).toHaveBeenCalledTimes(2));
    const ids = vi.mocked(client.post).mock.calls.map((c) => (c[1] as { consult_id: string }).consult_id);
    expect(ids[0]).toBe(ids[1]);
  });

  it('disables asking when no consults are left or not enough steps remain', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { ...info, used: 3, remaining: 0 } });
    const { unmount } = mount();
    expect((await screen.findByText(en.simPlayV2.advisors.ask)).closest('button')!.disabled).toBe(true);
    expect(screen.getByText(en.simPlayV2.advisors.noneLeft)).toBeTruthy();
    unmount();
    vi.mocked(client.get).mockResolvedValue({ data: info });
    mount({ ticksLeft: 1 });
    expect((await screen.findByText(en.simPlayV2.advisors.ask)).closest('button')!.disabled).toBe(true);
    expect(screen.getByText(en.simPlayV2.advisors.notEnoughSteps)).toBeTruthy();
  });

  it('shows the denied message on a 403', async () => {
    vi.mocked(client.post).mockRejectedValue({ response: { status: 403 } });
    mount();
    fireEvent.click(await screen.findByText(en.simPlayV2.advisors.ask));
    fireEvent.click(screen.getByText(en.simPlayV2.advisors.confirm));
    expect(await screen.findByText(en.simPlayV2.advisors.denied)).toBeTruthy();
  });

  it('is hidden when there are no advisors or the API fails', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { ...info, advisors: [] } });
    const { container, unmount } = mount();
    await waitFor(() => expect(client.get).toHaveBeenCalled());
    expect(container.querySelector('[data-testid="advisors-panel"]')).toBeNull();
    unmount();
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    const r = mount();
    await waitFor(() => expect(client.get).toHaveBeenCalledTimes(2));
    expect(r.container.querySelector('[data-testid="advisors-panel"]')).toBeNull();
  });

  it('shows unlimited text and Arabic strings', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockResolvedValue({ data: { ...info, limit: null, remaining: null } });
    mount({ lang: 'ar' });
    expect(await screen.findByText(ar.simPlayV2.advisors.unlimited)).toBeTruthy();
    expect(screen.getByText(ar.simPlayV2.advisors.title)).toBeTruthy();
  });
});
