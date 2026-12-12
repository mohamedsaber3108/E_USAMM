import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import type { CourseAccessLockedBody } from '@/lib/courseAccess';

/** Friendly "no access" screen for the course_access_locked 403. No prices: the plans page shows them. */
export default function CourseAccessLocked({ body, slug }: { body: CourseAccessLockedBody; slug?: string }) {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const text = (isAr ? body.detail_ar : body.detail_en) || body.detail || t('player.accessLocked.body');
  const hasUpsell = !!body.upsell_key || (body.upsell?.length ?? 0) > 0;
  return (
    <main className="container mx-auto px-4 py-16 text-center space-y-4" dir={isAr ? 'rtl' : 'ltr'}>
      <h1 className="text-xl font-semibold" role="alert">{t('player.accessLocked.title')}</h1>
      <p className="text-gray-500 dark:text-gray-400">{text}</p>
      <div className="flex justify-center gap-4">
        {hasUpsell && (
          <Link className="underline text-teal-700 min-h-11 inline-block" to="/pricing">{t('player.accessLocked.seePlans')}</Link>
        )}
        {slug && (
          <Link className="underline text-teal-700 min-h-11 inline-block" to={`/courses/${slug}`}>{t('player.goToCourse')}</Link>
        )}
      </div>
    </main>
  );
}
