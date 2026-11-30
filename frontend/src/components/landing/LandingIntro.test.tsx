import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import LandingIntro, { INTRO_SEEN_KEY, INTRO_MS, RETURN_FOCUS_ID, CTA_MS } from './LandingIntro';

const mocks = vi.hoisted(() => ({ reduced: false, lang: 'en' as 'en' | 'ar' }));

vi.mock('framer-motion', async (orig) => {
  const real = await orig<typeof import('framer-motion')>();
  return { ...real, useReducedMotion: () => mocks.reduced };
});

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) =>
      key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], mocks.lang === 'ar' ? ar : en) as string,
  }),
}));

function Page({ onStart }: { onStart?: () => void }) {
  return (
    <div data-testid="page">
      <h1 id={RETURN_FOCUS_ID} tabIndex={-1}>Hero</h1>
      <LandingIntro onStart={onStart} />
    </div>
  );
}

const skip = () => screen.getByRole('button', { name: (mocks.lang === 'ar' ? ar : en).landing.intro.skip });

beforeEach(() => {
  sessionStorage.clear();
  mocks.reduced = false;
  mocks.lang = 'en';
  vi.useFakeTimers();
});
afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

describe('LandingIntro (EDU-FE-04)', () => {
  it('opens as a labelled dialog with Skip focused and the headline words', () => {
    render(<Page />);
    expect(screen.getByRole('dialog', { name: en.landing.intro.label })).toBeTruthy();
    expect(document.activeElement).toBe(skip());
    for (const w of en.landing.intro.headline.split(' ')) expect(screen.getByText(w)).toBeTruthy();
  });

  it('hides the page behind from screen readers while open', () => {
    render(<Page />);
    expect(screen.getByTestId('page').closest('[aria-hidden="true"]')).not.toBeNull();
  });

  it('Skip closes it, remembers it, and moves focus to the page heading', () => {
    render(<Page />);
    fireEvent.click(skip());
    act(() => { vi.runOnlyPendingTimers(); }); // Radix moves focus on the next tick
    expect(screen.queryByTestId('landing-intro')).toBeNull();
    expect(sessionStorage.getItem(INTRO_SEEN_KEY)).toBe('1');
    expect(document.activeElement?.id).toBe(RETURN_FOCUS_ID);
  });

  it('Escape closes it', () => {
    render(<Page />);
    fireEvent.keyDown(document.activeElement as Element, { key: 'Escape' });
    expect(screen.queryByTestId('landing-intro')).toBeNull();
    expect(sessionStorage.getItem(INTRO_SEEN_KEY)).toBe('1');
  });

  it('closes by itself after the kit hero time (5 s), not before', () => {
    expect(INTRO_MS).toBe(5000);
    render(<Page />);
    act(() => { vi.advanceTimersByTime(INTRO_MS - 1); });
    expect(screen.getByTestId('landing-intro')).toBeTruthy();
    act(() => { vi.advanceTimersByTime(1); });
    expect(screen.queryByTestId('landing-intro')).toBeNull();
  });

  it('clears its timer on unmount', () => {
    const { unmount } = render(<Page />);
    unmount();
    act(() => { vi.advanceTimersByTime(INTRO_MS * 2); });
    expect(sessionStorage.getItem(INTRO_SEEN_KEY)).toBeNull();
  });

  it('the last beat offers the main CTA, which closes the intro and starts', () => {
    const onStart = vi.fn();
    render(<Page onStart={onStart} />);
    act(() => { vi.advanceTimersByTime(CTA_MS); });
    fireEvent.click(screen.getByRole('button', { name: en.landing.hero.cta }));
    act(() => { vi.runOnlyPendingTimers(); });
    expect(onStart).toHaveBeenCalledTimes(1);
    expect(screen.queryByTestId('landing-intro')).toBeNull();
    expect(document.activeElement?.id).not.toBe(RETURN_FOCUS_ID); // the CTA takes the visitor on; focus is not pulled back
  });

  it('the CTA cannot be reached by Tab or a screen reader before its beat shows it', () => {
    render(<Page onStart={() => {}} />);
    const cta = screen.getByText(en.landing.hero.cta);
    expect(cta.getAttribute('tabindex')).toBe('-1');
    expect(cta.getAttribute('aria-hidden')).toBe('true');
    act(() => { vi.advanceTimersByTime(CTA_MS); });
    expect(cta.getAttribute('tabindex')).toBe('0');
    expect(cta.getAttribute('aria-hidden')).toBeNull();
  });

  it('the 5 s close waits while the visitor is on the CTA', () => {
    render(<Page onStart={() => {}} />);
    act(() => { vi.advanceTimersByTime(CTA_MS); });
    const cta = screen.getByRole('button', { name: en.landing.hero.cta });
    cta.focus();
    act(() => { vi.advanceTimersByTime(INTRO_MS); });
    expect(screen.getByTestId('landing-intro')).toBeTruthy();
    expect(document.activeElement).toBe(cta);
  });

  it('the 5 s close with focus on Skip moves focus to the page heading', () => {
    render(<Page onStart={() => {}} />);
    expect(document.activeElement).toBe(skip());
    act(() => { vi.advanceTimersByTime(INTRO_MS); });
    act(() => { vi.runOnlyPendingTimers(); });
    expect(screen.queryByTestId('landing-intro')).toBeNull();
    expect(document.activeElement?.id).toBe(RETURN_FOCUS_ID);
  });

  it('does not open again in the same session', () => {
    sessionStorage.setItem(INTRO_SEEN_KEY, '1');
    render(<Page />);
    expect(screen.queryByTestId('landing-intro')).toBeNull();
  });

  it('does not open when storage is blocked', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('blocked'); });
    render(<Page />);
    expect(screen.queryByTestId('landing-intro')).toBeNull();
  });

  it('never opens under reduced motion', () => {
    mocks.reduced = true;
    render(<Page />);
    expect(screen.queryByTestId('landing-intro')).toBeNull();
  });

  it('Arabic: shows the Arabic words and puts Skip on the end side', () => {
    mocks.lang = 'ar';
    render(<Page />);
    for (const w of ar.landing.intro.headline.split(' ')) expect(screen.getAllByText(w).length).toBeGreaterThan(0);
    expect(skip().className).toContain('end-6');
    expect(Object.keys(ar.landing.intro).sort()).toEqual(Object.keys(en.landing.intro).sort());
  });
});
