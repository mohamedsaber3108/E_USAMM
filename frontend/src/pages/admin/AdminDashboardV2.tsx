import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  Users,
  UserPlus,
  BookOpen,
  GraduationCap,
  Activity,
  TrendingUp,
  Zap,
  Award,
  BarChart3,
  Wifi,
  ArrowUpRight,
  RefreshCw,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import client from '@/api/client';
import { useState, useEffect } from 'react';
import SEO from '@/components/SEO';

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
}

// ─── Animations ─────────────────────────────────────────────────────────────

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.05, delayChildren: 0.1 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 15 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

// ─── Animated Counter ───────────────────────────────────────────────────────

function AnimatedNumber({ value, duration = 1.2 }: { value: number; duration?: number }) {
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    if (value === 0) {
      setDisplay(0);
      return;
    }
    const start = performance.now();
    const step = (now: number) => {
      const progress = Math.min((now - start) / (duration * 1000), 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Math.floor(value * eased));
      if (progress < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }, [value, duration]);

  return <>{display.toLocaleString()}</>;
}

// ─── Stat Card ──────────────────────────────────────────────────────────────

function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  gradient,
}: {
  title: string;
  value: number;
  subtitle?: string;
  icon: React.ElementType;
  trend?: { value: number; label: string };
  gradient: string;
}) {
  return (
    <motion.div variants={itemVariants} whileHover={{ y: -4, transition: { duration: 0.2 } }}>
      <Card className="relative overflow-hidden border-0 shadow-lg hover:shadow-xl transition-shadow">
        <div className={`absolute top-0 left-0 right-0 h-1 bg-gradient-to-r ${gradient}`} />
        <CardContent className="pt-6 pb-5">
          <div className="flex items-start justify-between">
            <div className="space-y-1">
              <p className="text-sm font-medium text-gray-500 dark:text-gray-400">{title}</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white tracking-tight">
                <AnimatedNumber value={value} />
              </p>
              {subtitle && <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{subtitle}</p>}
            </div>
            <div className={`p-3 rounded-xl bg-gradient-to-br ${gradient} shadow-lg`}>
              <Icon className="w-5 h-5 text-white" />
            </div>
          </div>
          {trend && (
            <div className="flex items-center gap-1.5 mt-3 pt-3 border-t border-gray-100 dark:border-gray-800">
              <div className="flex items-center gap-1 px-2 py-0.5 rounded-full bg-green-50 dark:bg-green-900/20">
                <ArrowUpRight className="w-3 h-3 text-green-600" />
                <span className="text-xs font-semibold text-green-600">+{trend.value}</span>
              </div>
              <span className="text-xs text-gray-500">{trend.label}</span>
            </div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}

// ─── Quick Stats Bar ────────────────────────────────────────────────────────

function QuickStatsBar({ overview }: { overview?: AdminOverview }) {
  const items = [
    { label: 'Online Now', value: overview?.active_users_today || 0, icon: Wifi, color: 'text-green-500' },
    { label: 'New Today', value: overview?.new_users_today || 0, icon: UserPlus, color: 'text-blue-500' },
    { label: 'In Progress', value: overview?.active_enrollments || 0, icon: Activity, color: 'text-amber-500' },
    { label: 'XP Today', value: overview?.total_xp_awarded || 0, icon: Zap, color: 'text-purple-500' },
  ];

  return (
    <motion.div
      variants={itemVariants}
      className="grid grid-cols-2 lg:grid-cols-4 gap-3 p-4 rounded-xl bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 shadow-sm"
    >
      {items.map((item) => (
        <div key={item.label} className="flex items-center gap-2.5">
          <item.icon className={`w-5 h-5 ${item.color} shrink-0`} />
          <div className="min-w-0">
            <p className="text-lg font-bold text-gray-900 dark:text-white">{item.value.toLocaleString()}</p>
            <p className="text-xs text-gray-500 truncate">{item.label}</p>
          </div>
        </div>
      ))}
    </motion.div>
  );
}

// ─── System Status ──────────────────────────────────────────────────────────

function SystemStatus() {
  return (
    <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800">
      <span className="relative flex h-2 w-2">
        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75" />
        <span className="relative inline-flex rounded-full h-2 w-2 bg-green-500" />
      </span>
      <span className="text-xs font-medium text-green-700 dark:text-green-400">All Systems Operational</span>
    </div>
  );
}

// ─── Main Component ─────────────────────────────────────────────────────────

export default function AdminDashboardV2() {
  // Fetch admin overview
  const { data: overview, isLoading: overviewLoading, refetch } = useQuery({
    queryKey: ['admin-overview'],
    queryFn: async () => {
      const response = await client.get<AdminOverview>('/analytics/overview/');
      return response.data;
    },
  });

  // Fetch user growth
  const { data: userGrowth = [] } = useQuery({
    queryKey: ['admin-user-growth'],
    queryFn: async () => {
      const response = await client.get<UserGrowthPoint[]>('/analytics/users/', {
        params: { period: 'month' },
      });
      return response.data;
    },
  });

  // Fetch course performance
  const { data: courses = [] } = useQuery({
    queryKey: ['admin-course-performance'],
    queryFn: async () => {
      const response = await client.get<CoursePerformance[]>('/analytics/courses/', {
        params: { limit: 10, sort_by: 'enrollments' },
      });
      return response.data;
    },
  });

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  };

  if (overviewLoading) {
    return (
      <div className="container mx-auto px-4 py-8 max-w-7xl">
        <div className="animate-pulse space-y-6">
          <div className="h-10 bg-gray-200 dark:bg-gray-700 rounded w-64" />
          <div className="h-16 bg-gray-200 dark:bg-gray-700 rounded" />
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-36 bg-gray-200 dark:bg-gray-700 rounded-xl" />
            ))}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="h-96 bg-gray-200 dark:bg-gray-700 rounded-xl" />
            <div className="h-96 bg-gray-200 dark:bg-gray-700 rounded-xl" />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl bg-white/50 min-h-screen rounded-2xl">
      <SEO title="Admin Dashboard" description="Platform control center" />

      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-gray-800 flex items-center gap-3">
              <div className="p-2 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 shadow-lg">
                <BarChart3 className="w-6 h-6 text-white" />
              </div>
              Platform Overview
            </h1>
            <p className="text-sm text-blue-600 mt-1">Real-time platform metrics and analytics</p>
          </div>
          <div className="flex items-center gap-3">
            <SystemStatus />
            <button
              onClick={() => refetch()}
              className="p-2.5 rounded-xl border border-gray-200 dark:border-gray-700 hover:bg-white dark:hover:bg-gray-800 hover:shadow-md transition-all text-gray-500 hover:text-teal-600"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
          </div>
        </div>
      </motion.div>

      <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-6">
        {/* Quick Stats Bar */}
        <QuickStatsBar overview={overview} />

        {/* Main Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            title="Total Users"
            value={overview?.total_users || 0}
            subtitle={`${overview?.new_users_monthly || 0} new this month`}
            icon={Users}
            gradient="from-teal-500 to-emerald-600"
            trend={
              overview?.new_users_weekly ? { value: overview.new_users_weekly, label: 'this week' } : undefined
            }
          />
          <StatCard
            title="Active Users"
            value={overview?.active_users_monthly || 0}
            subtitle={`${overview?.active_users_today || 0} active today`}
            icon={Activity}
            gradient="from-blue-500 to-indigo-600"
          />
          <StatCard
            title="Total Courses"
            value={overview?.total_courses || 0}
            subtitle={`${overview?.total_enrollments?.toLocaleString() || 0} enrollments`}
            icon={BookOpen}
            gradient="from-amber-500 to-orange-600"
          />
          <StatCard
            title="Completions"
            value={overview?.total_completions || 0}
            subtitle={`${overview?.active_enrollments?.toLocaleString() || 0} in progress`}
            icon={GraduationCap}
            gradient="from-green-500 to-emerald-600"
          />
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* User Growth */}
          <motion.div variants={itemVariants}>
            <Card className="border-0 shadow-lg overflow-hidden">
              <div className="h-1 bg-gradient-to-r from-teal-500 to-emerald-600" />
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-lg">
                  <TrendingUp className="w-5 h-5 text-teal-600" />
                  User Growth
                </CardTitle>
                <CardDescription>New registrations over the last 30 days</CardDescription>
              </CardHeader>
              <CardContent>
                {userGrowth.length > 0 ? (
                  <ResponsiveContainer width="100%" height={280}>
                    <AreaChart data={userGrowth}>
                      <defs>
                        <linearGradient id="userGrowth" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#14b8a6" stopOpacity={0.2} />
                          <stop offset="95%" stopColor="#14b8a6" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" vertical={false} />
                      <XAxis
                        dataKey="date"
                        tickFormatter={formatDate}
                        tick={{ fill: '#9ca3af', fontSize: 11 }}
                        axisLine={false}
                        tickLine={false}
                      />
                      <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} axisLine={false} tickLine={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: 'white',
                          border: 'none',
                          borderRadius: '12px',
                          boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
                        }}
                        labelFormatter={formatDate}
                      />
                      <Area
                        type="monotone"
                        dataKey="new_users"
                        stroke="#14b8a6"
                        strokeWidth={2.5}
                        fill="url(#userGrowth)"
                        name="New Users"
                      />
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
          </motion.div>

          {/* Platform Health */}
          <motion.div variants={itemVariants}>
            <Card className="border-0 shadow-lg overflow-hidden">
              <div className="h-1 bg-gradient-to-r from-amber-500 to-orange-600" />
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-lg">
                  <Award className="w-5 h-5 text-amber-600" />
                  Platform Health
                </CardTitle>
                <CardDescription>Key engagement metrics</CardDescription>
              </CardHeader>
              <CardContent className="py-6">
                <div className="space-y-5">
                  {/* Completion Rate */}
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-sm font-medium text-gray-700 dark:text-gray-300">Completion Rate</span>
                      <span className="text-2xl font-bold text-gray-900 dark:text-white">
                        {overview?.overall_completion_rate?.toFixed(1) || 0}%
                      </span>
                    </div>
                    <div className="h-2 bg-gray-100 dark:bg-gray-800 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-green-500 to-emerald-600 rounded-full transition-all duration-1000"
                        style={{ width: `${overview?.overall_completion_rate || 0}%` }}
                      />
                    </div>
                  </div>

                  {/* Metrics Grid */}
                  <div className="grid grid-cols-3 gap-4 pt-4">
                    {[
                      { value: overview?.total_xp_awarded || 0, label: 'Total XP', icon: Zap, color: 'text-purple-500' },
                      { value: overview?.total_badges_earned || 0, label: 'Badges', icon: Award, color: 'text-amber-500' },
                      {
                        value: overview?.new_users_weekly || 0,
                        label: 'New/Week',
                        icon: UserPlus,
                        color: 'text-teal-500',
                      },
                    ].map((metric) => (
                      <div key={metric.label} className="text-center p-3 rounded-xl bg-gray-50 dark:bg-gray-800/50">
                        <metric.icon className={`w-4 h-4 mx-auto mb-1.5 ${metric.color}`} />
                        <p className="text-xl font-bold text-gray-900 dark:text-white">
                          {metric.value.toLocaleString()}
                        </p>
                        <p className="text-xs text-gray-500 mt-0.5">{metric.label}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        </div>

        {/* Top Courses */}
        <motion.div variants={itemVariants}>
          <Card className="border-0 shadow-lg overflow-hidden">
            <div className="h-1 bg-gradient-to-r from-blue-500 to-indigo-600" />
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg">
                <BookOpen className="w-5 h-5 text-blue-600" />
                Top Performing Courses
              </CardTitle>
              <CardDescription>Ranked by enrollments and engagement</CardDescription>
            </CardHeader>
            <CardContent>
              {courses.length > 0 ? (
                <ResponsiveContainer width="100%" height={350}>
                  <BarChart data={courses} layout="vertical" margin={{ left: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" horizontal={false} />
                    <XAxis type="number" tick={{ fill: '#9ca3af', fontSize: 11 }} axisLine={false} tickLine={false} />
                    <YAxis
                      type="category"
                      dataKey="course_title"
                      width={160}
                      tick={{ fill: '#6b7280', fontSize: 11 }}
                      tickFormatter={(v: string) => (v.length > 22 ? `${v.slice(0, 22)}...` : v)}
                      axisLine={false}
                      tickLine={false}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'white',
                        border: 'none',
                        borderRadius: '12px',
                        boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
                      }}
                    />
                    <Bar dataKey="total_enrollments" fill="#14b8a6" name="Total Enrolled" radius={[0, 6, 6, 0]} />
                    <Bar dataKey="active_enrollments" fill="#3b82f6" name="Active" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="h-[350px] flex flex-col items-center justify-center text-gray-400">
                  <BookOpen className="w-10 h-10 mb-2" />
                  <p className="text-sm">No course data available</p>
                </div>
              )}

              {/* Course Table */}
              {courses.length > 0 && (
                <div className="mt-6 overflow-x-auto rounded-xl border border-gray-200 dark:border-gray-700">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="bg-gray-50 dark:bg-gray-800/80">
                        <th className="text-left py-3 px-4 font-semibold text-gray-600 dark:text-gray-300 text-xs uppercase">
                          Course
                        </th>
                        <th className="text-right py-3 px-4 font-semibold text-gray-600 dark:text-gray-300 text-xs uppercase">
                          Enrolled
                        </th>
                        <th className="text-right py-3 px-4 font-semibold text-gray-600 dark:text-gray-300 text-xs uppercase">
                          Completion
                        </th>
                        <th className="text-right py-3 px-4 font-semibold text-gray-600 dark:text-gray-300 text-xs uppercase">
                          Rating
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100 dark:divide-gray-800">
                      {courses.slice(0, 5).map((course, i) => (
                        <tr key={course.course_id} className="hover:bg-gray-50 dark:hover:bg-gray-800/50">
                          <td className="py-3 px-4">
                            <div className="flex items-center gap-2">
                              <span className="text-gray-400 font-mono text-xs">#{i + 1}</span>
                              <a
                                href={`/courses/${course.course_slug}`}
                                className="text-teal-600 hover:text-teal-700 font-medium hover:underline"
                              >
                                {course.course_title}
                              </a>
                            </div>
                          </td>
                          <td className="py-3 px-4 text-right font-semibold">
                            {course.total_enrollments.toLocaleString()}
                          </td>
                          <td className="py-3 px-4 text-right">
                            <Badge
                              variant="outline"
                              className={`text-xs ${
                                course.completion_rate >= 70
                                  ? 'bg-green-50 text-green-700 border-green-200'
                                  : course.completion_rate >= 40
                                  ? 'bg-amber-50 text-amber-700 border-amber-200'
                                  : 'bg-red-50 text-red-700 border-red-200'
                              }`}
                            >
                              {course.completion_rate.toFixed(1)}%
                            </Badge>
                          </td>
                          <td className="py-3 px-4 text-right">
                            <span className="text-amber-500">★</span> {course.avg_rating.toFixed(1)}
                            <span className="text-gray-400 text-xs ml-1">({course.total_reviews})</span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </motion.div>
      </motion.div>
    </div>
  );
}
