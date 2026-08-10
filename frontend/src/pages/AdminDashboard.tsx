import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useEffect, useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  AreaChart,
  Area,
} from 'recharts';
import client from '@/api/client';
import {
  Users,
  BookOpen,
  TrendingUp,
  TrendingDown,
  Award,
  Activity,
  UserPlus,
  GraduationCap,
  BarChart3,
  Settings,
  Bell,
  Shield,
  Package,
  Brain,
  FileText,
  Search,
  Filter,
  Download,
  RefreshCw,
  Eye,
  Edit,
  Trash2,
  ToggleLeft,
  ToggleRight,
  AlertTriangle,
  CheckCircle,
  Clock,
  Zap,
  Globe,
  ArrowUpRight,
  ArrowDownRight,
  Sparkles,
  Server,
  Database,
  Wifi,
  MoreHorizontal,
  ChevronRight,
  Calendar,
  Mail,
  Send,
  PlusCircle,
  LayoutDashboard,
} from 'lucide-react';

// ─── Types ──────────────────────────────────────────────────────────────────

interface AdminOverview {
  total_users: number;
  active_users_today: number;
  active_users_weekly: number;
  active_users_monthly: number;
  new_users_today: number;
  new_users_weekly: number;
  new_users_monthly: number;
  total_courses: number;
  total_enrollments: number;
  active_enrollments: number;
  total_completions: number;
  overall_completion_rate: number;
  total_xp_awarded: number;
  total_badges_earned: number;
}

interface UserGrowthPoint {
  date: string;
  new_users: number;
  total_users: number;
}

interface CoursePerformance {
  course_id: number;
  course_title: string;
  course_slug: string;
  total_enrollments: number;
  active_enrollments: number;
  completion_rate: number;
  avg_rating: number;
  total_reviews: number;
  avg_quiz_score: number;
}

interface UserRecord {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  is_staff: boolean;
  is_active: boolean;
  date_joined: string;
  last_login: string | null;
  profile?: {
    xp: number;
    level: number;
    courses_completed: number;
  };
}

// ─── Animation Variants ─────────────────────────────────────────────────────

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.06, delayChildren: 0.1 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4, ease: [0.25, 0.46, 0.45, 0.94] } },
};

const scaleIn = {
  hidden: { opacity: 0, scale: 0.9 },
  visible: { opacity: 1, scale: 1, transition: { duration: 0.3 } },
};

// ─── Animated Counter ───────────────────────────────────────────────────────

function AnimatedNumber({ value, duration = 1.2 }: { value: number; duration?: number }) {
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    if (value === 0) { setDisplay(0); return; }
    const start = performance.now();
    const from = 0;
    const step = (now: number) => {
      const progress = Math.min((now - start) / (duration * 1000), 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Math.floor(from + (value - from) * eased));
      if (progress < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }, [value, duration]);

  return <>{display.toLocaleString()}</>;
}

// ─── Enhanced Stat Card ─────────────────────────────────────────────────────

function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  color = 'teal',
  index = 0,
}: {
  title: string;
  value: number;
  subtitle?: string;
  icon: React.ElementType;
  trend?: { value: number; label: string; positive?: boolean };
  color?: 'teal' | 'blue' | 'amber' | 'green' | 'purple' | 'red';
  index?: number;
}) {
  const gradients: Record<string, string> = {
    teal: 'from-teal-500 to-emerald-600',
    blue: 'from-blue-500 to-indigo-600',
    amber: 'from-amber-500 to-orange-600',
    green: 'from-green-500 to-emerald-600',
    purple: 'from-purple-500 to-violet-600',
    red: 'from-red-500 to-rose-600',
  };

  const bgGlow: Record<string, string> = {
    teal: 'shadow-teal-500/10',
    blue: 'shadow-blue-500/10',
    amber: 'shadow-amber-500/10',
    green: 'shadow-green-500/10',
    purple: 'shadow-purple-500/10',
    red: 'shadow-red-500/10',
  };

  return (
    <motion.div
      variants={itemVariants}
      whileHover={{ y: -4, transition: { duration: 0.2 } }}
    >
      <Card className={`relative overflow-hidden border-0 shadow-lg ${bgGlow[color]} hover:shadow-xl transition-shadow duration-300`}>
        <div className={`absolute top-0 left-0 right-0 h-1 bg-gradient-to-r ${gradients[color]}`} />
        <CardContent className="pt-6 pb-5">
          <div className="flex items-start justify-between">
            <div className="space-y-1">
              <p className="text-sm font-medium text-gray-500 dark:text-gray-400">{title}</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white tracking-tight">
                <AnimatedNumber value={value} />
              </p>
              {subtitle && (
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{subtitle}</p>
              )}
            </div>
            <div className={`p-3 rounded-xl bg-gradient-to-br ${gradients[color]} shadow-lg`}>
              <Icon className="w-5 h-5 text-white" />
            </div>
          </div>
          {trend && (
            <div className="flex items-center gap-1.5 mt-3 pt-3 border-t border-gray-100 dark:border-gray-800">
              {trend.positive !== false ? (
                <div className="flex items-center gap-1 px-2 py-0.5 rounded-full bg-green-50 dark:bg-green-900/20">
                  <ArrowUpRight className="w-3 h-3 text-green-600" />
                  <span className="text-xs font-semibold text-green-600">+{trend.value}</span>
                </div>
              ) : (
                <div className="flex items-center gap-1 px-2 py-0.5 rounded-full bg-red-50 dark:bg-red-900/20">
                  <ArrowDownRight className="w-3 h-3 text-red-600" />
                  <span className="text-xs font-semibold text-red-600">{trend.value}</span>
                </div>
              )}
              <span className="text-xs text-gray-500">{trend.label}</span>
            </div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}

// ─── Gauge Chart ────────────────────────────────────────────────────────────

function GaugeChart({ value, label }: { value: number; label: string }) {
  const angle = (value / 100) * 180;
  const radius = 80;
  const strokeWidth = 14;

  const getColor = (val: number) => {
    if (val >= 70) return { color: '#10b981', bg: '#d1fae5' };
    if (val >= 40) return { color: '#f59e0b', bg: '#fef3c7' };
    return { color: '#ef4444', bg: '#fecaca' };
  };

  const { color, bg } = getColor(value);

  const polarToCartesian = (centerX: number, centerY: number, r: number, angleDeg: number) => {
    const rad = ((angleDeg - 90) * Math.PI) / 180;
    return { x: centerX + r * Math.cos(rad), y: centerY + r * Math.sin(rad) };
  };

  const describeArc = (x: number, y: number, r: number, startAng: number, endAng: number) => {
    const start = polarToCartesian(x, y, r, endAng);
    const end = polarToCartesian(x, y, r, startAng);
    const largeArcFlag = endAng - startAng <= 180 ? '0' : '1';
    return ['M', start.x, start.y, 'A', r, r, 0, largeArcFlag, 0, end.x, end.y].join(' ');
  };

  return (
    <div className="flex flex-col items-center">
      <svg width="200" height="120" viewBox="0 0 200 120">
        <path d={describeArc(100, 100, radius, -180, 0)} fill="none" stroke={bg} strokeWidth={strokeWidth} strokeLinecap="round" />
        <motion.path
          d={describeArc(100, 100, radius, -180, -180 + angle)}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: 1.5, ease: 'easeOut' }}
        />
        <text x="100" y="80" textAnchor="middle" className="text-3xl font-bold" fill="currentColor" fontSize="28" fontWeight="700">
          {value.toFixed(1)}%
        </text>
        <text x="100" y="100" textAnchor="middle" fill="#6b7280" fontSize="11">
          {label}
        </text>
      </svg>
    </div>
  );
}

// ─── System Status Indicator ────────────────────────────────────────────────

function SystemStatus() {
  return (
    <div className="flex items-center gap-3">
      <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800">
        <span className="relative flex h-2 w-2">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75" />
          <span className="relative inline-flex rounded-full h-2 w-2 bg-green-500" />
        </span>
        <span className="text-xs font-medium text-green-700 dark:text-green-400">All Systems Online</span>
      </div>
    </div>
  );
}

// ─── Quick Stats Bar ────────────────────────────────────────────────────────

function QuickStatsBar({ overview }: { overview?: AdminOverview }) {
  const items = [
    { label: 'Online Now', value: overview?.active_users_today || 0, icon: Wifi, color: 'text-green-500' },
    { label: 'New Today', value: overview?.new_users_today || 0, icon: UserPlus, color: 'text-blue-500' },
    { label: 'In Progress', value: overview?.active_enrollments || 0, icon: Activity, color: 'text-amber-500' },
    { label: 'XP Awarded', value: overview?.total_xp_awarded || 0, icon: Zap, color: 'text-purple-500' },
  ];

  return (
    <motion.div
      variants={itemVariants}
      className="flex flex-wrap items-center gap-4 px-5 py-3 rounded-xl bg-gray-50 dark:bg-gray-800/50 border border-gray-200 dark:border-gray-700"
    >
      {items.map((item) => (
        <div key={item.label} className="flex items-center gap-2">
          <item.icon className={`w-4 h-4 ${item.color}`} />
          <span className="text-sm font-semibold text-gray-900 dark:text-white">{item.value.toLocaleString()}</span>
          <span className="text-xs text-gray-500">{item.label}</span>
        </div>
      ))}
    </motion.div>
  );
}

// ─── Loading Skeleton ───────────────────────────────────────────────────────

function LoadingSkeleton() {
  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      <div className="animate-pulse space-y-6">
        <div className="flex items-center gap-4">
          <div className="h-12 w-12 bg-gray-200 dark:bg-gray-700 rounded-xl" />
          <div>
            <div className="h-7 bg-gray-200 dark:bg-gray-700 rounded w-56 mb-2" />
            <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-72" />
          </div>
        </div>
        <div className="h-12 bg-gray-200 dark:bg-gray-700 rounded-xl w-full" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-36 bg-gray-200 dark:bg-gray-700 rounded-xl" />
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="h-80 bg-gray-200 dark:bg-gray-700 rounded-xl" />
          <div className="h-80 bg-gray-200 dark:bg-gray-700 rounded-xl" />
        </div>
      </div>
    </div>
  );
}

