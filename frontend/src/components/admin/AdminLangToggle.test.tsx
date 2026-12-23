import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, renderHook } from '@testing-library/react';
import i18n from '@/i18n';
import AdminLangToggle from './AdminLangToggle';
import { useApplyProfileLanguage } from '@/hooks/useApplyProfileLanguage';

const patch = vi.fn();
vi.mock('@/api/client', () => ({ default: { patch: (...a: unknown[]) => patch(...a) } }));

let mockUser: { id: number; admin_language_enabled?: boolean; profile?: { language?: string; language_set?: boolean } } | null = null;
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ user: mockUser }) }));

describe('AdminLangToggle flag', () => {
  beforeEach(async () => {
    localStorage.clear();
    await i18n.changeLanguage('en');
  });

  it('is hidden when the flag is off or missing', () => {
    mockUser = { id: 1, admin_language_enabled: false };
    const a = render(<AdminLangToggle />);
    expect(a.container.innerHTML).toBe('');
    a.unmount();
    mockUser = { id: 1 };
    const b = render(<AdminLangToggle />);
    expect(b.container.innerHTML).toBe('');
  });

  it('shows the switch with the English hint when on', () => {
    mockUser = { id: 1, admin_language_enabled: true };
    render(<AdminLangToggle />);
    expect(screen.getByRole('button', { name: 'Switch to Arabic' }).getAttribute('title')).toBe(
      'Your language choice is saved to your account.',
    );
  });

  it('shows the Arabic hint from the side module when on', async () => {
    await i18n.changeLanguage('ar');
    mockUser = { id: 1, admin_language_enabled: true };
    render(<AdminLangToggle />);
    expect(screen.getByRole('button', { name: 'التبديل إلى الإنجليزية' }).getAttribute('title')).toBe(
      'يتم حفظ اختيارك للغة في حسابك.',
    );
  });
});

describe('AdminLangToggle', () => {
  beforeEach(async () => {
    mockUser = { id: 1, admin_language_enabled: true };
    patch.mockReset();
    patch.mockResolvedValue({});
    localStorage.clear();
    await i18n.changeLanguage('en');
  });

  it('switches EN to AR, flips dir, saves to the account and is remembered', async () => {
    render(<AdminLangToggle />);
    expect(document.documentElement.dir).toBe('ltr');
    fireEvent.click(screen.getByRole('button', { name: 'Switch to Arabic' }));
    await waitFor(() => expect(document.documentElement.dir).toBe('rtl'));
    expect(document.documentElement.lang).toBe('ar');
    expect(patch).toHaveBeenCalledWith('/auth/user/', { profile: { language: 'ar' } });
    // the language detector reads this key after a reload
    expect(localStorage.getItem('i18nextLng')).toBe('ar');
  });

  it('switches AR back to EN and saves en', async () => {
    await i18n.changeLanguage('ar');
    render(<AdminLangToggle />);
    fireEvent.click(screen.getByRole('button', { name: 'التبديل إلى الإنجليزية' }));
    await waitFor(() => expect(document.documentElement.dir).toBe('ltr'));
    expect(patch).toHaveBeenCalledWith('/auth/user/', { profile: { language: 'en' } });
    expect(localStorage.getItem('i18nextLng')).toBe('en');
  });

  it('shows an alert when saving fails but keeps the new language', async () => {
    patch.mockRejectedValue(new Error('x'));
    render(<AdminLangToggle />);
    fireEvent.click(screen.getByRole('button', { name: 'Switch to Arabic' }));
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy());
    expect(i18n.language).toBe('ar');
  });
});

describe('useApplyProfileLanguage', () => {
  beforeEach(async () => {
    localStorage.clear();
    await i18n.changeLanguage('en');
  });

  it('applies Arabic and rtl when the profile says ar and it was chosen', async () => {
    mockUser = { id: 1, profile: { language: 'ar', language_set: true } };
    renderHook(() => useApplyProfileLanguage());
    await waitFor(() => expect(i18n.language).toBe('ar'));
    expect(document.documentElement.dir).toBe('rtl');
  });

  it('keeps the browser language when the language was never chosen', async () => {
    mockUser = { id: 2, profile: { language: 'ar', language_set: false } };
    renderHook(() => useApplyProfileLanguage());
    await Promise.resolve();
    expect(i18n.language).toBe('en');
  });

  it('does nothing when signed out', async () => {
    mockUser = null;
    renderHook(() => useApplyProfileLanguage());
    await Promise.resolve();
    expect(i18n.language).toBe('en');
  });
});
