/**
 * Admin Dashboard Component (AR11)
 *
 * Main dashboard view with statistics and i18n support.
 * Item: G (AR10+ Arabic admin UI parts)
 */
import React from 'react';
import { useTranslation } from 'react-i18next';
import { Users, BookOpen, DollarSign, Clock } from 'lucide-react';

interface StatCardProps {
  label: string;
  id: string;
  value: string | number;
  icon: React.ElementType;
}

function StatCard({ label, id, value, icon: Icon }: StatCardProps): React.ReactElement {
  return (
    <div className="rounded-lg border bg-card p-6 shadow-sm" data-testid={`stat-${id}`}>
      <div className="flex items-center gap-4">
        <div className="rounded-full bg-primary/10 p-3">
          <Icon className="h-6 w-6 text-primary" />
        </div>
        <div>
          <p className="text-sm text-muted-foreground">{label}</p>
          <p className="text-2xl font-bold">{value}</p>
        </div>
      </div>
    </div>
  );
}

interface DashboardData {
  activeUsers: number;
  totalCourses: number;
  revenue: string;
  pendingOrders: number;
}

interface AdminDashboardProps {
  data?: DashboardData;
  userName?: string;
}

export function AdminDashboard({ data, userName }: AdminDashboardProps): React.ReactElement {
  const { t } = useTranslation();

  // Default mock data for testing
  const stats = data || {
    activeUsers: 1247,
    totalCourses: 89,
    revenue: 'EGP 2.4M',
    pendingOrders: 23,
  };

  return (
    <div className="space-y-6" data-testid="admin-dashboard">
      <header>
        <h1 className="text-3xl font-bold">{t('admin.dashboard.title')}</h1>
        {userName && (
          <p className="text-muted-foreground mt-1">
            {t('admin.dashboard.welcome', { name: userName })}
          </p>
        )}
      </header>

      <section>
        <h2 className="text-lg font-semibold mb-4">{t('admin.dashboard.overview')}</h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <StatCard
            id="activeUsers"
            label={t("admin.dashboard.activeUsers")}
            value={stats.activeUsers.toLocaleString()}
            icon={Users}
          />
          <StatCard
            id="totalCourses"
            label={t("admin.dashboard.totalCourses")}
            value={stats.totalCourses}
            icon={BookOpen}
          />
          <StatCard
            id="revenue"
            label={t("admin.dashboard.revenue")}
            value={stats.revenue}
            icon={DollarSign}
          />
          <StatCard
            id="pendingOrders"
            label={t("admin.dashboard.pendingOrders")}
            value={stats.pendingOrders}
            icon={Clock}
          />
        </div>
      </section>
    </div>
  );
}

export default AdminDashboard;
