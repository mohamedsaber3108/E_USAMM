import { Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAdminGuard } from '@/components/admin/AdminShared';

import { ADMIN_NAV_GROUPS } from './adminConfig';

function isCurrent(pathname: string, path: string): boolean {
  const clean = pathname.length > 1 ? pathname.replace(/\/+$/, '') : pathname;
  return path === '/admin' ? clean === path : clean === path || clean.startsWith(`${path}/`);
}

export default function AdminNav() {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const { user } = useAdminGuard();
  const isSuper = Boolean(user?.is_superuser);

  return (
    <nav aria-label={t('adminNav.label')}>
      {ADMIN_NAV_GROUPS.map((group) => {
        const items = group.items.filter((i) => !i.superuserOnly || isSuper);
        if (items.length === 0) return null;
        return (
          <div key={group.key} className="mb-4">
            <p
              id={`admin-nav-group-${group.key}`}
              className="px-3 mb-1 text-xs font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400 text-start"
            >
              {t(`adminNav.groups.${group.key}`)}
            </p>
            <ul className="space-y-0.5" aria-labelledby={`admin-nav-group-${group.key}`}>
              {items.map((item) => {
                const current = isCurrent(pathname, item.path);
                return (
                  <li key={item.path}>
                    <Link
                      to={item.path}
                      aria-current={current ? 'page' : undefined}
                      className={`block rounded-md px-3 py-2 text-sm text-start ${
                        current
                          ? 'bg-teal-50 font-semibold text-teal-700 dark:bg-teal-900/30 dark:text-teal-300'
                          : 'text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-800'
                      }`}
                    >
                      {t(`adminNav.items.${item.labelKey}`)}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        );
      })}
    </nav>
  );
}
