import { describe, it, expect, vi, beforeAll } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, useLocation } from 'react-router-dom';
import AdminCommandPalette from './AdminCommandPalette';
import { ADMIN_NAV_GROUPS } from './adminConfig';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: true }, isLoading: false }),
}));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));

beforeAll(() => {
  // cmdk and Radix need these in jsdom.
  globalThis.ResizeObserver ??= class {
    observe() {}
    unobserve() {}
    disconnect() {}
  } as unknown as typeof ResizeObserver;
  Element.prototype.scrollIntoView ??= () => {};
});

function Probe() {
  return <div data-testid="loc">{useLocation().pathname}</div>;
}

function setup() {
  render(
    <MemoryRouter initialEntries={['/admin']}>
      <AdminCommandPalette />
      <Probe />
    </MemoryRouter>,
  );
  return screen.getByRole('button', { name: /adminPalette.button/ });
}

const pressCtrlK = () => fireEvent.keyDown(document.body, { key: 'k', ctrlKey: true });

describe('AdminCommandPalette', () => {
  it('opens with Ctrl+K and with Cmd+K, and the site search does not see the key', () => {
    const siteSearch = vi.fn();
    document.addEventListener('keydown', siteSearch);
    setup();
    pressCtrlK();
    expect(screen.getByRole('dialog')).toBeTruthy();
    expect(siteSearch).not.toHaveBeenCalled();
    document.removeEventListener('keydown', siteSearch);
    fireEvent.keyDown(document.body, { key: 'k', ctrlKey: true }); // toggles closed
    expect(screen.queryByRole('dialog')).toBeNull();
    fireEvent.keyDown(document.body, { key: 'k', metaKey: true });
    expect(screen.getByRole('dialog')).toBeTruthy();
  });

  it('opens from the visible button', () => {
    const button = setup();
    fireEvent.click(button);
    expect(screen.getByRole('dialog')).toBeTruthy();
  });

  it('offers every admin page', () => {
    setup();
    pressCtrlK();
    for (const g of ADMIN_NAV_GROUPS) {
      for (const i of g.items) {
        expect(screen.getByText(`adminNav.items.${i.labelKey}`)).toBeTruthy();
      }
    }
  });

  it('filters while typing and Enter goes to the page', async () => {
    setup();
    pressCtrlK();
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'adminNav.items.auditLog' } });
    expect(screen.queryByText('adminNav.items.users')).toBeNull();
    fireEvent.keyDown(screen.getByRole('combobox'), { key: 'Enter' });
    await waitFor(() => expect(screen.getByTestId('loc').textContent).toBe('/admin/audit-log'));
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('Escape closes and focus returns to the button', async () => {
    const button = setup();
    button.focus();
    fireEvent.click(button);
    fireEvent.keyDown(screen.getByRole('combobox'), { key: 'Escape' });
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
    await waitFor(() => expect(document.activeElement).toBe(button));
  });
});
