import { useTranslation } from 'react-i18next';

import { resolveAdminEnv, type Env } from './adminConfig';

const ENV_STYLE: Record<Env, string> = {
  production: 'bg-red-700 text-white',
  staging: 'bg-amber-400 text-gray-900',
  development: 'bg-sky-700 text-white',
};

export default function AdminEnvBar() {
  const { t } = useTranslation();
  const env = resolveAdminEnv(import.meta.env.VITE_APP_ENV as string | undefined, import.meta.env.MODE);

  return (
    <div
      role="region"
      aria-label={t('adminNav.environment')}
      data-env={env}
      className={`flex items-center justify-between gap-3 px-4 py-1.5 text-sm ${ENV_STYLE[env]}`}
    >
      <span className="font-semibold">{t('adminNav.product')}</span>
      <span>
        {t('adminNav.environment')}: <strong>{t(`adminNav.env.${env}`)}</strong>
      </span>
    </div>
  );
}
