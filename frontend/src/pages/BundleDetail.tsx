import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { bundlesApi, CourseBundle } from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import { Link, Navigate, useParams } from 'react-router-dom';
import { Button, buttonVariants } from '@/components/ui/button';
import { ToastAction } from '@/components/ui/toast';
import { useTranslation } from 'react-i18next';
import { motion, type Variants } from 'framer-motion';
import { BookOpen, Clock, TrendingUp, CheckCircle, ArrowLeft, Play, Package, Gamepad2 } from 'lucide-react';
import SEO from '@/components/SEO';
import { useToast } from '@/components/ui/use-toast';

const difficultyClasses: Record<string, string> = {
  beginner: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30',
  intermediate: 'bg-amber-500/20 text-amber-300 border-amber-500/30',
  advanced: 'bg-rose-500/20 text-rose-300 border-rose-500/30',
};

const difficultyClassesLight: Record<string, string> = {
  beginner: 'bg-emerald-100 text-emerald-700 border-emerald-200',
  intermediate: 'bg-amber-100 text-amber-700 border-amber-200',
  advanced: 'bg-rose-100 text-rose-700 border-rose-200',
};

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.08 },
  },
};

const itemVariants: Variants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4, ease: 'easeOut' } },
};

export default function BundleDetail() {
  const { t, i18n } = useTranslation();
  const { id } = useParams<{ id: string }>();
  const { isAuthenticated } = useAuth();
  const queryClient = useQueryClient();
  const { toast } = useToast();
  const isAr = i18n.language === 'ar';

  const { data, isLoading, error } = useQuery({
    queryKey: ['bundle', id],
    queryFn: () => bundlesApi.fetchById(id!),
    enabled: !!id,
  });

  const enrollMutation = useMutation({
    mutationFn: () => bundlesApi.enroll(id!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['bundle', id] });
      queryClient.invalidateQueries({ queryKey: ['bundles'] });
      toast({
        title: t('bundles.enrollSuccess'),
        description: t('bundles.enrollSuccessDesc'),
      });
    },
    onError: (err: any) => {
      if (err.response?.status === 402) {
        toast({
          title: t('bundles.purchaseRequired'),
          description: t('bundles.purchaseRequiredDesc'),
          action: (
            <ToastAction altText={t('bundles.viewPricing')} asChild>
              <Link to="/pricing">{t('bundles.viewPricing')}</Link>
            </ToastAction>
          ),
        });
        return;
      }
      toast({
        title: t('bundles.enrollFailed'),
        description: err.response?.data?.detail || t('bundles.enrollFailedDesc'),
        variant: 'destructive',
      });
    },
  });

  if (!isAuthenticated) {
    return <Navigate to={`/login?redirect=/bundles/${id}`} replace />;
  }

  if (isLoading) {
    return (
      <div className="min-h-screen">
        <div className="bg-gradient-to-br from-[#0a2929] via-[#0d3333] to-[#0f3d3d] py-16">
          <div className="container mx-auto px-4">
            <div className="space-y-4 animate-pulse">
              <div className="h-4 bg-white/10 rounded w-48" />
              <div className="h-10 bg-white/10 rounded w-2/3" />
              <div className="h-5 bg-white/10 rounded w-1/3" />
              <div className="h-4 bg-white/10 rounded w-56" />
            </div>
          </div>
        </div>
        <div className="container mx-auto px-4 py-12">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-64 bg-muted rounded-xl animate-pulse" />
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (error || !data?.data) {
    return (
      <div className="container mx-auto px-4 py-16 text-center">
        <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-muted flex items-center justify-center">
          <Package className="w-8 h-8 text-muted-foreground" />
        </div>
        <p className="text-lg font-medium text-foreground mb-2">{t('bundles.notFound')}</p>
        <Link to="/bundles" className="text-primary hover:underline">{t('bundles.browseBundles')}</Link>
      </div>
    );
  }

  const bundle: CourseBundle = data.data;
  const title = isAr ? bundle.title_ar || bundle.title : bundle.title;
  const description = isAr ? bundle.description_ar || bundle.description : bundle.description;
  const domain = isAr ? bundle.domain_ar || bundle.domain : bundle.domain;
  const learningOutcomes = isAr
    ? bundle.learning_outcomes_ar || bundle.learning_outcomes
    : bundle.learning_outcomes;
  const isEnrolled = bundle.is_enrolled;
  const progress = bundle.user_progress || 0;
  const paidCourses = bundle.courses.filter((c) => c.is_paid);
  const isPaid = !!bundle.is_paid || paidCourses.length > 0;

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
    >
      <SEO
        title={`${title} | ${t('bundles.title')}`}
        description={description?.slice(0, 160)}
      />

      {/* Hero Section */}
      <div className="bg-gradient-to-br from-[#0a2929] via-[#0d3333] to-[#0f3d3d] text-white relative overflow-hidden">
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute top-0 end-0 w-[500px] h-[500px] bg-teal-500/10 rounded-full blur-3xl -translate-y-1/2 translate-x-1/4 rtl:-translate-x-1/4" />
          <div className="absolute bottom-0 start-0 w-[400px] h-[400px] bg-emerald-500/8 rounded-full blur-3xl translate-y-1/2 -translate-x-1/4 rtl:translate-x-1/4" />
        </div>

        <div className="container mx-auto px-4 py-12 md:py-16 relative">
          {/* Breadcrumb */}
          <nav className="flex items-center gap-2 text-sm text-teal-300 mb-6">
            <Link to="/bundles" className="hover:text-white transition-colors flex items-center gap-1">
              <ArrowLeft className="w-3.5 h-3.5 rtl:rotate-180" />
              {t('bundles.title')}
            </Link>
            <svg className="w-3 h-3 rtl:rotate-180" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
            </svg>
            <span className="text-white font-medium truncate max-w-[300px]">{title}</span>
          </nav>

          <div className="flex flex-col lg:flex-row gap-8 lg:gap-12">
            {/* Left: Bundle Info */}
            <div className="flex-1">
              <div className="flex items-center gap-3 mb-4">
                <span className={`inline-block text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-md border ${difficultyClasses[bundle.skill_level] || difficultyClasses.beginner}`}>
                  {t(`bundles.difficulty.${bundle.skill_level}`, bundle.skill_level)}
                </span>
                {domain && (
                  <span className="text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-md bg-teal-500/20 text-teal-300 border border-teal-500/30">
                    {domain}
                  </span>
                )}
              </div>

              <h1 className="text-3xl md:text-4xl lg:text-5xl font-bold mb-4 leading-tight">
                {title}
              </h1>

              <p className="text-teal-100/80 text-lg mb-6 leading-relaxed max-w-2xl">
                {description}
              </p>

              {/* Stats Row */}
              <div className="flex flex-wrap gap-5 text-sm text-teal-200 mb-8">
                <span className="flex items-center gap-1.5">
                  <BookOpen className="w-4 h-4" />
                  {bundle.course_count} {t('bundles.courses')}
                </span>
                {bundle.estimated_hours && (
                  <span className="flex items-center gap-1.5">
                    <Clock className="w-4 h-4" />
                    {bundle.estimated_hours} {t('bundles.hours')}
                  </span>
                )}
                <span className="flex items-center gap-1.5">
                  <TrendingUp className="w-4 h-4" />
                  {bundle.enrolled_count} {t('bundles.enrolled')}
                </span>
              </div>

              {/* Progress (if enrolled) */}
              {isEnrolled && (
                <div className="mb-6">
                  <div className="flex items-center justify-between text-sm mb-2">
                    <span className="text-teal-200">{t('bundles.progress')}</span>
                    <span className="text-white font-semibold">{Math.round(progress)}%</span>
                  </div>
                  <div className="h-3 bg-white/10 rounded-full overflow-hidden">
                    <motion.div
                      className="h-full rounded-full bg-gradient-to-r from-teal-400 to-emerald-400"
                      initial={{ width: 0 }}
                      animate={{ width: `${progress}%` }}
                      transition={{ duration: 0.8, ease: 'easeOut', delay: 0.3 }}
                    />
                  </div>
                </div>
              )}

              {/* Action Buttons */}
              <div className="flex flex-wrap gap-3">
                {!isEnrolled && isPaid ? (
                  <div className="w-full">
                    <p className="text-teal-100 font-semibold mb-3">{t('bundles.paidBundle')}</p>
                    <ul className="space-y-2">
                      {paidCourses.map((course) => (
                        <li key={course.id} className="flex items-center gap-3 text-sm text-teal-100">
                          <span>{course.title}</span>
                          <Link
                            to={`/courses/${course.slug}`}
                            aria-label={`${t('bundles.buyCourse')}: ${course.title}`}
                            className={buttonVariants({ size: 'sm' })}
                          >
                            {t('bundles.buyCourse')}
                          </Link>
                        </li>
                      ))}
                    </ul>
                    {paidCourses.length === 0 && (
                      <Link to="/pricing" className={buttonVariants({ size: 'sm' })}>
                        {t('bundles.viewPricing')}
                      </Link>
                    )}
                  </div>
                ) : !isEnrolled ? (
                  <Button
                    size="lg"
                    onClick={() => enrollMutation.mutate()}
                    disabled={enrollMutation.isPending}
                    className="bg-teal-500 hover:bg-teal-600 text-white font-semibold px-8 py-3 rounded-xl shadow-lg shadow-teal-500/25 transition-all hover:shadow-teal-500/40"
                  >
                    {enrollMutation.isPending ? (
                      <span className="flex items-center gap-2">
                        <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                        </svg>
                        {t('bundles.enrolling')}
                      </span>
                    ) : (
                      <span className="flex items-center gap-2">
                        <Package className="w-4 h-4" />
                        {t('bundles.enrollBundle')}
                      </span>
                    )}
                  </Button>
                ) : (
                  <Link to={`/courses/${bundle.courses[0]?.slug}`}>
                    <Button
                      size="lg"
                      className="bg-emerald-500 hover:bg-emerald-600 text-white font-semibold px-8 py-3 rounded-xl"
                    >
                      <Play className="w-4 h-4 me-2" />
                      {t('bundles.continueLearning')}
                    </Button>
                  </Link>
                )}

                <Link to={`/ai-coach?topic=bundle-${bundle.id}`}>
                  <Button
                    size="lg"
                    variant="outline"
                    className="border-teal-400/30 text-teal-200 hover:bg-teal-500/10 hover:text-white rounded-xl"
                  >
                    {t('bundles.askMasar')}
                  </Button>
                </Link>
              </div>
            </div>

            {/* Right: Summary Card */}
            <div className="lg:w-80 shrink-0">
              <div className="bg-white/5 backdrop-blur-sm border border-white/10 rounded-2xl p-6">
                <h3 className="text-sm font-semibold text-teal-300 uppercase tracking-wider mb-4">
                  {t('bundles.bundleIncludes')}
                </h3>
                <ul className="space-y-3 text-sm text-teal-100">
                  <li className="flex items-center gap-3">
                    <BookOpen className="w-4 h-4 text-teal-400" />
                    {bundle.course_count} {t('bundles.courses')}
                  </li>
                  {bundle.estimated_hours && (
                    <li className="flex items-center gap-3">
                      <Clock className="w-4 h-4 text-teal-400" />
                      {bundle.estimated_hours} {t('bundles.estimatedHours')}
                    </li>
                  )}
                  <li className="flex items-center gap-3">
                    <TrendingUp className="w-4 h-4 text-teal-400" />
                    {t(`bundles.difficulty.${bundle.skill_level}`, bundle.skill_level)}
                  </li>
                  {bundle.learning_goal && (
                    <li className="flex items-start gap-3 pt-2 border-t border-white/10 mt-2">
                      <CheckCircle className="w-4 h-4 text-teal-400 mt-0.5 shrink-0" />
                      <span>{bundle.learning_goal}</span>
                    </li>
                  )}
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Learning Outcomes */}
      {learningOutcomes && learningOutcomes.length > 0 && (
        <section className="container mx-auto px-4 py-12">
          <motion.div
            variants={containerVariants}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: '-50px' }}
          >
            <motion.h2
              variants={itemVariants}
              className="text-2xl font-bold text-foreground mb-6 flex items-center gap-2"
            >
              <CheckCircle className="w-6 h-6 text-teal-500" />
              {t('bundles.learningOutcomes')}
            </motion.h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {learningOutcomes.map((outcome, index) => (
                <motion.div
                  key={index}
                  variants={itemVariants}
                  className="flex items-start gap-3 p-4 rounded-xl bg-card border border-border hover:border-teal-500/30 transition-colors"
                >
                  <div className="w-6 h-6 rounded-full bg-teal-500/10 flex items-center justify-center shrink-0 mt-0.5">
                    <CheckCircle className="w-3.5 h-3.5 text-teal-500" />
                  </div>
                  <span className="text-foreground/90">{outcome}</span>
                </motion.div>
              ))}
            </div>
          </motion.div>
        </section>
      )}

      {/* Content Tabs */}
      <section className="container mx-auto px-4 py-12">
        <motion.div
          variants={containerVariants}
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true, margin: '-50px' }}
        >
          <motion.div variants={itemVariants} className="mb-8">
            {/* Courses Section */}
            <div className="mb-12">
              <h2 className="text-2xl font-bold text-foreground flex items-center gap-2 mb-6">
                <BookOpen className="w-6 h-6 text-teal-500" />
                {t('bundles.courses')} ({bundle.courses.length})
              </h2>

              <div className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {bundle.courses.map((course, index) => (
                    <motion.div
                      key={course.id}
                      variants={itemVariants}
                      className="group relative bg-card border border-border rounded-2xl overflow-hidden hover:border-teal-500/40 hover:shadow-lg hover:shadow-teal-500/5 transition-all duration-300"
                    >
                      {/* Thumbnail */}
                      <div className="relative aspect-video bg-muted overflow-hidden">
                        {course.thumbnail ? (
                          <img
                            src={course.thumbnail}
                            alt={course.title}
                            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                          />
                        ) : (
                          <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-teal-500/10 to-emerald-500/10">
                            <BookOpen className="w-10 h-10 text-teal-500/40" />
                          </div>
                        )}

                        {/* Enrollment Badge */}
                        {course.is_enrolled && (
                          <div className="absolute top-3 end-3 px-2.5 py-1 rounded-full bg-emerald-500/90 text-white text-[10px] font-bold uppercase tracking-wider backdrop-blur-sm">
                            {t('bundles.enrolledBadge')}
                          </div>
                        )}

                        {/* Difficulty Badge */}
                        <div className={`absolute top-3 start-3 px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider border backdrop-blur-sm ${difficultyClasses[course.difficulty] || difficultyClasses.beginner}`}>
                          {t(`bundles.difficulty.${course.difficulty}`, course.difficulty)}
                        </div>
                      </div>

                      {/* Content */}
                      <div className="p-5">
                        <h3 className="font-semibold text-foreground mb-2 line-clamp-2 group-hover:text-teal-600 dark:group-hover:text-teal-400 transition-colors">
                          {course.title}
                        </h3>

                        <div className="flex items-center gap-3 text-xs text-muted-foreground mb-3">
                          <span className="flex items-center gap-1">
                            <Clock className="w-3.5 h-3.5" />
                            {course.duration_hours}h
                          </span>
                          <span className="flex items-center gap-1">
                            <BookOpen className="w-3.5 h-3.5" />
                            {course.total_cards} {t('bundles.cards')}
                          </span>
                        </div>

                        {/* Progress Bar (if enrolled) */}
                        {course.is_enrolled && course.user_progress !== undefined && (
                          <div className="mb-3">
                            <div className="flex items-center justify-between text-xs mb-1">
                              <span className="text-muted-foreground">{t('bundles.progress')}</span>
                              <span className="font-medium text-foreground">{Math.round(course.user_progress)}%</span>
                            </div>
                            <div className="h-1.5 bg-muted rounded-full overflow-hidden">
                              <div
                                className="h-full rounded-full bg-gradient-to-r from-teal-500 to-emerald-500 transition-all duration-500"
                                style={{ width: `${course.user_progress}%` }}
                              />
                            </div>
                          </div>
                        )}

                        {/* Action */}
                        <Link
                          to={`/courses/${course.slug}`}
                          className="inline-flex items-center gap-1.5 text-sm font-medium text-teal-600 dark:text-teal-400 hover:text-teal-700 dark:hover:text-teal-300 transition-colors mt-1"
                        >
                          {course.is_enrolled ? (
                            <>
                              <Play className="w-3.5 h-3.5" />
                              {t('bundles.continue')}
                            </>
                          ) : (
                            <>
                              <ArrowLeft className="w-3.5 h-3.5 rotate-180 rtl:rotate-0" />
                              {t('bundles.viewCourse')}
                            </>
                          )}
                        </Link>
                      </div>
                    </motion.div>
                  ))}
                </div>
              </div>
            </div>

            {/* Simulations Section */}
            {bundle.simulations && bundle.simulations.length > 0 && (
              <div className="mb-12">
                <h2 className="text-2xl font-bold text-foreground flex items-center gap-2 mb-6">
                  <Gamepad2 className="w-6 h-6 text-teal-500" />
                  {t('bundles.simulations')} ({bundle.simulations.length})
                </h2>

                <div className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {bundle.simulations.map((sim, index) => (
                      <motion.div
                        key={sim.id}
                        variants={itemVariants}
                        className="group relative bg-card border border-border rounded-2xl overflow-hidden hover:border-teal-500/40 hover:shadow-lg hover:shadow-teal-500/5 transition-all duration-300"
                      >
                        {/* Thumbnail */}
                        <div className="relative aspect-video bg-muted overflow-hidden">
                          {sim.thumbnail ? (
                            <img
                              src={sim.thumbnail}
                              alt={sim.title}
                              className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                            />
                          ) : (
                            <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-teal-500/10 to-emerald-500/10">
                              <Gamepad2 className="w-10 h-10 text-teal-500/40" />
                            </div>
                          )}

                          {/* Completed Badge */}
                          {sim.is_completed && (
                            <div className="absolute top-3 end-3 px-2.5 py-1 rounded-full bg-emerald-500/90 text-white text-[10px] font-bold uppercase tracking-wider backdrop-blur-sm">
                              {t('bundles.completedBadge')}
                            </div>
                          )}

                          {/* Difficulty Badge */}
                          <div className={`absolute top-3 start-3 px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider border backdrop-blur-sm ${difficultyClasses[sim.difficulty] || difficultyClasses.beginner}`}>
                            {t(`bundles.difficulty.${sim.difficulty}`, sim.difficulty)}
                          </div>
                        </div>

                        {/* Content */}
                        <div className="p-5">
                          <h3 className="font-semibold text-foreground mb-2 line-clamp-2 group-hover:text-teal-600 dark:group-hover:text-teal-400 transition-colors">
                            {sim.title}
                          </h3>

                          <div className="flex items-center gap-3 text-xs text-muted-foreground mb-3">
                            <span className="flex items-center gap-1">
                              <Clock className="w-3.5 h-3.5" />
                              {sim.estimated_minutes}m
                            </span>
                            <span className="flex items-center gap-1">
                              <TrendingUp className="w-3.5 h-3.5" />
                              {sim.xp_reward} XP
                            </span>
                          </div>

                          {/* Action */}
                          <Link
                            to={`/simulations/play/${sim.slug}`}
                            className="inline-flex items-center gap-1.5 text-sm font-medium text-teal-600 dark:text-teal-400 hover:text-teal-700 dark:hover:text-teal-300 transition-colors mt-1"
                          >
                            {sim.is_completed ? (
                              <>
                                <CheckCircle className="w-3.5 h-3.5" />
                                {t('bundles.completed')}
                              </>
                            ) : (
                              <>
                                <Gamepad2 className="w-3.5 h-3.5" />
                                {t('bundles.startSimulation')}
                              </>
                            )}
                          </Link>
                        </div>
                      </motion.div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </motion.div>
        </motion.div>
      </section>
    </motion.div>
  );
}
