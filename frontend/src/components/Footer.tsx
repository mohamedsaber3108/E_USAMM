import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useTheme } from '@/contexts/ThemeContext';
import { useCookieConsent } from '@/contexts/CookieConsentContext';

export function Footer() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const { openPreferences } = useCookieConsent();

  return (
    <footer className="bg-card/50 border-t border-border/60">
      <div className="container mx-auto px-6 md:px-8 py-14 md:py-18">
        <div className="grid grid-cols-2 md:grid-cols-12 gap-10 md:gap-8">
          {/* Brand */}
          <div className="col-span-2 md:col-span-4">
            <Link to="/" className="inline-block">
              <img
                src={theme === 'dark' ? '/logo-dark.svg' : '/logo-light.svg'}
                alt="USAM"
                className="h-8 w-auto"
              />
            </Link>
            <p className="text-sm text-muted-foreground mt-4 leading-relaxed max-w-[280px]">
              {t('footer.description')}
            </p>
            <div className="flex items-center gap-3 mt-5">
              <span className="inline-flex items-center gap-1.5 text-xs text-muted-foreground bg-muted/50 px-2.5 py-1 rounded-md">
                <svg className="w-3 h-3 text-emerald-500" fill="currentColor" viewBox="0 0 8 8"><circle cx="4" cy="4" r="3" /></svg>
                {t('footer.operational')}
              </span>
            </div>
          </div>

          {/* Platform */}
          <div className="md:col-span-2">
            <h4 className="text-xs font-semibold text-foreground uppercase tracking-wider mb-4">{t('footer.platform')}</h4>
            <ul className="space-y-3">
              <li><Link to="/features" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('nav.features', 'Explore')}</Link></li>
              <li><Link to="/courses" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('nav.courses')}</Link></li>
              <li><Link to="/challenges" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('nav.challenges', 'Challenges')}</Link></li>
              <li><Link to="/knowledge" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('nav.knowledge', 'Knowledge Library')}</Link></li>
              <li><Link to="/learning-paths" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('nav.learningPaths', 'Learning Paths')}</Link></li>
              <li><Link to="/ai-coach" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('nav.masar')}</Link></li>
            </ul>
          </div>

          {/* Learn */}
          <div className="md:col-span-2">
            <h4 className="text-xs font-semibold text-foreground uppercase tracking-wider mb-4">{t('footer.learn')}</h4>
            <ul className="space-y-3">
              <li><Link to="/courses?difficulty=beginner" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('courses.beginner')}</Link></li>
              <li><Link to="/courses?difficulty=intermediate" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('courses.intermediate')}</Link></li>
              <li><Link to="/courses?difficulty=advanced" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('courses.advanced')}</Link></li>
            </ul>
          </div>

          {/* Account */}
          <div className="md:col-span-2">
            <h4 className="text-xs font-semibold text-foreground uppercase tracking-wider mb-4">{t('footer.account')}</h4>
            <ul className="space-y-3">
              <li><Link to="/login" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('nav.signIn')}</Link></li>
              <li><Link to="/register" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('nav.getStarted')}</Link></li>
              <li><Link to="/my-learning" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('nav.myLearning')}</Link></li>
              <li><Link to="/privacy-center" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('privacyCenter.title', 'Privacy Center')}</Link></li>
            </ul>
          </div>

          {/* Company */}
          <div className="md:col-span-2">
            <h4 className="text-xs font-semibold text-foreground uppercase tracking-wider mb-4">{t('footer.company')}</h4>
            <ul className="space-y-3">
              <li><Link to="/about" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('nav.about')}</Link></li>
              <li><Link to="/contact" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('nav.contact')}</Link></li>
            </ul>
          </div>

          {/* Legal */}
          <div className="md:col-span-2">
            <h4 className="text-xs font-semibold text-foreground uppercase tracking-wider mb-4">{t('footer.legal', 'Legal')}</h4>
            <ul className="space-y-3">
              <li><Link to="/legal" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('legal.title', 'Legal Center')}</Link></li>
              <li><Link to="/legal/privacy" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('legalConsent.privacy', 'Privacy Policy')}</Link></li>
              <li><Link to="/legal/terms" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('legalConsent.terms', 'Terms of Service')}</Link></li>
              <li><Link to="/legal/refund" className="text-sm text-muted-foreground hover:text-foreground transition-colors">{t('footer.refunds', 'Refund Policy')}</Link></li>
              <li>
                <button
                  type="button"
                  onClick={openPreferences}
                  className="text-sm text-muted-foreground hover:text-foreground transition-colors"
                >
                  {t('cookies.cookieSettings', 'Cookie Settings')}
                </button>
              </li>
            </ul>
          </div>
        </div>

        {/* Bottom */}
        <div className="mt-14 pt-7 border-t border-border/50 flex flex-col sm:flex-row items-center justify-between gap-3">
          <p className="text-xs text-muted-foreground/70">
            &copy; {new Date().getFullYear()} USAM. {t('footer.rights')}
          </p>
          <p className="text-xs text-muted-foreground/50">
            {t('footer.tagline')}
          </p>
        </div>
      </div>
    </footer>
  );
}
