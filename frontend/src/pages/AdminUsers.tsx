import { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, AnimatePresence } from 'framer-motion';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import { adminApi } from '@/api/admin';
import AdminUserInsights from '@/components/admin/AdminUserInsights';
import AdminUserPackages from '@/components/admin/AdminUserPackages';
import UserAILimitPanel from '@/components/admin/aiCost/UserAILimitPanel';
import BulkOverrideBar from '@/components/admin/aiCost/BulkOverrideBar';
import PeopleImport from '@/components/admin/PeopleImport';
import { UsersFilters, UsersBulkBar, NO_FILTERS, filterParams, type UserFilters } from '@/components/admin/UsersBulkTools';
import { useEnabledFlags } from '@/admin/design/useEnabledFlags';
import SEO from '@/components/SEO';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Users,
  UserCheck,
  UserPlus,
  Shield,
  Search,
  ChevronLeft,
  ChevronRight,
  ToggleLeft,
  ToggleRight,
  ShieldCheck,
  ShieldOff,
  Calendar,
  Clock,
  Star,
  BookOpen,
  Trophy,
  AlertTriangle,
} from 'lucide-react';

// Types
interface UserProfile {
  level: number;
  total_xp: number;
  courses_completed: number;
}

interface AdminUser {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  is_active: boolean;
  is_staff: boolean;
  date_joined: string;
  last_login: string | null;
  profile: UserProfile | null;
}

interface UsersResponse {
  results: AdminUser[];
  count: number;
}

interface UsersStats {
  total_users: number;
  active_today: number;
  new_this_week: number;
  staff_count: number;
}

// Stat Card Component
// A 403 means the signed-in staff member is not a superuser: say so in plain words.
function userChangeError(err: any, t: (k: string, d: string) => string): string {
  if (err?.response?.status === 403) {
    return t('admin.users.superuserOnly', 'Only a super admin can change this.');
  }
  return t('admin.users.changeFailed', 'Could not update the user.');
}

function StatCard({
  title,
  value,
  icon: Icon,
  color = 'teal',
}: {
  title: string;
  value: string | number;
  icon: React.ElementType;
  color?: 'teal' | 'blue' | 'amber' | 'green' | 'purple';
}) {
  const colorClasses = {
    teal: 'bg-teal-50 text-teal-600 dark:bg-teal-900/30 dark:text-teal-400',
    blue: 'bg-blue-50 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400',
    amber: 'bg-amber-50 text-amber-600 dark:bg-amber-900/30 dark:text-amber-400',
    green: 'bg-green-50 text-green-600 dark:bg-green-900/30 dark:text-green-400',
    purple: 'bg-purple-50 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400',
  };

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
            <div className={`p-3 rounded-lg ${colorClasses[color]}`}>
              <Icon className="w-5 h-5" />
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

// Confirmation Dialog
function ConfirmDialog({
  open,
  onClose,
  onConfirm,
  title,
  description,
  loading,
}: {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void;
  title: string;
  description: string;
  loading?: boolean;
}) {
  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-amber-500" />
            {title}
          </DialogTitle>
        </DialogHeader>
        <p className="text-gray-600 dark:text-gray-400 text-sm">{description}</p>
        <div className="flex justify-end gap-3 mt-4">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800"
            disabled={loading}
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            disabled={loading}
            className="px-4 py-2 text-sm font-medium text-white bg-teal-600 rounded-lg hover:bg-teal-700 disabled:opacity-50"
          >
            {loading ? 'Processing...' : 'Confirm'}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}

// Loading Skeleton
function LoadingSkeleton() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="animate-pulse">
        <div className="h-8 bg-muted rounded w-48 mb-2" />
        <div className="h-4 bg-muted rounded w-64 mb-8" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-24 bg-muted rounded-lg" />
          ))}
        </div>
        <div className="h-12 bg-muted rounded-lg mb-4" />
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map(i => (
            <div key={i} className="h-16 bg-muted rounded-lg" />
          ))}
        </div>
      </div>
    </div>
  );
}

