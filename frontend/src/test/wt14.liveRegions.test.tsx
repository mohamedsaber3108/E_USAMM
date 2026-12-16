// WT-14: live regions. With VITE_WT_LIVE_REGIONS set, errors and loading are announced.
// With it unset, the markup is what it was before (no role, no region).
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { makeT, type Lang } from '@/test/accessibleNames';
import LoadingSpinner from '@/components/LoadingSpinner';
import { StatusRegion } from '@/components/ui/status-region';
import Contact from '@/pages/Contact';
import Pricing from '@/pages/Pricing';

const env = vi.hoisted(() => ({ lang: 'en', post: vi.fn(), get: vi.fn() }));

vi.mock('react-i18next', async () => {
  const { makeT: mk } = await import('@/test/accessibleNames');
  return {
    useTranslation: () => ({ t: mk(env.lang as Lang), i18n: { language: env.lang, dir: () => (env.lang === 'ar' ? 'rtl' : 'ltr') } }),
  };
});
vi.mock('@/api/client', () => ({ default: { post: env.post, get: env.get } }));
vi.mock('../api/client', () => ({ default: { post: env.post, get: env.get } }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/CurrencySelector', () => ({ default: () => null }));
vi.mock('@/components/CoursePrice', () => ({ CoursePrice: () => null }));
vi.mock('@/hooks/use-toast', () => ({ useToast: () => ({ toast: vi.fn() }) }));
vi.mock('@/contexts/CurrencyContext', () => ({
  useCurrency: () => ({ formatFromBase: (n: number) => String(n), isDisplayOnly: false, displayCurrency: 'USD' }),
}));

const LANGS: Lang[] = ['en', 'ar'];

afterEach(() => {
  vi.unstubAllEnvs();
});

describe.each(LANGS)('WT-14 live regions (%s)', (lang) => {
  beforeEach(() => {
    env.lang = lang;
    env.post.mockReset();
    env.get.mockReset();
  });

  it('flag on: spinner has role=status and a visible label', () => {
    vi.stubEnv('VITE_WT_LIVE_REGIONS', 'true');
    render(<LoadingSpinner />);
    const el = screen.getByRole('status');
    expect(el.textContent).toBe(makeT(lang)('wt14.loading'));
    expect(el.textContent).not.toBe('wt14.loading');
  });

  it('flag unset: spinner markup is unchanged (no role, no text)', () => {
    const { container } = render(<LoadingSpinner />);
    expect(container.querySelector('[role]')).toBeNull();
    expect(container.textContent).toBe('');
  });

  it('flag on: a failed contact submit puts text in the live region', async () => {
    vi.stubEnv('VITE_WT_LIVE_REGIONS', 'true');
    env.post.mockRejectedValue(new Error('down'));
    const { container } = render(<MemoryRouter><Contact /></MemoryRouter>);
    expect(screen.getByRole('status').textContent).toBe('');
    fireEvent.submit(container.querySelector('form') as HTMLFormElement);
    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe(makeT(lang)('wt14.contactError')));
  });

  it('flag on: a good contact submit announces success politely', async () => {
    vi.stubEnv('VITE_WT_LIVE_REGIONS', 'true');
    env.post.mockResolvedValue({});
    const { container } = render(<MemoryRouter><Contact /></MemoryRouter>);
    fireEvent.submit(container.querySelector('form') as HTMLFormElement);
    await waitFor(() => expect(screen.getByRole('status').textContent).toBe(makeT(lang)('wt14.contactSuccess')));
  });

  it('flag unset: contact has no live region after a failed submit', async () => {
    env.post.mockRejectedValue(new Error('down'));
    const { container } = render(<MemoryRouter><Contact /></MemoryRouter>);
    fireEvent.submit(container.querySelector('form') as HTMLFormElement);
    await waitFor(() => expect(env.post).toHaveBeenCalled());
    expect(screen.queryByTestId('status-region')).toBeNull();
    expect(container.querySelector('[role="alert"], [role="status"]')).toBeNull();
  });

  it('flag on: pricing load failure is announced', async () => {
    vi.stubEnv('VITE_WT_LIVE_REGIONS', 'true');
    env.get.mockRejectedValue(new Error('down'));
    render(<MemoryRouter><Pricing /></MemoryRouter>);
    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe(makeT(lang)('wt14.pricingError')));
  });

  it('flag unset: pricing failure shows no live region', async () => {
    env.get.mockRejectedValue(new Error('down'));
    render(<MemoryRouter><Pricing /></MemoryRouter>);
    await waitFor(() => expect(env.get).toHaveBeenCalled());
    await waitFor(() => expect(screen.queryByRole('status')).toBeNull());
    expect(screen.queryByTestId('status-region')).toBeNull();
  });
});

describe('StatusRegion', () => {
  it('assertive uses role=alert, polite uses role=status', () => {
    const { rerender } = render(<StatusRegion message="x" politeness="assertive" />);
    expect(screen.getByRole('alert').getAttribute('aria-live')).toBe('assertive');
    rerender(<StatusRegion message="x" />);
    expect(screen.getByRole('status').getAttribute('aria-live')).toBe('polite');
  });
});
