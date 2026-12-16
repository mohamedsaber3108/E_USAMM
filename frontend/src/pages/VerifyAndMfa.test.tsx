import { describe, it, expect, vi, beforeEach } from 'vitest';
import { useEffect } from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';
import { AuthProvider, useAuth } from '@/contexts/AuthContext';
import VerifyEmail from './VerifyEmail';
import MFAVerify from './MFAVerify';

const api = vi.hoisted(() => ({
  getUser: vi.fn(),
  verifyEmail: vi.fn(),
  resendCode: vi.fn(),
  verifyMFA: vi.fn(),
}));

vi.mock('@/api', () => ({ authApi: api }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (k: string, d?: unknown) => (typeof d === 'string' ? d : k),
    i18n: { language: 'en', changeLanguage: vi.fn() },
  }),
}));

function SeedMfa() {
  const { setMfaChallenge } = useAuth();
  useEffect(() => {
    setMfaChallenge({ challenge_name: 'SMS_MFA', session: 's1', email: 'a@b.co' });
  }, [setMfaChallenge]);
  return null;
}

const renderPage = (ui: React.ReactNode) =>
  render(
    <HelmetProvider>
      <MemoryRouter>
        <AuthProvider>{ui}</AuthProvider>
      </MemoryRouter>
    </HelmetProvider>,
  );

const type = (id: string, value: string) =>
  fireEvent.change(document.getElementById(id)!, { target: { value } });

beforeEach(() => {
  vi.clearAllMocks();
  sessionStorage.clear();
  api.getUser.mockRejectedValue(new Error('anon'));
});

describe('VerifyEmail with AuthProvider', () => {
  it('renders and submit calls the verify API', async () => {
    api.verifyEmail.mockResolvedValue({});
    renderPage(<VerifyEmail />);
    type('email', 'a@b.co');
    type('code', '123456');
    fireEvent.submit(document.getElementById('code')!.closest('form')!);
    await waitFor(() => expect(api.verifyEmail).toHaveBeenCalledWith('a@b.co', '123456'));
    expect(await screen.findByText(/Email verified/)).toBeInTheDocument();
  });

  it('resend calls the resend API', async () => {
    api.resendCode.mockResolvedValue({});
    renderPage(<VerifyEmail />);
    type('email', 'a@b.co');
    fireEvent.click(screen.getByText(/Resend/));
    await waitFor(() => expect(api.resendCode).toHaveBeenCalledWith('a@b.co'));
    expect(await screen.findByText(/Verification code resent/)).toBeInTheDocument();
  });

  it('keeps the pending email after a reload', () => {
    sessionStorage.setItem('pendingVerificationEmail', 'kept@b.co');
    renderPage(<VerifyEmail />);
    expect((document.getElementById('email') as HTMLInputElement).value).toBe('kept@b.co');
  });

  it('shows an error and does not throw when the endpoint is missing', async () => {
    api.verifyEmail.mockRejectedValue({ response: { status: 404, data: { detail: 'Not found.' } } });
    renderPage(<VerifyEmail />);
    type('email', 'a@b.co');
    type('code', '123456');
    fireEvent.submit(document.getElementById('code')!.closest('form')!);
    expect(await screen.findByRole('alert')).toHaveTextContent('Not found.');
  });
});

describe('MFAVerify with AuthProvider', () => {
  it('renders and submit calls the MFA API', async () => {
    api.verifyMFA.mockResolvedValue({});
    renderPage(
      <>
        <SeedMfa />
        <MFAVerify />
      </>,
    );
    await waitFor(() => expect(document.getElementById('mfaCode')).not.toBeNull());
    type('mfaCode', '123456');
    fireEvent.submit(document.getElementById('mfaCode')!.closest('form')!);
    await waitFor(() =>
      expect(api.verifyMFA).toHaveBeenCalledWith({
        session: 's1',
        code: '123456',
        email: 'a@b.co',
        challenge_name: 'SMS_MFA',
      }),
    );
  });

  it('shows the no-session message when there is no challenge', () => {
    renderPage(<MFAVerify />);
    expect(screen.getByText(/No MFA session active/)).toBeInTheDocument();
  });

  it('shows an error and does not throw when the endpoint fails', async () => {
    api.verifyMFA.mockRejectedValue({ response: { status: 404, data: { detail: 'Not found.' } } });
    renderPage(
      <>
        <SeedMfa />
        <MFAVerify />
      </>,
    );
    await waitFor(() => expect(document.getElementById('mfaCode')).not.toBeNull());
    type('mfaCode', '123456');
    fireEvent.submit(document.getElementById('mfaCode')!.closest('form')!);
    expect(await screen.findByRole('alert')).toHaveTextContent('Not found.');
  });
});
