import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

export default function ForgotPassword() {
  const { t } = useTranslation();
  const { forgotPassword } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [sent, setSent] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await forgotPassword(email);
      setSent(true);
    } catch (err: any) {
      setError(err.response?.data?.detail || t('auth.forgotPasswordFailed', 'Failed to send reset code.'));
    } finally {
      setLoading(false);
    }
  };

  if (sent) {
    return (
      <div className="min-h-[80vh] flex items-center justify-center px-4">
        <div className="w-full max-w-md">
          <div className="bg-card rounded-2xl shadow-lg border border-border p-8 text-center">
            <div className="text-4xl mb-4">&#9993;</div>
            <h1 className="text-2xl font-bold text-foreground mb-2">
              {t('auth.checkEmail', 'Check Your Email')}
            </h1>
            <p className="text-sm text-muted-foreground mb-6">
              {t('auth.resetCodeSent', 'We sent a password reset code to')} <strong>{email}</strong>
            </p>
            <Button onClick={() => navigate(`/reset-password?email=${encodeURIComponent(email)}`)} className="w-full">
              {t('auth.enterResetCode', 'Enter Reset Code')}
            </Button>
            <p className="text-sm text-muted-foreground mt-4">
              <Link to="/login" className="text-primary font-medium hover:underline">
                {t('auth.backToLogin', 'Back to Sign In')}
              </Link>
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="bg-card rounded-2xl shadow-lg border border-border p-8">
          <h1 className="text-2xl font-bold text-foreground mb-1">
            {t('auth.forgotPassword', 'Forgot Password?')}
          </h1>
          <p className="text-sm text-muted-foreground mb-6">
            {t('auth.forgotPasswordSubtitle', "Enter your email and we'll send you a reset code.")}
          </p>

          {error && (
            <div className="bg-destructive/10 text-destructive text-sm rounded-lg p-3 mb-4">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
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
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? t('auth.sending', 'Sending...') : t('auth.sendResetCode', 'Send Reset Code')}
            </Button>
          </form>

          <p className="text-sm text-muted-foreground text-center mt-6">
            {t('auth.rememberPassword', 'Remember your password?')}{' '}
            <Link to="/login" className="text-primary font-medium hover:underline">
              {t('auth.signIn')}
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
