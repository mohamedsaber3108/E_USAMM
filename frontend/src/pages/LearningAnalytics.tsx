import { useEffect, useMemo } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import LearnerInsightsCard from '@/components/LearnerInsightsCard';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Clock,
  Flame,
  GraduationCap,
  Target,
  Trophy,
  Brain,
  TrendingUp,
  TrendingDown,
  Calendar,
  Sun,
  Moon,
  Sunrise,
  Sunset,
  Lightbulb,
  ExternalLink,
  BarChart3,
  Activity,
  Zap,
} from 'lucide-react';
import { learningAnalyticsApi, smartNudgeApi } from '@/api/learningAnalytics';
import { analyticsApi } from '@/api';
import type { UserLearningPattern, StudySession, SmartNudge } from '@/api/learningAnalytics';

// ─── Helpers ────────────────────────────────────────────────────────────────

function formatDuration(minutes: number): string {
  if (minutes < 60) return `${Math.round(minutes)}m`;
  const h = Math.floor(minutes / 60);
  const m = Math.round(minutes % 60);
  return m > 0 ? `${h}h ${m}m` : `${h}h`;
}

function getTimeIcon(hour: number | null) {
  if (hour === null) return Sun;
  if (hour >= 5 && hour < 12) return Sunrise;
  if (hour >= 12 && hour < 17) return Sun;
  if (hour >= 17 && hour < 21) return Sunset;
  return Moon;
}

function getTimeLabel(hour: number | null, isAr: boolean): string {
  if (hour === null) return isAr ? 'غير محدد' : 'Not determined';
  if (hour >= 5 && hour < 12) return isAr ? 'الصباح' : 'Morning';
  if (hour >= 12 && hour < 17) return isAr ? 'الظهيرة' : 'Afternoon';
  if (hour >= 17 && hour < 21) return isAr ? 'المساء' : 'Evening';
  return isAr ? 'الليل' : 'Night';
}

function getDayName(dayIndex: number | null, isAr: boolean): string {
  if (dayIndex === null) return isAr ? 'غير محدد' : 'Not determined';
  const daysEn = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  const daysAr = ['الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد'];
  return isAr ? daysAr[dayIndex] || daysAr[0] : daysEn[dayIndex] || daysEn[0];
}

// ─── Skeleton Components ────────────────────────────────────────────────────

function StatCardSkeleton() {
  return (
    <div className="bg-white dark:bg-gray-800 rounded-2xl p-6 shadow-sm animate-pulse">
      <div className="flex items-center justify-between mb-3">
        <div className="w-8 h-8 bg-gray-200 dark:bg-gray-700 rounded-lg" />
        <div className="w-12 h-4 bg-gray-200 dark:bg-gray-700 rounded" />
      </div>
      <div className="w-16 h-8 bg-gray-200 dark:bg-gray-700 rounded mb-1" />
      <div className="w-24 h-4 bg-gray-200 dark:bg-gray-700 rounded" />
    </div>
  );
}

function SectionSkeleton() {
  return (
    <Card className="animate-pulse">
      <CardHeader>
        <div className="w-40 h-6 bg-gray-200 dark:bg-gray-700 rounded" />
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          <div className="w-full h-4 bg-gray-200 dark:bg-gray-700 rounded" />
          <div className="w-3/4 h-4 bg-gray-200 dark:bg-gray-700 rounded" />
          <div className="w-1/2 h-4 bg-gray-200 dark:bg-gray-700 rounded" />
        </div>
      </CardContent>
    </Card>
  );
}

// ─── Bar Chart Component ────────────────────────────────────────────────────

