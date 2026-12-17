import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import Register from './Register';

let lang: 'en' | 'ar' = 'en';
const registerMock = vi.fn().mockResolvedValue(undefined);

const lookup = (dict: any, key: string) => key.split('.').reduce((o, k) => o?.[k], dict);
const fakeT = (key: string) => lookup(lang === 'ar' ? ar : en, key) ?? key;

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: lang } }),
}));
vi.mock('@/components/auth/SocialLoginButtons', () => ({ default: () => null }));
vi.mock('@/api', () => ({ legalApi: { getCurrentPolicies: vi.fn().mockRejectedValue(new Error('x')) } }));
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ register: registerMock }) }));

const fill = () => {
  for (const [id, v] of [
    ['first_name', 'A'], ['last_name', 'B'], ['email', 'a@b.co'],
    ['password1', 'Str0ng-Pass!42'], ['password2', 'Str0ng-Pass!42'],
  ]) fireEvent.change(document.getElementById(id)!, { target: { value: v } });
};

const submitBtn = () => document.querySelector('button[type="submit"]') as HTMLButtonElement;

describe('Register 18+ checkbox', () => {
  beforeEach(() => { registerMock.mockClear(); lang = 'en'; });

  it('is required and keeps submit disabled until checked', () => {
    render(<HelmetProvider><MemoryRouter><Register /></MemoryRouter></HelmetProvider>);
    const box = document.getElementById('age_confirmed') as HTMLInputElement;
    expect(box).toBeRequired();
    expect(box.checked).toBe(false);
    fireEvent.click(screen.getByLabelText(/I agree to the/));
    expect(submitBtn()).toBeDisabled(); // terms ticked, age not
    fireEvent.click(box);
    expect(submitBtn()).toBeEnabled();
  });

  it('sends age_confirmed=true', async () => {
    render(<HelmetProvider><MemoryRouter><Register /></MemoryRouter></HelmetProvider>);
    fill();
    fireEvent.click(document.getElementById('age_confirmed')!);
    fireEvent.click(screen.getByLabelText(/I agree to the/));
    fireEvent.submit(document.getElementById('email')!.closest('form')!);
    await waitFor(() => expect(registerMock).toHaveBeenCalled());
    expect(registerMock.mock.calls[0][0]).toMatchObject({ age_confirmed: true });
  });

  it('does not submit when the box is not checked', async () => {
    render(<HelmetProvider><MemoryRouter><Register /></MemoryRouter></HelmetProvider>);
    fill();
    fireEvent.click(screen.getByLabelText(/I agree to the/));
    fireEvent.submit(document.getElementById('email')!.closest('form')!);
    expect(await screen.findByText(en.legalConsent.mustBe18)).toBeInTheDocument();
    expect(registerMock).not.toHaveBeenCalled();
  });

  it('shows the Arabic label', () => {
    lang = 'ar';
    render(<HelmetProvider><MemoryRouter><Register /></MemoryRouter></HelmetProvider>);
    expect(screen.getByText('عمري 18 عامًا أو أكثر')).toBeInTheDocument();
    expect((en as any).legalConsent.ageConfirm).toBe('I am 18 or older');
  });
});
