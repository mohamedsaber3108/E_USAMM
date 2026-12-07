import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import DebriefChat from './DebriefChat';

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

const msg = (id: number, role: 'user' | 'assistant', text: string) =>
  ({ id, role, text, cited_ticks: role === 'assistant' ? [2] : [], source: 'template' });

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
  vi.mocked(client.post).mockReset();
});

describe('DebriefChat', () => {
  it('shows nothing when the server switch is off (404)', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    const { container } = render(<DebriefChat sessionId={4} />);
    await waitFor(() => expect(client.get).toHaveBeenCalled());
    expect(container.querySelector('[data-testid="debrief-chat"]')).toBeNull();
  });

  it('shows saved messages, sends a question and adds the reply', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { messages: [msg(1, 'user', 'Old?'), msg(2, 'assistant', 'At step 2 old.')], max_messages: 20 } });
    vi.mocked(client.post).mockResolvedValue({ data: { message: msg(3, 'user', 'Why?'), reply: msg(4, 'assistant', 'At step 2 you set spend.') } });
    render(<DebriefChat sessionId={4} />);
    expect(await screen.findByText('At step 2 old.', { exact: false })).toBeTruthy();
    fireEvent.change(screen.getByLabelText(en.simPlayV2.chat.label), { target: { value: ' Why? ' } });
    fireEvent.click(screen.getByText(en.simPlayV2.chat.send));
    expect(await screen.findByText('At step 2 you set spend.', { exact: false })).toBeTruthy();
    expect(client.post).toHaveBeenCalledWith('/simulations/sim/v2/sessions/4/debrief/chat/', { message: 'Why?' });
  });

  it('shows the rate message on 429 and blocks at the limit', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { messages: [], max_messages: 1 } });
    vi.mocked(client.post).mockRejectedValue({ response: { status: 429 } });
    render(<DebriefChat sessionId={4} />);
    fireEvent.change(await screen.findByLabelText(en.simPlayV2.chat.label), { target: { value: 'Q' } });
    fireEvent.click(screen.getByText(en.simPlayV2.chat.send));
    expect(await screen.findByText(en.simPlayV2.chat.limit)).toBeTruthy();
  });

  it('is full when the limit is reached', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { messages: [msg(1, 'user', 'a')], max_messages: 1 } });
    render(<DebriefChat sessionId={4} />);
    expect(await screen.findByText(en.simPlayV2.chat.full)).toBeTruthy();
    expect((screen.getByText(en.simPlayV2.chat.send) as HTMLButtonElement).disabled).toBe(true);
  });

  it('renders Arabic and en/ar chat keys match', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockResolvedValue({ data: { messages: [], max_messages: 20 } });
    render(<DebriefChat sessionId={4} />);
    expect(await screen.findByText(ar.simPlayV2.chat.title)).toBeTruthy();
    expect(Object.keys(ar.simPlayV2.chat).sort()).toEqual(Object.keys(en.simPlayV2.chat).sort());
  });
});
