import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { MemoryRouter, Routes, Route, useLocation } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import wtEn from '@/i18n/modules/wt-51.en.json';
import wtAr from '@/i18n/modules/wt-51.ar.json';
import Register from './Register';
import VerifyEmail from './VerifyEmail';
import Checkout from './Checkout';
import { loginUrlWithRedirect } from '@/lib/wtAuthFlow';

let lang: 'en' | 'ar' = 'en';
const registerMock = vi.fn();
const verifyMock = vi.fn();
const resendMock = vi.fn();
const patchMock = vi.fn();
let authed = true;

const lookup = (dict: any, key: string) => key.split('.').reduce((o, k) => o?.[k], dict);
const fakeT = (key: string, def?: any) =>
  lookup(lang === 'ar' ? { ...ar, ...wtAr } : { ...en, ...wtEn }, key) ?? (typeof def === 'string' ? def : key);

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: lang } }),
}));
vi.mock('@/components/auth/SocialLoginButtons', () => ({ default: () => null }));
vi.mock('@/api', () => ({
  legalApi: { getCurrentPolicies: vi.fn().mockRejectedValue(new Error('x')) },
  coursesApi: { fetchBySlug: vi.fn().mockRejectedValue(new Error('x')) },
  paymentsApi: { getProviders: vi.fn().mockRejectedValue(new Error('x')) },
}));
vi.mock('@/api/client', () => ({ default: { patch: (...a: unknown[]) => patchMock(...a) } }));
vi.mock('@/contexts/CurrencyContext', () => ({ useCurrency: () => ({ isDisplayOnly: false, displayCurrency: 'USD' }) }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({
    register: registerMock,
    verifyEmail: verifyMock,
    resendCode: resendMock,
    pendingVerificationEmail: null,
    clearPendingVerification: vi.fn(),
    isAuthenticated: authed,
  }),
}));

function Where() {
  const l = useLocation();
  return <div data-testid="where">{l.pathname + l.search}</div>;
}
const wrap = (ui: React.ReactNode, at = '/', path = '*') => render(
  <HelmetProvider>
    <MemoryRouter initialEntries={[at]}>
      <Routes><Route path={path} element={ui} /></Routes>
      <Where />
    </MemoryRouter>
  </HelmetProvider>,
);

const fillRegister = () => {
  for (const [id, v] of [
    ['first_name', 'A'], ['last_name', 'B'], ['email', 'a@b.co'],
    ['password1', 'Str0ng-Pass!42'], ['password2', 'Str0ng-Pass!42'],
  ]) fireEvent.change(document.getElementById(id)!, { target: { value: v } });
  fireEvent.click(document.getElementById('age_confirmed')!);
  fireEvent.click(screen.getByLabelText(/I agree to the/));
  fireEvent.submit(document.getElementById('email')!.closest('form')!);
};

beforeEach(() => {
  lang = 'en'; authed = true;
  registerMock.mockReset().mockResolvedValue(undefined);
  verifyMock.mockReset(); resendMock.mockReset(); patchMock.mockReset().mockResolvedValue({});
});
afterEach(() => { vi.unstubAllEnvs(); vi.useRealTimers(); });

describe('WT-51 Register', () => {
  it('flag unset: goes to the redirect (default /), no profile write', async () => {
    wrap(<Register />, '/register');
    fillRegister();
    await waitFor(() => expect(screen.getByTestId('where').textContent).toBe('/'));
    expect(patchMock).not.toHaveBeenCalled();
  });

  it('flag set: first sign-up goes to /onboarding and clears first-login', async () => {
    vi.stubEnv('VITE_WT_AUTH_FLOW', '1');
    wrap(<Register />, '/register');
    fillRegister();
    await waitFor(() => expect(screen.getByTestId('where').textContent).toBe('/onboarding'));
    expect(patchMock).toHaveBeenCalledWith('/auth/user/', { profile: { is_first_login: false, onboarding_path_choice: 'masar_guided' } });
  });

  it('flag set: an explicit redirect still wins', async () => {
    vi.stubEnv('VITE_WT_AUTH_FLOW', '1');
    wrap(<Register />, '/register?redirect=%2Fcheckout%2Fa-b');
    fillRegister();
    await waitFor(() => expect(screen.getByTestId('where').textContent).toBe('/checkout/a-b'));
    expect(patchMock).not.toHaveBeenCalled();
  });

  it('flag set: a taken-email error is not shown, same text as any email error', async () => {
    vi.stubEnv('VITE_WT_AUTH_FLOW', '1');
    registerMock.mockRejectedValue({ response: { data: { email: ['A user with that email already exists.'] } } });
    wrap(<Register />, '/register');
    fillRegister();
    expect(await screen.findByRole('alert')).toHaveTextContent(wtEn.wt51.registerEmailGeneric);
    expect(screen.queryByText(/already exists/)).toBeNull();
  });

  it('flag unset: the server email message is shown as today', async () => {
    registerMock.mockRejectedValue({ response: { data: { email: ['A user with that email already exists.'] } } });
    wrap(<Register />, '/register');
    fillRegister();
    expect(await screen.findByRole('alert')).toHaveTextContent('already exists');
  });
});

