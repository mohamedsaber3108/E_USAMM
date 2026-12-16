import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import { MemoryRouter, Link, Route, Routes } from 'react-router-dom';
import i18n from '@/i18n';
import { Guard, ErrorBoundary } from './ErrorBoundary';
import { logger } from '@/lib/logger';

let shouldThrow = true;
function Bomb() {
  if (shouldThrow) throw new Error('secret-stack-detail');
  return <p>child ok</p>;
}

beforeEach(() => {
  shouldThrow = true;
  vi.spyOn(logger, 'error').mockImplementation(() => {});
  vi.spyOn(console, 'error').mockImplementation(() => {});
});
afterEach(async () => {
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
  await act(async () => {
    await i18n.changeLanguage('en');
  });
});

describe('WT-15 ErrorBoundary', () => {
  it('shows the English fallback, hides the error text, and reports to the logger', async () => {
    await act(async () => {
      await i18n.changeLanguage('en');
    });
    render(
      <ErrorBoundary>
        <Bomb />
      </ErrorBoundary>,
    );
    expect(screen.getByText('Something went wrong')).toBeTruthy();
    expect(screen.queryByText(/secret-stack-detail/)).toBeNull();
    expect(screen.getByRole('link', { name: 'Go to home page' }).getAttribute('href')).toBe('/');
    expect(logger.error).toHaveBeenCalled();
  });

  it('shows the Arabic fallback with RTL', async () => {
    await act(async () => {
      await i18n.changeLanguage('ar');
    });
    render(
      <ErrorBoundary>
        <Bomb />
      </ErrorBoundary>,
    );
    expect(screen.getByText('حدث خطأ ما')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'حاول مرة أخرى' })).toBeTruthy();
    expect(document.documentElement.dir).toBe('rtl');
  });

  it('Retry re-renders the child', () => {
    render(
      <ErrorBoundary>
        <Bomb />
      </ErrorBoundary>,
    );
    shouldThrow = false;
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(screen.getByText('child ok')).toBeTruthy();
  });

  it('a failed widget renders nothing and leaves siblings up', () => {
    render(
      <div>
        <ErrorBoundary scope="widget">
          <Bomb />
        </ErrorBoundary>
        <p>page up</p>
      </div>,
    );
    expect(screen.getByText('page up')).toBeTruthy();
    expect(screen.queryByRole('alert')).toBeNull();
  });
});

describe('WT-15 Guard (flag)', () => {
  it('flag OFF: does not wrap, the error propagates', () => {
    expect(() =>
      render(
        <Guard>
          <Bomb />
        </Guard>,
      ),
    ).toThrow('secret-stack-detail');
  });

  it('flag ON: wraps and resets on route change', () => {
    vi.stubEnv('VITE_WT_ERROR_BOUNDARY', 'true');
    render(
      <MemoryRouter initialEntries={['/a']}>
        <Link to="/b">go b</Link>
        <Guard>
          <Routes>
            <Route path="/a" element={<Bomb />} />
            <Route path="/b" element={<p>page b</p>} />
          </Routes>
        </Guard>
      </MemoryRouter>,
    );
    expect(screen.getByText('Something went wrong')).toBeTruthy();
    fireEvent.click(screen.getByText('go b'));
    expect(screen.getByText('page b')).toBeTruthy();
    expect(screen.queryByText('Something went wrong')).toBeNull();
  });
});
