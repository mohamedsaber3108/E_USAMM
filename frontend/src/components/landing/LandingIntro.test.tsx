import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import LandingIntro, { INTRO_SEEN_KEY, INTRO_MS } from './LandingIntro';

const mocks = vi.hoisted(() => ({ reduced: false }));

vi.mock('framer-motion', async (orig) => {
  const real = await orig<typeof import('framer-motion')>();
  return { ...real, useReducedMotion: () => mocks.reduced };
});

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en) as string,
  }),
}));

beforeEach(() => {
  sessionStorage.clear();
  mocks.reduced = false;
  vi.useFakeTimers();
});
afterEach(() => {
  vi.useRealTimers();
});

describe('LandingIntro (EDU-FE-04)', () => {
  it('plays once per session with a focused Skip button and the headline words', () => {
    render(<LandingIntro />);
    expect(screen.getByTestId('landing-intro')).toBeTruthy();
    const skip = screen.getByRole('button', { name: en.landing.intro.skip });
    expect(document.activeElement).toBe(skip);
    for (const w of en.landing.intro.headline.split(' ')) expect(screen.getByText(w)).toBeTruthy();
  });

  it('Skip ends it and remembers it for the session', () => {
    render(<LandingIntro />);
    fireEvent.click(screen.getByRole('button', { name: en.landing.intro.skip }));
    expect(sessionStorage.getItem(INTRO_SEEN_KEY)).toBe('1');
  });

  it('Escape ends it', () => {
    render(<LandingIntro />);
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(sessionStorage.getItem(INTRO_SEEN_KEY)).toBe('1');
  });

  it('ends by itself after the kit hero time (5 s)', () => {
    expect(INTRO_MS).toBe(5000);
    render(<LandingIntro />);
    act(() => { vi.advanceTimersByTime(INTRO_MS - 1); });
    expect(sessionStorage.getItem(INTRO_SEEN_KEY)).toBeNull();
    act(() => { vi.advanceTimersByTime(1); });
    expect(sessionStorage.getItem(INTRO_SEEN_KEY)).toBe('1');
  });

  it('does not play again in the same session', () => {
    sessionStorage.setItem(INTRO_SEEN_KEY, '1');
    render(<LandingIntro />);
    expect(screen.queryByTestId('landing-intro')).toBeNull();
  });

  it('never plays under reduced motion (the page is the final frame)', () => {
    mocks.reduced = true;
    render(<LandingIntro />);
    expect(screen.queryByTestId('landing-intro')).toBeNull();
  });

  it('has the same intro strings in Arabic', () => {
    expect(Object.keys(ar.landing.intro).sort()).toEqual(Object.keys(en.landing.intro).sort());
  });
});