// ─── Access Denied ──────────────────────────────────────────────────────────

function AccessDenied() {
  const navigate = useNavigate();
  return (
    <div className="min-h-[60vh] flex items-center justify-center px-4">
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        className="text-center max-w-md"
      >
        <div className="w-20 h-20 bg-gradient-to-br from-red-100 to-red-200 dark:from-red-900/30 dark:to-red-800/30 rounded-full flex items-center justify-center mx-auto mb-6">
          <Shield className="w-10 h-10 text-red-500" />
        </div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">Access Denied</h1>
        <p className="text-gray-600 dark:text-gray-400 mb-6">
          You need administrator privileges to view this page.
        </p>
        <button
          onClick={() => navigate('/dashboard')}
          className="px-6 py-2.5 bg-gray-900 dark:bg-white dark:text-gray-900 text-white rounded-lg hover:opacity-90 text-sm font-medium transition-opacity"
        >
          Go to Dashboard
        </button>
      </motion.div>
    </div>
  );
}

// ─── User Management Tab ────────────────────────────────────────────────────

function UserManagementTab() {
  const [searchTerm, setSearchTerm] = useState('');
  const [roleFilter, setRoleFilter] = useState<'all' | 'admin' | 'user'>('all');
  const queryClient = useQueryClient();

  const { data: users = [], isLoading } = useQuery({
    queryKey: ['admin-users', searchTerm, roleFilter],
    queryFn: async () => {
      const params: Record<string, string | number> = { limit: 50 };
      if (searchTerm) params.search = searchTerm;
      if (roleFilter !== 'all') params.role = roleFilter;
      try {
        const res = await client.get('/analytics/users/list/', { params });
        return res.data?.results || res.data || [];
      } catch {
        return [];
      }
    },
  });

  const toggleUserStatus = useMutation({
    mutationFn: async ({ userId, active }: { userId: number; active: boolean }) => {
      await client.patch(`/users/${userId}/`, { is_active: active });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-users'] }),
  });

  return (
    <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-6">
      {/* Search & Filter Bar */}
      <motion.div variants={itemVariants} className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search by email or name..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-10 pr-4 py-2.5 border border-gray-200 dark:border-gray-700 rounded-xl bg-white dark:bg-gray-800 text-sm focus:ring-2 focus:ring-teal-500/20 focus:border-teal-500 transition-all"
          />
        </div>
        <select
          value={roleFilter}
          onChange={(e) => setRoleFilter(e.target.value as 'all' | 'admin' | 'user')}
          className="px-4 py-2.5 border border-gray-200 dark:border-gray-700 rounded-xl bg-white dark:bg-gray-800 text-sm focus:ring-2 focus:ring-teal-500/20 focus:border-teal-500"
        >
          <option value="all">All Roles</option>
          <option value="admin">Admins Only</option>
          <option value="user">Users Only</option>
        </select>
        <button className="px-4 py-2.5 bg-gray-900 dark:bg-white dark:text-gray-900 text-white rounded-xl text-sm font-medium hover:opacity-90 transition-opacity flex items-center gap-2">
          <Download className="w-4 h-4" /> Export
        </button>
      </motion.div>

      {/* User Table */}
      <motion.div variants={itemVariants}>
        <Card className="border-0 shadow-lg overflow-hidden">
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="bg-gray-50 dark:bg-gray-800/80 border-b border-gray-200 dark:border-gray-700">
                    <th className="text-left py-3.5 px-5 text-xs font-semibold text-gray-500 uppercase tracking-wider">User</th>
                    <th className="text-left py-3.5 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Role</th>
                    <th className="text-left py-3.5 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Joined</th>
                    <th className="text-left py-3.5 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Last Login</th>
                    <th className="text-left py-3.5 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Level</th>
                    <th className="text-left py-3.5 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Status</th>
                    <th className="text-right py-3.5 px-5 text-xs font-semibold text-gray-500 uppercase tracking-wider">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100 dark:divide-gray-800">
                  {isLoading ? (
                    Array.from({ length: 5 }).map((_, i) => (
                      <tr key={i} className="animate-pulse">
                        <td className="py-4 px-5"><div className="h-10 bg-gray-100 dark:bg-gray-800 rounded-lg w-40" /></td>
                        <td className="py-4 px-4"><div className="h-6 bg-gray-100 dark:bg-gray-800 rounded w-16" /></td>
                        <td className="py-4 px-4"><div className="h-4 bg-gray-100 dark:bg-gray-800 rounded w-20" /></td>
                        <td className="py-4 px-4"><div className="h-4 bg-gray-100 dark:bg-gray-800 rounded w-20" /></td>
                        <td className="py-4 px-4"><div className="h-4 bg-gray-100 dark:bg-gray-800 rounded w-12" /></td>
                        <td className="py-4 px-4"><div className="h-6 bg-gray-100 dark:bg-gray-800 rounded-full w-16" /></td>
                        <td className="py-4 px-5"><div className="h-6 bg-gray-100 dark:bg-gray-800 rounded w-8 ml-auto" /></td>
                      </tr>
                    ))
                  ) : users.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="py-16 text-center">
                        <Users className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                        <p className="text-gray-500 font-medium">No users found</p>
                        <p className="text-sm text-gray-400 mt-1">Try adjusting your search or filters</p>
                      </td>
                    </tr>
                  ) : (
                    users.map((user: UserRecord) => (
                      <motion.tr
                        key={user.id}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className="hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors"
                      >
                        <td className="py-3.5 px-5">
                          <div className="flex items-center gap-3">
                            <div className="w-9 h-9 rounded-full bg-gradient-to-br from-teal-400 to-blue-500 flex items-center justify-center text-white text-xs font-bold shrink-0">
                              {user.first_name?.charAt(0) || user.email.charAt(0).toUpperCase()}
                            </div>
                            <div>
                              <p className="font-medium text-gray-900 dark:text-white text-sm">
                                {user.first_name} {user.last_name}
                              </p>
                              <p className="text-xs text-gray-500">{user.email}</p>
                            </div>
                          </div>
                        </td>
                        <td className="py-3.5 px-4">
                          <Badge variant={user.is_staff ? 'default' : 'outline'} className="text-xs">
                            {user.is_staff ? 'Admin' : 'User'}
                          </Badge>
                        </td>
                        <td className="py-3.5 px-4 text-sm text-gray-500">
                          {new Date(user.date_joined).toLocaleDateString()}
                        </td>
                        <td className="py-3.5 px-4 text-sm text-gray-500">
                          {user.last_login ? new Date(user.last_login).toLocaleDateString() : '—'}
                        </td>
                        <td className="py-3.5 px-4">
                          <div className="flex items-center gap-1.5">
                            <div className="w-6 h-6 rounded-md bg-purple-100 dark:bg-purple-900/30 flex items-center justify-center">
                              <span className="text-xs font-bold text-purple-600">{user.profile?.level || 1}</span>
                            </div>
                            <span className="text-xs text-gray-500">{user.profile?.xp || 0} XP</span>
                          </div>
                        </td>
                        <td className="py-3.5 px-4">
                          <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${
                            user.is_active
                              ? 'bg-green-50 text-green-700 dark:bg-green-900/20 dark:text-green-400'
                              : 'bg-red-50 text-red-700 dark:bg-red-900/20 dark:text-red-400'
                          }`}>
                            <span className={`w-1.5 h-1.5 rounded-full ${user.is_active ? 'bg-green-500' : 'bg-red-500'}`} />
                            {user.is_active ? 'Active' : 'Disabled'}
                          </span>
                        </td>
                        <td className="py-3.5 px-5 text-right">
                          <div className="flex items-center justify-end gap-1">
                            <button
                              onClick={() => toggleUserStatus.mutate({ userId: user.id, active: !user.is_active })}
                              className={`p-1.5 rounded-lg transition-colors ${
                                user.is_active
                                  ? 'hover:bg-red-50 dark:hover:bg-red-900/20 text-gray-400 hover:text-red-500'
                                  : 'hover:bg-green-50 dark:hover:bg-green-900/20 text-gray-400 hover:text-green-500'
                              }`}
                              title={user.is_active ? 'Deactivate' : 'Activate'}
                            >
                              {user.is_active ? <ToggleRight className="w-5 h-5 text-green-500" /> : <ToggleLeft className="w-5 h-5" />}
                            </button>
                            <button className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 text-gray-400 hover:text-gray-600">
                              <MoreHorizontal className="w-4 h-4" />
                            </button>
                          </div>
                        </td>
                      </motion.tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

// ─── Course Management Tab ──────────────────────────────────────────────────

function CourseManagementTab() {
  const { data: courses = [], isLoading } = useQuery({
    queryKey: ['admin-courses-list'],
    queryFn: async () => {
      try {
        const res = await client.get('/courses/', { params: { limit: 50 } });
        return res.data?.results || res.data || [];
      } catch {
        return [];
      }
    },
  });

  return (
    <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-6">
      {/* Actions Bar */}
      <motion.div variants={itemVariants} className="flex items-center justify-between">
        <div className="flex gap-3">
          <a
            href="/admin/simulations/generate"
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-teal-500 to-emerald-600 text-white rounded-xl hover:shadow-lg hover:shadow-teal-500/25 text-sm font-medium transition-all"
          >
            <Brain className="w-4 h-4" /> AI Generate Course
          </a>
          <button className="inline-flex items-center gap-2 px-4 py-2.5 border border-gray-200 dark:border-gray-700 rounded-xl hover:bg-gray-50 dark:hover:bg-gray-800 text-sm font-medium transition-colors">
            <PlusCircle className="w-4 h-4" /> Manual Create
          </button>
        </div>
        <div className="flex items-center gap-2 text-sm text-gray-500">
          <BookOpen className="w-4 h-4" />
          <span className="font-medium">{courses.length}</span> courses total
        </div>
      </motion.div>

      {/* Courses Grid */}
      <motion.div variants={itemVariants}>
        <Card className="border-0 shadow-lg overflow-hidden">
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="bg-gray-50 dark:bg-gray-800/80 border-b border-gray-200 dark:border-gray-700">
                    <th className="text-left py-3.5 px-5 text-xs font-semibold text-gray-500 uppercase tracking-wider">Course</th>
                    <th className="text-left py-3.5 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Category</th>
                    <th className="text-left py-3.5 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Difficulty</th>
                    <th className="text-right py-3.5 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Enrollments</th>
                    <th className="text-right py-3.5 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Rating</th>
                    <th className="text-left py-3.5 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Status</th>
                    <th className="text-right py-3.5 px-5 text-xs font-semibold text-gray-500 uppercase tracking-wider">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100 dark:divide-gray-800">
                  {isLoading ? (
                    Array.from({ length: 4 }).map((_, i) => (
                      <tr key={i} className="animate-pulse">
                        <td className="py-4 px-5"><div className="h-10 bg-gray-100 dark:bg-gray-800 rounded-lg w-48" /></td>
                        <td className="py-4 px-4"><div className="h-4 bg-gray-100 dark:bg-gray-800 rounded w-20" /></td>
                        <td className="py-4 px-4"><div className="h-6 bg-gray-100 dark:bg-gray-800 rounded-full w-20" /></td>
                        <td className="py-4 px-4"><div className="h-4 bg-gray-100 dark:bg-gray-800 rounded w-12 ml-auto" /></td>
                        <td className="py-4 px-4"><div className="h-4 bg-gray-100 dark:bg-gray-800 rounded w-12 ml-auto" /></td>
                        <td className="py-4 px-4"><div className="h-6 bg-gray-100 dark:bg-gray-800 rounded-full w-20" /></td>
                        <td className="py-4 px-5"><div className="h-6 bg-gray-100 dark:bg-gray-800 rounded w-16 ml-auto" /></td>
                      </tr>
                    ))
                  ) : courses.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="py-16 text-center">
                        <BookOpen className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                        <p className="text-gray-500 font-medium">No courses yet</p>
                        <p className="text-sm text-gray-400 mt-1">Create your first course with AI</p>
                      </td>
                    </tr>
                  ) : (
                    courses.map((course: any) => (
                      <tr key={course.id} className="hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors">
                        <td className="py-3.5 px-5">
                          <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-teal-400 to-blue-500 flex items-center justify-center text-white text-xs font-bold shadow-sm">
                              {course.title?.charAt(0) || 'C'}
                            </div>
                            <div>
                              <p className="font-medium text-gray-900 dark:text-white text-sm">{course.title}</p>
                              <p className="text-xs text-gray-500">{course.total_cards || 0} cards</p>
                            </div>
                          </div>
                        </td>
                        <td className="py-3.5 px-4 text-sm text-gray-600 dark:text-gray-400">
                          {course.category?.title || course.category || '—'}
                        </td>
                        <td className="py-3.5 px-4">
                          <Badge variant="outline" className={`text-xs ${
                            course.difficulty === 'beginner' ? 'bg-green-50 text-green-700 border-green-200 dark:bg-green-900/20 dark:text-green-400 dark:border-green-800' :
                            course.difficulty === 'intermediate' ? 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-900/20 dark:text-amber-400 dark:border-amber-800' :
                            'bg-red-50 text-red-700 border-red-200 dark:bg-red-900/20 dark:text-red-400 dark:border-red-800'
                          }`}>
                            {course.difficulty || 'N/A'}
                          </Badge>
                        </td>
                        <td className="py-3.5 px-4 text-right text-sm font-semibold text-gray-900 dark:text-white">
                          {course.enrollment_count?.toLocaleString() || 0}
                        </td>
                        <td className="py-3.5 px-4 text-right text-sm">
                          <span className="text-amber-500">★</span> {course.avg_rating?.toFixed(1) || '—'}
                        </td>
                        <td className="py-3.5 px-4">
                          <Badge variant="outline" className={`text-xs ${
                            course.is_published
                              ? 'bg-green-50 text-green-700 border-green-200 dark:bg-green-900/20 dark:text-green-400 dark:border-green-800'
                              : 'bg-gray-100 text-gray-600 border-gray-200 dark:bg-gray-800 dark:text-gray-400 dark:border-gray-700'
                          }`}>
                            {course.is_published ? 'Published' : 'Draft'}
                          </Badge>
                        </td>
                        <td className="py-3.5 px-5 text-right">
                          <div className="flex items-center justify-end gap-1">
                            <a href={`/courses/${course.slug}`} className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 text-gray-400 hover:text-teal-600 transition-colors">
                              <Eye className="w-4 h-4" />
                            </a>
                            <button className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 text-gray-400 hover:text-blue-600 transition-colors">
                              <Edit className="w-4 h-4" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

// ─── Content Queue Tab ──────────────────────────────────────────────────────

function ContentQueueTab() {
  const { data: queue = [], isLoading } = useQuery({
    queryKey: ['admin-content-queue'],
    queryFn: async () => {
      try {
        const res = await client.get('/courses/', { params: { status: 'draft', limit: 20 } });
        return res.data?.results || res.data || [];
      } catch {
        return [];
      }
    },
  });

  return (
    <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-6">
      {/* Queue Stats */}
      <motion.div variants={itemVariants} className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        {[
          { label: 'AI Generating', value: 0, icon: Brain, gradient: 'from-purple-500 to-violet-600', bg: 'bg-purple-50 dark:bg-purple-900/20' },
          { label: 'Awaiting Review', value: queue.length, icon: Eye, gradient: 'from-blue-500 to-indigo-600', bg: 'bg-blue-50 dark:bg-blue-900/20' },
          { label: 'Quality Issues', value: 0, icon: AlertTriangle, gradient: 'from-amber-500 to-orange-600', bg: 'bg-amber-50 dark:bg-amber-900/20' },
          { label: 'Published Today', value: 0, icon: CheckCircle, gradient: 'from-green-500 to-emerald-600', bg: 'bg-green-50 dark:bg-green-900/20' },
        ].map((stat) => (
          <Card key={stat.label} className="border-0 shadow-md hover:shadow-lg transition-shadow">
            <CardContent className="pt-5 pb-4">
              <div className="flex items-center gap-3">
                <div className={`p-2.5 rounded-xl ${stat.bg}`}>
                  <stat.icon className="w-5 h-5" style={{ color: 'currentColor' }} />
                </div>
                <div>
                  <p className="text-xs text-gray-500 font-medium">{stat.label}</p>
                  <p className="text-xl font-bold text-gray-900 dark:text-white">{stat.value}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </motion.div>

      {/* Content List */}
      <motion.div variants={itemVariants}>
        <Card className="border-0 shadow-lg">
          <CardHeader className="border-b border-gray-100 dark:border-gray-800">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-lg">Content Pipeline</CardTitle>
                <CardDescription>AI-generated and manually created content awaiting action</CardDescription>
              </div>
              <button className="px-4 py-2 text-sm font-medium text-teal-600 hover:bg-teal-50 dark:hover:bg-teal-900/20 rounded-lg transition-colors">
                View All
              </button>
            </div>
          </CardHeader>
          <CardContent className="p-5">
            {isLoading ? (
              <div className="space-y-3">
                {Array.from({ length: 3 }).map((_, i) => (
                  <div key={i} className="animate-pulse flex items-center gap-4 p-4 rounded-xl bg-gray-50 dark:bg-gray-800/50">
                    <div className="w-10 h-10 bg-gray-200 dark:bg-gray-700 rounded-xl" />
                    <div className="flex-1">
                      <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-48 mb-2" />
                      <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-32" />
                    </div>
                  </div>
                ))}
              </div>
            ) : queue.length === 0 ? (
              <div className="py-16 text-center">
                <div className="w-16 h-16 bg-green-50 dark:bg-green-900/20 rounded-full flex items-center justify-center mx-auto mb-4">
                  <CheckCircle className="w-8 h-8 text-green-500" />
                </div>
                <p className="text-gray-900 dark:text-white font-semibold text-lg">All caught up!</p>
                <p className="text-sm text-gray-500 mt-1">No content pending review</p>
              </div>
            ) : (
              <div className="space-y-3">
                {queue.map((item: any, i: number) => (
                  <motion.div
                    key={item.id}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.05 }}
                    className="flex items-center justify-between p-4 rounded-xl border border-gray-200 dark:border-gray-700 hover:border-teal-200 dark:hover:border-teal-800 hover:bg-teal-50/30 dark:hover:bg-teal-900/10 transition-all group"
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-teal-400 to-blue-500 flex items-center justify-center text-white text-xs font-bold shadow-sm">
                        {item.title?.charAt(0) || '?'}
                      </div>
                      <div>
                        <p className="font-medium text-gray-900 dark:text-white text-sm group-hover:text-teal-700 dark:group-hover:text-teal-400 transition-colors">{item.title}</p>
                        <p className="text-xs text-gray-500 mt-0.5">
                          {item.difficulty || 'course'} • {item.total_cards || 0} cards
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <Badge variant="outline" className="text-xs bg-gray-50 text-gray-600 dark:bg-gray-800 dark:text-gray-400">
                        Draft
                      </Badge>
                      <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                        <button className="p-1.5 rounded-lg bg-green-50 hover:bg-green-100 dark:bg-green-900/20 text-green-600" title="Publish">
                          <CheckCircle className="w-4 h-4" />
                        </button>
                        <a href={`/courses/${item.slug}`} className="p-1.5 rounded-lg bg-blue-50 hover:bg-blue-100 dark:bg-blue-900/20 text-blue-600" title="Preview">
                          <Eye className="w-4 h-4" />
                        </a>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

// ─── Platform Settings Tab ──────────────────────────────────────────────────

function PlatformSettingsTab() {
  const [aiModel, setAiModel] = useState('nova-lite');
  const [tourEnabled, setTourEnabled] = useState(true);
  const [maintenanceMode, setMaintenanceMode] = useState(false);

  return (
    <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-6 max-w-3xl">
      {/* AI Configuration */}
      <motion.div variants={itemVariants}>
        <Card className="border-0 shadow-lg overflow-hidden">
          <div className="h-1 bg-gradient-to-r from-purple-500 to-violet-600" />
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <div className="p-2 rounded-lg bg-purple-50 dark:bg-purple-900/20">
                <Brain className="w-5 h-5 text-purple-600" />
              </div>
              AI Configuration
            </CardTitle>
            <CardDescription>Manage AI model routing and generation settings</CardDescription>
          </CardHeader>
          <CardContent className="space-y-1">
            {[
              {
                label: 'Primary AI Model',
                description: 'Used for course generation and coaching',
                control: (
                  <select
                    value={aiModel}
                    onChange={(e) => setAiModel(e.target.value)}
                    className="px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg text-sm bg-white dark:bg-gray-800 focus:ring-2 focus:ring-purple-500/20 focus:border-purple-500"
                  >
                    <option value="nova-lite">Amazon Nova Lite</option>
                    <option value="deepseek">DeepSeek v3.2</option>
                    <option value="llama4">Llama 4 Maverick</option>
                  </select>
                ),
              },
              {
                label: 'Quality Gate',
                description: 'Minimum quality score to auto-publish (0-100)',
                control: (
                  <input
                    type="number"
                    defaultValue={70}
                    min={0}
                    max={100}
                    className="w-20 px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg text-sm bg-white dark:bg-gray-800 text-center focus:ring-2 focus:ring-purple-500/20 focus:border-purple-500"
                  />
                ),
              },
            ].map((item) => (
              <div key={item.label} className="flex items-center justify-between py-4 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <div>
                  <p className="font-medium text-sm text-gray-900 dark:text-white">{item.label}</p>
                  <p className="text-xs text-gray-500 mt-0.5">{item.description}</p>
                </div>
                {item.control}
              </div>
            ))}
          </CardContent>
        </Card>
      </motion.div>

      {/* Feature Flags */}
      <motion.div variants={itemVariants}>
        <Card className="border-0 shadow-lg overflow-hidden">
          <div className="h-1 bg-gradient-to-r from-teal-500 to-emerald-600" />
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <div className="p-2 rounded-lg bg-teal-50 dark:bg-teal-900/20">
                <Settings className="w-5 h-5 text-teal-600" />
              </div>
              Feature Flags
            </CardTitle>
            <CardDescription>Enable or disable platform features</CardDescription>
          </CardHeader>
          <CardContent className="space-y-1">
            {[
              { name: 'Guided Tour', description: 'Auto-start tour for new users', enabled: tourEnabled, toggle: () => setTourEnabled(!tourEnabled) },
              { name: 'AI Coach (Masar)', description: 'AI-powered learning assistant', enabled: true, toggle: () => {} },
              { name: 'Simulations', description: 'Interactive scenario simulations', enabled: true, toggle: () => {} },
              { name: 'Career Paths', description: 'Career roadmap feature', enabled: true, toggle: () => {} },
              { name: 'Maintenance Mode', description: 'Show maintenance page to non-admins', enabled: maintenanceMode, toggle: () => setMaintenanceMode(!maintenanceMode) },
            ].map((flag) => (
              <div key={flag.name} className="flex items-center justify-between py-4 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <div>
                  <p className="font-medium text-sm text-gray-900 dark:text-white">{flag.name}</p>
                  <p className="text-xs text-gray-500 mt-0.5">{flag.description}</p>
                </div>
                <button
                  onClick={flag.toggle}
                  className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors duration-200 ${
                    flag.enabled ? 'bg-teal-500' : 'bg-gray-300 dark:bg-gray-600'
                  }`}
                >
                  <span className={`inline-block h-4 w-4 transform rounded-full bg-white shadow-sm transition-transform duration-200 ${
                    flag.enabled ? 'translate-x-6' : 'translate-x-1'
                  }`} />
                </button>
              </div>
            ))}
          </CardContent>
        </Card>
      </motion.div>

      {/* Platform Info */}
      <motion.div variants={itemVariants}>
        <Card className="border-0 shadow-lg overflow-hidden">
          <div className="h-1 bg-gradient-to-r from-blue-500 to-indigo-600" />
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <div className="p-2 rounded-lg bg-blue-50 dark:bg-blue-900/20">
                <Globe className="w-5 h-5 text-blue-600" />
              </div>
              Platform Info
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-5">
              {[
                { label: 'Version', value: '1.0.0', icon: Package },
                { label: 'Environment', value: 'Production', icon: Server },
                { label: 'Backend', value: 'Django 5.2', icon: Database },
                { label: 'Frontend', value: 'React 18', icon: LayoutDashboard },
                { label: 'Database', value: 'PostgreSQL', icon: Database },
                { label: 'Languages', value: 'EN / AR', icon: Globe },
              ].map((info) => (
                <div key={info.label} className="flex items-start gap-3 p-3 rounded-xl bg-gray-50 dark:bg-gray-800/50">
                  <info.icon className="w-4 h-4 text-gray-400 mt-0.5" />
                  <div>
                    <p className="text-xs text-gray-500">{info.label}</p>
                    <p className="text-sm font-semibold text-gray-900 dark:text-white">{info.value}</p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

// ─── Notifications Tab ──────────────────────────────────────────────────────

function NotificationsTab() {
  const [title, setTitle] = useState('');
  const [message, setMessage] = useState('');
  const [audience, setAudience] = useState('all');

  return (
    <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-6">
      {/* Quick Send */}
      <motion.div variants={itemVariants}>
        <Card className="border-0 shadow-lg overflow-hidden">
          <div className="h-1 bg-gradient-to-r from-amber-500 to-orange-600" />
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <div className="p-2 rounded-lg bg-amber-50 dark:bg-amber-900/20">
                <Send className="w-5 h-5 text-amber-600" />
              </div>
              Send Notification
            </CardTitle>
            <CardDescription>Send a notification to all users or a specific group</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5 block">Title</label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Notification title..."
                className="w-full px-4 py-2.5 border border-gray-200 dark:border-gray-700 rounded-xl bg-white dark:bg-gray-800 text-sm focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500 transition-all"
              />
            </div>
            <div>
              <label className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5 block">Message</label>
              <textarea
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Write your message..."
                rows={4}
                className="w-full px-4 py-2.5 border border-gray-200 dark:border-gray-700 rounded-xl bg-white dark:bg-gray-800 text-sm resize-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500 transition-all"
              />
            </div>
            <div className="flex items-center gap-4 pt-2">
              <select
                value={audience}
                onChange={(e) => setAudience(e.target.value)}
                className="px-4 py-2.5 border border-gray-200 dark:border-gray-700 rounded-xl bg-white dark:bg-gray-800 text-sm focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
              >
                <option value="all">All Users</option>
                <option value="active">Active This Week</option>
                <option value="inactive">Inactive (30+ days)</option>
                <option value="admins">Admins Only</option>
              </select>
              <button
                disabled={!title || !message}
                className="px-6 py-2.5 bg-gradient-to-r from-amber-500 to-orange-600 text-white rounded-xl hover:shadow-lg hover:shadow-amber-500/25 text-sm font-medium transition-all disabled:opacity-50 disabled:cursor-not-allowed disabled:shadow-none flex items-center gap-2"
              >
                <Send className="w-4 h-4" /> Send Notification
              </button>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      {/* Recent Notifications */}
      <motion.div variants={itemVariants}>
        <Card className="border-0 shadow-lg">
          <CardHeader>
            <CardTitle className="text-lg">Recent Notifications Sent</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="py-16 text-center">
              <div className="w-16 h-16 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center mx-auto mb-4">
                <Mail className="w-8 h-8 text-gray-300" />
              </div>
              <p className="text-gray-500 font-medium">No notifications sent yet</p>
              <p className="text-sm text-gray-400 mt-1">Use the form above to send your first notification</p>
            </div>
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}

// ─── Main Admin Dashboard ───────────────────────────────────────────────────

export default function AdminDashboard() {
  const navigate = useNavigate();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate('/login');
    }
  }, [isAuthenticated, authLoading, navigate]);

  const isAdmin = user?.is_staff || user?.is_superuser;

  const { data: overviewData, isLoading: overviewLoading, refetch } = useQuery({
    queryKey: ['admin-overview'],
    queryFn: async () => {
      const response = await client.get<AdminOverview>('/analytics/overview/');
      return response.data;
    },
    enabled: !!isAdmin,
  });

  const { data: userGrowthData } = useQuery({
    queryKey: ['admin-user-growth'],
    queryFn: async () => {
      const response = await client.get<UserGrowthPoint[]>('/analytics/users/', {
        params: { period: 'month' },
      });
      return response.data;
    },
    enabled: !!isAdmin,
  });

  const { data: courseData } = useQuery({
    queryKey: ['admin-course-performance'],
    queryFn: async () => {
      const response = await client.get<CoursePerformance[]>('/analytics/courses/', {
        params: { limit: 10, sort_by: 'enrollments' },
      });
      return response.data;
    },
    enabled: !!isAdmin,
  });

  if (authLoading) return <LoadingSkeleton />;
  if (!isAdmin) return <AccessDenied />;

  const overview = overviewData;
  const userGrowth = userGrowthData || [];
  const courses = courseData || [];

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  };

  const COLORS = ['#14b8a6', '#3b82f6', '#f59e0b', '#10b981', '#8b5cf6', '#ef4444'];

  return (
    <div className="min-h-screen bg-gray-50/50 dark:bg-gray-900">
      <div className="container mx-auto px-4 py-8 max-w-7xl">
        <SEO title="Admin Dashboard" description="Platform analytics and administration dashboard" url="/admin" />

        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className="p-3 rounded-2xl bg-gradient-to-br from-teal-500 to-emerald-600 shadow-lg shadow-teal-500/20">
                <BarChart3 className="w-7 h-7 text-white" />
              </div>
              <div>
                <h1 className="text-2xl sm:text-3xl font-bold text-gray-900 dark:text-white">
                  Admin Control Center
                </h1>
                <p className="text-sm text-gray-500 dark:text-gray-400 mt-0.5">
                  Platform management, analytics & configuration
                </p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <SystemStatus />
              <button
                onClick={() => refetch()}
                className="p-2.5 rounded-xl border border-gray-200 dark:border-gray-700 hover:bg-white dark:hover:bg-gray-800 hover:shadow-md transition-all text-gray-500 hover:text-teal-600"
                title="Refresh data"
              >
                <RefreshCw className="w-4 h-4" />
              </button>
            </div>
          </div>
        </motion.div>

        {/* Main Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
            <TabsList className="bg-white dark:bg-gray-800 p-1.5 rounded-2xl shadow-sm border border-gray-200 dark:border-gray-700 w-full sm:w-auto flex-wrap h-auto gap-1">
              {[
                { value: 'overview', icon: BarChart3, label: 'Overview' },
                { value: 'users', icon: Users, label: 'Users' },
                { value: 'courses', icon: BookOpen, label: 'Courses' },
                { value: 'content', icon: FileText, label: 'Content' },
                { value: 'notifications', icon: Bell, label: 'Notifications' },
                { value: 'settings', icon: Settings, label: 'Settings' },
              ].map((tab) => (
                <TabsTrigger
                  key={tab.value}
                  value={tab.value}
                  className="rounded-xl gap-2 px-4 py-2 text-sm data-[state=active]:bg-gradient-to-r data-[state=active]:from-teal-500 data-[state=active]:to-emerald-600 data-[state=active]:text-white data-[state=active]:shadow-md data-[state=active]:shadow-teal-500/20 transition-all"
                >
                  <tab.icon className="w-4 h-4" />
                  <span className="hidden sm:inline">{tab.label}</span>
                </TabsTrigger>
              ))}
            </TabsList>
          </motion.div>

          {/* ─── Overview Tab ─────────────────────────────────────────── */}
          <TabsContent value="overview">
            <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-6">
              {/* Quick Stats Bar */}
              <QuickStatsBar overview={overview} />

              {/* Quick Actions */}
              <motion.div variants={itemVariants} className="flex flex-wrap gap-3">
                <a href="/admin/challenges" className="inline-flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-teal-500 to-emerald-600 text-white rounded-xl hover:shadow-lg hover:shadow-teal-500/25 text-sm font-medium transition-all">
                  <Award className="w-4 h-4" /> Manage Challenges
                </a>
                <a href="/admin/simulations/generate" className="inline-flex items-center gap-2 px-5 py-2.5 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-xl hover:border-teal-300 dark:hover:border-teal-700 hover:shadow-md text-sm font-medium transition-all">
                  <Sparkles className="w-4 h-4 text-purple-500" /> Generate Simulations
                </a>
                <a href="/admin/challenges" className="inline-flex items-center gap-2 px-5 py-2.5 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-xl hover:border-teal-300 dark:hover:border-teal-700 hover:shadow-md text-sm font-medium transition-all">
                  <Package className="w-4 h-4 text-blue-500" /> Manage Bundles
                </a>
              </motion.div>

              {/* Stats Grid */}
              <motion.div variants={containerVariants} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <StatCard
                  title="Total Users"
                  value={overview?.total_users || 0}
                  subtitle={`${overview?.new_users_monthly || 0} new this month`}
                  icon={Users}
                  color="teal"
                  trend={overview?.new_users_weekly ? { value: overview.new_users_weekly, label: 'this week', positive: true } : undefined}
                  index={0}
                />
                <StatCard
                  title="Active Users"
                  value={overview?.active_users_monthly || 0}
                  subtitle={`${overview?.active_users_today || 0} active today`}
                  icon={Activity}
                  color="blue"
                  index={1}
                />
                <StatCard
                  title="Total Courses"
                  value={overview?.total_courses || 0}
                  subtitle={`${overview?.total_enrollments?.toLocaleString() || 0} enrollments`}
                  icon={BookOpen}
                  color="amber"
                  index={2}
                />
                <StatCard
                  title="Completions"
                  value={overview?.total_completions || 0}
                  subtitle={`${overview?.active_enrollments?.toLocaleString() || 0} in progress`}
                  icon={GraduationCap}
                  color="green"
                  index={3}
                />
              </motion.div>

              {/* Charts Section */}
              <motion.div variants={itemVariants} className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* User Growth Chart */}
                <Card className="border-0 shadow-lg overflow-hidden">
                  <div className="h-1 bg-gradient-to-r from-teal-500 to-emerald-600" />
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2 text-lg">
                      <div className="p-1.5 rounded-lg bg-teal-50 dark:bg-teal-900/20">
                        <TrendingUp className="w-4 h-4 text-teal-600" />
                      </div>
                      User Growth
                    </CardTitle>
                    <CardDescription>New registrations over the last 30 days</CardDescription>
                  </CardHeader>
                  <CardContent>
                    {userGrowth.length > 0 ? (
                      <ResponsiveContainer width="100%" height={280}>
                        <AreaChart data={userGrowth}>
                          <defs>
                            <linearGradient id="colorGrowth" x1="0" y1="0" x2="0" y2="1">
                              <stop offset="5%" stopColor="#14b8a6" stopOpacity={0.2} />
                              <stop offset="95%" stopColor="#14b8a6" stopOpacity={0} />
                            </linearGradient>
                          </defs>
                          <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" vertical={false} />
                          <XAxis dataKey="date" tickFormatter={formatDate} tick={{ fill: '#9ca3af', fontSize: 11 }} axisLine={false} tickLine={false} />
                          <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} axisLine={false} tickLine={false} />
                          <Tooltip
                            contentStyle={{ backgroundColor: 'white', border: 'none', borderRadius: '12px', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}
                            labelFormatter={formatDate}
                          />
                          <Area type="monotone" dataKey="new_users" stroke="#14b8a6" strokeWidth={2.5} fill="url(#colorGrowth)" name="New Users" dot={false} activeDot={{ r: 5, strokeWidth: 2, fill: 'white' }} />
                        </AreaChart>
                      </ResponsiveContainer>
                    ) : (
                      <div className="h-[280px] flex flex-col items-center justify-center text-gray-400">
                        <TrendingUp className="w-10 h-10 mb-2" />
                        <p className="text-sm">No growth data available</p>
                      </div>
                    )}
                  </CardContent>
                </Card>

                {/* Completion Rate Gauge */}
                <Card className="border-0 shadow-lg overflow-hidden">
                  <div className="h-1 bg-gradient-to-r from-amber-500 to-orange-600" />
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2 text-lg">
                      <div className="p-1.5 rounded-lg bg-amber-50 dark:bg-amber-900/20">
                        <Award className="w-4 h-4 text-amber-600" />
                      </div>
                      Platform Health
                    </CardTitle>
                    <CardDescription>Completion rate and engagement metrics</CardDescription>
                  </CardHeader>
                  <CardContent className="flex flex-col items-center justify-center py-4">
                    <GaugeChart value={overview?.overall_completion_rate || 0} label="Course Completion Rate" />
                    <div className="grid grid-cols-3 gap-6 mt-8 w-full max-w-sm">
                      {[
                        { value: overview?.total_xp_awarded || 0, label: 'Total XP', icon: Zap, color: 'text-purple-500' },
                        { value: overview?.total_badges_earned || 0, label: 'Badges', icon: Award, color: 'text-amber-500' },
                        { value: overview?.new_users_weekly || 0, label: 'New/Week', icon: UserPlus, color: 'text-teal-500' },
                      ].map((metric) => (
                        <div key={metric.label} className="text-center p-3 rounded-xl bg-gray-50 dark:bg-gray-800/50">
                          <metric.icon className={`w-4 h-4 mx-auto mb-1 ${metric.color}`} />
                          <p className="text-lg font-bold text-gray-900 dark:text-white">{metric.value.toLocaleString()}</p>
                          <p className="text-xs text-gray-500">{metric.label}</p>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </motion.div>

              {/* Course Performance */}
              <motion.div variants={itemVariants}>
                <Card className="border-0 shadow-lg overflow-hidden">
                  <div className="h-1 bg-gradient-to-r from-blue-500 to-indigo-600" />
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div>
                        <CardTitle className="flex items-center gap-2 text-lg">
                          <div className="p-1.5 rounded-lg bg-blue-50 dark:bg-blue-900/20">
                            <BookOpen className="w-4 h-4 text-blue-600" />
                          </div>
                          Course Performance
                        </CardTitle>
                        <CardDescription>Top courses by enrollment and engagement</CardDescription>
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <Tabs defaultValue="chart">
                      <TabsList className="mb-4 bg-gray-100 dark:bg-gray-800 rounded-xl p-1">
                        <TabsTrigger value="chart" className="rounded-lg text-sm">Chart View</TabsTrigger>
                        <TabsTrigger value="table" className="rounded-lg text-sm">Table View</TabsTrigger>
                      </TabsList>

                      <TabsContent value="chart">
                        {courses.length > 0 ? (
                          <ResponsiveContainer width="100%" height={380}>
                            <BarChart data={courses} layout="vertical" margin={{ left: 20 }}>
                              <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" horizontal={false} />
                              <XAxis type="number" tick={{ fill: '#9ca3af', fontSize: 11 }} axisLine={false} tickLine={false} />
                              <YAxis
                                type="category"
                                dataKey="course_title"
                                width={160}
                                tick={{ fill: '#6b7280', fontSize: 11 }}
                                tickFormatter={(v: string) => v.length > 22 ? `${v.slice(0, 22)}...` : v}
                                axisLine={false}
                                tickLine={false}
                              />
                              <Tooltip
                                contentStyle={{ backgroundColor: 'white', border: 'none', borderRadius: '12px', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}
                              />
                              <Legend wrapperStyle={{ paddingTop: '16px' }} />
                              <Bar dataKey="total_enrollments" fill="#14b8a6" name="Total Enrolled" radius={[0, 6, 6, 0]} />
                              <Bar dataKey="active_enrollments" fill="#3b82f6" name="Active" radius={[0, 6, 6, 0]} />
                            </BarChart>
                          </ResponsiveContainer>
                        ) : (
                          <div className="h-[380px] flex flex-col items-center justify-center text-gray-400">
                            <BarChart3 className="w-10 h-10 mb-2" />
                            <p className="text-sm">No course data available</p>
                          </div>
                        )}
                      </TabsContent>

                      <TabsContent value="table">
                        <div className="overflow-x-auto rounded-xl border border-gray-200 dark:border-gray-700">
                          <table className="w-full">
                            <thead>
                              <tr className="bg-gray-50 dark:bg-gray-800/80">
                                <th className="text-left py-3 px-4 font-semibold text-gray-600 dark:text-gray-300 text-xs uppercase tracking-wider">Course</th>
                                <th className="text-right py-3 px-4 font-semibold text-gray-600 dark:text-gray-300 text-xs uppercase tracking-wider">Enrolled</th>
                                <th className="text-right py-3 px-4 font-semibold text-gray-600 dark:text-gray-300 text-xs uppercase tracking-wider">Active</th>
                                <th className="text-right py-3 px-4 font-semibold text-gray-600 dark:text-gray-300 text-xs uppercase tracking-wider">Completion</th>
                                <th className="text-right py-3 px-4 font-semibold text-gray-600 dark:text-gray-300 text-xs uppercase tracking-wider">Rating</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-100 dark:divide-gray-800">
                              {courses.map((course, i) => (
                                <tr key={course.course_id} className="hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors">
                                  <td className="py-3 px-4">
                                    <div className="flex items-center gap-2">
                                      <span className="text-gray-400 font-mono text-xs w-5">#{i + 1}</span>
                                      <a href={`/courses/${course.course_slug}`} className="text-teal-600 hover:text-teal-700 font-medium text-sm hover:underline">
                                        {course.course_title}
                                      </a>
                                    </div>
                                  </td>
                                  <td className="py-3 px-4 text-right font-semibold text-sm">{course.total_enrollments.toLocaleString()}</td>
                                  <td className="py-3 px-4 text-right text-gray-500 text-sm">{course.active_enrollments.toLocaleString()}</td>
                                  <td className="py-3 px-4 text-right">
                                    <Badge variant="outline" className={`text-xs ${
                                      course.completion_rate >= 70 ? 'bg-green-50 text-green-700 border-green-200' :
                                      course.completion_rate >= 40 ? 'bg-amber-50 text-amber-700 border-amber-200' :
                                      'bg-red-50 text-red-700 border-red-200'
                                    }`}>
                                      {course.completion_rate.toFixed(1)}%
                                    </Badge>
                                  </td>
                                  <td className="py-3 px-4 text-right text-sm">
                                    <span className="text-amber-500">★</span> {course.avg_rating.toFixed(1)}
                                    <span className="text-gray-400 text-xs ml-1">({course.total_reviews})</span>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </TabsContent>
                    </Tabs>
                  </CardContent>
                </Card>
              </motion.div>
            </motion.div>
          </TabsContent>

          {/* ─── Other Tabs ────────────────────────────────────────────── */}
          <TabsContent value="users">
            <UserManagementTab />
          </TabsContent>

          <TabsContent value="courses">
            <CourseManagementTab />
          </TabsContent>

          <TabsContent value="content">
            <ContentQueueTab />
          </TabsContent>

          <TabsContent value="notifications">
            <NotificationsTab />
          </TabsContent>

          <TabsContent value="settings">
            <PlatformSettingsTab />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
