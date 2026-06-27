import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { useTheme } from '@/contexts/ThemeContext';
import { useTranslation } from 'react-i18next';
import { useState, useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { Button } from '@/components/ui/button';
import { Sun, Moon } from 'lucide-react';

export function Navbar() {
  const { user, isAuthenticated, isLoading, logout } = useAuth();
  const queryClient = useQueryClient();
  const { theme, toggleTheme } = useTheme();
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();

  const toggleLanguage = () => {
    const newLang = i18n.language === 'ar' ? 'en' : 'ar';
    i18n.changeLanguage(newLang);
    // Refetch all queries so bilingual content updates without reload
    queryClient.invalidateQueries();
  };
  const [menuOpen, setMenuOpen] = useState(false);

  // Close menu on resize to desktop
  useEffect(() => {
    const handleResize = () => {
      if (window.innerWidth > 768) {
        setMenuOpen(false);
      }
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // Prevent body scroll when mobile menu is open
  useEffect(() => {
    if (menuOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = 'unset';
    }
    return () => {
      document.body.style.overflow = 'unset';
    };
  }, [menuOpen]);

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <nav 
      role="navigation" 
      aria-label="Main navigation" 
      className="sticky top-0 z-50 bg-background/80 backdrop-blur-md border-b border-border"
    >
      <div className="container mx-auto px-4 h-16 flex items-center justify-between">
        <Link 
          to="/" 
          className="text-xl font-bold text-primary hover:text-primary/80 transition-colors" 
          aria-label="E-USAM Home"
        >
          E-USAM
        </Link>

        {/* Desktop nav */}
        <div className="hidden md:flex items-center gap-6" role="menubar">
          <Link 
            to="/" 
            role="menuitem" 
            className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors"
          >
            Home
          </Link>
          <Link 
            to="/courses" 
            role="menuitem" 
            className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors"
          >
            Courses
          </Link>
          {isAuthenticated && (
            <Link 
              to="/my-learning" 
              role="menuitem" 
              className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors"
            >
              My Learning
            </Link>
          )}
          {isAuthenticated && (
            <Link 
              to="/ai-coach" 
              role="menuitem" 
              className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors"
            >
              AI Coach
            </Link>
          )}
          <Link 
            to="/leaderboard" 
            role="menuitem" 
            className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors"
          >
            Leaderboard
          </Link>
        </div>

        <div className="hidden md:flex items-center gap-3">
          {/* Language toggle */}
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleLanguage}
            aria-label={i18n.language === 'ar' ? 'Switch to English' : 'التبديل للعربية'}
            className="text-muted-foreground hover:text-foreground text-sm font-semibold"
          >
            {i18n.language === 'ar' ? 'EN' : 'ع'}
          </Button>
          {/* Dark mode toggle */}
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleTheme}
            aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            className="text-muted-foreground hover:text-foreground"
          >
            {theme === 'dark' ? (
              <Sun className="h-5 w-5" aria-hidden="true" />
            ) : (
              <Moon className="h-5 w-5" aria-hidden="true" />
            )}
          </Button>

          {isLoading ? (
            <div className="w-20 h-8" /> 
          ) : isAuthenticated ? (
            <div className="flex items-center gap-3">
              <span className="text-sm text-muted-foreground" aria-label={`Logged in as ${user?.first_name || user?.email}`}>
                {user?.first_name || user?.email}
              </span>
              <Button variant="outline" size="sm" onClick={handleLogout} aria-label="Log out">{t("nav.logout")}</Button>
            </div>
          ) : (
            <>
              <Button variant="ghost" size="sm" onClick={() => navigate('/login')} aria-label="Log in">{t("nav.login")}</Button>
              <Button size="sm" onClick={() => navigate('/register')} aria-label="Sign up">{t("nav.signUp")}</Button>
            </>
          )}
        </div>

        {/* Mobile hamburger */}
        <div className="md:hidden flex items-center gap-2">
          {/* Language toggle for mobile */}
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleLanguage}
            className="text-muted-foreground hover:text-foreground text-sm font-semibold"
          >
            {i18n.language === 'ar' ? 'EN' : '\u0639'}
          </Button>
          {/* Dark mode toggle for mobile */}
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleTheme}
            aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            className="text-muted-foreground hover:text-foreground"
          >
            {theme === 'dark' ? (
              <Sun className="h-5 w-5" aria-hidden="true" />
            ) : (
              <Moon className="h-5 w-5" aria-hidden="true" />
            )}
          </Button>
          
          <button 
            className="p-2 text-foreground" 
            onClick={() => setMenuOpen(!menuOpen)}
            aria-label="Toggle menu"
            aria-expanded={menuOpen}
            aria-controls="mobile-menu"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
              {menuOpen ? (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              ) : (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              )}
            </svg>
          </button>
        </div>
      </div>

      {/* Mobile menu */}
      {menuOpen && (
        <div 
          id="mobile-menu" 
          className="md:hidden bg-background border-t border-border px-4 py-3 space-y-2" 
          role="menu"
        >
          <Link 
            to="/" 
            role="menuitem" 
            className="block py-2 text-foreground hover:text-primary transition-colors" 
            onClick={() => setMenuOpen(false)}
          >
            Home
          </Link>
          <Link 
            to="/courses" 
            role="menuitem" 
            className="block py-2 text-foreground hover:text-primary transition-colors" 
            onClick={() => setMenuOpen(false)}
          >
            Courses
          </Link>
          {isAuthenticated ? (
            <>
              <Link 
                to="/my-learning" 
                role="menuitem" 
                className="block py-2 text-foreground hover:text-primary transition-colors" 
                onClick={() => setMenuOpen(false)}
              >
                My Learning
              </Link>
              <Link 
                to="/ai-coach" 
                role="menuitem" 
                className="block py-2 text-foreground hover:text-primary transition-colors" 
                onClick={() => setMenuOpen(false)}
              >
                AI Coach
              </Link>
              <Link 
                to="/leaderboard" 
                role="menuitem" 
                className="block py-2 text-foreground hover:text-primary transition-colors" 
                onClick={() => setMenuOpen(false)}
              >
                Leaderboard
              </Link>
              <button 
                role="menuitem" 
                className="block py-2 text-destructive hover:text-destructive/80 w-full text-left transition-colors" 
                onClick={() => { handleLogout(); setMenuOpen(false); }}
              >
                Logout
              </button>
            </>
          ) : (
            <>
              <Link 
                to="/login" 
                role="menuitem" 
                className="block py-2 text-foreground hover:text-primary transition-colors" 
                onClick={() => setMenuOpen(false)}
              >
                Login
              </Link>
              <Link 
                to="/register" 
                role="menuitem" 
                className="block py-2 text-primary font-medium hover:text-primary/80 transition-colors" 
                onClick={() => setMenuOpen(false)}
              >
                Sign Up
              </Link>
            </>
          )}
        </div>
      )}
    </nav>
  );
}