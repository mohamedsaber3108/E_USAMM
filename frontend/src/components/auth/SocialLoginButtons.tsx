import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || '';
const GITHUB_CLIENT_ID = import.meta.env.VITE_GITHUB_CLIENT_ID || '';

declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (config: Record<string, unknown>) => void;
          renderButton: (element: HTMLElement, config: Record<string, unknown>) => void;
          prompt: () => void;
        };
      };
    };
  }
}

function GoogleIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" xmlns="http://www.w3.org/2000/svg">
      <path d="M17.64 9.2c0-.637-.057-1.251-.164-1.84H9v3.481h4.844a4.14 4.14 0 0 1-1.796 2.716v2.259h2.908c1.702-1.567 2.684-3.875 2.684-6.615z" fill="#4285F4"/>
      <path d="M9 18c2.43 0 4.467-.806 5.956-2.18l-2.908-2.259c-.806.54-1.837.86-3.048.86-2.344 0-4.328-1.584-5.036-3.711H.957v2.332A8.997 8.997 0 0 0 9 18z" fill="#34A853"/>
      <path d="M3.964 10.71A5.41 5.41 0 0 1 3.682 9c0-.593.102-1.17.282-1.71V4.958H.957A8.997 8.997 0 0 0 0 9c0 1.452.348 2.827.957 4.042l3.007-2.332z" fill="#FBBC05"/>
      <path d="M9 3.58c1.321 0 2.508.454 3.44 1.345l2.582-2.58C13.463.891 11.426 0 9 0A8.997 8.997 0 0 0 .957 4.958L3.964 7.29C4.672 5.163 6.656 3.58 9 3.58z" fill="#EA4335"/>
    </svg>
  );
}

function GitHubIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" xmlns="http://www.w3.org/2000/svg" className="fill-current">
      <path d="M9 0C4.03 0 0 4.03 0 9c0 3.977 2.58 7.35 6.155 8.54.45.083.614-.196.614-.434 0-.214-.008-.78-.012-1.531-2.504.544-3.032-1.207-3.032-1.207-.41-1.04-1-1.316-1-1.316-.816-.558.062-.547.062-.547.902.064 1.377.926 1.377.926.803 1.374 2.106.977 2.62.747.081-.581.314-.977.571-1.201-1.999-.227-4.1-1-4.1-4.449 0-.983.35-1.787.926-2.416-.093-.228-.401-1.143.088-2.382 0 0 .755-.242 2.475.922A8.627 8.627 0 0 1 9 4.372c.765.004 1.534.103 2.253.303 1.718-1.164 2.472-.922 2.472-.922.49 1.24.182 2.154.089 2.382.577.629.925 1.433.925 2.416 0 3.458-2.104 4.22-4.108 4.442.323.278.61.827.61 1.666 0 1.203-.011 2.173-.011 2.469 0 .24.162.52.618.432C15.423 16.346 18 12.975 18 9c0-4.97-4.03-9-9-9z"/>
    </svg>
  );
}

const AGE_KEY = 'usam-age-confirmed';

