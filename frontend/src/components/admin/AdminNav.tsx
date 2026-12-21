/**
 * Admin Navigation Component (AR10)
 *
 * Navigation sidebar for admin dashboard with i18n support.
 * Item: G (AR10+ Arabic admin UI parts)
 */
import React from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  BookOpen,
  ShoppingCart,
  BarChart3,
  Settings,
  Bot,
  FileText,
  Gamepad2,
} from 'lucide-react';
import { cn } from '@/lib/utils';

interface NavItem {
  key: string;
  icon: React.ElementType;
  href: string;
}

const navItems: NavItem[] = [
  { key: 'dashboard', icon: LayoutDashboard, href: '/admin' },
  { key: 'users', icon: Users, href: '/admin/users' },
  { key: 'courses', icon: BookOpen, href: '/admin/courses' },
  { key: 'orders', icon: ShoppingCart, href: '/admin/orders' },
  { key: 'analytics', icon: BarChart3, href: '/admin/analytics' },
  { key: 'aiTools', icon: Bot, href: '/admin/ai' },
  { key: 'content', icon: FileText, href: '/admin/content' },
  { key: 'simulations', icon: Gamepad2, href: '/admin/simulations' },
  { key: 'settings', icon: Settings, href: '/admin/settings' },
];

export function AdminNav(): React.ReactElement {
  const { t } = useTranslation();
  const location = useLocation();

  return (
    <nav className="admin-nav" data-testid="admin-nav">
      <ul className="space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = location.pathname === item.href;
          
          return (
            <li key={item.key}>
              <Link
                to={item.href}
                className={cn(
                  'flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                )}
                data-testid={`admin-nav-${item.key}`}
              >
                <Icon className="h-4 w-4" />
                <span>{t(`admin.nav.${item.key}`)}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

export default AdminNav;
