import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';

/**
 * Applies the language saved on the account (login and app load), once per signed-in user.
 * Only when the user or an owner command chose one (language_set). Until then the
 * browser's choice stays. i18n's languageChanged handler sets html lang and dir.
 * Later changes (toggle, Profile) win: this does not run again for the same user.
 */
export function useApplyProfileLanguage() {
  const { user } = useAuth();
  const { i18n } = useTranslation();
  const appliedFor = useRef<number | null>(null);

  useEffect(() => {
    if (!user) {
      appliedFor.current = null;
      return;
    }
    if (appliedFor.current === user.id) return;
    appliedFor.current = user.id;
    const p = user.profile;
    if (p?.language_set && (p.language === 'ar' || p.language === 'en') && i18n.language !== p.language) {
      void i18n.changeLanguage(p.language);
    }
  }, [user, i18n]);
}