// ageConfirmed: the 18+ box on the Register page. A NEW social account is only
// created when it is true; existing accounts sign in as before.
export default function SocialLoginButtons({ ageConfirmed = false }: { ageConfirmed?: boolean }) {
  const { t } = useTranslation();
  const { socialLogin } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState<string | null>(null);
  const [error, setError] = useState('');
  const ageRef = useRef(ageConfirmed);
  ageRef.current = ageConfirmed;

  // Set when the server says a NEW account needs the 18+ box (code age_confirmation_required).
  const [needAge, setNeedAge] = useState<{ provider: 'google' | 'github'; token: string } | null>(null);

  const retryWithAge = async () => {
    if (!needAge) return;
    if (needAge.provider === 'github') {
      // A GitHub code works once, so ask GitHub again and send the answer on return.
      try { sessionStorage.setItem(AGE_KEY, '1'); } catch { /* ignore */ }
      redirectToGitHub();
      return;
    }
    setLoading('google');
    setError('');
    try {
      await socialLogin('google', needAge.token, true);
      setNeedAge(null);
      navigate('/');
    } catch (err: any) {
      setError(err.response?.data?.detail || t('auth.socialLoginFailed', 'Social login failed.'));
    } finally {
      setLoading(null);
    }
  };

  const handleGoogleCallback = useCallback(async (response: { credential: string }) => {
    setLoading('google');
    setError('');
    setNeedAge(null);
    try {
      await socialLogin('google', response.credential, ageRef.current);
      navigate('/');
    } catch (err: any) {
      if (err.response?.data?.code === 'age_confirmation_required') {
        setNeedAge({ provider: 'google', token: response.credential });
      } else {
        setError(err.response?.data?.detail || t('auth.socialLoginFailed', 'Social login failed.'));
      }
    } finally {
      setLoading(null);
    }
  }, [socialLogin, navigate, t]);

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return;

    const script = document.createElement('script');
    script.src = 'https://accounts.google.com/gsi/client';
    script.async = true;
    script.defer = true;
    script.onload = () => {
      window.google?.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: handleGoogleCallback,
      });
      const container = document.getElementById('google-signin-btn');
      if (container) {
        window.google?.accounts.id.renderButton(container, {
          type: 'standard',
          shape: 'rectangular',
          theme: 'outline',
          text: 'continue_with',
          size: 'large',
          width: '100%',
        });
      }
    };
    document.head.appendChild(script);

    return () => {
      document.head.removeChild(script);
    };
  }, [handleGoogleCallback]);

  const handleGitHub = () => {
    if (!GITHUB_CLIENT_ID) return;
    // The page reloads after GitHub; keep the 18+ answer for the return trip.
    try { sessionStorage.setItem(AGE_KEY, ageRef.current ? '1' : ''); } catch { /* ignore */ }
    redirectToGitHub();
  };

  const redirectToGitHub = () => {
    const redirectUri = `${window.location.origin}/login`;
    const githubUrl = `https://github.com/login/oauth/authorize?client_id=${GITHUB_CLIENT_ID}&redirect_uri=${encodeURIComponent(redirectUri)}&scope=user:email`;
    window.location.href = githubUrl;
  };

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const code = params.get('code');
    if (!code) return;

    window.history.replaceState({}, '', window.location.pathname);

    (async () => {
      setLoading('github');
      setError('');
      try {
        let age = false;
        try { age = sessionStorage.getItem(AGE_KEY) === '1'; sessionStorage.removeItem(AGE_KEY); } catch { /* ignore */ }
        await socialLogin('github', code, age);
        navigate('/');
      } catch (err: any) {
        if (err.response?.data?.code === 'age_confirmation_required') {
          setNeedAge({ provider: 'github', token: code });
        } else {
          setError(err.response?.data?.detail || t('auth.socialLoginFailed', 'Social login failed.'));
        }
      } finally {
        setLoading(null);
      }
    })();
  }, [socialLogin, navigate, t]);

  const hasGoogle = !!GOOGLE_CLIENT_ID;
  const hasGitHub = !!GITHUB_CLIENT_ID;

  if (!hasGoogle && !hasGitHub) return null;

  return (
    <div className="space-y-3">
      {error && (
        <div className="bg-destructive/10 text-destructive text-sm rounded-lg p-3">
          {error}
        </div>
      )}

      {needAge && (
        <div className="space-y-2">
          <p role="alert" className="bg-destructive/10 text-destructive text-sm rounded-lg p-3">
            {t('legalConsent.mustBe18')}
          </p>
          <label className="flex items-start gap-2.5 text-sm text-muted-foreground cursor-pointer">
            <input
              type="checkbox"
              id="social_age_confirmed"
              checked={false}
              onChange={(e) => { if (e.target.checked) void retryWithAge(); }}
              className="mt-0.5 h-4 w-4 rounded border-border text-primary focus:ring-2 focus:ring-primary/40"
            />
            <span>{t('legalConsent.ageConfirm')}</span>
          </label>
        </div>
      )}

      {hasGoogle && (
        <div id="google-signin-btn" className="flex justify-center [&>div]:!w-full" />
      )}

      {hasGitHub && (
        <Button
          type="button"
          variant="outline"
          className="w-full gap-2"
          onClick={handleGitHub}
          disabled={loading === 'github'}
        >
          <GitHubIcon />
          {loading === 'github'
            ? t('auth.connecting', 'Connecting...')
            : t('auth.continueWithGitHub', 'Continue with GitHub')}
        </Button>
      )}
    </div>
  );
}
