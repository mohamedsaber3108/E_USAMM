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

const env = vi.hoisted(() => ({ lang: 'en', post: vi.fn(), get: vi.fn(), toast: vi.fn() }));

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
vi.mock('@/hooks/use-toast', () => ({ useToast: () => ({ toast: env.toast }) }));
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
    env.toast.mockReset();
  });

  it('flag on: spinner has role=status and a visible label', async () => {
    vi.stubEnv('VITE_WT_LIVE_REGIONS', 'true');
    render(<LoadingSpinner />);
    const el = screen.getByRole('status');
    await waitFor(() => expect(el.textContent).toBe(makeT(lang)('wt14.loading')));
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

  it('flag on: pricing regions stay mounted through loading, text is added after', async () => {
    vi.stubEnv('VITE_WT_LIVE_REGIONS', 'true');
    let fail: (e: Error) => void = () => {};
    env.get.mockReturnValue(new Promise((_, reject) => { fail = reject; }));
    render(<MemoryRouter><Pricing /></MemoryRouter>);
    const alertEl = screen.getByTestId('status-region-alert');
    expect(alertEl.textContent).toBe('');
    expect(screen.getByTestId('status-region').textContent).toBe('');
    fail(new Error('down'));
    await waitFor(() => expect(alertEl.textContent).toBe(makeT(lang)('wt14.pricingError')));
    // Same DOM node: it was not remounted when loading ended.
    expect(screen.getByTestId('status-region-alert')).toBe(alertEl);
    expect(screen.getByTestId('status-region').textContent).toBe('');
  });

  it('flag on: contact result is announced once (toast is skipped)', async () => {
    vi.stubEnv('VITE_WT_LIVE_REGIONS', 'true');
    env.post.mockResolvedValue({});
    const { container } = render(<MemoryRouter><Contact /></MemoryRouter>);
    fireEvent.submit(container.querySelector('form') as HTMLFormElement);
    await waitFor(() => expect(screen.getByTestId('status-region').textContent).toBe(makeT(lang)('wt14.contactSuccess')));
    expect(env.toast).not.toHaveBeenCalled();
  });

  it('flag unset: contact still fires the toast', async () => {
    env.post.mockResolvedValue({});
    const { container } = render(<MemoryRouter><Contact /></MemoryRouter>);
    fireEvent.submit(container.querySelector('form') as HTMLFormElement);
    await waitFor(() => expect(env.toast).toHaveBeenCalled());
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
  it('renders both regions, fills only one, keeps the same nodes and roles', () => {
    const { rerender } = render(<StatusRegion message="" />);
    const status = screen.getByRole('status');
    const alert = screen.getByRole('alert');
    expect(status.getAttribute('aria-live')).toBe('polite');
    expect(alert.getAttribute('aria-live')).toBe('assertive');
    expect(status.textContent).toBe('');
    expect(alert.textContent).toBe('');
    rerender(<StatusRegion message="x" politeness="assertive" />);
    expect(alert.textContent).toBe('x');
    expect(status.textContent).toBe('');
    rerender(<StatusRegion message="y" />);
    expect(status.textContent).toBe('y');
    expect(alert.textContent).toBe('');
    expect(screen.getByRole('status')).toBe(status);
    expect(screen.getByRole('alert')).toBe(alert);
  });
});
