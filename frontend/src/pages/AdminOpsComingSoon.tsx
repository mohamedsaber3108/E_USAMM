import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useEnabledFlags } from '@/admin/design/useEnabledFlags';

/** Placeholder for a Learner Ops page. Shown only while its flag is on; otherwise back to /admin. */
export default function AdminOpsComingSoon({ labelKey, flag }: { labelKey: string; flag: string }) {
  const { t } = useTranslation();
  const { loaded, isOn } = useEnabledFlags();
  if (!loaded) return null;
  if (!isOn(flag)) return <Navigate to="/admin" replace />;
  return (
    <section className="p-6 text-start">
      <h1 className="text-xl font-semibold text-gray-900 dark:text-white">{t(`adminNav.items.${labelKey}`)}</h1>
      <p className="mt-2 text-sm text-gray-600 dark:text-gray-300">{t('adminNav.comingSoon')}</p>
    </section>
  );
}
