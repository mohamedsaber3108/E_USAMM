import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  BarChart3,
  Users,
  BookOpen,
  TrendingUp,
  DollarSign,
  Clock,
  Award,
  Target,
  Activity,
  Calendar,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { AreaChart, Area, BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import client from '@/api/client';
import SEO from '@/components/SEO';
import { useState } from 'react';

// ─── Types ──────────────────────────────────────────────────────────────────

interface AnalyticsData {
  user_growth: Array<{ date: string; users: number }>;
  course_performance: Array<{ title: string; enrollments: number; completion_rate: number }>;
  revenue_trend: Array<{ month: string; revenue: number }>;
  engagement_metrics: {
    avg_session_duration: number;
    daily_active_users: number;
    weekly_active_users: number;
    monthly_active_users: number;
  };
}

// ─── Main Component ─────────────────────────────────────────────────────────

export default function Analytics() {
  const [period, setPeriod] = useState<'7d' | '30d' | '90d' | '1y'>('30d');

  // Fetch analytics data
  const { data: analyticsData, isLoading } = useQuery({
    queryKey: ['admin-analytics', period],
    queryFn: async () => {
      try {
        const res = await client.get('/analytics/overview/', { params: { period } });
        return res.data;
      } catch (error) {
        console.error('Failed to fetch analytics:', error);
        return null;
      }
    },
  });

  // Fetch user growth
  const { data: userGrowth } = useQuery({
    queryKey: ['analytics-users', period],
    queryFn: async () => {
      try {
        const res = await client.get('/analytics/users/', { params: { period } });
        return res.data?.growth || [];
      } catch {
        return [];
      }
    },
  });

  // Fetch course performance
  const { data: coursePerformance } = useQuery({
    queryKey: ['analytics-courses'],
    queryFn: async () => {
      try {
        const res = await client.get('/analytics/courses/');
        return res.data?.top_courses || [];
      } catch {
        return [];
      }
    },
  });

  const COLORS = ['#3b82f6', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981'];

  // Mock data for demo (replace with real data when available)
  const revenueData = [
    { month: 'Jan', revenue: 4500 },
    { month: 'Feb', revenue: 5200 },
    { month: 'Mar', revenue: 4800 },
    { month: 'Apr', revenue: 6100 },
    { month: 'May', revenue: 7300 },
    { month: 'Jun', revenue: 8200 },
  ];

  const categoryDistribution = [
    { name: 'Programming', value: 35 },
    { name: 'Design', value: 25 },
    { name: 'Business', value: 20 },
    { name: 'Data Science', value: 15 },
    { name: 'Other', value: 5 },
  ];

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      <SEO title="Analytics Dashboard" description="Platform analytics and insights" />

      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 shadow-lg">
              <BarChart3 className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-800">Analytics Dashboard</h1>
              <p className="text-sm text-blue-600 mt-0.5">Platform insights and performance metrics</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {(['7d', '30d', '90d', '1y'] as const).map((p) => (
              <button
                key={p}
                onClick={() => setPeriod(p)}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                  period === p
                    ? 'bg-gradient-to-r from-blue-500 to-indigo-600 text-white shadow-md'
                    : 'bg-white text-gray-600 border border-blue-200 hover:border-blue-400'
                }`}
              >
                {p === '7d' ? '7 Days' : p === '30d' ? '30 Days' : p === '90d' ? '90 Days' : '1 Year'}
              </button>
            ))}
          </div>
        </div>
      </motion.div>

      <div className="space-y-6">
        {/* Key Metrics */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: 'Daily Active Users', value: analyticsData?.daily_active_users || 234, icon: Users, color: 'text-blue-600', bg: 'bg-blue-50', change: '+12%' },
            { label: 'Total Revenue', value: `$${analyticsData?.total_revenue || 52400}`, icon: DollarSign, color: 'text-green-600', bg: 'bg-green-50', change: '+23%' },
            { label: 'Avg Session', value: `${analyticsData?.avg_session_duration || 28}m`, icon: Clock, color: 'text-purple-600', bg: 'bg-purple-50', change: '+5%' },
            { label: 'Completion Rate', value: `${analyticsData?.avg_completion_rate || 67}%`, icon: Target, color: 'text-amber-600', bg: 'bg-amber-50', change: '+8%' },
          ].map((metric) => (
            <Card key={metric.label} className="border-blue-100 shadow-md bg-white">
              <CardContent className="pt-5 pb-4">
                <div className="flex items-center gap-3">
                  <div className={`p-2.5 rounded-xl ${metric.bg}`}>
                    <metric.icon className={`w-5 h-5 ${metric.color}`} />
                  </div>
                  <div className="flex-1">
                    <p className="text-xs text-gray-500 font-medium">{metric.label}</p>
                    <div className="flex items-center gap-2">
                      <p className="text-2xl font-bold text-gray-800">{metric.value}</p>
                      <span className="text-xs text-green-600 font-medium">{metric.change}</span>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </motion.div>

        {/* Charts Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* User Growth Chart */}
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transition: { delay: 0.1 } }}>
            <Card className="border-blue-100 shadow-md bg-white">
              <CardHeader>
                <CardTitle className="text-lg font-semibold text-gray-800 flex items-center gap-2">
                  <Users className="w-5 h-5 text-blue-600" />
                  User Growth
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <AreaChart data={userGrowth?.length > 0 ? userGrowth : revenueData.map(d => ({ date: d.month, users: d.revenue / 10 }))}>
                    <defs>
                      <linearGradient id="colorUsers" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="date" stroke="#9ca3af" style={{ fontSize: 12 }} />
                    <YAxis stroke="#9ca3af" style={{ fontSize: 12 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#fff', border: '1px solid #e5e7eb', borderRadius: '8px' }} />
                    <Area type="monotone" dataKey="users" stroke="#3b82f6" strokeWidth={2} fillOpacity={1} fill="url(#colorUsers)" />
                  </AreaChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </motion.div>

          {/* Revenue Trend */}
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transition: { delay: 0.2 } }}>
            <Card className="border-blue-100 shadow-md bg-white">
              <CardHeader>
                <CardTitle className="text-lg font-semibold text-gray-800 flex items-center gap-2">
                  <DollarSign className="w-5 h-5 text-green-600" />
                  Revenue Trend
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={revenueData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="month" stroke="#9ca3af" style={{ fontSize: 12 }} />
                    <YAxis stroke="#9ca3af" style={{ fontSize: 12 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#fff', border: '1px solid #e5e7eb', borderRadius: '8px' }} />
                    <Line type="monotone" dataKey="revenue" stroke="#10b981" strokeWidth={3} dot={{ fill: '#10b981', r: 4 }} />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </motion.div>

          {/* Course Performance */}
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transition: { delay: 0.3 } }}>
            <Card className="border-blue-100 shadow-md bg-white">
              <CardHeader>
                <CardTitle className="text-lg font-semibold text-gray-800 flex items-center gap-2">
                  <BookOpen className="w-5 h-5 text-amber-600" />
                  Top Courses
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={coursePerformance?.length > 0 ? coursePerformance.slice(0, 5) : revenueData.map(d => ({ title: d.month, enrollments: d.revenue / 100 }))}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="title" stroke="#9ca3af" style={{ fontSize: 11 }} />
                    <YAxis stroke="#9ca3af" style={{ fontSize: 12 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#fff', border: '1px solid #e5e7eb', borderRadius: '8px' }} />
                    <Bar dataKey="enrollments" fill="#f59e0b" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </motion.div>

          {/* Category Distribution */}
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transition: { delay: 0.4 } }}>
            <Card className="border-blue-100 shadow-md bg-white">
              <CardHeader>
                <CardTitle className="text-lg font-semibold text-gray-800 flex items-center gap-2">
                  <Activity className="w-5 h-5 text-purple-600" />
                  Category Distribution
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={categoryDistribution}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                      outerRadius={100}
                      fill="#8884d8"
                      dataKey="value"
                    >
                      {categoryDistribution.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ backgroundColor: '#fff', border: '1px solid #e5e7eb', borderRadius: '8px' }} />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </motion.div>
        </div>

        {/* Engagement Metrics */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transition: { delay: 0.5 } }}>
          <Card className="border-blue-100 shadow-md bg-white">
            <CardHeader>
              <CardTitle className="text-lg font-semibold text-gray-800 flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-cyan-600" />
                Engagement Metrics
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
                {[
                  { label: 'Daily Active', value: analyticsData?.daily_active_users || 234, icon: Users, color: 'text-blue-600' },
                  { label: 'Weekly Active', value: analyticsData?.weekly_active_users || 1420, icon: Calendar, color: 'text-purple-600' },
                  { label: 'Monthly Active', value: analyticsData?.monthly_active_users || 4890, icon: Activity, color: 'text-green-600' },
                  { label: 'Avg Session', value: `${analyticsData?.avg_session_duration || 28} min`, icon: Clock, color: 'text-amber-600' },
                ].map((metric) => (
                  <div key={metric.label} className="text-center">
                    <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-gradient-to-br from-blue-50 to-indigo-100 mb-3">
                      <metric.icon className={`w-6 h-6 ${metric.color}`} />
                    </div>
                    <p className="text-2xl font-bold text-gray-800 mb-1">{metric.value}</p>
                    <p className="text-sm text-gray-500">{metric.label}</p>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </div>
  );
}
