import { useState } from 'react';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import SocialLoginButtons from '@/components/auth/SocialLoginButtons';
import { safeRedirect } from '@/lib/safeRedirect';

export default function Register() {
  const { t } = useTranslation();
  const { register } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const redirect = safeRedirect(searchParams.get('redirect'), '/');
  const [form, setForm] = useState({ first_name: '', last_name: '', email: '', password1: '', password2: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const update = (field: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm(f => ({ ...f, [field]: e.target.value }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (form.password1 !== form.password2) { setError(t('auth.passwordsMismatch')); return; }
    setLoading(true);
    try {
      await register(form);
      navigate(redirect);
    } catch (err: any) {
      const data = err.response?.data;
      const msg = data?.email?.[0] || data?.password1?.[0] || data?.non_field_errors?.[0] || t('auth.registrationFailed');
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="bg-card rounded-2xl shadow-lg border border-border p-8">
          <h1 className="text-2xl font-bold text-foreground mb-1">{t('auth.createAccount')}</h1>
          <p className="text-sm text-muted-foreground mb-6">{t('auth.startJourney')}</p>

          {error && <div className="bg-destructive/10 text-destructive text-sm rounded-lg p-3 mb-4">{error}</div>}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label htmlFor="first_name">{t('auth.firstName')}</Label>
                <Input id="first_name" value={form.first_name} onChange={update('first_name')} required />
              </div>
              <div>
                <Label htmlFor="last_name">{t('auth.lastName')}</Label>
                <Input id="last_name" value={form.last_name} onChange={update('last_name')} required />
              </div>
            </div>
            <div>
              <Label htmlFor="email">{t('auth.email')}</Label>
              <Input id="email" type="email" value={form.email} onChange={update('email')} required />
            </div>
            <div>
              <Label htmlFor="password1">{t('auth.password')}</Label>
              <Input id="password1" type="password" value={form.password1} onChange={update('password1')} required minLength={8} />
            </div>
            <div>
              <Label htmlFor="password2">{t('auth.confirmPassword')}</Label>
              <Input id="password2" type="password" value={form.password2} onChange={update('password2')} required />
            </div>
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? t('auth.creating') : t('auth.registerBtn')}
            </Button>
          </form>

          <div className="mt-6">
            <div className="relative mb-6">
              <div className="absolute inset-0 flex items-center">
                <span className="w-full border-t border-border" />
              </div>
              <div className="relative flex justify-center text-xs uppercase">
                <span className="bg-card px-2 text-muted-foreground">
                  {t('auth.orContinueWith', 'Or continue with')}
                </span>
              </div>
            </div>
            <SocialLoginButtons />
          </div>

          <p className="text-sm text-muted-foreground text-center mt-6">
            {t('auth.hasAccount')} <Link to="/login" className="text-primary font-medium hover:underline">{t('auth.signIn')}</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
