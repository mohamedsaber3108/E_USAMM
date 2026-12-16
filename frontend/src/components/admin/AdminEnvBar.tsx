import { useTranslation } from 'react-i18next';

import { ENV_HELP_KEYS, ENV_LABEL_KEYS } from '@/admin/design/navKeys';
import { resolveAdminEnv, type Env } from './adminConfig';

const ENV_STYLE: Record<Env, string> = {
  production: 'bg-red-700 text-white',
  staging: 'bg-amber-400 text-gray-900',
  development: 'bg-sky-700 text-white',
};

export default function AdminEnvBar() {
  const { t } = useTranslation();
  const env = resolveAdminEnv(import.meta.env.VITE_APP_ENV as string | undefined, import.meta.env.MODE);
  const help = t(ENV_HELP_KEYS[env]);

  return (
    <div
      role="region"
      aria-label={t('adminNav.environment')}
      data-env={env}
      title={help}
      className={`flex items-center justify-between gap-3 px-4 py-1.5 text-sm ${ENV_STYLE[env]}`}
    >
      <span className="font-semibold">{t('adminNav.product')}</span>
      <span className="hidden min-w-0 flex-1 truncate text-xs md:inline">{help}</span>
      <span>
        {t('adminNav.environment')}: <strong>{t(ENV_LABEL_KEYS[env])}</strong>
      </span>
    </div>
  );
}
