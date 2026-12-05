import { describe, it, expect } from 'vitest';
import { useRef } from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Link, Route, Routes, useLocation } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { useRouteFocus } from './routeFocus';

function Shell() {
  const location = useLocation();
  const main = useRef<HTMLElement>(null);
  useRouteFocus(location.pathname, main);
  return (
    <>
      <nav>
        <Link to="/a">A</Link>
        <Link to="/b">B</Link>
        <Link to="/a?tab=2">A with query</Link>
      </nav>
      <main ref={main} tabIndex={-1} data-testid="main">
        <Routes>
          <Route path="/a" element={<h1>Page A</h1>} />
          <Route path="/b" element={<h1>Page B</h1>} />
        </Routes>
      </main>
    </>
  );
}

describe('focus moves to the main content after a page change (EDU-FE-03 part 3)', () => {
  it('does not steal focus on the first render', () => {
    render(<MemoryRouter initialEntries={['/a']}><Shell /></MemoryRouter>);
    expect(document.activeElement).not.toBe(screen.getByTestId('main'));
  });

  it('focuses main after clicking a link', () => {
    render(<MemoryRouter initialEntries={['/a']}><Shell /></MemoryRouter>);
    const link = screen.getByText('B');
    link.focus();
    fireEvent.click(link);
    expect(screen.getByText('Page B')).toBeTruthy();
    expect(document.activeElement).toBe(screen.getByTestId('main'));
  });

  it('has the skip link text in English and Arabic', () => {
    expect((en as { common: Record<string, string> }).common.skipToContent).toBe('Skip to main content');
    expect((ar as { common: Record<string, string> }).common.skipToContent).toBeTruthy();
  });

  it('a query-string-only change does not move focus', () => {
    render(<MemoryRouter initialEntries={['/a']}><Shell /></MemoryRouter>);
    const link = screen.getByText('A with query');
    link.focus();
    fireEvent.click(link);
    expect(document.activeElement).not.toBe(screen.getByTestId('main'));
  });

  it('does not take focus away from an open dialog', () => {
    function WithDialog() {
      const location = useLocation();
      const main = useRef<HTMLElement>(null);
      useRouteFocus(location.pathname, main);
      return (
        <>
          <div role="dialog"><Link to="/b">Go from dialog</Link></div>
          <main ref={main} tabIndex={-1} data-testid="main2"><Routes><Route path="*" element={<p>x</p>} /></Routes></main>
        </>
      );
    }
    render(<MemoryRouter initialEntries={['/a']}><WithDialog /></MemoryRouter>);
    const link = screen.getByText('Go from dialog');
    link.focus();
    fireEvent.click(link);
    expect(document.activeElement).toBe(link);
  });
});
