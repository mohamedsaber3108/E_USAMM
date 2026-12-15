import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { expectNoAxeViolations } from '@/test/axe';

const env = vi.hoisted(() => ({ lang: 'en' }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((x, k) => (x as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v.replace(/\{\{(\w+)\}\}/g, (_m, k) => String(o?.[k] ?? '')) : key;
    },
    i18n: { language: env.lang },
  }),
}));
const api = vi.hoisted(() => ({ hintsApi: { next: vi.fn() } }));
vi.mock('@/api/p27/hints', () => api);

import HintLadder from './HintLadder';

const step = (level: number, extra: Record<string, unknown> = {}) => ({
  card_id: 5, level, of: 3, kind: 'hint', text: `EN hint ${level}`, text_ar: `تلميح ${level}`, text_ar_is_fallback: false,
  last: level === 3, variant: 'default', ...extra,
});

beforeEach(() => {
  vi.clearAllMocks();
  env.lang = 'en';
  api.hintsApi.next.mockImplementation(async () => ({ data: step(api.hintsApi.next.mock.calls.length) }));
});

const show = () => screen.getByRole('button', { name: /Show (a|the next) hint/ });

describe('HintLadder', () => {
  it('flag off: draws nothing and calls nothing', () => {
    const { container } = render(<HintLadder slug="js" cardId={5} enabled={false} />);
    expect(container.innerHTML).toBe('');
    expect(api.hintsApi.next).not.toHaveBeenCalled();
  });

  it('reveals steps in order and ends after the last one', async () => {
    const onCount = vi.fn();
    render(<HintLadder slug="js" cardId={5} enabled onCount={onCount} />);
    expect(screen.queryByRole('listitem')).toBeNull();
    for (let i = 1; i <= 3; i += 1) {
      fireEvent.click(show());
      await screen.findByText(`EN hint ${i}`);
      expect(screen.getAllByRole('listitem')).toHaveLength(i);
    }
    expect(api.hintsApi.next).toHaveBeenCalledTimes(3);
    expect(api.hintsApi.next).toHaveBeenCalledWith('js', 5);
    expect(screen.getAllByRole('listitem').map(li => li.textContent)).toEqual([
      expect.stringContaining('EN hint 1'), expect.stringContaining('EN hint 2'), expect.stringContaining('EN hint 3'),
    ]);
    expect(screen.queryByRole('button')).toBeNull();
    expect(screen.getByText(en.p27Hints.allShown)).toBeTruthy();
    expect(onCount).toHaveBeenLastCalledWith(3);
  });

  it('keyboard: the button is reachable and focus moves to the new step', async () => {
    render(<HintLadder slug="js" cardId={5} enabled />);
    const btn = show();
    btn.focus();
    expect(document.activeElement).toBe(btn);
    fireEvent.click(btn); // Enter and Space on a real button fire click
    const li = (await screen.findByText('EN hint 1')).closest('li') as HTMLElement;
    await waitFor(() => expect(document.activeElement).toBe(li));
  });

  it('does not show the experiment arm', async () => {
    const { container } = render(<HintLadder slug="js" cardId={5} enabled />);
    fireEvent.click(show());
    await screen.findByText('EN hint 1');
    expect(container.textContent).not.toContain('default');
  });

  it('404 hides the ladder; 423 and 429 say why and keep the button', async () => {
    api.hintsApi.next.mockRejectedValueOnce({ response: { status: 423 } });
    const { container } = render(<HintLadder slug="js" cardId={5} enabled />);
    fireEvent.click(show());
    await screen.findByText(en.p27Hints.locked);
    api.hintsApi.next.mockRejectedValueOnce({ response: { status: 429 } });
    fireEvent.click(show());
    await screen.findByText(en.p27Hints.busy);
    api.hintsApi.next.mockRejectedValueOnce({ response: { status: 404 } });
    fireEvent.click(show());
    await waitFor(() => expect(container.innerHTML).toBe(''));
  });

  it('disabled: shows opened steps but no button', async () => {
    const { rerender } = render(<HintLadder slug="js" cardId={5} enabled />);
    fireEvent.click(show());
    await screen.findByText('EN hint 1');
    rerender(<HintLadder slug="js" cardId={5} enabled disabled />);
    expect(screen.queryByRole('button')).toBeNull();
    expect(screen.getByText('EN hint 1')).toBeTruthy();
  });

  it('Arabic: shows the Arabic text in rtl, and says so when it is the English fallback', async () => {
    env.lang = 'ar';
    api.hintsApi.next
      .mockResolvedValueOnce({ data: step(1) })
      .mockResolvedValueOnce({ data: step(2, { text_ar: 'EN hint 2', text_ar_is_fallback: true }) });
    render(<HintLadder slug="js" cardId={5} enabled />);
    fireEvent.click(screen.getByRole('button', { name: ar.p27Hints.show }));
    const first = await screen.findByText('تلميح 1');
    expect(first.getAttribute('dir')).toBe('rtl');
    fireEvent.click(screen.getByRole('button', { name: ar.p27Hints.next }));
    const second = await screen.findByText('EN hint 2');
    expect(second.getAttribute('lang')).toBe('en');
    expect(screen.getByText(ar.p27Hints.englishOnly)).toBeTruthy();
  });

  it('reload: opens every step the server already counted, without a request, then continues', async () => {
    const onCount = vi.fn();
    render(<HintLadder slug="js" cardId={5} enabled onCount={onCount} initial={[step(1), step(2)] as never} />);
    expect(screen.getAllByRole('listitem')).toHaveLength(2);
    expect(screen.getByText('EN hint 1')).toBeTruthy();
    expect(screen.getByText('EN hint 2')).toBeTruthy();
    expect(onCount).toHaveBeenCalledWith(2);
    expect(api.hintsApi.next).not.toHaveBeenCalled();
    api.hintsApi.next.mockResolvedValueOnce({ data: step(3) });
    fireEvent.click(screen.getByRole('button', { name: en.p27Hints.next }));
    await screen.findByText('EN hint 3');
    expect(screen.getAllByRole('listitem')).toHaveLength(3);
  });

  it('axe: no violations before and after a step', async () => {
    const { container } = render(<HintLadder slug="js" cardId={5} enabled />);
    await expectNoAxeViolations(container);
    fireEvent.click(show());
    await screen.findByText('EN hint 1');
    await expectNoAxeViolations(container);
  });

  it('EN and AR strings have the same keys', () => {
    expect(Object.keys(ar.p27Hints).sort()).toEqual(Object.keys(en.p27Hints).sort());
  });
});
