import { describe, it, expect, vi, beforeEach } from 'vitest';
import { act, render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import DeckJoin from './DeckJoin';

const env = vi.hoisted(() => ({ lang: 'en' }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, vars?: Record<string, unknown>) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      if (typeof v !== 'string') return key;
      return v.replace(/\{\{(\w+)\}\}/g, (_, k: string) => String(vars?.[k] ?? ''));
    },
    i18n: { language: env.lang },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
const api = vi.hoisted(() => ({ liveApi: { join: vi.fn(), poll: vi.fn(), respond: vi.fn() } }));
vi.mock('@/api/decks', () => api);
vi.mock('@/api', () => ({ journeyApi: { completeBeat: vi.fn() } }));
vi.mock('framer-motion', async importOriginal => ({
  ...(await importOriginal<typeof import('framer-motion')>()),
  useReducedMotion: () => true,
}));

const card = (id: number, title: string, extra = {}) => ({
  id, card_id: `c${id}`, title, title_ar: `ع${id}`, type: 'knowledge', variant: '', phase: null,
  content: `Body ${id}`, content_ar: `نص ${id}`, details: {}, details_ar: {}, ...extra,
});
const state = (over = {}) => ({
  id: 5, status: 'open', index: 0, total: 3, version: 2, poll_ms: 20, changed: true, number: 4,
  title: 'Lecture', title_ar: 'محاضرة', card: card(1, 'One'), my_choice: null, approved_texts: [], ...over,
});
const httpError = (status: number, code?: string) => ({ response: { status, data: code ? { code } : {} } });

function open(path = '/join/abcd-2345') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/join" element={<DeckJoin />} />
        <Route path="/join/:code" element={<DeckJoin />} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  env.lang = 'en';
  api.liveApi.join.mockReset();
  api.liveApi.poll.mockReset();
  api.liveApi.respond.mockReset();
  api.liveApi.join.mockResolvedValue({ data: { session: 5, number: 4 } });
  api.liveApi.poll.mockResolvedValue({ data: state() });
  api.liveApi.respond.mockResolvedValue({ data: { id: 1, status: 'approved' } });
});

