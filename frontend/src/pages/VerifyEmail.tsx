import { useState, useEffect } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { tooManyAttemptsMessage } from '@/lib/rateLimit';
import SEO from '@/components/SEO';
import { isAuthFlowOn } from '@/lib/wtAuthFlow';

export default function VerifyEmail() {
  const { t } = useTranslation();
  const { verifyEmail, resendCode, pendingVerificationEmail, clearPendingVerification } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [email, setEmail] = useState(pendingVerificationEmail || searchParams.get('email') || '');
  const [code, setCode] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);
  const [resendLoading, setResendLoading] = useState(false);
  const [countdown, setCountdown] = useState(0);
  const flow = isAuthFlowOn();
  const [verified, setVerified] = useState(false);

  useEffect(() => {
    if (countdown > 0) {
      const timer = setTimeout(() => setCountdown(c => c - 1), 1000);
      return () => clearTimeout(timer);
    }
  }, [countdown]);

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);
    try {
      await verifyEmail(email, code);
      setSuccess(t('auth.emailVerified', 'Email verified successfully! You can now sign in.'));
      if (flow) setVerified(true);
      else setTimeout(() => navigate('/login'), 2000);
    } catch (err: any) {
      setError(tooManyAttemptsMessage(err, t) || (flow ? t('wt51.verifyFailedGeneric') : err.response?.data?.detail) || t('auth.verificationFailed', 'Verification failed. Please try again.'));
    } finally {
      setLoading(false);
    }
  };

  const handleResend = async () => {
    setError('');
    setResendLoading(true);
    try {
      await resendCode(email);
      setSuccess(t('auth.codeResent', 'Verification code resent. Check your email.'));
      setCountdown(60);
    } catch (err: any) {
      setError(tooManyAttemptsMessage(err, t) || (flow ? t('wt51.resendFailedGeneric') : err.response?.data?.detail) || t('auth.resendFailed', 'Failed to resend code.'));
    } finally {
      setResendLoading(false);
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4">
      <SEO title={t('auth.verifyEmail', 'Verify Your Email')} />
      <div className="w-full max-w-md">
        <div className="bg-card rounded-2xl shadow-lg border border-border p-8">
          <h1 className="text-2xl font-bold text-foreground mb-1">
            {t('auth.verifyEmail', 'Verify Your Email')}
          </h1>
          <p className="text-sm text-muted-foreground mb-6">
            {t('auth.verifyEmailSubtitle', 'Enter the 6-digit code we sent to your email.')}
          </p>

          {error && (
            <div role="alert" className="bg-destructive/10 text-destructive text-sm rounded-lg p-3 mb-4">
              {error}
            </div>
          )}
          {success && (
            <div className="bg-green-500/10 text-green-700 dark:text-green-400 text-sm rounded-lg p-3 mb-4">
              {success}
            </div>
          )}
          {flow && verified && (
            <Button type="button" className="w-full mb-4" autoFocus onClick={() => navigate('/login')}>
              {t('wt51.verifyContinue')}
            </Button>
          )}

          <form onSubmit={handleVerify} className="space-y-4">
            <div>
              <Label htmlFor="email">{t('auth.email')}</Label>
              <Input
                id="email"
                type="email"
                value={email}
                onChange={e => setEmail(e.target.value)}
                required
                placeholder="you@example.com"
              />
            </div>
            <div>
              <Label htmlFor="code">{t('auth.verificationCode', 'Verification Code')}</Label>
              <Input
                id="code"
                type="text"
                inputMode="numeric"
                value={code}
                onChange={e => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                required
                placeholder="123456"
                maxLength={6}
                className="text-center text-2xl tracking-widest font-mono"
              />
            </div>
            <Button type="submit" className="w-full" disabled={loading || code.length !== 6}>
              {loading ? t('auth.verifying', 'Verifying...') : t('auth.verifyBtn', 'Verify Email')}
            </Button>
          </form>

          <div className="mt-4 text-center">
            <button
              onClick={handleResend}
              disabled={resendLoading || countdown > 0}
              className="text-sm text-primary hover:underline disabled:opacity-50 disabled:no-underline"
            >
              {countdown > 0
                ? `${t('auth.resendIn', 'Resend code in')} ${countdown}s`
                : resendLoading
                  ? t('auth.resending', 'Resending...')
                  : t('auth.resendCode', "Didn't get the code? Resend")}
            </button>
          </div>

          <p className="text-sm text-muted-foreground text-center mt-6">
            <Link to="/login" className="text-primary font-medium hover:underline">
              {t('auth.backToLogin', 'Back to Sign In')}
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
