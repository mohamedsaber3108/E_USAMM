import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Languages } from 'lucide-react';
import client from '@/api/client';

/** Admin language switch. Changes the screen now, saves to the signed-in account, and is remembered. */
export default function AdminLangToggle() {
  const { t, i18n } = useTranslation();
  const [failed, setFailed] = useState(false);
  // The branch only picks which translated key to show; no text is hard-coded.
  const goingToAr = i18n.language !== 'ar';
  const next = goingToAr ? 'ar' : 'en';

  const onClick = async () => {
    setFailed(false);
    await i18n.changeLanguage(next);
    try {
      await client.patch('/auth/user/', { profile: { language: next } });
    } catch {
      setFailed(true);
    }
  };

  return (
    <div className="px-4 py-2">
      <button
        type="button"
        className="flex items-center gap-2 rounded-md border px-3 py-1.5 text-sm"
        aria-label={goingToAr ? t('ar3.switchToAr') : t('ar3.switchToEn')}
        onClick={onClick}
      >
        <Languages className="h-4 w-4" aria-hidden="true" />
        <span lang={next}>{goingToAr ? t('ar3.nameAr') : t('ar3.nameEn')}</span>
      </button>
      {failed && (
        <p role="alert" className="mt-1 text-xs text-red-600">
          {t('ar3.saveFailed')}
        </p>
      )}
    </div>
  );
}
