import { describe, it, expect, vi, afterEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import { renderHook } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { LivePoll, LiveQuiz, LiveWordCloud, LiveQa } from './LiveBlocks';
import { LivePublicStrip } from './LivePublicStrip';
import { parseLiveState, usePollFallback } from './liveState';
import type { LiveProps, LiveState } from './liveState';
import type { BlockProps, SceneSpec } from '../types';

const env = vi.hoisted(() => ({ lang: 'en' }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, string>) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v.replace(/\{\{(\w+)\}\}/g, (_m, k) => opts?.[k] ?? '') : key;
    },
  }),
}));

afterEach(() => { vi.useRealTimers(); });

const p = (e: string, a: string) => ({ en: e, ar: a });
const alt = { alt: p('Alt text', 'نص بديل'), fallback: p('Fallback caption', 'وصف بديل') };

function props(block: string, data: Record<string, unknown> | undefined, lang: 'en' | 'ar' = 'en', reducedMotion = false): BlockProps {
  const beat = (id: string) => ({ id, block, text: p(`Beat ${id}`, `خطوة ${id}`), ops: [], reveal: 'auto' as const, data });
  const spec: SceneSpec = { elements: [], beats: [beat('b0'), beat('b1')] };
  env.lang = lang;
  return { spec, beatIndex: 0, lang, reducedMotion };
}

const opts = [p('Cache', 'ذاكرة'), p('Disk', 'قرص'), p('Tape', 'شريط')];
const CASES: Array<[string, (b: BlockProps & LiveProps) => JSX.Element, Record<string, unknown>]> = [
  ['live_poll', LivePoll, { question: p('Which is faster?', 'أيهما أسرع؟'), options: opts }],
  ['live_quiz', LiveQuiz, { question: p('Which is faster?', 'أيهما أسرع؟'), options: opts }],
  ['live_word_cloud', LiveWordCloud, { prompt: p('One word for risk', 'كلمة للمخاطرة') }],
  ['live_qa', LiveQa, { prompt: p('Ask the speaker', 'اسأل المحاضر') }],
];

describe.each(CASES)('%s', (name, Comp, data) => {
  const full = { ...data, ...alt };

  it('renders English and Arabic with RTL only in Arabic, and reads as not live with no state', () => {
    const { container, unmount } = render(<Comp {...props(name, full, 'en')} />);
    expect(screen.getByTestId(`element-${name}`).getAttribute('dir')).toBe('ltr');
    expect(container.querySelector('[data-testid="element-fallback"]')).toBeNull();
    expect(screen.getByTestId('live-status').getAttribute('data-status')).toBe('idle');
    expect(screen.getByTestId('live-status').textContent).toBe('Not live yet');
    unmount();
    render(<Comp {...props(name, full, 'ar')} />);
    expect(screen.getByTestId(`element-${name}`).getAttribute('dir')).toBe('rtl');
    expect(screen.getByTestId('live-status').textContent).toBe('ليس مباشراً بعد');
    expect(screen.getByTestId(`element-${name}`).textContent).toContain('خطوة b0');
  });

  it('shows the fallback caption when the data is missing or the wrong shape', () => {
    const { unmount } = render(<Comp {...props(name, undefined)} />);
    expect(screen.getByTestId('element-fallback')).toBeTruthy();
    unmount();
    render(<Comp {...props(name, { ...alt, junk: 5 })} />);
    expect(screen.getByTestId('element-fallback').textContent).toBe('Fallback caption');
  });

  it('exposes alt text and honours reduced motion', () => {
    render(<Comp {...props(name, full, 'en', true)} />);
    expect(screen.getByLabelText('Alt text')).toBeTruthy();
    expect(screen.getByTestId(`element-${name}`).getAttribute('data-reduced-motion')).toBe('true');
  });

  it('never turns text into markup', () => {
    const evil = JSON.parse(JSON.stringify(full).replace(/Which is faster\?|One word for risk|Ask the speaker/g, '<img src=x onerror=alert(1)>'));
    const live: LiveState = { status: 'open', words: [{ text: '<img src=x>', count: 1 }], questions: [{ id: 'q1', text: '<img src=x>', votes: 1 }] };
    const { container } = render(<Comp {...props(name, evil)} live={live} />);
    expect(container.querySelector('img')).toBeNull();
  });
});