// Access Denied
function AccessDenied() {
  const { t } = useTranslation();
  return (
    <div className="container mx-auto px-4 py-16 text-center">
      <div className="max-w-md mx-auto">
        <div className="w-20 h-20 bg-red-100 dark:bg-red-900/30 rounded-full flex items-center justify-center mx-auto mb-4">
          <Shield className="w-10 h-10 text-red-500" />
        </div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
          {t('admin.accessDenied', 'Access Denied')}
        </h1>
        <p className="text-gray-600 dark:text-gray-400 mb-6">
          {t('admin.accessDeniedDesc', 'You need administrator privileges to view this page.')}
        </p>
      </div>
    </div>
  );
}

// User Detail Dialog
function UserDetailDialog({
  user,
  open,
  onClose,
}: {
  user: AdminUser | null;
  open: boolean;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const { user: currentUser } = useAuth();

  if (!user) return null;

  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return t('admin.users.never', 'Never');
    return new Date(dateStr).toLocaleDateString(undefined, {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Users className="w-5 h-5 text-teal-600" />
            {t('admin.users.userDetails', 'User Details')}
          </DialogTitle>
        </DialogHeader>
        <div className="space-y-4 mt-4">
          {/* Name & Email */}
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-full bg-teal-100 dark:bg-teal-900/30 flex items-center justify-center text-teal-600 dark:text-teal-400 font-bold text-lg">
              {(user.first_name || user.email)[0].toUpperCase()}
            </div>
            <div>
              <p className="font-semibold text-gray-900 dark:text-white">
                {user.first_name} {user.last_name}
              </p>
              <p className="text-sm text-gray-500 dark:text-gray-400">{user.email}</p>
            </div>
          </div>

          {/* Badges */}
          <div className="flex gap-2 flex-wrap">
            {user.is_staff && (
              <Badge className="bg-purple-100 text-purple-700 border-purple-200 dark:bg-purple-900/30 dark:text-purple-400">
                <ShieldCheck className="w-3 h-3 me-1" />
                {t('admin.users.staff', 'Staff')}
              </Badge>
            )}
            <Badge
              className={
                user.is_active
                  ? 'bg-green-100 text-green-700 border-green-200 dark:bg-green-900/30 dark:text-green-400'
                  : 'bg-red-100 text-red-700 border-red-200 dark:bg-red-900/30 dark:text-red-400'
              }
            >
              {user.is_active ? t('admin.users.active', 'Active') : t('admin.users.inactive', 'Inactive')}
            </Badge>
          </div>

          {/* Profile Stats */}
          {user.profile && (
            <div className="grid grid-cols-3 gap-3">
              <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-3 text-center">
                <Star className="w-4 h-4 text-amber-500 mx-auto mb-1" />
                <p className="text-lg font-bold text-gray-900 dark:text-white">{user.profile.level}</p>
                <p className="text-xs text-gray-500 dark:text-gray-400">{t('admin.users.level', 'Level')}</p>
              </div>
              <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-3 text-center">
                <Trophy className="w-4 h-4 text-teal-500 mx-auto mb-1" />
                <p className="text-lg font-bold text-gray-900 dark:text-white">{user.profile.total_xp.toLocaleString()}</p>
                <p className="text-xs text-gray-500 dark:text-gray-400">{t('admin.users.xp', 'XP')}</p>
              </div>
              <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-3 text-center">
                <BookOpen className="w-4 h-4 text-blue-500 mx-auto mb-1" />
                <p className="text-lg font-bold text-gray-900 dark:text-white">{user.profile.courses_completed}</p>
                <p className="text-xs text-gray-500 dark:text-gray-400">{t('admin.users.courses', 'Courses')}</p>
              </div>
            </div>
          )}

          {/* Dates */}
          <div className="space-y-2 border-t border-gray-200 dark:border-gray-700 pt-4">
            <div className="flex items-center gap-2 text-sm">
              <Calendar className="w-4 h-4 text-gray-400" />
              <span className="text-gray-500 dark:text-gray-400">{t('admin.users.joined', 'Joined')}:</span>
              <span className="text-gray-900 dark:text-white">{formatDate(user.date_joined)}</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <Clock className="w-4 h-4 text-gray-400" />
              <span className="text-gray-500 dark:text-gray-400">{t('admin.users.lastLogin', 'Last Login')}:</span>
              <span className="text-gray-900 dark:text-white">{formatDate(user.last_login)}</span>
            </div>
          </div>

          {/* EDU-ADM-22 part 2: why access, timeline, notes, grants */}
          <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
            <AdminUserInsights userId={user.id} canGrant={!!currentUser?.is_superuser} />
          </div>

          {/* Owner order 2026-12-07: package and per-feature values (server checks pricing.override.grant) */}
          <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
            <AdminUserPackages userId={user.id} />
          </div>

          {/* AI-COST-C: AI limit of this user (Super Admin only; the panel hides itself otherwise) */}
          {currentUser?.is_superuser && (
            <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
              <UserAILimitPanel userId={user.id} isStaff={user.is_staff} />
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}

// Main Page Component
export default function AdminUsers() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();

  const [searchQuery, setSearchQuery] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [page, setPage] = useState(1);
  const [selectedUser, setSelectedUser] = useState<AdminUser | null>(null);
  const [detailOpen, setDetailOpen] = useState(false);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [importOpen, setImportOpen] = useState(false);
  const [filters, setFilters] = useState<UserFilters>(NO_FILTERS);
  const [confirmAction, setConfirmAction] = useState<{
    type: 'toggle_active' | 'toggle_staff';
    user: AdminUser;
  } | null>(null);

  const PAGE_SIZE = 20;

  // Debounce search
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(searchQuery);
      setPage(1);
    }, 300);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  // Redirect non-authenticated users
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate('/login');
    }
  }, [isAuthenticated, authLoading, navigate]);

  const isAdmin = user?.is_staff || user?.is_superuser;
  // The import is hidden until the server flag people_import_enabled is on (default off).
  const { isOn } = useEnabledFlags(Boolean(isAdmin));
  const importEnabled = isOn('PEOPLE_IMPORT_ENABLED');
  // P24-A2: filters and bulk actions, hidden until the server flag users_bulk_enabled is on (default off).
  const bulkEnabled = isOn('USERS_BULK_ENABLED');
  const showSelect = !!user?.is_superuser || bulkEnabled;
  const activeFilters = bulkEnabled ? filters : NO_FILTERS;

  // Fetch stats
  const { data: stats } = useQuery({
    queryKey: ['admin-users-stats'],
    queryFn: async () => {
      const response = await adminApi.users.stats<UsersStats>();
      return response.data;
    },
    enabled: !!isAdmin,
  });

  // Fetch users
  const { data: usersData, isLoading: usersLoading, isError: usersError } = useQuery({
    queryKey: ['admin-users', page, debouncedSearch, activeFilters],
    queryFn: async () => {
      const response = await adminApi.users.list<UsersResponse>({
        page,
        page_size: PAGE_SIZE,
        search: debouncedSearch || undefined,
        ...filterParams(activeFilters),
      });
      return response.data;
    },
    enabled: !!isAdmin,
  });

  // A new page, search or filter shows other people, so the old selection must not carry over.
  useEffect(() => {
    setSelectedIds([]);
  }, [page, debouncedSearch, activeFilters]);

  // Toggle active mutation
  const toggleActiveMutation = useMutation({
    mutationFn: async ({ userId, isActive }: { userId: number; isActive: boolean }) => {
      const response = await adminApi.users.setActive(userId, isActive);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      queryClient.invalidateQueries({ queryKey: ['admin-users-stats'] });
      setConfirmAction(null);
    },
    onError: (err: any) => {
      setConfirmAction(null);
      toast.error(userChangeError(err, t));
    },
  });

  // Toggle staff mutation
  const toggleStaffMutation = useMutation({
    mutationFn: async ({ userId, isStaff }: { userId: number; isStaff: boolean }) => {
      const response = await adminApi.users.setStaff(userId, isStaff);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      queryClient.invalidateQueries({ queryKey: ['admin-users-stats'] });
      setConfirmAction(null);
    },
    onError: (err: any) => {
      setConfirmAction(null);
      toast.error(userChangeError(err, t));
    },
  });

  const handleConfirm = () => {
    if (!confirmAction) return;
    if (confirmAction.type === 'toggle_active') {
      toggleActiveMutation.mutate({
        userId: confirmAction.user.id,
        isActive: !confirmAction.user.is_active,
      });
    } else if (confirmAction.type === 'toggle_staff') {
      toggleStaffMutation.mutate({
        userId: confirmAction.user.id,
        isStaff: !confirmAction.user.is_staff,
      });
    }
  };

  const totalPages = usersData ? Math.ceil(usersData.count / PAGE_SIZE) : 0;

  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleDateString(undefined, {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    });
  };

  // Show loading while checking auth
  if (authLoading) {
    return <LoadingSkeleton />;
  }

  // Show access denied for non-admins
  if (!isAdmin) {
    return <AccessDenied />;
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title={t('admin.users.title', 'User Management')}
        description="Manage platform users and permissions"
        url="/admin/users"
      />

      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
          <Users className="w-8 h-8 text-teal-600" />
          {t('admin.users.title', 'User Management')}
        </h1>
        <p className="text-gray-600 dark:text-gray-400 mt-1">
          {t('admin.users.subtitle', 'Manage platform users, roles, and permissions')}
        </p>
      </motion.div>

      {/* P24-A1-T8: people import, behind the people_import_enabled flag */}
      {importEnabled && (
        importOpen ? (
          <PeopleImport canGrant={!!user?.is_superuser} onClose={() => setImportOpen(false)} />
        ) : (
          <div className="mb-8">
            <button
              type="button"
              onClick={() => setImportOpen(true)}
              className="rounded-md bg-teal-600 px-3 py-2 text-sm font-medium text-white hover:bg-teal-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-teal-600"
            >
              {t('peopleImport.open')}
            </button>
          </div>
        )
      )}

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          title={t('admin.users.totalUsers', 'Total Users')}
          value={stats?.total_users?.toLocaleString() || '0'}
          icon={Users}
          color="teal"
        />
        <StatCard
          title={t('admin.users.activeToday', 'Active Today')}
          value={stats?.active_today?.toLocaleString() || '0'}
          icon={UserCheck}
          color="green"
        />
        <StatCard
          title={t('admin.users.newThisWeek', 'New This Week')}
          value={stats?.new_this_week?.toLocaleString() || '0'}
          icon={UserPlus}
          color="blue"
        />
        <StatCard
          title={t('admin.users.staffMembers', 'Staff Members')}
          value={stats?.staff_count?.toLocaleString() || '0'}
          icon={Shield}
          color="purple"
        />
      </div>

      {/* Search Bar */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="mb-6"
      >
        <div className="relative">
          <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-5 h-5 text-muted-foreground pointer-events-none" />
          <Input
            type="text"
            placeholder={t('admin.users.searchPlaceholder', 'Search by email or name...')}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="ps-10 pe-4 py-3 h-auto"
          />
        </div>
      </motion.div>

      {bulkEnabled && (
        <>
          <UsersFilters value={filters} onChange={(f) => { setFilters(f); setPage(1); setSelectedIds([]); }} />
          <UsersBulkBar userIds={selectedIds} canDeactivate={!!user?.is_superuser} onClear={() => setSelectedIds([])} />
        </>
      )}

      <BulkOverrideBar userIds={selectedIds} staffIds={(usersData?.results ?? []).filter((u) => u.is_staff).map((u) => u.id)} onClear={() => setSelectedIds([])} />

      {/* Users Table */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
      >
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">
              {t('admin.users.usersList', 'Users')}
              {usersData && (
                <span className="text-sm font-normal text-gray-500 dark:text-gray-400 ms-2">
                  ({usersData.count} {t('admin.users.total', 'total')})
                </span>
              )}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {usersLoading ? (
              <div className="space-y-3">
                {[1, 2, 3, 4, 5].map(i => (
                  <div key={i} className="h-14 bg-gray-100 dark:bg-gray-800 rounded-lg animate-pulse" />
                ))}
              </div>
            ) : usersError ? (
              <p role="alert" className="py-12 text-center text-gray-500 dark:text-gray-400">
                {t('usersBulk.listFailed')}
              </p>
            ) : !usersData?.results?.length ? (
              <div className="text-center py-12">
                <Users className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-3" />
                <p className="text-gray-500 dark:text-gray-400">
                  {debouncedSearch
                    ? t('admin.users.noResults', 'No users match your search')
                    : t('admin.users.noUsers', 'No users found')}
                </p>
              </div>
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b border-gray-200 dark:border-gray-700">
                        {showSelect && (
                          <th className="py-3 px-3 w-8">
                            <input
                              type="checkbox"
                              aria-label={t('aiCost.selectAllUsers')}
                              checked={usersData.results.length > 0 && usersData.results.every((u) => selectedIds.includes(u.id))}
                              onChange={(e) =>
                                setSelectedIds((s) => {
                                  const page = usersData.results.map((u) => u.id);
                                  return e.target.checked ? Array.from(new Set([...s, ...page])) : s.filter((id) => !page.includes(id));
                                })
                              }
                            />
                          </th>
                        )}
                        <th className="text-start py-3 px-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">
                          {t('admin.users.user', 'User')}
                        </th>
                        <th className="text-start py-3 px-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">
                          {t('admin.users.role', 'Role')}
                        </th>
                        <th className="text-start py-3 px-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase hidden md:table-cell">
                          {t('admin.users.level', 'Level')}
                        </th>
                        <th className="text-start py-3 px-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase hidden lg:table-cell">
                          {t('admin.users.xp', 'XP')}
                        </th>
                        <th className="text-start py-3 px-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase hidden lg:table-cell">
                          {t('admin.users.courses', 'Courses')}
                        </th>
                        <th className="text-start py-3 px-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase hidden md:table-cell">
                          {t('admin.users.joined', 'Joined')}
                        </th>
                        <th className="text-start py-3 px-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase hidden lg:table-cell">
                          {t('admin.users.lastLogin', 'Last Login')}
                        </th>
                        <th className="text-start py-3 px-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">
                          {t('admin.users.status', 'Status')}
                        </th>
                        <th className="text-end py-3 px-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">
                          {t('admin.users.actions', 'Actions')}
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      <AnimatePresence>
                        {usersData.results.map((u, index) => (
                          <motion.tr
                            key={u.id}
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, x: 10 }}
                            transition={{ delay: index * 0.03 }}
                            className="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50 cursor-pointer transition-colors"
                            onClick={() => {
                              setSelectedUser(u);
                              setDetailOpen(true);
                            }}
                          >
                            {showSelect && (
                              <td className="py-3 px-3" onClick={(e) => e.stopPropagation()}>
                                <input
                                  type="checkbox"
                                  aria-label={t('aiCost.selectUser', { email: u.email })}
                                  checked={selectedIds.includes(u.id)}
                                  onChange={(e) =>
                                    setSelectedIds((s) => (e.target.checked ? [...s, u.id] : s.filter((id) => id !== u.id)))
                                  }
                                />
                              </td>
                            )}
                            <td className="py-3 px-3">
                              <div className="flex items-center gap-3">
                                <div className="w-8 h-8 rounded-full bg-teal-100 dark:bg-teal-900/30 flex items-center justify-center text-teal-600 dark:text-teal-400 font-semibold text-sm flex-shrink-0">
                                  {(u.first_name || u.email)[0].toUpperCase()}
                                </div>
                                <div className="min-w-0">
                                  <p className="text-sm font-medium text-gray-900 dark:text-white truncate">
                                    {u.first_name} {u.last_name}
                                  </p>
                                  <p className="text-xs text-gray-500 dark:text-gray-400 truncate">
                                    {u.email}
                                  </p>
                                </div>
                              </div>
                            </td>
                            <td className="py-3 px-3">
                              {u.is_staff ? (
                                <Badge className="bg-purple-100 text-purple-700 border-purple-200 dark:bg-purple-900/30 dark:text-purple-400 text-xs">
                                  <ShieldCheck className="w-3 h-3 me-1" />
                                  {t('admin.users.staff', 'Staff')}
                                </Badge>
                              ) : (
                                <span className="text-xs text-gray-500 dark:text-gray-400">
                                  {t('admin.users.member', 'Member')}
                                </span>
                              )}
                            </td>
                            <td className="py-3 px-3 hidden md:table-cell">
                              <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                                {u.profile?.level ?? '-'}
                              </span>
                            </td>
                            <td className="py-3 px-3 hidden lg:table-cell">
                              <span className="text-sm text-gray-700 dark:text-gray-300">
                                {u.profile?.total_xp?.toLocaleString() ?? '-'}
                              </span>
                            </td>
                            <td className="py-3 px-3 hidden lg:table-cell">
                              <span className="text-sm text-gray-700 dark:text-gray-300">
                                {u.profile?.courses_completed ?? '-'}
                              </span>
                            </td>
                            <td className="py-3 px-3 hidden md:table-cell">
                              <span className="text-xs text-gray-500 dark:text-gray-400">
                                {formatDate(u.date_joined)}
                              </span>
                            </td>
                            <td className="py-3 px-3 hidden lg:table-cell">
                              <span className="text-xs text-gray-500 dark:text-gray-400">
                                {formatDate(u.last_login)}
                              </span>
                            </td>
                            <td className="py-3 px-3">
                              <Badge
                                variant="outline"
                                className={
                                  u.is_active
                                    ? 'bg-green-50 text-green-700 border-green-200 dark:bg-green-900/20 dark:text-green-400 dark:border-green-800'
                                    : 'bg-red-50 text-red-700 border-red-200 dark:bg-red-900/20 dark:text-red-400 dark:border-red-800'
                                }
                              >
                                {u.is_active
                                  ? t('admin.users.active', 'Active')
                                  : t('admin.users.inactive', 'Inactive')}
                              </Badge>
                            </td>
                            <td className="py-3 px-3">
                              <div className="flex items-center justify-end gap-1" onClick={(e) => e.stopPropagation()}>
                                <button
                                  onClick={() => setConfirmAction({ type: 'toggle_active', user: u })}
                                  title={u.is_active ? t('admin.users.deactivate', 'Deactivate') : t('admin.users.activate', 'Activate')}
                                  className={`p-1.5 rounded-md transition-colors ${
                                    u.is_active
                                      ? 'text-green-600 hover:bg-green-50 dark:hover:bg-green-900/20'
                                      : 'text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20'
                                  }`}
                                >
                                  {u.is_active ? (
                                    <ToggleRight className="w-4 h-4" />
                                  ) : (
                                    <ToggleLeft className="w-4 h-4" />
                                  )}
                                </button>
                                <button
                                  onClick={() => setConfirmAction({ type: 'toggle_staff', user: u })}
                                  title={u.is_staff ? t('admin.users.removeStaff', 'Remove staff') : t('admin.users.makeStaff', 'Make staff')}
                                  className={`p-1.5 rounded-md transition-colors ${
                                    u.is_staff
                                      ? 'text-purple-600 hover:bg-purple-50 dark:hover:bg-purple-900/20'
                                      : 'text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800'
                                  }`}
                                >
                                  {u.is_staff ? (
                                    <ShieldCheck className="w-4 h-4" />
                                  ) : (
                                    <ShieldOff className="w-4 h-4" />
                                  )}
                                </button>
                              </div>
                            </td>
                          </motion.tr>
                        ))}
                      </AnimatePresence>
                    </tbody>
                  </table>
                </div>

                {/* Pagination */}
                {totalPages > 1 && (
                  <div className="flex items-center justify-between mt-6 pt-4 border-t border-gray-200 dark:border-gray-700">
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      {t('admin.users.showing', 'Showing')} {(page - 1) * PAGE_SIZE + 1}-
                      {Math.min(page * PAGE_SIZE, usersData.count)} {t('admin.users.of', 'of')}{' '}
                      {usersData.count}
                    </p>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => setPage(p => Math.max(1, p - 1))}
                        disabled={page === 1}
                        className="p-2 rounded-lg border border-gray-300 dark:border-gray-600 disabled:opacity-40 hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors"
                      >
                        <ChevronLeft className="w-4 h-4" />
                      </button>
                      <div className="flex items-center gap-1">
                        {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                          let pageNum: number;
                          if (totalPages <= 5) {
                            pageNum = i + 1;
                          } else if (page <= 3) {
                            pageNum = i + 1;
                          } else if (page >= totalPages - 2) {
                            pageNum = totalPages - 4 + i;
                          } else {
                            pageNum = page - 2 + i;
                          }
                          return (
                            <button
                              key={pageNum}
                              onClick={() => setPage(pageNum)}
                              className={`w-8 h-8 rounded-lg text-sm font-medium transition-colors ${
                                page === pageNum
                                  ? 'bg-teal-600 text-white'
                                  : 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800'
                              }`}
                            >
                              {pageNum}
                            </button>
                          );
                        })}
                      </div>
                      <button
                        onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                        disabled={page === totalPages}
                        className="p-2 rounded-lg border border-gray-300 dark:border-gray-600 disabled:opacity-40 hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors"
                      >
                        <ChevronRight className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                )}
              </>
            )}
          </CardContent>
        </Card>
      </motion.div>

      {/* User Detail Dialog */}
      <UserDetailDialog
        user={selectedUser}
        open={detailOpen}
        onClose={() => {
          setDetailOpen(false);
          setSelectedUser(null);
        }}
      />

      {/* Confirmation Dialog */}
      <ConfirmDialog
        open={!!confirmAction}
        onClose={() => setConfirmAction(null)}
        onConfirm={handleConfirm}
        loading={toggleActiveMutation.isPending || toggleStaffMutation.isPending}
        title={
          confirmAction?.type === 'toggle_active'
            ? confirmAction.user.is_active
              ? t('admin.users.confirmDeactivate', 'Deactivate User?')
              : t('admin.users.confirmActivate', 'Activate User?')
            : confirmAction?.type === 'toggle_staff'
            ? confirmAction.user.is_staff
              ? t('admin.users.confirmRemoveStaff', 'Remove Staff Role?')
              : t('admin.users.confirmMakeStaff', 'Grant Staff Role?')
            : ''
        }
        description={
          confirmAction?.type === 'toggle_active'
            ? confirmAction.user.is_active
              ? t('admin.users.deactivateDesc', { email: confirmAction.user.email })
              : t('admin.users.activateDesc', { email: confirmAction.user.email })
            : confirmAction?.type === 'toggle_staff'
            ? confirmAction.user.is_staff
              ? t('admin.users.removeStaffDesc', { email: confirmAction.user.email })
              : t('admin.users.makeStaffDesc', { email: confirmAction.user.email })
            : ''
        }
      />
    </div>
  );
}
