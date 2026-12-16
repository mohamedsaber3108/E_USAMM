import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, renderHook } from '@testing-library/react';
import i18n from '@/i18n';
import AdminLangToggle from './AdminLangToggle';
import { useApplyProfileLanguage } from '@/hooks/useApplyProfileLanguage';

const patch = vi.fn();
vi.mock('@/api/client', () => ({ default: { patch: (...a: unknown[]) => patch(...a) } }));

let mockUser: { id: number; profile?: { language?: string; language_set?: boolean } } | null = null;
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ user: mockUser }) }));

describe('AdminLangToggle', () => {
  beforeEach(async () => {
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