function StudyBarChart({ sessions, days = 30, isAr }: { sessions: StudySession[]; days?: number; isAr: boolean }) {
  const chartData = useMemo(() => {
    const today = new Date();
    const data: { date: string; minutes: number; label: string }[] = [];

    for (let i = days - 1; i >= 0; i--) {
      const d = new Date(today);
      d.setDate(d.getDate() - i);
      const dateStr = d.toISOString().split('T')[0];
      const dayLabel = d.toLocaleDateString(isAr ? 'ar-SA' : 'en-US', { day: 'numeric', month: 'short' });

      const dayMinutes = sessions
        .filter(s => s.started_at?.startsWith(dateStr))
        .reduce((sum, s) => sum + (s.duration_minutes || 0), 0);

      data.push({ date: dateStr, minutes: dayMinutes, label: dayLabel });
    }

    return data;
  }, [sessions, days, isAr]);

  const maxMinutes = Math.max(...chartData.map(d => d.minutes), 1);

  if (chartData.every(d => d.minutes === 0)) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-gray-500 dark:text-gray-400">
        <BarChart3 className="w-12 h-12 mb-3 opacity-40" />
        <p className="text-sm">{isAr ? 'لا توجد جلسات دراسية في هذه الفترة' : 'No study sessions in this period'}</p>
      </div>
    );
  }

  return (
    <div className="w-full">
      <div className="flex items-end gap-[2px] h-40 w-full">
        {chartData.map((d, i) => {
          const height = d.minutes > 0 ? Math.max((d.minutes / maxMinutes) * 100, 4) : 0;
          return (
            <div
              key={d.date}
              className="flex-1 flex flex-col items-center justify-end group relative"
            >
              {/* Tooltip */}
              <div className="absolute bottom-full mb-2 hidden group-hover:block z-10">
                <div className="bg-gray-900 dark:bg-gray-100 text-white dark:text-gray-900 text-xs rounded px-2 py-1 whitespace-nowrap shadow-lg">
                  {d.label}: {formatDuration(d.minutes)}
                </div>
              </div>
              {/* Bar */}
              <motion.div
                initial={{ height: 0 }}
                animate={{ height: `${height}%` }}
                transition={{ duration: 0.5, delay: i * 0.01 }}
                className={`w-full rounded-t-sm transition-colors ${
                  d.minutes > 0
                    ? 'bg-gradient-to-t from-teal-600 to-teal-400 dark:from-teal-500 dark:to-teal-300 hover:from-teal-700 hover:to-teal-500'
                    : 'bg-gray-100 dark:bg-gray-800'
                }`}
              />
            </div>
          );
        })}
      </div>
      {/* X-axis labels (show every 7th) */}
      <div className="flex items-center gap-[2px] mt-1 w-full">
        {chartData.map((d, i) => (
          <div key={d.date} className="flex-1 text-center">
            {i % 7 === 0 && (
              <span className="text-[10px] text-gray-400 dark:text-gray-500">{d.label}</span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Main Component ─────────────────────────────────────────────────────────

export default function LearningAnalytics() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();

  // Redirect if not authenticated
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate('/login');
    }
  }, [isAuthenticated, authLoading, navigate]);

  // Fetch learning patterns
  const {
    data: patternRes,
    isLoading: patternLoading,
    error: patternError,
  } = useQuery({
    queryKey: ['learningPattern'],
    queryFn: () => learningAnalyticsApi.getPattern(),
    enabled: isAuthenticated,
  });

  // Fetch study sessions (30 days)
  const {
    data: sessionsRes,
    isLoading: sessionsLoading,
    error: sessionsError,
  } = useQuery({
    queryKey: ['studySessions', 30],
    queryFn: () => learningAnalyticsApi.getStudyHistory(30),
    enabled: isAuthenticated,
  });

  // Fetch smart nudges
  const {
    data: nudgesRes,
    isLoading: nudgesLoading,
  } = useQuery({
    queryKey: ['smartNudges'],
    queryFn: () => smartNudgeApi.getActive(),
    enabled: isAuthenticated,
  });

  // Fetch overall stats
  const {
    data: statsRes,
    isLoading: statsLoading,
  } = useQuery({
    queryKey: ['learningStats'],
    queryFn: () => analyticsApi.getMyStats(),
    enabled: isAuthenticated,
  });

  // Extract data from responses (handling axios response wrapper)
  const pattern: UserLearningPattern | undefined = patternRes?.data;
  const sessions: StudySession[] = sessionsRes?.data || [];
  const nudges: SmartNudge[] = nudgesRes?.data?.nudges || [];
  const stats = statsRes?.data;

  const isDataLoading = patternLoading || sessionsLoading || nudgesLoading || statsLoading;

  // If still checking auth, show nothing
  if (authLoading) {
    return null;
  }

  // If not authenticated, show message (should redirect, but fallback)
  if (!isAuthenticated) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Card className="p-8 text-center">
          <p className="text-gray-600 dark:text-gray-400 mb-4">
            {isAr ? 'يرجى تسجيل الدخول لعرض التحليلات' : 'Please log in to view your analytics'}
          </p>
          <Link
            to="/login"
            className="px-4 py-2 bg-teal-600 text-white rounded-lg hover:bg-teal-700 transition-colors"
          >
            {isAr ? 'تسجيل الدخول' : 'Log In'}
          </Link>
        </Card>
      </div>
    );
  }

  // Error state
  if (patternError || sessionsError) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4">
        <Card className="p-8 text-center max-w-md">
          <Activity className="w-12 h-12 text-red-400 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
            {isAr ? 'تعذر تحميل التحليلات' : 'Failed to Load Analytics'}
          </h2>
          <p className="text-gray-600 dark:text-gray-400 mb-4">
            {isAr
              ? 'حدث خطأ أثناء جلب بياناتك. يرجى المحاولة مرة أخرى.'
              : 'An error occurred while fetching your data. Please try again.'}
          </p>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-teal-600 text-white rounded-lg hover:bg-teal-700 transition-colors"
          >
            {isAr ? 'إعادة المحاولة' : 'Retry'}
          </button>
        </Card>
      </div>
    );
  }

  // Animation variants
  const containerVariants = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: { staggerChildren: 0.08 },
    },
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    show: { opacity: 1, y: 0 },
  };

  // Stat cards data
  const statCards = [
    {
      icon: Clock,
      value: stats ? formatDuration(stats.total_learning_minutes) : '--',
      label: isAr ? 'إجمالي ساعات الدراسة' : 'Total Study Time',
      color: 'from-blue-500 to-cyan-500',
    },
    {
      icon: Flame,
      value: stats?.current_streak ?? pattern?.consecutive_study_days ?? 0,
      label: isAr ? 'أيام متتالية' : 'Current Streak',
      suffix: isAr ? ' يوم' : ' days',
      color: 'from-orange-500 to-amber-500',
    },
    {
      icon: GraduationCap,
      value: stats?.courses_completed ?? 0,
      label: isAr ? 'دورات مكتملة' : 'Courses Completed',
      color: 'from-emerald-500 to-teal-500',
    },
    {
      icon: Target,
      value: pattern ? `${Math.round(pattern.average_quiz_score)}%` : '--',
      label: isAr ? 'متوسط الدرجات' : 'Average Score',
      color: 'from-purple-500 to-pink-500',
    },
    {
      icon: Trophy,
      value: stats?.current_level ?? 1,
      label: isAr ? 'المستوى' : 'Level',
      suffix: stats?.level_name ? ` (${stats.level_name})` : '',
      color: 'from-amber-500 to-yellow-500',
    },
  ];

  // Recent sessions (last 10)
  const recentSessions = [...sessions]
    .sort((a, b) => new Date(b.started_at).getTime() - new Date(a.started_at).getTime())
    .slice(0, 10);

  // Time icon for learning pattern
  const TimeIcon = getTimeIcon(pattern?.best_study_hour ?? null);

  return (
    <>
      <SEO
        title={isAr ? 'تحليلات التعلم' : 'Learning Analytics'}
        description={isAr ? 'تتبع أنماط تعلمك وتقدمك' : 'Track your learning patterns and progress'}
      />

      <div className="min-h-screen bg-gradient-to-br from-purple-50 via-white to-pink-50 dark:from-gray-900 dark:via-gray-900 dark:to-purple-900/20">
        <div className="container mx-auto px-4 py-8 max-w-7xl">
          {/* Page Header */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8"
          >
            <h1 className="text-3xl md:text-4xl font-bold text-gray-900 dark:text-white mb-2">
              {isAr ? 'تحليلات التعلم' : 'Learning Analytics'}
            </h1>
            <p className="text-gray-600 dark:text-gray-400">
              {isAr
                ? 'نظرة شاملة على أنماط تعلمك وأدائك'
                : 'A comprehensive view of your learning patterns and performance'}
            </p>
          </motion.div>

          <LearnerInsightsCard />

          {/* Stat Cards */}
          {isDataLoading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
              {Array.from({ length: 5 }).map((_, i) => (
                <StatCardSkeleton key={i} />
              ))}
            </div>
          ) : (
            <motion.div
              className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-8"
              variants={containerVariants}
              initial="hidden"
              animate="show"
            >
              {statCards.map((card, i) => (
                <motion.div
                  key={i}
                  variants={itemVariants}
                  whileHover={{ scale: 1.03, y: -4 }}
                  transition={{ duration: 0.2 }}
                  className={`bg-gradient-to-br ${card.color} rounded-2xl p-5 text-white shadow-lg hover:shadow-xl cursor-default`}
                >
                  <div className="flex items-center justify-between mb-3">
                    <card.icon className="w-7 h-7 opacity-90" />
                  </div>
                  <div className="text-2xl font-bold mb-0.5">
                    {typeof card.value === 'number' ? card.value : card.value}
                    {card.suffix && <span className="text-sm font-normal opacity-80">{card.suffix}</span>}
                  </div>
                  <div className="text-white/80 text-sm">{card.label}</div>
                </motion.div>
              ))}
            </motion.div>
          )}

          {/* Main Content Tabs */}
          <Tabs defaultValue="patterns" className="space-y-6">
            <TabsList className="bg-white dark:bg-gray-800 shadow-sm border dark:border-gray-700 p-1 rounded-xl">
              <TabsTrigger value="patterns" className="rounded-lg">
                {isAr ? 'الأنماط' : 'Patterns'}
              </TabsTrigger>
              <TabsTrigger value="activity" className="rounded-lg">
                {isAr ? 'النشاط' : 'Activity'}
              </TabsTrigger>
              <TabsTrigger value="nudges" className="rounded-lg">
                {isAr ? 'التوصيات' : 'Recommendations'}
              </TabsTrigger>
              <TabsTrigger value="sessions" className="rounded-lg">
                {isAr ? 'الجلسات' : 'Sessions'}
              </TabsTrigger>
            </TabsList>

            {/* ─── Patterns Tab ──────────────────────────────────────── */}
            <TabsContent value="patterns">
              {isDataLoading ? (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <SectionSkeleton />
                  <SectionSkeleton />
                </div>
              ) : (
                <motion.div
                  className="grid grid-cols-1 lg:grid-cols-2 gap-6"
                  variants={containerVariants}
                  initial="hidden"
                  animate="show"
                >
                  {/* Learning Patterns */}
                  <motion.div variants={itemVariants}>
                    <Card className="h-full">
                      <CardHeader>
                        <CardTitle className="flex items-center gap-2 text-lg">
                          <Brain className="w-5 h-5 text-teal-600" />
                          {isAr ? 'أنماط التعلم' : 'Learning Patterns'}
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-5">
                        {/* Preferred study time */}
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-lg bg-amber-100 dark:bg-amber-900/30 flex items-center justify-center">
                            <TimeIcon className="w-5 h-5 text-amber-600 dark:text-amber-400" />
                          </div>
                          <div>
                            <p className="text-sm text-gray-500 dark:text-gray-400">
                              {isAr ? 'أفضل وقت للدراسة' : 'Best Study Time'}
                            </p>
                            <p className="font-semibold text-gray-900 dark:text-white">
                              {getTimeLabel(pattern?.best_study_hour ?? null, isAr)}
                              {pattern?.best_study_time_message && (
                                <span className="text-xs text-gray-500 dark:text-gray-400 ms-2">
                                  ({pattern.best_study_time_message})
                                </span>
                              )}
                            </p>
                          </div>
                        </div>

                        {/* Most productive day */}
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-lg bg-blue-100 dark:bg-blue-900/30 flex items-center justify-center">
                            <Calendar className="w-5 h-5 text-blue-600 dark:text-blue-400" />
                          </div>
                          <div>
                            <p className="text-sm text-gray-500 dark:text-gray-400">
                              {isAr ? 'أكثر يوم إنتاجية' : 'Most Productive Day'}
                            </p>
                            <p className="font-semibold text-gray-900 dark:text-white">
                              {getDayName(pattern?.best_study_day ?? null, isAr)}
                            </p>
                          </div>
                        </div>

                        {/* Average session duration */}
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-lg bg-purple-100 dark:bg-purple-900/30 flex items-center justify-center">
                            <Clock className="w-5 h-5 text-purple-600 dark:text-purple-400" />
                          </div>
                          <div>
                            <p className="text-sm text-gray-500 dark:text-gray-400">
                              {isAr ? 'متوسط مدة الجلسة' : 'Avg Session Duration'}
                            </p>
                            <p className="font-semibold text-gray-900 dark:text-white">
                              {pattern ? formatDuration(pattern.average_session_minutes) : '--'}
                            </p>
                          </div>
                        </div>

                        {/* Learning style */}
                        {pattern?.learning_style && pattern.learning_style !== 'unknown' && (
                          <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-lg bg-teal-100 dark:bg-teal-900/30 flex items-center justify-center">
                              <Zap className="w-5 h-5 text-teal-600 dark:text-teal-400" />
                            </div>
                            <div>
                              <p className="text-sm text-gray-500 dark:text-gray-400">
                                {isAr ? 'أسلوب التعلم' : 'Learning Style'}
                              </p>
                              <p className="font-semibold text-gray-900 dark:text-white capitalize">
                                {pattern.learning_style}
                              </p>
                            </div>
                          </div>
                        )}

                        {/* Completion rate */}
                        {pattern && (
                          <div className="pt-2">
                            <div className="flex items-center justify-between mb-1.5">
                              <span className="text-sm text-gray-500 dark:text-gray-400">
                                {isAr ? 'معدل الإنجاز' : 'Completion Rate'}
                              </span>
                              <span className="text-sm font-medium text-gray-900 dark:text-white">
                                {Math.round(pattern.completion_rate)}%
                              </span>
                            </div>
                            <Progress value={pattern.completion_rate} className="h-2" />
                          </div>
                        )}
                      </CardContent>
                    </Card>
                  </motion.div>

                  {/* Strengths & Weaknesses */}
                  <motion.div variants={itemVariants}>
                    <Card className="h-full">
                      <CardHeader>
                        <CardTitle className="flex items-center gap-2 text-lg">
                          <TrendingUp className="w-5 h-5 text-emerald-600" />
                          {isAr ? 'نقاط القوة والضعف' : 'Strengths & Weaknesses'}
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-5">
                        {/* Quiz Score */}
                        <div>
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-sm text-gray-600 dark:text-gray-400">
                              {isAr ? 'متوسط درجة الاختبارات' : 'Average Quiz Score'}
                            </span>
                            <Badge
                              variant={
                                (pattern?.average_quiz_score ?? 0) >= 80
                                  ? 'default'
                                  : (pattern?.average_quiz_score ?? 0) >= 60
                                  ? 'secondary'
                                  : 'destructive'
                              }
                            >
                              {pattern ? `${Math.round(pattern.average_quiz_score)}%` : '--'}
                            </Badge>
                          </div>
                          <Progress
                            value={pattern?.average_quiz_score ?? 0}
                            className="h-2"
                          />
                        </div>

                        {/* Weak Skills */}
                        {pattern?.weak_skills && Object.keys(pattern.weak_skills).length > 0 && (
                          <div>
                            <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3 flex items-center gap-2">
                              <TrendingDown className="w-4 h-4 text-orange-500" />
                              {isAr ? 'مجالات تحتاج تحسين' : 'Areas to Improve'}
                            </p>
                            <div className="space-y-2.5">
                              {Object.entries(pattern.weak_skills)
                                .sort(([, a], [, b]) => a - b)
                                .slice(0, 5)
                                .map(([skill, score]) => (
                                  <div key={skill}>
                                    <div className="flex items-center justify-between mb-1">
                                      <span className="text-sm text-gray-600 dark:text-gray-400 capitalize">
                                        {skill.replace(/_/g, ' ')}
                                      </span>
                                      <span className="text-xs text-gray-500">{Math.round(score)}%</span>
                                    </div>
                                    <Progress value={score} className="h-1.5" />
                                  </div>
                                ))}
                            </div>
                          </div>
                        )}

                        {/* Risk indicators */}
                        <div className="flex flex-wrap gap-2 pt-2">
                          {pattern?.streak_at_risk && (
                            <Badge variant="destructive" className="text-xs">
                              {isAr ? 'السلسلة مهددة' : 'Streak at Risk'}
                            </Badge>
                          )}
                          {pattern?.burnout_risk && (
                            <Badge variant="destructive" className="text-xs">
                              {isAr ? 'خطر الإرهاق' : 'Burnout Risk'}
                            </Badge>
                          )}
                          {pattern?.at_risk_of_dropout && (
                            <Badge variant="destructive" className="text-xs">
                              {isAr ? 'خطر التسرب' : 'Dropout Risk'}
                            </Badge>
                          )}
                          {!pattern?.streak_at_risk && !pattern?.burnout_risk && !pattern?.at_risk_of_dropout && (
                            <Badge variant="default" className="text-xs bg-emerald-600">
                              {isAr ? 'أداء صحي' : 'Healthy Performance'}
                            </Badge>
                          )}
                        </div>
                      </CardContent>
                    </Card>
                  </motion.div>
                </motion.div>
              )}
            </TabsContent>

            {/* ─── Activity Tab ───────────────────────────────────────── */}
            <TabsContent value="activity">
              {isDataLoading ? (
                <SectionSkeleton />
              ) : (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                >
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2 text-lg">
                        <BarChart3 className="w-5 h-5 text-teal-600" />
                        {isAr ? 'نشاط الدراسة - آخر 30 يوم' : 'Study Activity - Last 30 Days'}
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <StudyBarChart sessions={sessions} days={30} isAr={isAr} />

                      {/* Summary stats below chart */}
                      {sessions.length > 0 && (
                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-6 pt-6 border-t dark:border-gray-700">
                          <div className="text-center">
                            <p className="text-2xl font-bold text-gray-900 dark:text-white">
                              {sessions.length}
                            </p>
                            <p className="text-xs text-gray-500 dark:text-gray-400">
                              {isAr ? 'جلسات' : 'Sessions'}
                            </p>
                          </div>
                          <div className="text-center">
                            <p className="text-2xl font-bold text-gray-900 dark:text-white">
                              {formatDuration(sessions.reduce((s, sess) => s + sess.duration_minutes, 0))}
                            </p>
                            <p className="text-xs text-gray-500 dark:text-gray-400">
                              {isAr ? 'إجمالي الوقت' : 'Total Time'}
                            </p>
                          </div>
                          <div className="text-center">
                            <p className="text-2xl font-bold text-gray-900 dark:text-white">
                              {sessions.reduce((s, sess) => s + sess.cards_completed, 0)}
                            </p>
                            <p className="text-xs text-gray-500 dark:text-gray-400">
                              {isAr ? 'بطاقات مكتملة' : 'Cards Completed'}
                            </p>
                          </div>
                          <div className="text-center">
                            <p className="text-2xl font-bold text-gray-900 dark:text-white">
                              {Math.round(
                                sessions.reduce((s, sess) => s + sess.focus_score, 0) / sessions.length
                              )}%
                            </p>
                            <p className="text-xs text-gray-500 dark:text-gray-400">
                              {isAr ? 'متوسط التركيز' : 'Avg Focus'}
                            </p>
                          </div>
                        </div>
                      )}
                    </CardContent>
                  </Card>
                </motion.div>
              )}
            </TabsContent>

            {/* ─── Nudges Tab ─────────────────────────────────────────── */}
            <TabsContent value="nudges">
              {nudgesLoading ? (
                <SectionSkeleton />
              ) : nudges.length === 0 ? (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                >
                  <Card>
                    <CardContent className="flex flex-col items-center justify-center py-12">
                      <Lightbulb className="w-12 h-12 text-gray-300 dark:text-gray-600 mb-3" />
                      <p className="text-gray-500 dark:text-gray-400 text-center">
                        {isAr
                          ? 'لا توجد توصيات حالية. استمر في التعلم وسنقدم لك نصائح مخصصة!'
                          : 'No recommendations right now. Keep learning and we\'ll provide personalized tips!'}
                      </p>
                    </CardContent>
                  </Card>
                </motion.div>
              ) : (
                <motion.div
                  className="space-y-4"
                  variants={containerVariants}
                  initial="hidden"
                  animate="show"
                >
                  {nudges
                    .filter(n => !n.is_dismissed)
                    .sort((a, b) => b.priority - a.priority)
                    .map((nudge) => (
                      <motion.div key={nudge.id} variants={itemVariants}>
                        <Card className="hover:shadow-md transition-shadow">
                          <CardContent className="p-5">
                            <div className="flex items-start gap-4">
                              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-teal-100 to-cyan-100 dark:from-teal-900/30 dark:to-cyan-900/30 flex items-center justify-center flex-shrink-0">
                                <Lightbulb className="w-5 h-5 text-teal-600 dark:text-teal-400" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <h3 className="font-semibold text-gray-900 dark:text-white mb-1">
                                  {isAr ? nudge.title_ar : nudge.title}
                                </h3>
                                <p className="text-sm text-gray-600 dark:text-gray-400 mb-3">
                                  {isAr ? nudge.message_ar : nudge.message}
                                </p>
                                <div className="flex items-center gap-3 flex-wrap">
                                  {nudge.cta_url && (
                                    <Link
                                      to={nudge.cta_url}
                                      className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium bg-teal-600 hover:bg-teal-700 text-white rounded-lg transition-colors"
                                    >
                                      {isAr ? nudge.cta_label_ar : nudge.cta_label}
                                      <ExternalLink className="w-3.5 h-3.5" />
                                    </Link>
                                  )}
                                  <Badge variant="outline" className="text-xs capitalize">
                                    {nudge.nudge_type.replace(/_/g, ' ')}
                                  </Badge>
                                </div>
                              </div>
                            </div>
                          </CardContent>
                        </Card>
                      </motion.div>
                    ))}
                </motion.div>
              )}
            </TabsContent>

            {/* ─── Sessions Tab ───────────────────────────────────────── */}
            <TabsContent value="sessions">
              {sessionsLoading ? (
                <SectionSkeleton />
              ) : recentSessions.length === 0 ? (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                >
                  <Card>
                    <CardContent className="flex flex-col items-center justify-center py-12">
                      <Clock className="w-12 h-12 text-gray-300 dark:text-gray-600 mb-3" />
                      <p className="text-gray-500 dark:text-gray-400 text-center">
                        {isAr
                          ? 'لا توجد جلسات دراسية بعد. ابدأ التعلم لتتبع تقدمك!'
                          : 'No study sessions yet. Start learning to track your progress!'}
                      </p>
                      <Link
                        to="/courses"
                        className="mt-4 px-4 py-2 bg-teal-600 text-white rounded-lg hover:bg-teal-700 transition-colors text-sm"
                      >
                        {isAr ? 'استكشف الدورات' : 'Explore Courses'}
                      </Link>
                    </CardContent>
                  </Card>
                </motion.div>
              ) : (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                >
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2 text-lg">
                        <Activity className="w-5 h-5 text-teal-600" />
                        {isAr ? 'الجلسات الأخيرة' : 'Recent Sessions'}
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="overflow-x-auto">
                        <table className="w-full text-sm">
                          <thead>
                            <tr className="border-b dark:border-gray-700">
                              <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                                {isAr ? 'التاريخ' : 'Date'}
                              </th>
                              <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                                {isAr ? 'الدورة' : 'Course'}
                              </th>
                              <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                                {isAr ? 'المدة' : 'Duration'}
                              </th>
                              <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                                {isAr ? 'البطاقات' : 'Cards'}
                              </th>
                              <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                                {isAr ? 'التركيز' : 'Focus'}
                              </th>
                            </tr>
                          </thead>
                          <tbody>
                            {recentSessions.map((session) => (
                              <tr
                                key={session.id}
                                className="border-b dark:border-gray-700/50 last:border-0 hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors"
                              >
                                <td className="py-3 px-2 text-gray-900 dark:text-white">
                                  {new Date(session.started_at).toLocaleDateString(
                                    isAr ? 'ar-SA' : 'en-US',
                                    { month: 'short', day: 'numeric' }
                                  )}
                                </td>
                                <td className="py-3 px-2 text-gray-700 dark:text-gray-300 max-w-[200px] truncate">
                                  {session.course_title || (isAr ? 'جلسة عامة' : 'General Session')}
                                </td>
                                <td className="py-3 px-2 text-gray-700 dark:text-gray-300">
                                  {session.duration_human || formatDuration(session.duration_minutes)}
                                </td>
                                <td className="py-3 px-2 text-gray-700 dark:text-gray-300">
                                  {session.cards_completed}
                                </td>
                                <td className="py-3 px-2">
                                  <Badge
                                    variant={
                                      session.focus_score >= 80
                                        ? 'default'
                                        : session.focus_score >= 50
                                        ? 'secondary'
                                        : 'outline'
                                    }
                                    className="text-xs"
                                  >
                                    {session.focus_score}%
                                  </Badge>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </CardContent>
                  </Card>
                </motion.div>
              )}
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </>
  );
}
