import { Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ChevronDown } from 'lucide-react';
import { useAdminGuard } from '@/components/admin/AdminShared';
import { ADMIN_NAV_GROUPS, isNavItemVisible } from '@/admin/design/navConfig';
import { ADMIN_ICONS } from '@/admin/design/icons';
import { NAV_GROUP_KEYS, NAV_ITEM_KEYS } from '@/admin/design/navKeys';
import { useCollapsedGroups } from '@/admin/design/useCollapsedGroups';
import { useHiddenModules } from '@/admin/design/useHiddenModules';
import { useEnabledFlags } from '@/admin/design/useEnabledFlags';

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-600';

function isCurrent(pathname: string, path: string): boolean {
  const clean = pathname.length > 1 ? pathname.replace(/\/+$/, '') : pathname;
  return path === '/admin' ? clean === path : clean === path || clean.startsWith(`${path}/`);
}

export default function AdminNav() {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const { user } = useAdminGuard();
  const { collapsed, toggle } = useCollapsedGroups();
  const isSuper = Boolean(user?.is_superuser);
  const hidden = useHiddenModules(Boolean(user?.is_staff));
  const { isOn } = useEnabledFlags(Boolean(user?.is_staff));

  const visible = (group: (typeof ADMIN_NAV_GROUPS)[number]) =>
    group.items.filter((i) => (!i.superuserOnly || isSuper) && !hidden.includes(i.labelKey) && isNavItemVisible(i, isOn));
  const isEmpty = ADMIN_NAV_GROUPS.every((g) => visible(g).length === 0);

  return (
    <nav aria-label={t('adminNav.label')}>
      {isEmpty && <p className="px-3 py-2 text-sm text-gray-600 dark:text-gray-400">{t('adminShell.navEmpty')}</p>}
      {ADMIN_NAV_GROUPS.map((group) => {
        const items = visible(group);
        if (items.length === 0) return null;
        const isCollapsed = collapsed.includes(group.key);
        const listId = `admin-nav-list-${group.key}`;
        return (
          <div key={group.key} className="mb-3">
            <button
              type="button"
              id={`admin-nav-group-${group.key}`}
              aria-expanded={!isCollapsed}
              aria-controls={listId}
              onClick={() => toggle(group.key)}
              className={`flex w-full items-center justify-between rounded-md px-3 py-1 mb-1 text-xs font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400 text-start ${FOCUS}`}
            >
              {t(NAV_GROUP_KEYS[group.key])}
              <ChevronDown
                className={`h-3.5 w-3.5 transition-transform ${isCollapsed ? '-rotate-90 rtl:rotate-90' : ''}`}
                aria-hidden="true"
              />
            </button>
            <ul id={listId} hidden={isCollapsed} className="space-y-0.5" aria-labelledby={`admin-nav-group-${group.key}`}>
              {items.map((item) => {
                const current = isCurrent(pathname, item.path);
                const Icon = ADMIN_ICONS[item.icon];
                return (
                  <li key={item.path}>
                    <Link
                      to={item.path}
                      aria-current={current ? 'page' : undefined}
                      className={`flex items-center gap-2 rounded-md px-3 py-2 text-sm text-start ${FOCUS} ${
                        current
                          ? 'bg-teal-50 font-semibold text-teal-700 dark:bg-teal-900/30 dark:text-teal-300'
                          : 'text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-800'
                      }`}
                    >
                      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                      {t(NAV_ITEM_KEYS[item.labelKey])}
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
