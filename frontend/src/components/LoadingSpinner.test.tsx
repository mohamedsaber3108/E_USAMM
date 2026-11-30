import { describe, it, expect, vi } from 'vitest';
import { render } from '@testing-library/react';
import LoadingSpinner, { InlineSpinner, PulseLoader, Skeleton } from './LoadingSpinner';

vi.mock('@/contexts/ThemeContext', () => ({ useTheme: () => ({ theme: 'light' }) }));

// prefers-reduced-motion: reduce
window.matchMedia = vi.fn().mockImplementation((query: string) => ({
  matches: query.includes('prefers-reduced-motion'),
  media: query,
  onchange: null,
  addListener: vi.fn(),
  removeListener: vi.fn(),
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
  dispatchEvent: vi.fn(),
})) as unknown as typeof window.matchMedia;

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
// Frozen at its first keyframe: the style is the same at 100 ms and 600 ms.
async function still(get: () => Element | null) {
  await wait(100);
  const el = get() as HTMLElement;
  expect(el).not.toBeNull();
  const a = `${el.style.transform}|${el.style.opacity}|${el.style.backgroundPosition}`;
  await wait(500);
  const b = `${el.style.transform}|${el.style.opacity}|${el.style.backgroundPosition}`;
  expect(b).toBe(a);
}

describe('LoadingSpinner under reduced motion (T-26, review of #40)', () => {
  it('the page spinner does not pulse', async () => {
    const { container } = render(<LoadingSpinner />);
    await still(() => container.querySelector('img')!.parentElement);
  });

  it('the inline spinner does not rotate', async () => {
    const { container } = render(<InlineSpinner />);
    await still(() => container.firstElementChild);
  });

  it('the pulse dots do not move', async () => {
    const { container } = render(<PulseLoader />);
    await still(() => container.querySelector('.rounded-full'));
  });

  it('the skeleton shimmer does not slide', async () => {
    const { container } = render(<Skeleton />);
    await still(() => container.firstElementChild);
  });
});
