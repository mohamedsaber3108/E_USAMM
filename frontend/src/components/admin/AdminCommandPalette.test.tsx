import { describe, it, expect, vi, beforeAll } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, useLocation } from 'react-router-dom';
import AdminCommandPalette from './AdminCommandPalette';
import { ADMIN_NAV_GROUPS } from './adminConfig';
import { isNavItemVisible } from '@/admin/design/navConfig';
import { NAV_ITEM_KEYS } from '@/admin/design/navKeys';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: true }, isLoading: false }),
}));

vi.mock('@/api/admin', async () => {
  const { ADMIN_NAV_GROUPS: groups } = await import('./adminConfig');
  const keys = groups.flatMap((g) => g.items.map((i) => i.flag)).filter(Boolean);
  return {
    adminApi: {
      featureFlags: { list: () => Promise.resolve({ data: { modules: keys.map((key) => ({ key, enabled: true })) } }) },
    },
  };
});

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

  it('opens with Ctrl+K on an Arabic keyboard layout (key is an Arabic letter, code is KeyK)', () => {
    setup();
    fireEvent.keyDown(document.body, { key: 'ن', code: 'KeyK', ctrlKey: true });
    expect(screen.getByRole('dialog')).toBeTruthy();
  });

  it('leaves Ctrl+V alone on Dvorak (key v sits on the KeyK position)', () => {
    const pasteHandler = vi.fn();
    document.addEventListener('keydown', pasteHandler);
    setup();
    const ev = new KeyboardEvent('keydown', { key: 'v', code: 'KeyK', ctrlKey: true, bubbles: true, cancelable: true });
    document.body.dispatchEvent(ev);
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(ev.defaultPrevented).toBe(false);
    expect(pasteHandler).toHaveBeenCalledTimes(1);
    document.removeEventListener('keydown', pasteHandler);
  });

  it('opens with Ctrl+K on Dvorak (key k sits on the KeyV position)', () => {
    setup();
    fireEvent.keyDown(document.body, { key: 'k', code: 'KeyV', ctrlKey: true });
    expect(screen.getByRole('dialog')).toBeTruthy();
  });

  it('leaves Cmd+V alone on Dvorak and opens with Cmd+K on Arabic', () => {
    setup();
    const ev = new KeyboardEvent('keydown', { key: 'v', code: 'KeyK', metaKey: true, bubbles: true, cancelable: true });
    document.body.dispatchEvent(ev);
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(ev.defaultPrevented).toBe(false);
    fireEvent.keyDown(document.body, { key: 'ن', code: 'KeyK', metaKey: true });
    expect(screen.getByRole('dialog')).toBeTruthy();
  });

  it('ignores Dead and IME Process keys on the KeyK position', () => {
    setup();
    fireEvent.keyDown(document.body, { key: 'Dead', code: 'KeyK', ctrlKey: true });
    fireEvent.keyDown(document.body, { key: 'Process', code: 'KeyK', ctrlKey: true });
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('ignores Ctrl+Shift+K, while plain Ctrl+K still opens', () => {
    setup();
    fireEvent.keyDown(document.body, { key: 'K', code: 'KeyK', ctrlKey: true, shiftKey: true });
    expect(screen.queryByRole('dialog')).toBeNull();
    fireEvent.keyDown(document.body, { key: 'k', code: 'KeyK', ctrlKey: true });
    expect(screen.getByRole('dialog')).toBeTruthy();
  });

  it('ignores Ctrl+K while an IME is composing, while plain Ctrl+K still opens', () => {
    setup();
    fireEvent.keyDown(document.body, { key: 'k', code: 'KeyK', ctrlKey: true, isComposing: true });
    expect(screen.queryByRole('dialog')).toBeNull();
    fireEvent.keyDown(document.body, { key: 'k', code: 'KeyK', ctrlKey: true });
    expect(screen.getByRole('dialog')).toBeTruthy();
  });

  it('opens from the visible button', () => {
    const button = setup();
    fireEvent.click(button);
    expect(screen.getByRole('dialog')).toBeTruthy();
  });

  it('offers every admin page', async () => {
    setup();
    pressCtrlK();
    await screen.findAllByText('adminNav.items.opsApprovals'); // flag-gated entries appear once the flags load
    expect(screen.getByText('adminNav.items.opsLive')).toBeTruthy(); // flag on and the page exists (RQ-001)
    expect(screen.getByText('adminNav.items.opsSegments')).toBeTruthy(); // flag on and the page exists (WG-2)
    expect(screen.getByText('adminNav.items.opsAutomations')).toBeTruthy(); // flag on and the page exists (WG-3)
    expect(screen.getByText('adminNav.items.opsPeopleImport')).toBeTruthy(); // flag on and the page exists (WG-4)
    expect(screen.getByText('adminNav.items.opsCampaigns')).toBeTruthy(); // flag on and the page exists (WG-5)
    expect(screen.getByText('adminNav.items.opsFunnels')).toBeTruthy(); // flag on and the page exists (WG-6)
    for (const g of ADMIN_NAV_GROUPS) {
      for (const i of g.items.filter((x) => isNavItemVisible(x, () => true))) {
        expect(screen.getByText(NAV_ITEM_KEYS[i.labelKey])).toBeTruthy();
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

describe('AdminCommandPalette review fixes', () => {
  it('the dialog has an accessible name', async () => {
    setup();
    pressCtrlK();
    expect(await screen.findByRole('dialog', { name: 'adminPalette.label' })).toBeTruthy();
  });

  it('opened with Ctrl+K from a form field, Escape puts focus back in that field', async () => {
    render(
      <MemoryRouter initialEntries={['/admin']}>
        <input aria-label="name field" />
        <AdminCommandPalette />
      </MemoryRouter>,
    );
    const field = screen.getByLabelText('name field');
    field.focus();
    pressCtrlK();
    const dialog = await screen.findByRole('dialog');
    fireEvent.keyDown(dialog, { key: 'Escape' });
    await waitFor(() => expect(document.activeElement).toBe(field));
  });

  it('the shortcut hint is hidden from screen readers and stays left-to-right', () => {
    const button = setup();
    const kbd = button.querySelector('kbd')!;
    expect(kbd.getAttribute('aria-hidden')).toBe('true');
    expect(kbd.getAttribute('dir')).toBe('ltr');
  });
});
