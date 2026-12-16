import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { useAuth } from '@/contexts/AuthContext';
import { Card, CardContent } from '@/components/ui/card';
import { ArrowLeft } from 'lucide-react';
import { helpKeyForRoute, helpText } from '@/i18n/adminHelp';

// ── Auth Guard Hook ──────────────────────────────────────────────
export function useAdminGuard() {
  const { user, isLoading } = useAuth();
  const isAdmin = !!(user?.is_staff || user?.is_superuser);
  return { user, isLoading, isAdmin };
}

// ── Page Header ──────────────────────────────────────────────────
export function AdminPageHeader({
  icon: Icon,
  iconColor = 'text-teal-600',
  title,
  subtitle,
  backTo = '/admin',
  actions,
}: {
  icon: React.ElementType;
  iconColor?: string;
  title: string;
  subtitle?: string;
  backTo?: string;
  actions?: React.ReactNode;
}) {
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  const isAr = i18n.language === 'ar';

  return (
    <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
      <button
        onClick={() => navigate(backTo)}
        className="flex items-center gap-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 mb-4 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        {isAr ? 'لوحة التحكم' : 'Dashboard'}
      </button>
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-3">
            <Icon className={`w-8 h-8 ${iconColor}`} />
            {title}
          </h1>
          {subtitle && (
            <p className="text-gray-500 dark:text-gray-400 mt-1">{subtitle}</p>
          )}
        </div>
        {actions}
      </div>
    </motion.div>
  );
}

// ── Help text (reads side-file keys; renders nothing when the key is missing) ──
export function AdminHelp({ route, helpKey }: { route?: string; helpKey?: string }) {
  const { i18n } = useTranslation();
  const text = helpText(i18n, helpKey ?? (route ? helpKeyForRoute(route) : undefined));
  if (!text) return null;
  return (
    <p data-testid="admin-help" className="text-sm text-gray-500 dark:text-gray-400 mb-4 max-w-3xl">
      {text}
    </p>
  );
}

export function FieldHelp({ helpKey, id }: { helpKey: string; id?: string }) {
  const { i18n } = useTranslation();
  const text = helpText(i18n, helpKey);
  if (!text) return null;
  return (
    <p id={id} data-testid="field-help" className="text-xs text-gray-500 dark:text-gray-400 mt-1">
      {text}
    </p>
  );
}

// ── Loading Skeleton ─────────────────────────────────────────────
export function AdminLoadingSkeleton({ statCards = 4 }: { statCards?: number }) {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="animate-pulse">
        <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-48 mb-2" />
        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-64 mb-8" />
        <div className={`grid grid-cols-1 md:grid-cols-2 lg:grid-cols-${statCards} gap-4 mb-8`}>
          {Array.from({ length: statCards }, (_, i) => (
            <div key={i} className="h-24 bg-gray-200 dark:bg-gray-700 rounded-lg" />
          ))}
        </div>
        <div className="h-96 bg-gray-200 dark:bg-gray-700 rounded-lg" />
      </div>
    </div>
  );
}

// ── Empty State ──────────────────────────────────────────────────
export function AdminEmptyState({
  icon: Icon,
  message,
}: {
  icon: React.ElementType;
  message: string;
}) {
  return (
    <div className="py-16 text-center">
      <Icon className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" />
      <p className="text-gray-500 dark:text-gray-400">{message}</p>
    </div>
  );
}

// ── Stat Card ────────────────────────────────────────────────────
export function AdminStatCard({
  title,
  value,
  icon: Icon,
  color,
}: {
  title: string;
  value: number | string;
  icon: React.ElementType;
  color: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      <Card>
        <CardContent className="pt-6">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500 dark:text-gray-400">{title}</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">{value}</p>
            </div>
            <div className={`p-3 rounded-lg ${color}`}>
              <Icon className="w-5 h-5" />
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
