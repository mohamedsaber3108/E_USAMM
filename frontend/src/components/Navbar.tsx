import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { useTheme } from '@/contexts/ThemeContext';
import { useTranslation } from 'react-i18next';
import { useState, useEffect, Fragment } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { Button } from '@/components/ui/button';
import { Sun, Moon, Home, Info, Layers, HelpCircle, Mail, LayoutDashboard, BookOpen, Compass, Package, Gamepad2, Trophy, Dumbbell, Sparkles, Milestone, GraduationCap, Award, Tag } from 'lucide-react';
import { useProgramsEnabled } from '@/hooks/useProgramsEnabled';
import { useLeaguesEnabled } from '@/hooks/useLeague';
import { useSkillTreeEnabled } from '@/hooks/useSkillTree';
import { Network } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { MasarIconCompact } from '@/components/MasarIcon';
import GlobalSearch from '@/components/GlobalSearch';
import { SolutionsMenu } from '@/components/SolutionsMenu';
import CurrencySelector from '@/components/CurrencySelector';
import UsamLogo from "@/components/brand/UsamLogo";

export function Navbar() {
  const { user, isAuthenticated, isLoading, logout } = useAuth();
  const queryClient = useQueryClient();
  const { theme, toggleTheme } = useTheme();
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const programsEnabled = useProgramsEnabled();
  const leaguesEnabled = useLeaguesEnabled(isAuthenticated);
  const skillTreeEnabled = useSkillTreeEnabled(isAuthenticated);

  const toggleLanguage = () => {
    const newLang = i18n.language === 'ar' ? 'en' : 'ar';
    i18n.changeLanguage(newLang);
    queryClient.invalidateQueries();
  };
  const [menuOpen, setMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 8);
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  useEffect(() => {
    const handleResize = () => {
      if (window.innerWidth > 768) setMenuOpen(false);
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  useEffect(() => {
    document.body.style.overflow = menuOpen ? 'hidden' : 'unset';
    return () => { document.body.style.overflow = 'unset'; };
  }, [menuOpen]);

  useEffect(() => { setMenuOpen(false); }, [location.pathname]);

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  const handleNavClick = (e: React.MouseEvent, link: { to: string; requiresAuth?: boolean }) => {
    if (link.requiresAuth && !isAuthenticated) {
      e.preventDefault();
      navigate(`/login?redirect=${link.to}`);
    }
  };

  // Navigation links based on authentication state
  const publicLinks = [
    { to: '/', label: t('nav.home'), show: true, icon: Home },
    { to: '/features', label: t('nav.features'), show: true, icon: Sparkles },
    { to: '/categories', label: t('nav.categories'), show: true, icon: Layers },
    { to: '/bundles', label: t('nav.bundles'), show: true, icon: Package },
    { to: '/pricing', label: t('nav.pricing'), show: true, icon: Tag },
    { to: '/simulations', label: t('nav.simulations'), show: true, icon: Gamepad2, requiresAuth: true },
    { to: '/about', label: t('nav.about'), show: true, icon: Info },
    { to: '/faq', label: t('nav.faq'), show: true, icon: HelpCircle },
    { to: '/contact', label: t('nav.contact'), show: true, icon: Mail },
  ];

  const authenticatedLinks = [
    { to: '/dashboard', label: t('nav.dashboard'), show: true, icon: LayoutDashboard },
    { to: '/my-learning', label: t('nav.myLearning'), show: true, icon: BookOpen },
    { to: '/my-path', label: t('nav.myPath'), show: true, icon: Milestone },
    { to: '/simulations', label: t('nav.simulations'), show: true, icon: Gamepad2 },
    { to: '/practice', label: t('nav.practice'), show: true, icon: Dumbbell },
    { to: '/categories', label: t('nav.categories'), show: true, icon: Layers },
    { to: '/bundles', label: t('nav.bundles'), show: true, icon: Package },
    { to: '/ai-coach', label: t('nav.masar'), show: true, icon: Compass },
    { to: '/leaderboard', label: t('nav.leaderboard', 'Leaderboard'), show: true, icon: Trophy },
  ];

  const baseLinks = isAuthenticated ? authenticatedLinks : publicLinks;
  // The programs link shows only when the API answers (flag on). A 404 hides it.
  const programsLink = { to: '/programs', label: t('programs.nav'), show: true, icon: GraduationCap };
  const withPrograms = programsEnabled
    ? baseLinks.flatMap(l => (l.to === '/bundles' ? [l, programsLink] : [l]))
    : baseLinks;
  // The leagues link shows only when the API answers (LEAGUES_ENABLED on). A 404 hides it.
  const leaguesLink = { to: '/leagues', label: t('leagues.nav'), show: true, icon: Trophy };
  const withLeagues = leaguesEnabled
    ? withPrograms.flatMap(l => (l.to === '/leaderboard' ? [l, leaguesLink] : [l]))
    : withPrograms;
  // The skill tree link shows only for signed-in learners when the API answers (flag on).
  const skillTreeLink = { to: '/skill-tree', label: t('skillTree.nav'), show: true, icon: Network };
  const navLinks = skillTreeEnabled
    ? withLeagues.flatMap(l => (l.to === '/leaderboard' ? [l, skillTreeLink] : [l]))
    : withLeagues;

  const isActive = (path: string) => location.pathname === path;

  return (
    <nav
      role="navigation"
      aria-label="Main navigation"
      className={`sticky top-0 z-[60] transition-all duration-300 ${
        scrolled
          ? 'bg-background/85 backdrop-blur-xl border-b border-border/80 shadow-sm shadow-black/[0.03]'
          : 'bg-transparent backdrop-blur-sm border-b border-transparent'
      }`}
    >
      <div className="container mx-auto px-6 md:px-8 h-16 flex items-center justify-between">
        {/* Logo - Theme Adaptive */}
        <Link
          to="/"
          className="flex items-center gap-2 me-2 text-xl font-bold tracking-tight text-foreground hover:text-primary transition-colors duration-200"
          aria-label={t('nav.home')}
        >
          <UsamLogo height={32} />
        </Link>

        {/* Desktop nav - Enhanced Animations */}
        <div className="hidden md:flex items-center gap-0.5" role="menubar">
          {navLinks.map(link => (
            <Fragment key={link.to}>
            <div>
              <Link
                to={link.to}
                role="menuitem"
                aria-current={isActive(link.to) ? 'page' : undefined}
                onClick={(e) => handleNavClick(e, link)}
                className={`relative text-sm font-medium px-3.5 py-2 rounded-lg transition-all duration-200 flex items-center gap-1.5 ${
                  isActive(link.to)
                    ? 'text-primary bg-primary/[0.08]'
                    : 'text-muted-foreground hover:text-foreground'
                }`}
              >
                {link.icon && (
                  <motion.div
                    whileHover={{ scale: 1.15, rotate: 5 }}
                    transition={{ type: 'spring', stiffness: 400, damping: 15 }}
                  >
                    {link.to === '/ai-coach' ? (
                      <MasarIconCompact size={16} className="text-current" />
                    ) : (
                      <link.icon className="w-4 h-4" />
                    )}
                  </motion.div>
                )}
                <span className="relative">
                  {link.label}
                  {!isActive(link.to) && (
                    <motion.span
                      className="absolute -bottom-1 left-0 right-0 h-[2px] bg-primary origin-left"
                      initial={{ scaleX: 0 }}
                      whileHover={{ scaleX: 1 }}
                      transition={{ duration: 0.2 }}
                    />
                  )}
                </span>
              </Link>
            </div>
            {/* Solutions dropdown sits right after the first nav item, for
                both logged-out and logged-in users. */}
            {link.to === navLinks[0].to && <SolutionsMenu />}
            </Fragment>
          ))}
        </div>

        {/* Desktop right section */}
        <div className="hidden md:flex items-center gap-1.5">
          <GlobalSearch />
          <CurrencySelector />
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleLanguage}
            aria-label={i18n.language === 'ar' ? 'Switch to English' : 'Switch to Arabic'}
            className="text-muted-foreground hover:text-foreground text-xs font-bold h-8 w-8 rounded-lg"
          >
            {i18n.language === 'ar' ? 'EN' : 'ع'}
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleTheme}
            aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            className="text-muted-foreground hover:text-foreground h-8 w-8 rounded-lg"
          >
            {theme === 'dark' ? (
              <Sun className="h-[15px] w-[15px]" aria-hidden="true" />
            ) : (
              <Moon className="h-[15px] w-[15px]" aria-hidden="true" />
            )}
          </Button>

          <div className="w-px h-5 bg-border/60 mx-2" />

          {isLoading ? (
            <div className="w-20 h-8" />
          ) : isAuthenticated ? (
            <div className="flex items-center gap-3">
              <Link
                to="/pricing"
                aria-label={t('nav.pricing')}
                title={t('nav.pricing')}
                className="text-muted-foreground hover:text-foreground transition-colors"
              >
                <Tag className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                to="/certificates"
                aria-label={t('nav.certificates')}
                title={t('nav.certificates')}
                className="text-muted-foreground hover:text-foreground transition-colors"
              >
                <Award className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                to="/profile"
                className="text-sm text-muted-foreground hover:text-foreground font-medium transition-colors"
              >
                {user?.first_name || user?.email}
              </Link>
              <Button variant="outline" size="sm" onClick={handleLogout} className="h-8 text-xs rounded-lg border-border/60">
                {t("nav.logout")}
              </Button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Button variant="ghost" size="sm" onClick={() => navigate('/login')} className="h-8 text-xs font-medium rounded-lg">
                {t("nav.signIn")}
              </Button>
              <Button size="sm" onClick={() => navigate('/register')} className="h-8 text-xs font-medium rounded-lg shadow-sm">
                {t("nav.getStarted")}
              </Button>
            </div>
          )}
        </div>

        {/* Mobile controls */}
        <div className="md:hidden flex items-center gap-1">
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleLanguage}
            className="text-muted-foreground hover:text-foreground text-xs font-bold h-8 w-8 rounded-lg"
          >
            {i18n.language === 'ar' ? 'EN' : 'ع'}
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleTheme}
            aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            className="text-muted-foreground hover:text-foreground h-8 w-8 rounded-lg"
          >
            {theme === 'dark' ? <Sun className="h-[15px] w-[15px]" /> : <Moon className="h-[15px] w-[15px]" />}
          </Button>
          <button
            className="p-2 text-foreground rounded-lg hover:bg-accent/50 transition-colors ms-0.5"
            onClick={() => setMenuOpen(!menuOpen)}
            aria-label="Toggle menu"
            aria-expanded={menuOpen}
            aria-controls="mobile-menu"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
              {menuOpen ? (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              ) : (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 6h16M4 12h16M4 18h16" />
              )}
            </svg>
          </button>
        </div>
      </div>

      {/* Mobile menu */}
      <AnimatePresence>
        {menuOpen && (
          <motion.div
            id="mobile-menu"
            role="menu"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
            className="md:hidden overflow-hidden bg-background/95 backdrop-blur-xl border-t border-border/60"
          >
            <div className="px-6 py-5 space-y-1">
              {!isAuthenticated && (
                <div className="pb-3 mb-3 border-b border-border/60">
                  <p className="px-4 pb-1.5 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                    {t('nav.solutions')}
                  </p>
                  {[
                    { to: '/solutions/individuals', label: t('nav.forIndividuals') },
                    { to: '/solutions/business', label: t('nav.forBusiness') },
                    { to: '/solutions/government', label: t('nav.forGovernment') },
                  ].map((s) => (
                    <Link
                      key={s.to}
                      to={s.to}
                      role="menuitem"
                      className="block py-2.5 px-4 rounded-xl text-sm font-medium text-foreground hover:text-primary hover:bg-accent/40 transition-colors"
                      onClick={() => setMenuOpen(false)}
                    >
                      {s.label}
                    </Link>
                  ))}
                </div>
              )}
              {navLinks.map((link, index) => (
                <motion.div
                  key={link.to}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.05, duration: 0.2 }}
                >
                  <Link
                    to={link.to}
                    role="menuitem"
                    className={`flex items-center gap-2 py-3 px-4 rounded-xl text-sm font-medium transition-all duration-200 ${
                      isActive(link.to)
                        ? 'text-primary bg-primary/[0.08]'
                        : 'text-foreground hover:text-primary hover:bg-accent/40'
                    }`}
                    onClick={(e) => {
                      handleNavClick(e, link);
                      setMenuOpen(false);
                    }}
                  >
                    {link.icon && (
                      link.to === '/ai-coach' ? (
                        <MasarIconCompact size={16} className="text-current" />
                      ) : (
                        <link.icon className="w-4 h-4" />
                      )
                    )}
                    {link.label}
                  </Link>
                </motion.div>
              ))}

              <div className="pt-4 mt-4 border-t border-border/60 space-y-1">
                {isAuthenticated ? (
                  <>
                    <Link
                      to="/profile"
                      role="menuitem"
                      className="block py-3 px-4 rounded-xl text-sm font-medium text-foreground hover:text-primary hover:bg-accent/40 transition-colors"
                      onClick={() => setMenuOpen(false)}
                    >
                      {t('nav.profile')}
                    </Link>
                    <Link
                      to="/certificates"
                      role="menuitem"
                      className="block py-3 px-4 rounded-xl text-sm font-medium text-foreground hover:text-primary hover:bg-accent/40 transition-colors"
                      onClick={() => setMenuOpen(false)}
                    >
                      {t('nav.certificates')}
                    </Link>
                    <Link
                      to="/pricing"
                      role="menuitem"
                      className="block py-3 px-4 rounded-xl text-sm font-medium text-foreground hover:text-primary hover:bg-accent/40 transition-colors"
                      onClick={() => setMenuOpen(false)}
                    >
                      {t('nav.pricing')}
                    </Link>
                    <button
                      role="menuitem"
                      className="block w-full text-start py-3 px-4 rounded-xl text-sm font-medium text-destructive hover:bg-destructive/8 transition-colors"
                      onClick={() => { handleLogout(); setMenuOpen(false); }}
                    >
                      {t('nav.logout')}
                    </button>
                  </>
                ) : (
                  <>
                    <Link
                      to="/login"
                      role="menuitem"
                      className="block py-3 px-4 rounded-xl text-sm font-medium text-foreground hover:text-primary hover:bg-accent/40 transition-colors"
                      onClick={() => setMenuOpen(false)}
                    >
                      {t('nav.login')}
                    </Link>
                    <Link
                      to="/register"
                      role="menuitem"
                      className="block py-3 px-4 rounded-xl text-sm font-semibold text-primary-foreground bg-primary hover:bg-primary/90 transition-colors text-center mt-2"
                      onClick={() => setMenuOpen(false)}
                    >
                      {t('nav.signUp')}
                    </Link>
                  </>
                )}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </nav>
  );
}
