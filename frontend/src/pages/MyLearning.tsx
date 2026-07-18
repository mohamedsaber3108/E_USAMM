import { useQuery } from '@tanstack/react-query';
import { enrollmentsApi, Enrollment, DashboardStats, analyticsApi, bundlesApi, CourseBundle } from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import { Link, Navigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { Sparkles, BookOpen, TrendingUp } from 'lucide-react';
import StreakWidget from '@/components/StreakWidget';
import MasarSuggestions from '@/components/MasarSuggestions';
import QuickActions from '@/components/QuickActions';
import SEO from '@/components/SEO';
import LevelProgress from '@/components/LevelProgress';

// Stagger animation variants for enrollment list
const container = {
  hidden: {},
  show: { transition: { staggerChildren: 0.06 } }
};

const item = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.4, ease: [0.22, 1, 0.36, 1] as const } }
};

export default function MyLearning() {
  const { t, i18n } = useTranslation();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();
  const isAr = i18n.language === 'ar';

  const { data: enrollmentsData, isLoading: enrollLoading } = useQuery({
    queryKey: ['my-enrollments'],
    queryFn: () => enrollmentsApi.fetchMyCourses(),
    enabled: isAuthenticated,
  });

  const { data: statsData } = useQuery({
    queryKey: ['my-progress'],
    queryFn: () => enrollmentsApi.fetchMyProgress(),
    enabled: isAuthenticated,
  });

  // Fetch user learning stats for XP/level
  const { data: userStatsData } = useQuery({
    queryKey: ['user-stats'],
    queryFn: () => analyticsApi.getMyStats(),
    enabled: isAuthenticated,
  });

  // Fetch user's learning path bundles
  const { data: bundlesData, isLoading: bundlesLoading } = useQuery({
    queryKey: ['my-bundles'],
    queryFn: () => bundlesApi.fetchMyBundles(),
    enabled: isAuthenticated,
  });

  if (authLoading) return (
    <div className="container mx-auto px-4 py-16 text-center">
      <div className="animate-pulse h-8 bg-gray-200 rounded w-64 mx-auto" />
    </div>
  );

  if (!isAuthenticated) {
    return <Navigate to="/login?redirect=/my-learning" replace />;
  }

  const enrollments: Enrollment[] = enrollmentsData?.data?.results || [];
  const stats: DashboardStats | null = statsData?.data || null;
  const userStats = userStatsData?.data;
  const bundlesResponse = bundlesData?.data;
  const bundles: CourseBundle[] = Array.isArray(bundlesResponse) ? bundlesResponse : (bundlesResponse?.results || []);

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title={t('myLearning.pageTitle')}
        description={t('myLearning.pageDescription')}
        url="/my-learning"
      />
      {/* Welcome */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white dark:text-white">
          {t('myLearning.welcome')}, {user?.first_name || t('common.learner')}! 👋
        </h1>
        <p className="text-gray-600 dark:text-gray-300 mt-1">{t('myLearning.trackProgress')}</p>
      </div>

      {/* Streak + Stats Row */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
        <div className="col-span-1">
          <StreakWidget />
        </div>
        {stats && (
          <>
            <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-4 shadow-sm">
              <div className="text-2xl mb-1">📚</div>
              <div className="text-2xl font-bold text-gray-900 dark:text-white">{stats.total_enrollments}</div>
              <div className="text-sm text-gray-500 dark:text-gray-400">{t('myLearning.enrolled')}</div>
            </div>
            <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-4 shadow-sm">
              <div className="text-2xl mb-1">▶️</div>
              <div className="text-2xl font-bold text-gray-900 dark:text-white">{stats.active_courses}</div>
              <div className="text-sm text-gray-500 dark:text-gray-400">{t('myLearning.active')}</div>
            </div>
            <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-4 shadow-sm">
              <div className="text-2xl mb-1">✅</div>
              <div className="text-2xl font-bold text-gray-900 dark:text-white">{stats.completed_courses}</div>
              <div className="text-sm text-gray-500 dark:text-gray-400">{t('myLearning.completed')}</div>
            </div>
            <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-4 shadow-sm">
              <div className="text-2xl mb-1">🏆</div>
              <div className="text-2xl font-bold text-gray-900 dark:text-white">{stats.total_points_earned}</div>
              <div className="text-sm text-gray-500 dark:text-gray-400">{t('myLearning.totalPoints')}</div>
            </div>
          </>
        )}
      </div>

      {/* Level Progress */}
      {userStats && (
        <div className="mb-6">
          <LevelProgress 
            totalXp={userStats.total_xp} 
            compact 
          />
        </div>
      )}

      {/* Quick Actions */}
      <div className="mb-6">
        <QuickActions />
      </div>

      {/* Masar Suggestions */}
      <div className="mb-8">
        <MasarSuggestions />
      </div>

      {/* Learning Path Bundles */}
      {bundles.length > 0 && (
        <div className="mb-8">
          <div className="flex items-center gap-3 mb-4">
            <motion.div
              animate={{ rotate: [0, 10, -10, 0], scale: [1, 1.1, 1] }}
              transition={{ duration: 2, repeat: Infinity, repeatDelay: 3 }}
            >
              <Sparkles className="w-6 h-6 text-teal-600 dark:text-teal-400" />
            </motion.div>
            <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
              {isAr ? 'مساراتي التعليمية' : 'My Learning Paths'}
            </h2>
          </div>
          <p className="text-gray-600 dark:text-gray-400 mb-4 text-sm">
            {isAr
              ? 'مسارات تعليمية مخصصة أنشأها مسار بناءً على أهدافك'
              : 'Personalized learning paths created by Masar based on your goals'}
          </p>

          <motion.div
            variants={container}
            initial="hidden"
            animate="show"
            className="grid grid-cols-1 lg:grid-cols-2 gap-4"
          >
            {bundles.map((bundle) => (
              <motion.div
                key={bundle.id}
                variants={item}
                className="bg-gradient-to-br from-teal-50 to-cyan-50 dark:from-teal-900/20 dark:to-cyan-900/20 rounded-xl border-2 border-teal-200 dark:border-teal-800 p-5 hover:shadow-lg transition-shadow"
              >
                <div className="flex items-start gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center flex-shrink-0 shadow-md">
                    <TrendingUp className="w-5 h-5 text-white" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="font-bold text-gray-900 dark:text-white mb-1">
                      {isAr ? bundle.title_ar || bundle.title : bundle.title}
                    </h3>
                    {(bundle.description || bundle.description_ar) && (
                      <p className="text-sm text-gray-600 dark:text-gray-400 line-clamp-2">
                        {isAr ? bundle.description_ar || bundle.description : bundle.description}
                      </p>
                    )}
                  </div>
                </div>

                {/* Bundle metadata */}
                <div className="flex items-center gap-4 text-xs text-gray-500 dark:text-gray-400 mb-3">
                  <span className="flex items-center gap-1">
                    <BookOpen className="w-3.5 h-3.5" />
                    {bundle.course_count} {isAr ? 'دورات' : 'courses'}
                  </span>
                  {bundle.skill_level && (
                    <span className="px-2 py-0.5 bg-teal-100 dark:bg-teal-900/30 text-teal-700 dark:text-teal-300 rounded-full font-medium">
                      {bundle.skill_level}
                    </span>
                  )}
                  <span className="ms-auto text-teal-600 dark:text-teal-400 font-medium">
                    {bundle.enrolled_count}/{bundle.course_count} {isAr ? 'مسجل' : 'enrolled'}
                  </span>
                </div>

                {/* Progress bar */}
                <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden mb-3">
                  <motion.div
                    className="h-full bg-gradient-to-r from-teal-500 to-cyan-600 rounded-full"
                    initial={{ width: 0 }}
                    animate={{ width: `${(bundle.enrolled_count / bundle.course_count) * 100}%` }}
                    transition={{ duration: 1, delay: 0.2 }}
                  />
                </div>

                {/* Courses preview */}
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-3">
                  {bundle.courses.slice(0, 3).map((course) => (
                    <Link
                      key={course.id}
                      to={`/courses/${course.slug}`}
                      className="group flex items-center gap-2 p-2 bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 hover:border-teal-400 dark:hover:border-teal-600 transition-colors"
                    >
                      {course.thumbnail ? (
                        <img
                          src={course.thumbnail}
                          alt=""
                          className="w-8 h-8 rounded object-cover flex-shrink-0"
                        />
                      ) : (
                        <div className="w-8 h-8 rounded bg-gradient-to-br from-teal-600 to-teal-800 flex items-center justify-center text-white text-xs font-bold flex-shrink-0">
                          {course.title.charAt(0)}
                        </div>
                      )}
                      <span className="text-xs font-medium text-gray-700 dark:text-gray-300 group-hover:text-teal-600 dark:group-hover:text-teal-400 line-clamp-2 flex-1 min-w-0">
                        {course.title}
                      </span>
                    </Link>
                  ))}
                </div>

                {bundle.courses.length > 3 && (
                  <p className="text-xs text-gray-500 dark:text-gray-400 text-center mb-3">
                    {isAr
                      ? `+ ${bundle.courses.length - 3} دورات أخرى`
                      : `+ ${bundle.courses.length - 3} more courses`}
                  </p>
                )}

                {/* Action button */}
                <Link to="/ai-coach">
                  <Button size="sm" className="w-full bg-gradient-to-r from-teal-600 to-cyan-600 hover:from-teal-700 hover:to-cyan-700 text-white">
                    {isAr ? 'عرض التفاصيل مع مسار' : 'View Details with Masar'}
                  </Button>
                </Link>
              </motion.div>
            ))}
          </motion.div>
        </div>
      )}

      {/* Enrollments */}
      {enrollLoading ? (
        <div className="space-y-4">
          {[1, 2].map(i => <div key={i} className="h-24 bg-gray-100 dark:bg-gray-800 rounded-xl animate-pulse" />)}
        </div>
      ) : enrollments.length === 0 ? (
        <div className="text-center py-16 bg-gray-50 dark:bg-gray-900 rounded-xl">
          <p className="text-gray-500 dark:text-gray-400 text-lg mb-2">{t('myLearning.noCourses')}</p>
          <Link to="/courses">
            <Button className="bg-teal-700 hover:bg-teal-800">{t('myLearning.browseCourses')}</Button>
          </Link>
        </div>
      ) : (
        <motion.div
          variants={container}
          initial="hidden"
          animate="show"
          className="space-y-4"
        >
          {enrollments.map(e => (
            <motion.div key={e.id} variants={item} className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-4 shadow-sm hover:shadow-md transition flex flex-col sm:flex-row gap-4">
              {/* Thumbnail */}
              <div className="sm:w-32 shrink-0 aspect-video sm:aspect-square bg-gradient-to-br from-teal-600 to-teal-800 rounded-lg overflow-hidden flex items-center justify-center text-white/60 text-2xl font-bold">
                {e.course_thumbnail ? (
                  <img src={e.course_thumbnail} alt="" className="w-full h-full object-cover" loading="lazy" decoding="async" />
                ) : (
                  e.course_title.charAt(0)
                )}
              </div>

              <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="font-semibold text-gray-900 dark:text-white line-clamp-1">{e.course_title}</h3>
                    <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">{e.course_category}</p>
                  </div>
                  <span className={`text-xs px-2 py-1 rounded-full font-medium shrink-0 ${
                    e.status === 'completed' ? 'bg-green-100 text-green-800' :
                    e.status === 'active' ? 'bg-blue-100 text-blue-800' : 'bg-gray-100 dark:bg-gray-800 text-gray-600'
                  }`}>
                    {t(`myLearning.status.${e.status}`)}
                  </span>
                </div>

                {/* Progress */}
                <div className="mt-3">
                  <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 mb-1">
                    <span>{e.cards_revealed}/{e.course_total_cards} {t('myLearning.cards')}</span>
                    <span>{Math.round(e.progress_percentage)}%</span>
                  </div>
                  <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all ${e.status === 'completed' ? 'bg-green-500' : 'bg-teal-500'}`}
                      style={{ width: `${e.progress_percentage}%` }}
                    />
                  </div>
                  <div className="flex justify-between text-xs text-gray-400 mt-1">
                    <span>{e.points_earned}/{e.course_total_points} {t('myLearning.pts')}</span>
                    <span>{t('myLearning.last')}: {new Date(e.last_accessed_at).toLocaleDateString()}</span>
                  </div>
                </div>

                <div className="mt-3">
                  <Link to={`/player/${e.course_slug}`}>
                    <Button size="sm" className="bg-teal-700 hover:bg-teal-800">
                      {e.status === 'completed' ? t('myLearning.review') : t('myLearning.continue')}
                    </Button>
                  </Link>
                </div>
              </div>
            </motion.div>
          ))}
        </motion.div>
      )}
    </div>
  );
}
