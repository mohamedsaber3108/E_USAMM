import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { fmtDate, fmtNumber } from '@/lib/formatAdmin';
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
} from 'recharts';
import client from '@/api/client';
import {
  Users,
  BookOpen,
  TrendingUp,
  Award,
  Activity,
  UserPlus,
  GraduationCap,
  BarChart3,
} from 'lucide-react';

// Types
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

// Stat Card Component
function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  color = 'teal',
}: {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ElementType;
  trend?: { value: number; label: string };
  color?: 'teal' | 'blue' | 'amber' | 'green' | 'purple';
}) {
  const colorClasses = {
    teal: 'bg-teal-50 text-teal-600',
    blue: 'bg-blue-50 text-blue-600',
    amber: 'bg-amber-50 text-amber-600',
    green: 'bg-green-50 text-green-600',
    purple: 'bg-purple-50 text-purple-600',
  };

  return (
    <Card>
      <CardContent className="pt-6">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-sm font-medium text-gray-500 dark:text-gray-400">{title}</p>
            <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">{value}</p>
            {subtitle && (
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{subtitle}</p>
            )}
            {trend && (
              <div className="flex items-center gap-1 mt-2">
                <TrendingUp className="w-3 h-3 text-green-500" />
                <span className="text-xs text-green-600 font-medium">+{trend.value}</span>
                <span className="text-xs text-gray-500">{trend.label}</span>
              </div>
            )}
          </div>
          <div className={`p-3 rounded-lg ${colorClasses[color]}`}>
            <Icon className="w-5 h-5" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

// Gauge Chart Component (Completion Rate)
function GaugeChart({ value, label, lang }: { value: number; label: string; lang?: string }) {
  // Calculate the angle for the gauge (0-180 degrees)
  const angle = (value / 100) * 180;
  const radius = 80;
  const strokeWidth = 16;
  
  // Determine color based on value
  const getColor = (val: number) => {
    if (val >= 70) return '#10b981'; // green
    if (val >= 40) return '#f59e0b'; // amber
    return '#ef4444'; // red
  };
  
  const color = getColor(value);
  
  // SVG path calculations
  const startAngle = -180;
  const endAngle = startAngle + angle;
  
  const polarToCartesian = (centerX: number, centerY: number, r: number, angleDegrees: number) => {
    const angleRadians = ((angleDegrees - 90) * Math.PI) / 180;
    return {
      x: centerX + r * Math.cos(angleRadians),
      y: centerY + r * Math.sin(angleRadians),
    };
  };
  
  const describeArc = (x: number, y: number, r: number, startAng: number, endAng: number) => {
    const start = polarToCartesian(x, y, r, endAng);
    const end = polarToCartesian(x, y, r, startAng);
    const largeArcFlag = endAng - startAng <= 180 ? '0' : '1';
    
    return [
      'M', start.x, start.y,
      'A', r, r, 0, largeArcFlag, 0, end.x, end.y
    ].join(' ');
  };

  return (
    <div className="flex flex-col items-center">
      <svg width="200" height="120" viewBox="0 0 200 120">
        {/* Background arc */}
        <path
          d={describeArc(100, 100, radius, -180, 0)}
          fill="none"
          stroke="#e5e7eb"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />
        {/* Value arc */}
        <path
          d={describeArc(100, 100, radius, -180, -180 + angle)}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          style={{
            transition: 'stroke-dashoffset 0.5s ease',
          }}
        />
        {/* Center text */}
        <text
          x="100"
          y="85"
          textAnchor="middle"
          className="text-3xl font-bold"
          fill="currentColor"
        >
          {fmtNumber(value, lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%
        </text>
      </svg>
      <p className="text-sm text-gray-500 dark:text-gray-400 mt-2">{label}</p>
    </div>
  );
}

// Loading Skeleton
function LoadingSkeleton() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="animate-pulse">
        <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-48 mb-2" />
        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-64 mb-8" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-24 bg-gray-200 dark:bg-gray-700 rounded-lg" />
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="h-80 bg-gray-200 dark:bg-gray-700 rounded-lg" />
          <div className="h-80 bg-gray-200 dark:bg-gray-700 rounded-lg" />
        </div>
      </div>
    </div>
  );
}

// Access Denied Component
function AccessDenied() {
  const { t } = useTranslation();
  return (
    <div className="container mx-auto px-4 py-16 text-center">
      <div className="max-w-md mx-auto">
        <div className="w-20 h-20 bg-red-100 dark:bg-red-900/30 rounded-full flex items-center justify-center mx-auto mb-4">
          <BarChart3 className="w-10 h-10 text-red-500" />
        </div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">{t('ar10Dashboard.denied.title')}</h1>
        <p className="text-gray-600 dark:text-gray-400 mb-6">
          {t('ar10Dashboard.denied.body')}
        </p>
      </div>
    </div>
  );
}

export default function AdminDashboard() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const num = (v: number | null | undefined) => fmtNumber(v ?? 0, lang);
  const navigate = useNavigate();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();

  // Redirect non-authenticated users
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate('/login');
    }
  }, [isAuthenticated, authLoading, navigate]);

  // Check if user is admin
  const isAdmin = user?.is_staff || user?.is_superuser;

  // Fetch admin overview
  const { data: overviewData, isLoading: overviewLoading } = useQuery({
    queryKey: ['admin-overview'],
    queryFn: async () => {
      const response = await client.get<AdminOverview>('/analytics/overview/');
      return response.data;
    },
    enabled: isAdmin,
  });

  // Fetch user growth data
  const { data: userGrowthData, isLoading: userGrowthLoading } = useQuery({
    queryKey: ['admin-user-growth'],
    queryFn: async () => {
      const response = await client.get<UserGrowthPoint[]>('/analytics/users/', {
        params: { period: 'month' },
      });
      return response.data;
    },
    enabled: isAdmin,
  });

  // Fetch course performance data
  const { data: courseData, isLoading: courseLoading } = useQuery({
    queryKey: ['admin-course-performance'],
    queryFn: async () => {
      const response = await client.get<CoursePerformance[]>('/analytics/courses/', {
        params: { limit: 10, sort_by: 'enrollments' },
      });
      return response.data;
    },
    enabled: isAdmin,
  });

  // Show loading while checking auth
  if (authLoading) {
    return <LoadingSkeleton />;
  }

  // Show access denied for non-admins
  if (!isAdmin) {
    return <AccessDenied />;
  }

  const isLoading = overviewLoading || userGrowthLoading || courseLoading;

  if (isLoading) {
    return <LoadingSkeleton />;
  }

  const overview = overviewData;
  const userGrowth = userGrowthData || [];
  const courses = courseData || [];

  // Format date for chart
  const formatDate = (dateStr: string) => fmtDate(dateStr, lang);

  // Colors for charts
  const COLORS = ['#14b8a6', '#3b82f6', '#f59e0b', '#10b981', '#8b5cf6', '#ef4444'];

  return (
    <div className="container mx-auto px-4 py-8" dir={lang.startsWith('ar') ? 'rtl' : 'ltr'} data-testid="admin-dashboard">
      <SEO
        title={t('ar10Dashboard.seoTitle')}
        description={t('ar10Dashboard.seoDescription')}
        url="/admin"
      />

      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
          <BarChart3 className="w-8 h-8 text-teal-600" />
          {t('ar10Dashboard.title')}
        </h1>
        <p className="text-gray-600 dark:text-gray-400 mt-1">
          {t('ar10Dashboard.subtitle')}
        </p>
      </div>

      {/* Quick Actions */}
      <div className="flex flex-wrap gap-3 mb-6">
        <a href="/admin/courses" className="inline-flex items-center gap-2 px-4 py-2 bg-teal-600 text-white rounded-lg hover:bg-teal-700 text-sm font-medium">
          <BookOpen className="w-4 h-4" /> {t('ar10Dashboard.actions.courses')}
        </a>
        <a href="/admin/users" className="inline-flex items-center gap-2 px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 text-sm font-medium">
          <Users className="w-4 h-4" /> {t('ar10Dashboard.actions.users')}
        </a>
        <a href="/admin/challenges" className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 text-sm font-medium">
          <Award className="w-4 h-4" /> {t('ar10Dashboard.actions.challenges')}
        </a>
        <a href="/admin/simulations/generate" className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 text-sm font-medium">
          <Activity className="w-4 h-4" /> {t('ar10Dashboard.actions.simulations')}
        </a>
        <a href="/admin/knowledge" className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 text-sm font-medium">
          <BookOpen className="w-4 h-4" /> {t('ar10Dashboard.actions.knowledge')}
        </a>
        <a href="/admin/pricing" className="inline-flex items-center gap-2 px-4 py-2 bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 text-sm font-medium">
          <Activity className="w-4 h-4" /> {t('ar10Dashboard.actions.pricing')}
        </a>
        <a href="/admin/bundles" className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 text-sm font-medium">
          <Activity className="w-4 h-4" /> {t('ar10Dashboard.actions.bundles')}
        </a>
        <a href="/admin/certificates" className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 text-sm font-medium">
          <Award className="w-4 h-4" /> {t('ar10Dashboard.actions.certificates')}
        </a>
        <a href="/admin/notifications" className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 text-sm font-medium">
          <Activity className="w-4 h-4" /> {t('ar10Dashboard.actions.notifications')}
        </a>
        <a href="/admin/learning-paths" className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 text-sm font-medium">
          <TrendingUp className="w-4 h-4" /> {t('ar10Dashboard.actions.learningPaths')}
        </a>
        <a href="/admin/roadmaps" className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 text-sm font-medium">
          <TrendingUp className="w-4 h-4" /> {t('ar10Dashboard.actions.roadmaps')}
        </a>
        <a href="/admin/content-standards" className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 text-sm font-medium">
          <BookOpen className="w-4 h-4" /> {t('ar10Dashboard.actions.contentStandards')}
        </a>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          title={t('ar10Dashboard.stats.totalUsers')}
          value={num(overview?.total_users)}
          subtitle={t('ar10Dashboard.stats.newThisMonth', { count: num(overview?.new_users_monthly) })}
          icon={Users}
          color="teal"
          trend={overview?.new_users_weekly ? { value: overview.new_users_weekly, label: t('ar10Dashboard.stats.thisWeek') } : undefined}
        />
        <StatCard
          title={t('ar10Dashboard.stats.activeUsers')}
          value={num(overview?.active_users_monthly)}
          subtitle={t('ar10Dashboard.stats.activeToday', { count: num(overview?.active_users_today) })}
          icon={Activity}
          color="blue"
        />
        <StatCard
          title={t('ar10Dashboard.stats.totalCourses')}
          value={num(overview?.total_courses)}
          subtitle={t('ar10Dashboard.stats.enrollments', { count: num(overview?.total_enrollments) })}
          icon={BookOpen}
          color="amber"
        />
        <StatCard
          title={t('ar10Dashboard.stats.completions')}
          value={num(overview?.total_completions)}
          subtitle={t('ar10Dashboard.stats.inProgress', { count: num(overview?.active_enrollments) })}
          icon={GraduationCap}
          color="green"
        />
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        {/* User Growth Chart */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <UserPlus className="w-5 h-5 text-teal-600" />
              {t('ar10Dashboard.growth.title')}
            </CardTitle>
            <CardDescription>{t('ar10Dashboard.growth.description')}</CardDescription>
          </CardHeader>
          <CardContent>
            {userGrowth.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={userGrowth}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis
                    dataKey="date"
                    tickFormatter={formatDate}
                    tick={{ fill: '#6b7280', fontSize: 12 }}
                  />
                  <YAxis tick={{ fill: '#6b7280', fontSize: 12 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'white',
                      border: '1px solid #e5e7eb',
                      borderRadius: '8px',
                    }}
                    labelFormatter={formatDate}
                  />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey="new_users"
                    stroke="#14b8a6"
                    strokeWidth={2}
                    name={t('ar10Dashboard.growth.newUsers')}
                    dot={{ fill: '#14b8a6', strokeWidth: 2 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="total_users"
                    stroke="#3b82f6"
                    strokeWidth={2}
                    name={t('ar10Dashboard.growth.totalUsers')}
                    dot={{ fill: '#3b82f6', strokeWidth: 2 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-[300px] flex items-center justify-center text-gray-500">
                {t('ar10Dashboard.growth.empty')}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Completion Rate Gauge */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Award className="w-5 h-5 text-amber-600" />
              {t('ar10Dashboard.completion.title')}
            </CardTitle>
            <CardDescription>{t('ar10Dashboard.completion.description')}</CardDescription>
          </CardHeader>
          <CardContent className="flex justify-center py-4">
            <GaugeChart
              value={overview?.overall_completion_rate || 0}
              label={t('ar10Dashboard.completion.label')}
              lang={lang}
            />
          </CardContent>
        </Card>
      </div>

      {/* Course Performance Section */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-blue-600" />
            {t('ar10Dashboard.performance.title')}
          </CardTitle>
          <CardDescription>{t('ar10Dashboard.performance.description')}</CardDescription>
        </CardHeader>
        <CardContent>
          <Tabs defaultValue="chart">
            <TabsList className="mb-4">
              <TabsTrigger value="chart">{t('ar10Dashboard.performance.tabChart')}</TabsTrigger>
              <TabsTrigger value="table">{t('ar10Dashboard.performance.tabTable')}</TabsTrigger>
            </TabsList>

            <TabsContent value="chart">
              {courses.length > 0 ? (
                <ResponsiveContainer width="100%" height={400}>
                  <BarChart data={courses} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis type="number" tick={{ fill: '#6b7280', fontSize: 12 }} />
                    <YAxis
                      type="category"
                      dataKey="course_title"
                      width={150}
                      tick={{ fill: '#6b7280', fontSize: 11 }}
                      tickFormatter={(value) => value.length > 20 ? `${value.slice(0, 20)}...` : value}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'white',
                        border: '1px solid #e5e7eb',
                        borderRadius: '8px',
                      }}
                    />
                    <Legend />
                    <Bar dataKey="total_enrollments" fill="#14b8a6" name={t('ar10Dashboard.performance.totalEnrollments')} />
                    <Bar dataKey="active_enrollments" fill="#3b82f6" name={t('ar10Dashboard.performance.active')} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="h-[400px] flex items-center justify-center text-gray-500">
                  {t('ar10Dashboard.performance.empty')}
                </div>
              )}
            </TabsContent>

            <TabsContent value="table">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-gray-200 dark:border-gray-700">
                      <th className="text-start py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">{t('ar10Dashboard.performance.colCourse')}</th>
                      <th className="text-end py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">{t('ar10Dashboard.performance.colEnrollments')}</th>
                      <th className="text-end py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">{t('ar10Dashboard.performance.colActive')}</th>
                      <th className="text-end py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">{t('ar10Dashboard.performance.colCompletion')}</th>
                      <th className="text-end py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">{t('ar10Dashboard.performance.colRating')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {courses.map((course, index) => (
                      <tr
                        key={course.course_id}
                        className="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                      >
                        <td className="py-3 px-4">
                          <div className="flex items-center gap-2">
                            <span className="text-gray-400 font-mono text-sm">#{index + 1}</span>
                            <a
                              href={`/courses/${course.course_slug}`}
                              className="text-teal-600 hover:text-teal-700 font-medium"
                            >
                              {course.course_title}
                            </a>
                          </div>
                        </td>
                        <td className="py-3 px-4 text-end font-semibold text-gray-900 dark:text-white">
                          {num(course.total_enrollments)}
                        </td>
                        <td className="py-3 px-4 text-end text-gray-600 dark:text-gray-400">
                          {num(course.active_enrollments)}
                        </td>
                        <td className="py-3 px-4 text-end">
                          <Badge
                            variant="outline"
                            className={
                              course.completion_rate >= 70
                                ? 'bg-green-50 text-green-700 border-green-200'
                                : course.completion_rate >= 40
                                ? 'bg-amber-50 text-amber-700 border-amber-200'
                                : 'bg-red-50 text-red-700 border-red-200'
                            }
                          >
                            {fmtNumber(course.completion_rate, lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%
                          </Badge>
                        </td>
                        <td className="py-3 px-4 text-end">
                          <div className="flex items-center justify-end gap-1">
                            <span className="text-amber-500">★</span>
                            <span className="text-gray-700 dark:text-gray-300">
                              {fmtNumber(course.avg_rating, lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 })}
                            </span>
                            <span className="text-gray-400 text-sm">
                              ({course.total_reviews})
                            </span>
                          </div>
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

      {/* Additional Stats Footer */}
      <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 rounded-lg bg-amber-50">
                <Award className="w-6 h-6 text-amber-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">{t('ar10Dashboard.footer.xp')}</p>
                <p className="text-xl font-bold text-gray-900 dark:text-white">
                  {num(overview?.total_xp_awarded)}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 rounded-lg bg-purple-50">
                <Award className="w-6 h-6 text-purple-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">{t('ar10Dashboard.footer.badges')}</p>
                <p className="text-xl font-bold text-gray-900 dark:text-white">
                  {num(overview?.total_badges_earned)}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-4">
              <div className="p-3 rounded-lg bg-green-50">
                <TrendingUp className="w-6 h-6 text-green-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">{t('ar10Dashboard.footer.weeklyUsers')}</p>
                <p className="text-xl font-bold text-gray-900 dark:text-white">
                  <bdi dir="ltr">+{num(overview?.new_users_weekly)}</bdi>
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}