describe('audience view', () => {
  it('joins with the code in the link and shows the card with no notes or names', async () => {
    open();
    expect(await screen.findByText('One')).toBeTruthy();
    expect(api.liveApi.join).toHaveBeenCalledWith('ABCD2345');
    expect(screen.getByText('You are participant 4')).toBeTruthy();
    expect(screen.getByTestId('live-status').textContent).toBe('Card 1 of 3');
    expect(document.body.textContent).not.toMatch(/speaker|notes/i);
  });

  it('polls again with the last version and shows the new card when the presenter moves', async () => {
    api.liveApi.poll
      .mockResolvedValueOnce({ data: state() })
      .mockResolvedValue({ data: state({ version: 3, index: 1, card: card(2, 'Two') }) });
    open();
    expect(await screen.findByText('Two')).toBeTruthy();
    const sinces = api.liveApi.poll.mock.calls.map(c => c[1]);
    expect(sinces[0]).toBeUndefined();
    expect(sinces[1]).toBe(2);
  });

  it('keeps the screen and says so when the connection drops, then recovers', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      api.liveApi.poll
        .mockResolvedValueOnce({ data: state() })
        .mockRejectedValueOnce(httpError(500))
        .mockResolvedValue({ data: state({ changed: false }) });
      open();
      expect(await screen.findByText('One')).toBeTruthy();
      await act(async () => { await vi.advanceTimersByTimeAsync(100); }); // second poll fails
      expect(await screen.findByText('Connection lost. Trying again...')).toBeTruthy();
      await act(async () => { await vi.advanceTimersByTimeAsync(4100); }); // retry after the 4 s back-off works
      await waitFor(() => expect(screen.queryByText('Connection lost. Trying again...')).toBeNull());
      expect(screen.getByText('One')).toBeTruthy();
    } finally {
      vi.useRealTimers();
    }
  });

  it('shows a clear message for a wrong code and does not poll', async () => {
    api.liveApi.join.mockRejectedValue(httpError(404, 'not_found'));
    open();
    expect((await screen.findByRole('alert')).textContent).toBe(en.liveJoin.notFound);
    expect(api.liveApi.poll).not.toHaveBeenCalled();
  });

  it('says the class is closed when the flag is off, and when it is full or rate limited', async () => {
    api.liveApi.join.mockRejectedValueOnce(httpError(404));
    const first = open();
    expect((await screen.findByRole('alert')).textContent).toBe(en.liveJoin.unavailable);
    first.unmount();
    api.liveApi.join.mockRejectedValueOnce(httpError(409, 'full'));
    const second = open();
    expect((await screen.findByRole('alert')).textContent).toBe(en.liveJoin.full);
    second.unmount();
    api.liveApi.join.mockRejectedValueOnce(httpError(429));
    open();
    expect((await screen.findByRole('alert')).textContent).toBe(en.liveJoin.tooMany);
  });

  it('joins from the typed code', async () => {
    open('/join');
    fireEvent.change(screen.getByLabelText('Class code'), { target: { value: 'wxyz9876' } });
    fireEvent.click(screen.getByRole('button', { name: 'Join' }));
    expect(await screen.findByText('One')).toBeTruthy();
    expect(api.liveApi.join).toHaveBeenCalledWith('WXYZ9876');
  });

  it('does not call the server for a code of the wrong length', async () => {
    open('/join');
    fireEvent.change(screen.getByLabelText('Class code'), { target: { value: '123' } });
    fireEvent.click(screen.getByRole('button', { name: 'Join' }));
    expect((await screen.findByRole('alert')).textContent).toBe(en.liveJoin.notFound);
    expect(api.liveApi.join).not.toHaveBeenCalled();
  });

  it('sends a choice for the card on screen and marks it', async () => {
    api.liveApi.poll
      .mockResolvedValueOnce({ data: state({ card: card(1, 'Quiz', { type: 'quiz', details: { options: ['a', 'b'] } }) }) })
      .mockResolvedValue({ data: state({ changed: false }) }); // the server sends no body change at the same version
    open();
    fireEvent.click(await screen.findByRole('button', { name: 'b' })); // the button shows the option text
    await waitFor(() => expect(api.liveApi.respond).toHaveBeenCalledWith(5, { card: 1, kind: 'choice', choice: 1 }));
    expect(await screen.findByText(en.liveJoin.choiceSaved)).toBeTruthy();
    await waitFor(() => expect(screen.getByRole('button', { name: 'b' }).getAttribute('aria-pressed')).toBe('true'));
    expect(screen.queryByText('Option 2')).toBeNull();
  });

  it('falls back to "Option N" when an option has no text', async () => {
    api.liveApi.poll.mockResolvedValue({ data: state({ card: card(1, 'Quiz', { type: 'quiz', details: { options: [{ text: 'Yes' }, {}] } }) }) });
    open();
    expect(await screen.findByRole('button', { name: 'Yes' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Option 2' })).toBeTruthy();
  });

  it('clears the typed answer and the notice when the card changes', async () => {
    api.liveApi.poll
      .mockResolvedValueOnce({ data: state() })
      .mockResolvedValueOnce({ data: state({ changed: false }) })
      .mockResolvedValue({ data: state({ version: 3, index: 1, card: card(2, 'Two') }) });
    open();
    const box = (await screen.findByLabelText('Share a thought')) as HTMLTextAreaElement;
    fireEvent.change(box, { target: { value: 'half typed' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));
    expect(await screen.findByText(en.liveJoin.textSent)).toBeTruthy();
    fireEvent.change(box, { target: { value: 'next thought' } });
    await screen.findByText('Two');
    await waitFor(() => expect((screen.getByLabelText('Share a thought') as HTMLTextAreaElement).value).toBe(''));
    expect(screen.queryByText(en.liveJoin.textSent)).toBeNull();
  });

  it('says the class is no longer available when the server answers 404 mid-session', async () => {
    api.liveApi.poll.mockResolvedValueOnce({ data: state() }).mockRejectedValue(httpError(404));
    open();
    await screen.findByText('One');
    expect((await screen.findByRole('alert')).textContent).toBe(en.liveJoin.gone);
    const calls = api.liveApi.poll.mock.calls.length;
    await new Promise(r => setTimeout(r, 120));
    expect(api.liveApi.poll.mock.calls.length).toBe(calls); // it stopped polling
  });

  it('sends open text and tells the learner it waits for the presenter', async () => {
    open();
    fireEvent.change(await screen.findByLabelText('Share a thought'), { target: { value: '  my idea ' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));
    await waitFor(() => expect(api.liveApi.respond).toHaveBeenCalledWith(5, { card: 1, kind: 'text', text: 'my idea' }));
    expect(await screen.findByText(en.liveJoin.textSent)).toBeTruthy();
  });

  it('shows a stale-card notice when the presenter already moved on', async () => {
    api.liveApi.respond.mockRejectedValue(httpError(409, 'stale_card'));
    open();
    fireEvent.change(await screen.findByLabelText('Share a thought'), { target: { value: 'late' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));
    expect(await screen.findByText(en.liveJoin.stale)).toBeTruthy();
  });

  it('shows approved shared answers without any author', async () => {
    api.liveApi.poll.mockResolvedValue({ data: state({ approved_texts: [{ id: 9, text: 'Good point' }] }) });
    open();
    expect(await screen.findByText('Good point')).toBeTruthy();
  });

  it('disables answers while paused and stops polling when the class ends', async () => {
    api.liveApi.poll
      .mockResolvedValueOnce({ data: state({ status: 'paused' }) })
      .mockResolvedValue({ data: state({ status: 'ended', version: 4, card: null }) });
    open();
    expect(await screen.findByText(en.liveJoin.paused)).toBeTruthy();
    expect((screen.getByLabelText('Share a thought') as HTMLTextAreaElement).disabled).toBe(true);
    expect(await screen.findByText(en.liveJoin.ended)).toBeTruthy();
    const calls = api.liveApi.poll.mock.calls.length;
    await new Promise(r => setTimeout(r, 120));
    expect(api.liveApi.poll.mock.calls.length).toBe(calls);
  });

  it('renders Arabic strings with right-to-left direction', async () => {
    env.lang = 'ar';
    open();
    expect(await screen.findByText('ع1')).toBeTruthy();
    expect(screen.getByText('أنت المشارك رقم 4')).toBeTruthy();
    expect(screen.getByText('البطاقة 1 من 3')).toBeTruthy();
    expect(screen.getByRole('main').getAttribute('dir')).toBe('rtl');
  });

  it('has the same liveJoin keys in English and Arabic', () => {
    expect(Object.keys(ar.liveJoin).sort()).toEqual(Object.keys(en.liveJoin).sort());
  });
});
