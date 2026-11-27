import { useState } from 'react';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { CheckCircle2 } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useTheme } from '@/contexts/ThemeContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { InlineSpinner } from '@/components/LoadingSpinner';
import SocialLoginButtons from '@/components/auth/SocialLoginButtons';
import { MasarCharacterFull } from '@/components/MasarCharacterFull';
import { safeRedirect } from '@/lib/safeRedirect';
import { tooManyAttemptsMessage } from '@/lib/rateLimit';

// Animation variants
const containerVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      duration: 0.25,
      staggerChildren: 0.05,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 10 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.2 } },
};

const errorVariants = {
  hidden: { opacity: 0, x: -10, height: 0 },
  visible: {
    opacity: 1,
    x: 0,
    height: 'auto',
    transition: { duration: 0.2 },
  },
  exit: {
    opacity: 0,
    x: 10,
    height: 0,
    transition: { duration: 0.15 },
  },
};

export default function Login() {
  const { t, i18n } = useTranslation();
  const { theme } = useTheme();
  const { login } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  // Validate the return destination so a crafted ?redirect= can never bounce
  // the user to an external origin (open-redirect protection). Deep links from
  // the USAM Master site (e.g. /practice, /ai-coach) pass through unchanged.
  const redirect = safeRedirect(searchParams.get('redirect'), '/');

  const toggleLanguage = () => {
    i18n.changeLanguage(i18n.language === 'ar' ? 'en' : 'ar');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await login(email, password);
      navigate(redirect);
    } catch (err: any) {
      setError(tooManyAttemptsMessage(err, t) || err.response?.data?.detail || err.response?.data?.non_field_errors?.[0] || t('auth.loginFailed'));
    } finally {
      setLoading(false);
    }
  };

  const brandPoints = [t('auth.brandPoint1'), t('auth.brandPoint2'), t('auth.brandPoint3')];

  return (
    <div className="min-h-[calc(100vh-64px)] grid lg:grid-cols-2">
      {/* Branded panel — hidden on small screens */}
      <div className="relative hidden lg:flex flex-col justify-between overflow-hidden bg-gradient-to-br from-primary/90 to-teal-700 text-white p-12">
        <div className="pointer-events-none absolute inset-0 opacity-20">
          <div className="absolute -top-20 -end-20 h-80 w-80 rounded-full bg-white/20 blur-3xl" />
          <div className="absolute bottom-0 start-0 h-72 w-72 rounded-full bg-white/10 blur-3xl" />
        </div>
        <Link to="/" className="relative z-10 inline-flex items-center gap-2 text-2xl font-bold tracking-tight">
          <img src={theme === 'dark' ? '/logo-dark.svg' : '/logo-light.svg'} alt="USAM" className="h-9 w-auto brightness-0 invert" />
        </Link>
        <div className="relative z-10">
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5 }}
            className="mb-6"
          >
            <MasarCharacterFull size={140} expression="waving" pose="waving" animated />
          </motion.div>
          <h2 className="text-3xl font-bold leading-tight max-w-sm">{t('auth.brandTagline')}</h2>
          <ul className="mt-6 space-y-3">
            {brandPoints.map((point) => (
              <li key={point} className="flex items-center gap-3 text-white/90">
                <CheckCircle2 className="h-5 w-5 shrink-0" aria-hidden="true" />
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>
        <div className="relative z-10 text-sm text-white/70">© {new Date().getFullYear()} USAM</div>
      </div>

      {/* Form panel */}
      <div className="flex items-center justify-center px-4 py-10 relative">
        {/* On-page language toggle */}
        <button
          onClick={toggleLanguage}
          className="absolute top-4 end-4 rounded-lg border border-border px-3 py-1.5 text-xs font-bold text-muted-foreground hover:text-foreground hover:bg-accent/50 transition-colors focus-ring"
          aria-label={i18n.language === 'ar' ? 'Switch to English' : 'التبديل إلى العربية'}
        >
          {i18n.language === 'ar' ? 'EN' : 'ع'}
        </button>

        <motion.div
          className="w-full max-w-md"
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          <motion.div
            className="bg-card rounded-2xl shadow-lg border border-border p-8"
            variants={itemVariants}
          >
          <motion.h1
            className="text-2xl font-bold text-foreground mb-1"
            variants={itemVariants}
          >
            {t('auth.welcomeBack')}
          </motion.h1>
          <motion.p
            className="text-sm text-muted-foreground mb-6"
            variants={itemVariants}
          >
            {t('auth.signInSubtitle')}
          </motion.p>

          <AnimatePresence mode="wait">
            {error && (
              <motion.div
                key="error"
                variants={errorVariants}
                initial="hidden"
                animate="visible"
                exit="exit"
                className="overflow-hidden"
              >
                <div role="alert" className="bg-destructive/10 text-destructive text-sm rounded-lg p-3 mb-4 flex items-center gap-2">
                  <motion.span
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ delay: 0.1, type: 'spring', stiffness: 500 }}
                  >
                    ⚠️
                  </motion.span>
                  {error}
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          <form onSubmit={handleSubmit} className="space-y-4">
            <motion.div variants={itemVariants}>
              <Label htmlFor="email">{t('auth.email')}</Label>
              <Input
                id="email"
                type="email"
                value={email}
                onChange={e => setEmail(e.target.value)}
                required
                placeholder="you@example.com"
                className="transition-all duration-200 focus:ring-2 focus:ring-primary/20"
              />
            </motion.div>
            <motion.div variants={itemVariants}>
              <div className="flex items-center justify-between">
                <Label htmlFor="password">{t('auth.password')}</Label>
                <Link
                  to="/forgot-password"
                  className="text-xs text-primary hover:underline"
                >
                  {t('auth.forgotPassword', 'Forgot password?')}
                </Link>
              </div>
              <Input
                id="password"
                type="password"
                value={password}
                onChange={e => setPassword(e.target.value)}
                required
                placeholder="••••••••"
                className="transition-all duration-200 focus:ring-2 focus:ring-primary/20"
              />
            </motion.div>
            <motion.div variants={itemVariants}>
              <Button
                type="submit"
                className="w-full relative"
                disabled={loading}
              >
                <AnimatePresence mode="wait">
                  {loading ? (
                    <motion.div
                      key="loading"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      className="flex items-center justify-center gap-2"
                    >
                      <InlineSpinner size={18} />
                      {t('auth.signingIn')}
                    </motion.div>
                  ) : (
                    <motion.span
                      key="idle"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                    >
                      {t('auth.loginBtn')}
                    </motion.span>
                  )}
                </AnimatePresence>
              </Button>
            </motion.div>
          </form>

          <motion.div variants={itemVariants} className="mt-6">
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
          </motion.div>

          <motion.p
            className="text-sm text-muted-foreground text-center mt-6"
            variants={itemVariants}
          >
            {t('auth.noAccount')}{' '}
            <Link
              to="/register"
              className="text-primary font-medium hover:underline transition-colors"
            >
              {t('auth.signUp')}
            </Link>
          </motion.p>
          </motion.div>
        </motion.div>
      </div>
    </div>
  );
}