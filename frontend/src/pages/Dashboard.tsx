import { useEffect, useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import LoadingSpinner from '@/components/LoadingSpinner';
import SEO from '@/components/SEO';
import {
  BookOpen,
  TrendingUp,
  Trophy,
  Target,
  Sparkles,
  Flame,
  Award,
  Clock,
  ChevronRight,
  Compass,
  Zap,
  Star
} from 'lucide-react';
import { coursesApi, bundlesApi } from '@/api';

export default function Dashboard() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { isAuthenticated, isLoading, user } = useAuth();
  const navigate = useNavigate();

  // Fetch user progress data
  const { data: inProgressCourses } = useQuery({
    queryKey: ['myLearning'],
    queryFn: coursesApi.fetchMyCourses,
    enabled: isAuthenticated,
  });

  const { data: bundles } = useQuery({
    queryKey: ['myBundles'],
    queryFn: bundlesApi.fetchMyBundles,
    enabled: isAuthenticated,
  });

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      navigate('/login');
    }
  }, [isAuthenticated, isLoading, navigate]);

  if (isLoading || !isAuthenticated) {
    return <LoadingSpinner />;
  }

  // Calculate stats
  const totalCourses = inProgressCourses?.length || 0;
  const completedCourses = inProgressCourses?.filter((c: any) => c.progress === 100).length || 0;
  const totalBundles = bundles?.length || 0;
  const currentStreak = user?.streak || 0;

  // Quick actions
  const quickActions = [
    {
      icon: BookOpen,
      label: isAr ? 'استكشف الدورات' : 'Explore Courses',
      href: '/courses',
      color: 'from-blue-500 to-cyan-500',
    },
    {
      icon: Compass,
      label: isAr ? 'مسار AI' : 'Masar AI',
      href: '/ai-coach',
      color: 'from-purple-500 to-pink-500',
    },
    {
      icon: Trophy,
      label: isAr ? 'الإنجازات' : 'Achievements',
      href: '/badges',
      color: 'from-amber-500 to-orange-500',
    },
    {
      icon: Award,
      label: isAr ? 'الشهادات' : 'Certificates',
      href: '/certificates',
      color: 'from-emerald-500 to-teal-500',
    },
  ];

  return (
    <>
      <SEO
        title={isAr ? 'لوحة التحكم' : 'Dashboard'}
        description={isAr ? 'نظرة عامة على تقدمك التعليمي' : 'Overview of your learning progress'}
      />

      <div className="min-h-screen bg-gradient-to-br from-purple-50 via-white to-pink-50 dark:from-gray-900 dark:via-gray-900 dark:to-purple-900/20">
        <div className="container mx-auto px-4 py-8 max-w-7xl">

          {/* Welcome Section */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8"
          >
            <h1 className="text-3xl md:text-4xl font-bold text-gray-900 dark:text-white mb-2">
              {isAr ? `مرحباً، ${user?.username || 'المتعلم'}!` : `Welcome back, ${user?.username || 'Learner'}!`}
            </h1>
            <p className="text-gray-600 dark:text-gray-400">
              {isAr ? 'إليك نظرة عامة على رحلتك التعليمية' : "Here's an overview of your learning journey"}
            </p>
          </motion.div>

          {/* Stats Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-gradient-to-br from-blue-500 to-cyan-500 rounded-2xl p-6 text-white shadow-lg"
            >
              <div className="flex items-center justify-between mb-3">
                <BookOpen className="w-8 h-8" />
                <TrendingUp className="w-5 h-5 opacity-75" />
              </div>
              <div className="text-3xl font-bold mb-1">{totalCourses}</div>
              <div className="text-blue-100 text-sm">
                {isAr ? 'دورات نشطة' : 'Active Courses'}
              </div>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="bg-gradient-to-br from-emerald-500 to-teal-500 rounded-2xl p-6 text-white shadow-lg"
            >
              <div className="flex items-center justify-between mb-3">
                <Trophy className="w-8 h-8" />
                <Star className="w-5 h-5 opacity-75" />
              </div>
              <div className="text-3xl font-bold mb-1">{completedCourses}</div>
              <div className="text-emerald-100 text-sm">
                {isAr ? 'دورات مكتملة' : 'Completed Courses'}
              </div>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="bg-gradient-to-br from-orange-500 to-red-500 rounded-2xl p-6 text-white shadow-lg"
            >
              <div className="flex items-center justify-between mb-3">
                <Flame className="w-8 h-8" />
                <Zap className="w-5 h-5 opacity-75" />
              </div>
              <div className="text-3xl font-bold mb-1">{currentStreak}</div>
              <div className="text-orange-100 text-sm">
                {isAr ? 'أيام متتالية' : 'Day Streak'}
              </div>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
              className="bg-gradient-to-br from-purple-500 to-pink-500 rounded-2xl p-6 text-white shadow-lg"
            >
              <div className="flex items-center justify-between mb-3">
                <Target className="w-8 h-8" />
                <Sparkles className="w-5 h-5 opacity-75" />
              </div>
              <div className="text-3xl font-bold mb-1">{totalBundles}</div>
              <div className="text-purple-100 text-sm">
                {isAr ? 'مسارات تعليمية' : 'Learning Paths'}
              </div>
            </motion.div>
          </div>

          {/* Quick Actions */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.5 }}
            className="mb-8"
          >
            <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
              <Zap className="w-5 h-5 text-purple-600" />
              {isAr ? 'إجراءات سريعة' : 'Quick Actions'}
            </h2>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              {quickActions.map((action, index) => (
                <Link
                  key={index}
                  to={action.href}
                  className="group"
                >
                  <motion.div
                    whileHover={{ scale: 1.05, y: -5 }}
                    whileTap={{ scale: 0.95 }}
                    className={`bg-gradient-to-br ${action.color} rounded-xl p-6 text-white shadow-lg hover:shadow-2xl transition-all`}
                  >
                    <action.icon className="w-8 h-8 mb-3 mx-auto" />
                    <div className="text-sm font-medium text-center">
                      {action.label}
                    </div>
                  </motion.div>
                </Link>
              ))}
            </div>
          </motion.div>

          {/* Continue Learning */}
          {inProgressCourses && inProgressCourses.length > 0 && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.6 }}
              className="mb-8"
            >
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
                  <Clock className="w-5 h-5 text-blue-600" />
                  {isAr ? 'تابع التعلم' : 'Continue Learning'}
                </h2>
                <Link
                  to="/my-learning"
                  className="text-purple-600 hover:text-purple-700 text-sm font-medium flex items-center gap-1"
                >
                  {isAr ? 'عرض الكل' : 'View All'}
                  <ChevronRight className="w-4 h-4" />
                </Link>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {inProgressCourses.slice(0, 3).map((course: any) => (
                  <Link
                    key={course.id}
                    to={`/player/${course.slug}`}
                    className="group"
                  >
                    <motion.div
                      whileHover={{ y: -5 }}
                      className="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-lg hover:shadow-xl transition-all border border-gray-100 dark:border-gray-700"
                    >
                      <div className="flex items-start justify-between mb-3">
                        <h3 className="font-semibold text-gray-900 dark:text-white group-hover:text-purple-600 transition-colors line-clamp-2">
                          {isAr ? course.title_ar || course.title : course.title}
                        </h3>
                        <ChevronRight className="w-5 h-5 text-gray-400 group-hover:text-purple-600 flex-shrink-0" />
                      </div>
                      <div className="flex items-center gap-2 mb-2">
                        <div className="flex-1 bg-gray-200 dark:bg-gray-700 rounded-full h-2">
                          <div
                            className="bg-gradient-to-r from-purple-600 to-pink-600 h-2 rounded-full transition-all"
                            style={{ width: `${course.progress || 0}%` }}
                          />
                        </div>
                        <span className="text-xs font-medium text-gray-600 dark:text-gray-400">
                          {Math.round(course.progress || 0)}%
                        </span>
                      </div>
                    </motion.div>
                  </Link>
                ))}
              </div>
            </motion.div>
          )}

          {/* AI Coach Suggestion */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.7 }}
          >
            <Link to="/ai-coach">
              <div className="bg-gradient-to-r from-purple-600 via-pink-600 to-purple-600 rounded-2xl p-8 text-white shadow-2xl hover:shadow-3xl transition-all cursor-pointer group">
                <div className="flex items-center gap-4">
                  <div className="bg-white/20 rounded-full p-4 group-hover:scale-110 transition-transform">
                    <Compass className="w-8 h-8" />
                  </div>
                  <div className="flex-1">
                    <h3 className="text-xl font-bold mb-2">
                      {isAr ? 'احصل على توصيات مخصصة من مسار AI' : 'Get Personalized Recommendations from Masar AI'}
                    </h3>
                    <p className="text-purple-100">
                      {isAr ? 'دع الذكاء الاصطناعي يساعدك في اختيار المسار المناسب لأهدافك' : 'Let AI help you choose the right path for your goals'}
                    </p>
                  </div>
                  <ChevronRight className="w-8 h-8 group-hover:translate-x-2 transition-transform" />
                </div>
              </div>
            </Link>
          </motion.div>

        </div>
      </div>
    </>
  );
}
