import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { tooManyAttemptsMessage } from '@/lib/rateLimit';
import SEO from '@/components/SEO';

export default function MFAVerify() {
  const { t } = useTranslation();
  const { verifyMFA, mfaChallenge, clearMFA } = useAuth();
  const navigate = useNavigate();
  const [code, setCode] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  if (!mfaChallenge) {
    return (
      <div className="min-h-[80vh] flex items-center justify-center px-4">
      <SEO title={t('auth.mfaTitle', 'Two-Factor Authentication')} />
        <div className="w-full max-w-md text-center">
          <p className="text-muted-foreground mb-4">
            {t('auth.noMfaSession', 'No MFA session active. Please sign in first.')}
          </p>
          <Link to="/login">
            <Button>{t('auth.signIn')}</Button>
          </Link>
        </div>
      </div>
    );
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await verifyMFA(code);
      navigate('/');
    } catch (err: any) {
      setError(tooManyAttemptsMessage(err, t) || err.response?.data?.detail || t('auth.mfaFailed', 'Invalid code. Please try again.'));
    } finally {
      setLoading(false);
    }
  };

  const isSMS = mfaChallenge.challenge_name === 'SMS_MFA';

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4">
      <SEO title={t('auth.mfaTitle', 'Two-Factor Authentication')} />
      <div className="w-full max-w-md">
        <div className="bg-card rounded-2xl shadow-lg border border-border p-8">
          <h1 className="text-2xl font-bold text-foreground mb-1">
            {t('auth.mfaTitle', 'Two-Factor Authentication')}
          </h1>
          <p className="text-sm text-muted-foreground mb-6">
            {isSMS
              ? t('auth.mfaSmsSubtitle', 'Enter the code sent to your phone via SMS.')
              : t('auth.mfaAppSubtitle', 'Enter the code from your authenticator app.')}
          </p>

          {error && (
            <div role="alert" className="bg-destructive/10 text-destructive text-sm rounded-lg p-3 mb-4">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label htmlFor="mfaCode">
                {t('auth.mfaCode', 'Authentication Code')}
              </Label>
              <Input
                id="mfaCode"
                type="text"
                inputMode="numeric"
                value={code}
                onChange={e => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                required
                placeholder="123456"
                maxLength={6}
                autoFocus
                className="text-center text-2xl tracking-widest font-mono"
              />
            </div>
            <Button type="submit" className="w-full" disabled={loading || code.length !== 6}>
              {loading ? t('auth.verifying', 'Verifying...') : t('auth.verifyBtn', 'Verify')}
            </Button>
          </form>

          <p className="text-sm text-muted-foreground text-center mt-6">
            <button
              onClick={() => { clearMFA(); navigate('/login'); }}
              className="text-primary font-medium hover:underline"
            >
              {t('auth.cancelLogin', 'Cancel and sign in again')}
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
