import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { tooManyAttemptsMessage } from '@/lib/rateLimit';
import Login from './Login';
import MFAVerify from './MFAVerify';

const rejected429 = (retryAfter: string) => ({
  response: { status: 429, headers: { 'retry-after': retryAfter }, data: { detail: 'Rate limit exceeded.' } },
});

// Real en.json text, with {{minutes}} filled in like i18next does.
const fakeT = (key: string, opts?: any) => {
  const text = key === 'auth.tooManyAttempts' ? (en as any).auth.tooManyAttempts : key;
  return typeof opts === 'object' ? text.replace('{{minutes}}', String(opts.minutes)) : text;
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: 'en', changeLanguage: vi.fn() } }),
}));
vi.mock('@/contexts/ThemeContext', () => ({ useTheme: () => ({ theme: 'light' }) }));
vi.mock('@/components/auth/SocialLoginButtons', () => ({ default: () => null }));
vi.mock('@/components/MasarCharacterFull', () => ({ MasarCharacterFull: () => null }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({
    login: vi.fn().mockRejectedValue(rejected429('120')),
    verifyMFA: vi.fn().mockRejectedValue(rejected429('120')),
    mfaChallenge: { challenge_name: 'SOFTWARE_TOKEN_MFA' },
    clearMFA: vi.fn(),
  }),
}));

describe('429 message', () => {
  it('has its own text in each language file', () => {
    expect((en as any).auth.tooManyAttempts).toContain('{{minutes}}');
    expect((ar as any).auth.tooManyAttempts).toContain('{{minutes}}');
    expect((ar as any).auth.tooManyAttempts.replace('{{minutes}}', '')).not.toMatch(/[A-Za-z]/);
  });

  it('rounds Retry-After up to whole minutes', () => {
    expect(tooManyAttemptsMessage(rejected429('61'), fakeT as any)).toContain('2 minutes');
    expect(tooManyAttemptsMessage({ response: { status: 400 } }, fakeT as any)).toBeNull();
  });

  it('Login shows it in role=alert, not the response detail', async () => {
    render(<HelmetProvider><MemoryRouter><Login /></MemoryRouter></HelmetProvider>);
    fireEvent.change(document.getElementById('email')!, { target: { value: 'a@b.co' } });
    fireEvent.change(document.getElementById('password')!, { target: { value: 'x' } });
    fireEvent.submit(document.getElementById('email')!.closest('form')!);
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('Too many attempts. Please try again in 2 minutes.');
    expect(alert).not.toHaveTextContent('Rate limit exceeded');
  });

  it('MFAVerify shows it in role=alert', async () => {
    render(<HelmetProvider><MemoryRouter><MFAVerify /></MemoryRouter></HelmetProvider>);
    fireEvent.change(document.getElementById('mfaCode')!, { target: { value: '123456' } });
    fireEvent.submit(document.getElementById('mfaCode')!.closest('form')!);
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('in 2 minutes'));
  });
});
