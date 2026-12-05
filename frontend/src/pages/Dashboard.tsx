import { useEffect, useState, useRef } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { useQuery } from '@tanstack/react-query';
import ContinueLearningCard from '@/components/ContinueLearningCard';
import { motion, useInView } from 'framer-motion';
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
  Star,
  PlayCircle
} from 'lucide-react';
import { dashboardApi } from '@/api';
import { startOnboarding, isOnboardingComplete } from '@/lib/onboarding/engine';

// Animated Counter Component
function AnimatedCounter({ value, duration = 2 }: { value: number; duration?: number }) {
  const [count, setCount] = useState(0);
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true });

  useEffect(() => {
    if (!isInView) return;

    let startTime: number;
    const animateCount = (timestamp: number) => {
      if (!startTime) startTime = timestamp;
      const progress = Math.min((timestamp - startTime) / (duration * 1000), 1);
      setCount(Math.floor(progress * value));
      if (progress < 1) {
        requestAnimationFrame(animateCount);
      }
    };
    requestAnimationFrame(animateCount);
  }, [isInView, value, duration]);

  return <span ref={ref}>{count}</span>;
}

export default function Dashboard() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { isAuthenticated, isLoading, user } = useAuth();
  const navigate = useNavigate();
  const [showTourButton, setShowTourButton] = useState(false);

  // Fetch unified dashboard stats
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['dashboardStats'],
    queryFn: () => dashboardApi.getStats().then((res) => res.data),
    enabled: isAuthenticated,
    staleTime: 30000, // Match backend cache TTL
  });

  // Check if user has completed the tour
  useEffect(() => {
    setShowTourButton(isOnboardingComplete());
  }, []);

  // Handler to restart the platform tour
  const handleRestartTour = () => {
    localStorage.removeItem('eusam_onboarding');
    startOnboarding(0, i18n.language === 'ar' ? 'ar' : 'en', navigate);
  };

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      navigate('/login');
    }
  }, [isAuthenticated, isLoading, navigate]);

  if (isLoading || !isAuthenticated || statsLoading) {
    return <LoadingSpinner />;
  }

  // Extract stats from unified API
  const totalCourses = stats?.enrollments.active || 0;
  const completedCourses = stats?.enrollments.completed || 0;
  const totalEnrollments = stats?.enrollments.total || 0;
  const currentStreak = stats?.streak.current || 0;
  const totalCertificates = stats?.certificates.count || 0;
  const totalBadges = stats?.badges.count || 0;
  const currentLevel = stats?.xp.current_level || 1;
  const levelName = stats?.xp.level_name || 'Explorer';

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
      label: isAr ? 'التحديات' : 'Challenges',
      href: '/challenges',
      color: 'from-amber-500 to-orange-500',
    },
    {
      icon: TrendingUp,
      label: isAr ? 'تحليلات التعلم' : 'My Analytics',
      href: '/analytics',
      color: 'from-emerald-500 to-teal-500',
    },
  ];

  return (
    <>
      <SEO
        title={isAr ? 'لوحة التحكم' : 'Dashboard'}
        description={isAr ? 'نظرة عامة على تقدمك التعليمي' : 'Overview of your learning progress'}
      />

      <div className="min-h-screen bg-gradient-to-br from-purple-50 via-white to-pink-50 dark:from-gray-900 dark:via-gray-900 dark:to-purple-900/20" data-tour="dashboard">
        <div className="container mx-auto px-4 py-8 max-w-7xl">

          {/* Welcome Section */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8"
          >
            <div className="flex items-start justify-between gap-4 flex-wrap">
              <div>
                <h1 className="text-3xl md:text-4xl font-bold text-gray-900 dark:text-white mb-2">
                  {isAr ? `مرحباً، ${user?.first_name || 'المتعلم'}!` : `Welcome back, ${user?.first_name || 'Learner'}!`}
                </h1>
                <p className="text-gray-600 dark:text-gray-400">
                  {isAr ? 'إليك نظرة عامة على رحلتك التعليمية' : "Here's an overview of your learning journey"}
                </p>
              </div>

              {/* Take Tour Button */}
              {showTourButton && (
                <motion.button
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                  onClick={handleRestartTour}
                  className="flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-teal-500 to-cyan-500 hover:from-teal-600 hover:to-cyan-600 text-white font-medium shadow-md hover:shadow-lg transition-all"
                >
                  <PlayCircle className="w-5 h-5" />
                  <span>{isAr ? 'بدء الجولة' : 'Take Tour'}</span>
                </motion.button>
              )}
            </div>
          </motion.div>

          {/* FE-23: continue where you stopped (real enrollments only) */}
          <ContinueLearningCard />

          {/* Stats Grid */}
          <motion.div
            data-tour="progress-stats"
            className="progress-section grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8"
            variants={{
              hidden: { opacity: 0 },
              show: {
                opacity: 1,
                transition: { staggerChildren: 0.1 }
              }
            }}
            initial="hidden"
            whileInView="show"
            viewport={{ once: true, margin: "-100px" }}
          >
            <motion.div
              variants={{
                hidden: { opacity: 0, y: 40 },
                show: { opacity: 1, y: 0 }
              }}
              whileHover={{ scale: 1.05, y: -5 }}
              transition={{ duration: 0.3 }}
              className="bg-gradient-to-br from-blue-500 to-cyan-500 rounded-2xl p-6 text-white shadow-lg hover:shadow-2xl cursor-pointer"
            >
              <div className="flex items-center justify-between mb-3">
                <BookOpen className="w-8 h-8" />
                <TrendingUp className="w-5 h-5 opacity-75" />
              </div>
              <div className="text-3xl font-bold mb-1"><AnimatedCounter value={totalCourses} /></div>
              <div className="text-blue-100 text-sm">
                {isAr ? 'دورات نشطة' : 'Active Courses'}
              </div>
            </motion.div>

            <motion.div
              variants={{
                hidden: { opacity: 0, y: 40 },
                show: { opacity: 1, y: 0 }
              }}
              whileHover={{ scale: 1.05, y: -5 }}
              transition={{ duration: 0.3 }}
              className="bg-gradient-to-br from-emerald-500 to-teal-500 rounded-2xl p-6 text-white shadow-lg hover:shadow-2xl cursor-pointer"
            >
              <div className="flex items-center justify-between mb-3">
                <Trophy className="w-8 h-8" />
                <Star className="w-5 h-5 opacity-75" />
              </div>
              <div className="text-3xl font-bold mb-1"><AnimatedCounter value={completedCourses} /></div>
              <div className="text-emerald-100 text-sm">
                {isAr ? 'دورات مكتملة' : 'Completed Courses'}
              </div>
            </motion.div>

            <motion.div
              variants={{
                hidden: { opacity: 0, y: 40 },
                show: { opacity: 1, y: 0 }
              }}
              whileHover={{ scale: 1.05, y: -5 }}
              transition={{ duration: 0.3 }}
              className="streak-widget bg-gradient-to-br from-orange-500 to-red-500 rounded-2xl p-6 text-white shadow-lg hover:shadow-2xl cursor-pointer"
            >
              <div className="flex items-center justify-between mb-3">
                <Flame className="w-8 h-8" />
                <Zap className="w-5 h-5 opacity-75" />
              </div>
              <div className="text-3xl font-bold mb-1"><AnimatedCounter value={currentStreak} /></div>
              <div className="text-orange-100 text-sm">
                {isAr ? 'أيام متتالية' : 'Day Streak'}
              </div>
            </motion.div>

            <motion.div
              variants={{
                hidden: { opacity: 0, y: 40 },
                show: { opacity: 1, y: 0 }
              }}
              whileHover={{ scale: 1.05, y: -5 }}
              transition={{ duration: 0.3 }}
              className="bg-gradient-to-br from-purple-500 to-pink-500 rounded-2xl p-6 text-white shadow-lg hover:shadow-2xl cursor-pointer"
            >
              <div className="flex items-center justify-between mb-3">
                <Award className="w-8 h-8" />
                <Sparkles className="w-5 h-5 opacity-75" />
              </div>
              <div className="text-3xl font-bold mb-1"><AnimatedCounter value={totalCertificates} /></div>
              <div className="text-purple-100 text-sm">
                {isAr ? 'شهادات' : 'Certificates'}
              </div>
            </motion.div>
          </motion.div>

          {/* Quick Actions */}
          <motion.div
            data-tour="quick-actions"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.5 }}
            className="my-learning-section mb-8"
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

          {/* Learning Progress Overview */}
          <motion.div
            data-tour="leaderboard"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.6 }}
            className="mb-8"
          >
            <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
              <TrendingUp className="w-5 h-5 text-purple-600" />
              {isAr ? 'نظرة عامة على التقدم' : 'Progress Overview'}
            </h2>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow border border-gray-100 dark:border-gray-700">
                <div className="text-2xl font-bold text-purple-600 mb-1">{totalEnrollments}</div>
                <div className="text-sm text-gray-600 dark:text-gray-400">
                  {isAr ? 'إجمالي الدورات' : 'Total Enrolled'}
                </div>
              </div>
              <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow border border-gray-100 dark:border-gray-700">
                <div className="text-2xl font-bold text-blue-600 mb-1">{totalBadges}</div>
                <div className="text-sm text-gray-600 dark:text-gray-400">
                  {isAr ? 'الشارات المكتسبة' : 'Badges Earned'}
                </div>
              </div>
              <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow border border-gray-100 dark:border-gray-700">
                <div className="text-2xl font-bold text-emerald-600 mb-1">{currentLevel}</div>
                <div className="text-sm text-gray-600 dark:text-gray-400">
                  {isAr ? `المستوى - ${levelName}` : `Level - ${levelName}`}
                </div>
              </div>
              <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow border border-gray-100 dark:border-gray-700">
                <div className="text-2xl font-bold text-amber-600 mb-1">{stats?.xp.total || 0}</div>
                <div className="text-sm text-gray-600 dark:text-gray-400">
                  {isAr ? 'نقاط الخبرة' : 'Total XP'}
                </div>
              </div>
            </div>
          </motion.div>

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
