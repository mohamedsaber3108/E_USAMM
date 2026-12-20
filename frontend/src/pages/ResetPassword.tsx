import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { tooManyAttemptsMessage } from '@/lib/rateLimit';
import SEO from '@/components/SEO';

export default function ResetPassword() {
  const { t } = useTranslation();
  const { resetPassword } = useAuth();
  const navigate = useNavigate();
  const { uid, token } = useParams<{ uid: string; token: string }>();
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);

  if (!uid || !token) {
    return (
      <div className="min-h-[80vh] flex items-center justify-center px-4">
      <SEO title={t('auth.resetPasswordTitle', 'Reset Password')} />
        <div className="w-full max-w-md">
          <div className="bg-card rounded-2xl shadow-lg border border-border p-8 text-center">
            <div className="text-4xl mb-4">&#9888;</div>
            <h1 className="text-2xl font-bold text-foreground mb-2">
              {t('auth.invalidResetLink', 'Invalid Reset Link')}
            </h1>
            <p className="text-sm text-muted-foreground mb-6">
              {t('auth.invalidResetLinkMsg', 'This password reset link is invalid or has expired. Please request a new one.')}
            </p>
            <Link to="/forgot-password">
              <Button className="w-full">{t('auth.requestNewLink', 'Request New Link')}</Button>
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (newPassword !== confirmPassword) {
      setError(t('auth.passwordsMismatch', 'Passwords do not match.'));
      return;
    }

    if (newPassword.length < 8) {
      setError(t('auth.passwordTooShort', 'Password must be at least 8 characters.'));
      return;
    }

    setLoading(true);
    try {
      await resetPassword(uid, token, newPassword);
      setSuccess(true);
      setTimeout(() => navigate('/login'), 3000);
    } catch (err: any) {
      const data = err.response?.data;
      const msg = tooManyAttemptsMessage(err, t) || data?.new_password1?.[0] || data?.non_field_errors?.[0] || data?.detail || t('auth.resetFailed', 'Password reset failed. The link may have expired.');
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  if (success) {
    return (
      <div className="min-h-[80vh] flex items-center justify-center px-4">
      <SEO title={t('auth.resetPasswordTitle', 'Reset Password')} />
        <div className="w-full max-w-md">
          <div className="bg-card rounded-2xl shadow-lg border border-border p-8 text-center">
            <div className="text-4xl mb-4">&#10003;</div>
            <h1 className="text-2xl font-bold text-foreground mb-2">
              {t('auth.passwordResetSuccess', 'Password Reset!')}
            </h1>
            <p className="text-sm text-muted-foreground mb-6">
              {t('auth.passwordResetSuccessMsg', 'Your password has been changed. Redirecting to login...')}
            </p>
            <Link to="/login">
              <Button className="w-full">{t('auth.signIn')}</Button>
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4">
      <SEO title={t('auth.resetPasswordTitle', 'Reset Password')} />
      <div className="w-full max-w-md">
        <div className="bg-card rounded-2xl shadow-lg border border-border p-8">
          <h1 className="text-2xl font-bold text-foreground mb-1">
            {t('auth.resetPasswordTitle', 'Reset Password')}
          </h1>
          <p className="text-sm text-muted-foreground mb-6">
            {t('auth.resetPasswordSubtitle', 'Choose a new password for your account.')}
          </p>

          {error && (
            <div role="alert" className="bg-destructive/10 text-destructive text-sm rounded-lg p-3 mb-4">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label htmlFor="newPassword">{t('auth.newPassword', 'New Password')}</Label>
              <Input
                id="newPassword"
                type="password"
                value={newPassword}
                onChange={e => setNewPassword(e.target.value)}
                required
                minLength={8}
                placeholder="••••••••"
              />
            </div>
            <div>
              <Label htmlFor="confirmPassword">{t('auth.confirmNewPassword', 'Confirm New Password')}</Label>
              <Input
                id="confirmPassword"
                type="password"
                value={confirmPassword}
                onChange={e => setConfirmPassword(e.target.value)}
                required
                placeholder="••••••••"
              />
            </div>
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? t('auth.resetting', 'Resetting...') : t('auth.resetPasswordBtn', 'Reset Password')}
            </Button>
          </form>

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
