import { useQuery } from '@tanstack/react-query';
import { enrollmentsApi, Enrollment, DashboardStats, analyticsApi } from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import { Link, Navigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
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
  const { t } = useTranslation();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();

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
