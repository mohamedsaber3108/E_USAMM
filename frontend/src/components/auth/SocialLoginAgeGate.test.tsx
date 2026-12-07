import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';

let lang: 'en' | 'ar' = 'en';
const socialLoginMock = vi.fn();

const lookup = (dict: any, key: string) => key.split('.').reduce((o, k) => o?.[k], dict);
const fakeT = (key: string, fallback?: string) => lookup(lang === 'ar' ? ar : en, key) ?? fallback ?? key;

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: lang } }),
}));
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ socialLogin: socialLoginMock }) }));

async function mountWithGoogle() {
  vi.stubEnv('VITE_GOOGLE_CLIENT_ID', 'test-client');
  vi.resetModules();
  let callback: (r: { credential: string }) => void = () => {};
  (window as any).google = {
    accounts: {
      id: {
        initialize: (cfg: any) => { callback = cfg.callback; },
        renderButton: () => {},
        prompt: () => {},
      },
    },
  };
  const realAppend = document.head.appendChild.bind(document.head);
  vi.spyOn(document.head, 'appendChild').mockImplementation((node: any) => {
    const r = realAppend(node);
    if (node.tagName === 'SCRIPT') setTimeout(() => node.onload?.(), 0);
    return r;
  });
  const { default: SocialLoginButtons } = await import('./SocialLoginButtons');
  render(<MemoryRouter><SocialLoginButtons /></MemoryRouter>);
  await waitFor(() => expect(callback).not.toBe(undefined));
  await new Promise((r) => setTimeout(r, 5));
  return (cred: string) => act(async () => { callback({ credential: cred }); });
}

describe('Social login inline 18+ prompt', () => {
  beforeEach(() => {
    socialLoginMock.mockReset();
    lang = 'en';
    vi.restoreAllMocks();
  });

  it('shows the checkbox on age_confirmation_required, then retries with age_confirmed=true', async () => {
    socialLoginMock
      .mockRejectedValueOnce({ response: { data: { code: 'age_confirmation_required' } } })
      .mockResolvedValueOnce(undefined);
    const send = await mountWithGoogle();
    await send('cred-1');

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent(en.legalConsent.mustBe18);
    expect(socialLoginMock).toHaveBeenLastCalledWith('google', 'cred-1', false);

    fireEvent.click(document.getElementById('social_age_confirmed')!);
    await waitFor(() => expect(socialLoginMock).toHaveBeenCalledTimes(2));
    expect(socialLoginMock).toHaveBeenLastCalledWith('google', 'cred-1', true);
  });

  it('shows the Arabic text', async () => {
    lang = 'ar';
    socialLoginMock.mockRejectedValueOnce({ response: { data: { code: 'age_confirmation_required' } } });
    const send = await mountWithGoogle();
    await send('cred-2');
    expect(await screen.findByRole('alert')).toHaveTextContent(ar.legalConsent.mustBe18);
    expect(screen.getByText(ar.legalConsent.ageConfirm)).toBeInTheDocument();
  });
});
