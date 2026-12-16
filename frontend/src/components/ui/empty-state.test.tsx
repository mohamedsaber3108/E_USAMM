import { describe, it, expect, afterEach, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Search } from 'lucide-react';
import i18n from '@/i18n';
import { EmptyState } from './empty-state';

const wrap = (ui: React.ReactElement) => render(<MemoryRouter>{ui}</MemoryRouter>);

afterEach(async () => {
  await i18n.changeLanguage('en');
});

describe('EmptyState', () => {
  it('shows default English text and no buttons without an action', async () => {
    await i18n.changeLanguage('en');
    wrap(<EmptyState />);
    expect(screen.getByRole('heading', { name: 'Nothing here yet' })).toBeTruthy();
    expect(screen.getByText('When there is something to show, it will appear here.')).toBeTruthy();
    expect(screen.queryByRole('button')).toBeNull();
    expect(screen.queryByRole('link')).toBeNull();
  });

  it('shows default Arabic text', async () => {
    await i18n.changeLanguage('ar');
    wrap(<EmptyState />);
    expect(screen.getByRole('heading', { name: 'لا يوجد شيء هنا بعد' })).toBeTruthy();
  });

  it('uses given title and description over the defaults', () => {
    wrap(<EmptyState title="No courses" description="Try another filter." />);
    expect(screen.getByRole('heading', { name: 'No courses' })).toBeTruthy();
    expect(screen.getByText('Try another filter.')).toBeTruthy();
  });

  it('runs the action on click, and is a focusable native button for Enter and Space', () => {
    // shortcut: user-event is not installed, so Enter/Space is not simulated. A native
    // type=button element that takes focus gets Enter and Space from the browser.
    const onClick = vi.fn();
    wrap(<EmptyState action={{ label: 'Browse', onClick }} />);
    const btn = screen.getByRole('button', { name: 'Browse' });
    expect(btn.tagName).toBe('BUTTON');
    expect(btn.getAttribute('type')).toBe('button');
    expect(btn.getAttribute('tabindex')).toBeNull();
    btn.focus();
    expect(document.activeElement).toBe(btn);
    fireEvent.click(btn);
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it('renders an action with a path as a link', () => {
    wrap(<EmptyState action={{ label: 'Go', to: '/courses' }} />);
    expect(screen.getByRole('link', { name: 'Go' }).getAttribute('href')).toBe('/courses');
  });

  it('renders the secondary link', () => {
    wrap(<EmptyState secondaryLink={{ label: 'Learn more', to: '/help' }} />);
    expect(screen.getByRole('link', { name: 'Learn more' }).getAttribute('href')).toBe('/help');
  });

  it('flips the icon in Arabic and not in English', async () => {
    await i18n.changeLanguage('en');
    const en = wrap(<EmptyState icon={Search} />);
    expect(en.container.querySelector('svg')!.getAttribute('class')).not.toContain('-scale-x-100');
    en.unmount();
    await i18n.changeLanguage('ar');
    const ar = wrap(<EmptyState icon={Search} />);
    expect(ar.container.querySelector('svg')!.getAttribute('class')).toContain('-scale-x-100');
    expect(ar.container.querySelector('svg')!.getAttribute('aria-hidden')).toBe('true');
  });

  it('does not flip when flipIcon is false', async () => {
    await i18n.changeLanguage('ar');
    const { container } = wrap(<EmptyState flipIcon={false} />);
    expect(container.querySelector('svg')!.getAttribute('class')).not.toContain('-scale-x-100');
  });

  it('has two sizes with different heading levels', () => {
    const page = wrap(<EmptyState size="page" />);
    expect(page.getByRole('heading', { level: 2 })).toBeTruthy();
    expect(page.getByTestId('empty-state').getAttribute('data-size')).toBe('page');
    page.unmount();
    const card = wrap(<EmptyState size="card" />);
    expect(card.getByRole('heading', { level: 3 })).toBeTruthy();
  });

  it('is not a status region by default, and is one when live', () => {
    const off = wrap(<EmptyState />);
    expect(off.queryByRole('status')).toBeNull();
    off.unmount();
    const on = wrap(<EmptyState live />);
    expect(on.getByRole('status').getAttribute('aria-live')).toBe('polite');
  });
});
