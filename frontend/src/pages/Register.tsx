import { useState } from 'react';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import SocialLoginButtons from '@/components/auth/SocialLoginButtons';
import { safeRedirect } from '@/lib/safeRedirect';
import { legalApi } from '@/api';
import SEO from '@/components/SEO';
import { isAuthFlowOn } from '@/lib/wtAuthFlow';

export default function Register() {
  const { t } = useTranslation();
  const { register } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const redirect = safeRedirect(searchParams.get('redirect'), '/');
  // Separated legal consent — Terms is mandatory (blocks submit); marketing is
  // optional and unchecked by default (no "agree to everything" checkbox).
  const [agreeTerms, setAgreeTerms] = useState(false);
  const [marketingOptIn, setMarketingOptIn] = useState(false);
  // 18+ only (owner ruling 2026-12-06): required, no birth date asked.
  const [ageConfirmed, setAgeConfirmed] = useState(false);
  const [form, setForm] = useState({ first_name: '', last_name: '', email: '', password1: '', password2: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const update = (field: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm(f => ({ ...f, [field]: e.target.value }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (form.password1 !== form.password2) { setError(t('auth.passwordsMismatch')); return; }
    if (!ageConfirmed) { setError(t('legalConsent.mustBe18')); return; }
    if (!agreeTerms) { setError(t('legalConsent.mustAgree')); return; }
    setLoading(true);
    try {
      await register({ ...form, age_confirmed: true });
      // Record legal acceptance + marketing consent (best-effort; never blocks signup).
      try {
        const res = await legalApi.getCurrentPolicies();
        const terms = res.data.policies.find((p) => p.policy_type === 'terms');
        if (terms) await legalApi.acceptPolicy(terms.id, 'signup');
        await legalApi.updateConsent('marketing_email', marketingOptIn);
      } catch { /* non-blocking */ }
      if (isAuthFlowOn() && !searchParams.get('redirect')) {
        // WT-51: first sign-up lands on the guided start. Mark first login done so the
        // welcome overlay does not open on top of it (best-effort, same call the overlay makes).
        try {
          const { default: client } = await import('@/api/client'); // lazy: flag off never loads it here
          await client.patch('/auth/user/', { profile: { is_first_login: false, onboarding_path_choice: 'masar_guided' } });
        } catch { /* non-blocking */ }
        navigate('/onboarding');
      } else {
        navigate(redirect);
      }
    } catch (err: any) {
      const data = err.response?.data;
      // WT-51: never echo the server's email message (it can say the email is taken).
      const emailMsg = isAuthFlowOn() && data?.email?.[0] ? t('wt51.registerEmailGeneric') : data?.email?.[0];
      const msg = (data?.age_confirmed ? t('legalConsent.mustBe18') : '') || emailMsg || data?.password1?.[0] || data?.non_field_errors?.[0] || t('auth.registrationFailed');
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4">
      <SEO title={t('seo5.registerTitle')} />
      <div className="w-full max-w-md">
        <div className="bg-card rounded-2xl shadow-lg border border-border p-8">
          <h1 className="text-2xl font-bold text-foreground mb-1">{t('auth.createAccount')}</h1>
          <p className="text-sm text-muted-foreground mb-6">{t('auth.startJourney')}</p>

          {error && <div role="alert" className="bg-destructive/10 text-destructive text-sm rounded-lg p-3 mb-4">{error}</div>}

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
            {/* Separated legal consent — no single "agree to everything" box */}
            <div className="space-y-3 pt-1">
              <label className="flex items-start gap-2.5 text-sm text-muted-foreground cursor-pointer">
                <input
                  type="checkbox"
                  id="age_confirmed"
                  checked={ageConfirmed}
                  onChange={(e) => setAgeConfirmed(e.target.checked)}
                  required
                  className="mt-0.5 h-4 w-4 rounded border-border text-primary focus:ring-2 focus:ring-primary/40"
                />
                <span>{t('legalConsent.ageConfirm')}</span>
              </label>

              <label className="flex items-start gap-2.5 text-sm text-muted-foreground cursor-pointer">
                <input
                  type="checkbox"
                  checked={agreeTerms}
                  onChange={(e) => setAgreeTerms(e.target.checked)}
                  required
                  className="mt-0.5 h-4 w-4 rounded border-border text-primary focus:ring-2 focus:ring-primary/40"
                />
                <span>
                  {t('legalConsent.termsPrefix')}{' '}
                  <Link to="/legal/terms" target="_blank" className="text-primary hover:underline">{t('legalConsent.terms')}</Link>
                  {' '}{t('legalConsent.and')}{' '}
                  <Link to="/legal/privacy" target="_blank" className="text-primary hover:underline">{t('legalConsent.privacy')}</Link>.
                </span>
              </label>

              <label className="flex items-start gap-2.5 text-sm text-muted-foreground cursor-pointer">
                <input
                  type="checkbox"
                  checked={marketingOptIn}
                  onChange={(e) => setMarketingOptIn(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-border text-primary focus:ring-2 focus:ring-primary/40"
                />
                <span>{t('legalConsent.marketing')}</span>
              </label>
            </div>

            <Button type="submit" className="w-full" disabled={loading || !agreeTerms || !ageConfirmed}>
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
            <SocialLoginButtons ageConfirmed={ageConfirmed} />
          </div>

          <p className="text-sm text-muted-foreground text-center mt-6">
            {t('auth.hasAccount')} <Link to="/login" className="text-primary font-medium hover:underline">{t('auth.signIn')}</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