describe('WT-51 VerifyEmail', () => {
  const submit = async () => {
    fireEvent.change(document.getElementById('email')!, { target: { value: 'a@b.co' } });
    fireEvent.change(document.getElementById('code')!, { target: { value: '123456' } });
    await act(async () => { fireEvent.submit(document.getElementById('code')!.closest('form')!); });
  };

  it('flag unset: redirects to /login after 2 seconds, no button', async () => {
    verifyMock.mockResolvedValue(undefined);
    wrap(<VerifyEmail />, '/verify-email');
    vi.useFakeTimers();
    await submit();
    expect(screen.queryByRole('button', { name: wtEn.wt51.verifyContinue })).toBeNull();
    expect(screen.getByTestId('where').textContent).toBe('/verify-email');
    await act(async () => { vi.advanceTimersByTime(2100); });
    expect(screen.getByTestId('where').textContent).toBe('/login');
  });

  it('flag set: shows a focused button, no automatic redirect', async () => {
    vi.stubEnv('VITE_WT_AUTH_FLOW', '1');
    verifyMock.mockResolvedValue(undefined);
    wrap(<VerifyEmail />, '/verify-email');
    vi.useFakeTimers();
    await submit();
    const btn = screen.getByRole('button', { name: wtEn.wt51.verifyContinue });
    expect(btn).toHaveFocus();
    await act(async () => { vi.advanceTimersByTime(5000); });
    expect(screen.getByTestId('where').textContent).toBe('/verify-email');
    fireEvent.click(btn);
    expect(screen.getByTestId('where').textContent).toBe('/login');
  });

  it('flag set: Arabic button label', async () => {
    vi.stubEnv('VITE_WT_AUTH_FLOW', '1');
    lang = 'ar';
    verifyMock.mockResolvedValue(undefined);
    wrap(<VerifyEmail />, '/verify-email');
    await submit();
    expect(screen.getByRole('button', { name: wtAr.wt51.verifyContinue })).toBeInTheDocument();
  });

  it('flag set: server detail (could name the email) is replaced by a generic text', async () => {
    vi.stubEnv('VITE_WT_AUTH_FLOW', '1');
    verifyMock.mockRejectedValue({ response: { status: 400, data: { detail: 'No account for a@b.co' } } });
    wrap(<VerifyEmail />, '/verify-email');
    await submit();
    expect(await screen.findByRole('alert')).toHaveTextContent(wtEn.wt51.verifyFailedGeneric);
    expect(screen.queryByText(/No account/)).toBeNull();
  });

  it('flag set: resend failure is generic; flag unset keeps the server text', async () => {
    vi.stubEnv('VITE_WT_AUTH_FLOW', '1');
    resendMock.mockRejectedValue({ response: { status: 404, data: { detail: 'No account for a@b.co' } } });
    const { unmount } = wrap(<VerifyEmail />, '/verify-email');
    fireEvent.change(document.getElementById('email')!, { target: { value: 'a@b.co' } });
    await act(async () => { fireEvent.click(screen.getByText(/Didn't get the code/)); });
    expect(await screen.findByRole('alert')).toHaveTextContent(wtEn.wt51.resendFailedGeneric);
    unmount();
    vi.unstubAllEnvs();
    wrap(<VerifyEmail />, '/verify-email');
    fireEvent.change(document.getElementById('email')!, { target: { value: 'a@b.co' } });
    await act(async () => { fireEvent.click(screen.getByText(/Didn't get the code/)); });
    expect(await screen.findByRole('alert')).toHaveTextContent('No account for a@b.co');
  });

  it('inputs keep their labels', () => {
    vi.stubEnv('VITE_WT_AUTH_FLOW', '1');
    wrap(<VerifyEmail />, '/verify-email');
    expect(document.querySelector('label[for="email"]')).not.toBeNull();
    expect(document.querySelector('label[for="code"]')).not.toBeNull();
  });
});

describe('WT-51 Checkout login redirect', () => {
  it('helper encodes a slug with odd characters', () => {
    expect(loginUrlWithRedirect('/checkout/a&b?c=1#x y')).toBe('/login?redirect=%2Fcheckout%2Fa%26b%3Fc%3D1%23x%20y');
  });

  it('flag unset: old unencoded URL', async () => {
    authed = false;
    wrap(<Checkout />, '/checkout/my-course', '/checkout/:slug');
    await waitFor(() => expect(screen.getByTestId('where').textContent).toBe('/login?redirect=/checkout/my-course'));
  });

  it('flag set: encoded URL', async () => {
    vi.stubEnv('VITE_WT_AUTH_FLOW', '1');
    authed = false;
    wrap(<Checkout />, '/checkout/my-course', '/checkout/:slug');
    await waitFor(() => expect(screen.getByTestId('where').textContent).toBe('/login?redirect=%2Fcheckout%2Fmy-course'));
  });
});
