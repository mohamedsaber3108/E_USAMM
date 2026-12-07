import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import RewindPanel from './RewindPanel';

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

const attempts = (n: number) => ({
  data: { parent: null, branches: Array.from({ length: n }, (_, i) => ({ session_id: i + 2, branch_point_tick: 1 })), max_branches: 5 },
});

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
  vi.mocked(client.post).mockReset();
});

describe('RewindPanel', () => {
  it('shows nothing when the server switch is off (404)', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    const { container } = render(<RewindPanel sessionId={1} tick={5} onView={() => {}} />);
    await waitFor(() => expect(client.get).toHaveBeenCalled());
    expect(container.querySelector('[data-testid="rewind"]')).toBeNull();
  });

  it('sends the step and hands the new session to the stage', async () => {
    vi.mocked(client.get).mockResolvedValue(attempts(1));
    vi.mocked(client.post).mockResolvedValue({ data: { session_id: 9, tick: 3 } });
    const onView = vi.fn();
    render(<RewindPanel sessionId={1} tick={5} onView={onView} />);
    const input = await screen.findByLabelText(en.simPlayV2.rewind.step);
    fireEvent.change(input, { target: { value: '3' } });
    fireEvent.click(screen.getByText(en.simPlayV2.rewind.go));
    await waitFor(() => expect(onView).toHaveBeenCalledWith({ session_id: 9, tick: 3 }));
    expect(client.post).toHaveBeenCalledWith('/simulations/sim/v2/sessions/1/rewind/', { tick: 3 });
  });

  it('blocks a step after the current one and a full branch list', async () => {
    vi.mocked(client.get).mockResolvedValue(attempts(5));
    render(<RewindPanel sessionId={1} tick={5} onView={() => {}} />);
    await screen.findByText(en.simPlayV2.rewind.full);
    expect((screen.getByText(en.simPlayV2.rewind.go) as HTMLButtonElement).disabled).toBe(true);
  });

  it('rejects a step above the current tick', async () => {
    vi.mocked(client.get).mockResolvedValue(attempts(0));
    render(<RewindPanel sessionId={1} tick={5} onView={() => {}} />);
    fireEvent.change(await screen.findByLabelText(en.simPlayV2.rewind.step), { target: { value: '6' } });
    expect((screen.getByText(en.simPlayV2.rewind.go) as HTMLButtonElement).disabled).toBe(true);
  });

  it('renders Arabic and en/ar keys match', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockResolvedValue(attempts(0));
    render(<RewindPanel sessionId={1} tick={5} onView={() => {}} />);
    expect(await screen.findByText(ar.simPlayV2.rewind.title)).toBeTruthy();
    expect(Object.keys(ar.simPlayV2.rewind).sort()).toEqual(Object.keys(en.simPlayV2.rewind).sort());
  });
});