describe('poll and quiz', () => {
  it('a vote goes to the handler once, then the options lock', () => {
    const onVote = vi.fn();
    render(<LivePoll {...props('live_poll', { ...CASES[0][2], ...alt })} live={{ status: 'open' }} handlers={{ onVote }} />);
    fireEvent.click(screen.getByTestId('live-option-1'));
    fireEvent.click(screen.getByTestId('live-option-0'));
    expect(onVote).toHaveBeenCalledTimes(1);
    expect(onVote).toHaveBeenCalledWith(1);
    expect((screen.getByTestId('live-option-0') as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByTestId('live-mine').textContent).toBe('Your answer: Disk');
  });

  it('options stay locked unless the room is open', () => {
    render(<LivePoll {...props('live_poll', { ...CASES[0][2], ...alt })} live={{ status: 'closed' }} />);
    expect((screen.getByTestId('live-option-0') as HTMLButtonElement).disabled).toBe(true);
  });

  it('poll bars follow the counts', () => {
    render(<LivePoll {...props('live_poll', { ...CASES[0][2], ...alt })} live={{ status: 'open', counts: [3, 1, 0] }} />);
    expect(screen.getByTestId('live-bar-0').getAttribute('data-pct')).toBe('75');
    expect(screen.getByTestId('live-count-1').textContent).toBe('1');
  });

  it('reduced motion drops the bar transition', () => {
    const { unmount } = render(<LivePoll {...props('live_poll', { ...CASES[0][2], ...alt }, 'en', true)} live={{ status: 'open', counts: [1, 1, 0] }} />);
    expect(screen.getByTestId('live-bar-0').className).not.toContain('transition');
    unmount();
    render(<LivePoll {...props('live_poll', { ...CASES[0][2], ...alt }, 'en', false)} live={{ status: 'open', counts: [1, 1, 0] }} />);
    expect(screen.getByTestId('live-bar-0').className).toContain('transition');
  });

  it('quiz hides counts while open and marks the right option only after reveal', () => {
    const data = { ...CASES[1][2], ...alt };
    const { unmount } = render(<LiveQuiz {...props('live_quiz', data)} live={{ status: 'open', counts: [1, 2, 0], correct: 1 }} />);
    expect(screen.queryByTestId('live-bar-0')).toBeNull();
    expect(screen.getByTestId('live-option-1').getAttribute('data-correct')).toBeNull();
    unmount();
    render(<LiveQuiz {...props('live_quiz', data)} live={{ status: 'closed', counts: [1, 2, 0], correct: 1 }} />);
    expect(screen.getByTestId('live-bar-0')).toBeTruthy();
    expect(screen.getByTestId('live-option-1').getAttribute('data-correct')).toBeNull();
    cleanupRender();
    render(<LiveQuiz {...props('live_quiz', data)} live={{ status: 'revealed', counts: [1, 2, 0], correct: 1 }} />);
    expect(screen.getByTestId('live-option-1').getAttribute('data-correct')).toBe('true');
    expect(screen.getByTestId('live-option-0').getAttribute('data-correct')).toBe('false');
  });
});

function cleanupRender() {
  document.body.innerHTML = '';
}

describe('word cloud', () => {
  const full = { ...CASES[2][2], ...alt };
  const live: LiveState = { status: 'open', words: [{ text: 'luck', count: 4, by: 'Salma' }, { text: 'fire', count: 1 }] };

  it('sizes words by count and sends a trimmed word', () => {
    const onWord = vi.fn();
    render(<LiveWordCloud {...props('live_word_cloud', full)} live={live} handlers={{ onWord }} />);
    const big = parseInt(screen.getByTestId('live-word-0').style.fontSize, 10);
    const small = parseInt(screen.getByTestId('live-word-1').style.fontSize, 10);
    expect(big).toBeGreaterThan(small);
    fireEvent.change(screen.getByTestId('live-word-input'), { target: { value: '  storm ' } });
    fireEvent.click(screen.getByTestId('live-word-send'));
    expect(onWord).toHaveBeenCalledWith('storm');
    expect(screen.getByTestId('live-word-sent')).toBeTruthy();
  });

  it('shows no names by default, and names only when the deck allows', () => {
    const { unmount } = render(<LiveWordCloud {...props('live_word_cloud', full)} live={live} />);
    expect(screen.queryByTestId('live-by-0')).toBeNull();
    expect(screen.getByTestId('element-live_word_cloud').textContent).not.toContain('Salma');
    unmount();
    render(<LiveWordCloud {...props('live_word_cloud', full)} live={{ ...live, showNames: true }} />);
    expect(screen.getByTestId('live-by-0').textContent).toBe('(Salma)');
  });

  it('cannot send while closed', () => {
    render(<LiveWordCloud {...props('live_word_cloud', full)} live={{ status: 'closed' }} />);
    expect((screen.getByTestId('live-word-input') as HTMLInputElement).disabled).toBe(true);
  });
});

describe('questions', () => {
  const full = { ...CASES[3][2], ...alt };
  const live: LiveState = { status: 'open', questions: [{ id: 'a', text: 'Why?', votes: 1, by: 'Omar' }, { id: 'b', text: 'How?', votes: 5 }] };

  it('lists the most voted first, upvotes once, hides names by default', () => {
    const onUpvote = vi.fn();
    render(<LiveQa {...props('live_qa', full)} live={live} handlers={{ onUpvote }} />);
    expect(screen.getByTestId('live-q-0').textContent).toContain('How?');
    fireEvent.click(screen.getByTestId('live-up-0'));
    fireEvent.click(screen.getByTestId('live-up-0'));
    expect(onUpvote).toHaveBeenCalledTimes(1);
    expect(onUpvote).toHaveBeenCalledWith('b');
    expect(screen.getByTestId('element-live_qa').textContent).not.toContain('Omar');
  });

  it('sends a question', () => {
    const onAsk = vi.fn();
    render(<LiveQa {...props('live_qa', full)} live={live} handlers={{ onAsk }} />);
    fireEvent.change(screen.getByTestId('live-ask-input'), { target: { value: 'When?' } });
    fireEvent.click(screen.getByTestId('live-ask-send'));
    expect(onAsk).toHaveBeenCalledWith('When?');
  });
});

describe('public strip', () => {
  it('shows status, code, people and the update mode, and never an answer', () => {
    render(<LivePublicStrip lang="en" reducedMotion={false} live={{ status: 'open', joinCode: 'AB-12<x>', participants: 12, transport: 'poll', words: [{ text: 'secret', count: 1 }] }} />);
    expect(screen.getByTestId('strip-state').textContent).toBe('Open now');
    expect(screen.getByTestId('strip-code').textContent).toContain('AB-12x');
    expect(screen.getByTestId('strip-people').textContent).toBe('12 in the room');
    expect(screen.getByTestId('strip-transport').textContent).toBe('Updating every 2 seconds');
    expect(screen.getByTestId('live-strip').textContent).not.toContain('secret');
  });

  it('is RTL in Arabic, idle with no state, and still when motion is reduced', () => {
    render(<LivePublicStrip lang="ar" reducedMotion live={undefined} />);
    expect(screen.getByTestId('live-strip').getAttribute('dir')).toBe('rtl');
    expect(screen.getByTestId('live-strip').getAttribute('data-status')).toBe('idle');
    expect(screen.getByTestId('live-strip').innerHTML).not.toContain('animate-pulse');
  });
});

describe('poll fallback', () => {
  it('parses only good shapes', () => {
    expect(parseLiveState(null)).toBeUndefined();
    expect(parseLiveState({ status: 'nope' })).toBeUndefined();
    const s = parseLiveState({ status: 'open', counts: [1, -2, 'x'], words: [{ text: 'a', count: 2 }, 5], showNames: 'yes' });
    expect(s?.counts).toEqual([1, 0, 0]);
    expect(s?.words).toEqual([{ text: 'a', count: 2, by: undefined }]);
    expect(s?.showNames).toBe(false);
    expect(s?.transport).toBe('poll');
  });

  it('asks every 2 seconds while enabled, stops on unmount, ignores errors', async () => {
    vi.useFakeTimers();
    const fetchState = vi.fn().mockResolvedValueOnce({ status: 'open' }).mockRejectedValueOnce(new Error('down')).mockResolvedValue({ status: 'closed' });
    const { result, unmount } = renderHook(() => usePollFallback(fetchState, true));
    await act(async () => { await Promise.resolve(); });
    expect(result.current?.status).toBe('open');
    await act(async () => { await vi.advanceTimersByTimeAsync(2000); });
    expect(result.current?.status).toBe('open');
    await act(async () => { await vi.advanceTimersByTimeAsync(2000); });
    expect(result.current?.status).toBe('closed');
    expect(fetchState).toHaveBeenCalledTimes(3);
    unmount();
    await vi.advanceTimersByTimeAsync(6000);
    expect(fetchState).toHaveBeenCalledTimes(3);
  });

  it('does nothing when disabled', async () => {
    vi.useFakeTimers();
    const fetchState = vi.fn().mockResolvedValue({ status: 'open' });
    renderHook(() => usePollFallback(fetchState, false));
    await vi.advanceTimersByTimeAsync(5000);
    expect(fetchState).not.toHaveBeenCalled();
  });
});
