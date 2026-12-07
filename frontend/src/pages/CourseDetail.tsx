import { useParams, useNavigate, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { coursesApi, CourseDetail as CourseDetailType, CardType } from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger, AnimatedTabs } from '@/components/ui/tabs';
import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence, useScroll, useTransform } from 'framer-motion';
import SEO, { buildCourseJsonLd } from '@/components/SEO';
import client from '@/api/client';
import { CoursePrice } from '@/components/CoursePrice';
import GuidedPathButton, { useGuidedPath } from '@/features/journey/GuidedPathButton';
import { isFreeCourse } from '@/lib/pricing';

const cardTypeConfig: Record<string, { color: string; key: string; icon: string }> = {
  knowledge: { color: 'bg-teal-500', key: 'knowledge', icon: '📖' },
  quiz: { color: 'bg-blue-500', key: 'quiz', icon: '❓' },
  action: { color: 'bg-emerald-500', key: 'action', icon: '⚡' },
  discussion: { color: 'bg-violet-500', key: 'discussion', icon: '💬' },
  power: { color: 'bg-amber-500', key: 'power', icon: '⭐' },
};

const difficultyClasses: Record<string, string> = {
  beginner: 'badge-beginner',
  intermediate: 'badge-intermediate',
  advanced: 'badge-advanced',
};

function AnimatedBar({ percentage, color, delay }: { percentage: number; color: string; delay: number }) {
  const [width, setWidth] = useState(0);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => { if (entry.isIntersecting) setWidth(percentage); },
      { threshold: 0.3 }
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, [percentage]);

  return (
    <div ref={ref} className="h-3 bg-muted rounded-full overflow-hidden">
      <motion.div
        initial={{ width: 0 }}
        animate={{ width: width > 0 ? `${width}%` : 0 }}
        transition={{ duration: 0.8, ease: "easeOut", delay: delay / 1000 }}
        className={`h-full rounded-full ${color} relative overflow-hidden`}
      >
        <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/20 to-transparent animate-shimmer" />
      </motion.div>
    </div>
  );
}

function CourseCitations({ courseId }: { courseId: number }) {
  const { t } = useTranslation();
  const { data: citations = [] } = useQuery({
    queryKey: ['course-citations', courseId],
    queryFn: async () => {
      try {
        const res = await client.get('/knowledge/citations/for-content/', {
          params: { content_type: 'course', object_id: courseId },
        });
        return res.data.results || res.data || [];
      } catch {
        return [];
      }
    },
    enabled: !!courseId,
    staleTime: 60000,
  });

  if (!citations || (citations as Array<{ id: number; source_title: string; source_type: string }>).length === 0) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.4 }}
      className="mt-6"
    >
      <h2 className="text-xl font-bold text-foreground mb-3">
        {t('courseDetail.sources', 'Sources & References')}
      </h2>
      <div className="space-y-2">
        {(citations as Array<{ id: number; source_title: string; source_type: string }>).map((c) => (
          <div
            key={c.id}
            className="flex items-center gap-2 p-2 bg-muted/50 rounded-lg text-sm"
          >
            <span className="text-muted-foreground">📚</span>
            <span className="font-medium">{c.source_title}</span>
            <Badge variant="outline" className="text-xs ms-auto">
              {c.source_type}
            </Badge>
          </div>
        ))}
      </div>
    </motion.div>
  );
}

export default function CourseDetail() {
  const { t, i18n } = useTranslation();
  const { slug } = useParams<{ slug: string }>();
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [enrollError, setEnrollError] = useState('');

  // Parallax effect for hero
  const heroRef = useRef(null);
  const { scrollYProgress } = useScroll({
    target: heroRef,
    offset: ["start start", "end start"]
  });
  const heroY = useTransform(scrollYProgress, [0, 1], [0, 100]);
  const heroOpacity = useTransform(scrollYProgress, [0, 0.5], [1, 0]);

  const { data, isLoading, error } = useQuery({
    queryKey: ['course', slug],
    queryFn: () => coursesApi.fetchBySlug(slug!),
    enabled: !!slug,
  });

  const guided = useGuidedPath(slug, data?.data?.structure_version, !!data?.data?.is_enrolled);

  const enrollMutation = useMutation({
    mutationFn: () => coursesApi.enroll(slug!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['course', slug] });
    },
    onError: (err: any) => {
      if (err.response?.status === 409) setEnrollError(t('courseDetail.alreadyEnrolled'));
      else if (err.response?.status === 401) navigate(`/login?redirect=/courses/${slug}`);
      else setEnrollError(err.response?.data?.detail || t('courseDetail.enrollFailed'));
    },
  });

  if (isLoading) return (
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
    </div>
  );

  if (error || !data?.data) return (
    <div className="container mx-auto px-4 py-16 text-center">
      <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-muted flex items-center justify-center">
        <svg className="w-8 h-8 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.34 16.5c-.77.833.192 2.5 1.732 2.5z" /></svg>
      </div>
      <p className="text-lg font-medium text-foreground mb-2">{t('courseDetail.notFound')}</p>
      <Link to="/courses" className="text-primary hover:underline">{t('courseDetail.browseCourses')}</Link>
    </div>
  );

  const course: CourseDetailType = data.data;
  const isEnrolled = course.is_enrolled;
  const totalCards = Object.values(course.card_breakdown).reduce((a: number, b: any) => a + (b as number), 0);

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
    >
      <SEO
        title={course.title}
        description={course.description?.slice(0, 160) || t('courseDetail.seoDesc', { title: course.title })}
        url={`/courses/${course.slug}`}
        jsonLd={buildCourseJsonLd({
          title: course.title,
          base_price_egp: course.base_price_egp,
          description: course.description,
          slug: course.slug,
          difficulty: course.difficulty,
          duration_hours: course.duration_hours,
          average_rating: parseFloat(course.average_rating) || undefined,
          enrollment_count: course.enrollment_count,
          instructor_name: course.instructor_name,
        })}
      />
      {/* Hero header */}
      <div ref={heroRef} className="bg-gradient-to-br from-[#0a2929] via-[#0d3333] to-[#0f3d3d] text-white relative overflow-hidden">
        <motion.div
          className="absolute inset-0 pointer-events-none"
          style={{ y: heroY, opacity: heroOpacity }}
        >
          <div className="absolute top-0 end-0 w-[500px] h-[500px] bg-teal-500/10 rounded-full blur-3xl -translate-y-1/2 translate-x-1/4 rtl:-translate-x-1/4" />
        </motion.div>
        <motion.div
          className="container mx-auto px-4 py-12 md:py-16 relative"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
        >
          {/* Breadcrumb */}
          <nav className="flex items-center gap-2 text-sm text-teal-300 mb-6">
            <Link to="/" className="hover:text-white transition-colors">{t('courseDetail.home')}</Link>
            <svg className="w-3 h-3 rtl:rotate-180" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" /></svg>
            <Link to="/courses" className="hover:text-white transition-colors">{t('courses.title')}</Link>
            <svg className="w-3 h-3 rtl:rotate-180" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" /></svg>
            <span className="text-white font-medium truncate max-w-[200px]">{course.category_name}</span>
          </nav>

          <div className="flex flex-col lg:flex-row gap-8 lg:gap-12">
            <div className="flex-1">
              <span className={`inline-block text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-md mb-4 ${difficultyClasses[course.difficulty] || 'badge-beginner'}`}>
                {course.difficulty}
              </span>
              <h1 className="text-3xl md:text-4xl lg:text-5xl font-bold mb-4 leading-tight">{course.title}</h1>
              {course.subtitle && <p className="text-lg text-teal-200/80 mb-4">{course.subtitle}</p>}
              <p className="text-teal-100 font-medium mb-6">{course.instructor_name}</p>
              <div className="flex flex-wrap gap-4 text-sm text-teal-200">
                <span className="flex items-center gap-1.5">
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                  {course.duration_hours} {t('courseDetail.hours')}
                </span>
                <span className="flex items-center gap-1.5">
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" /></svg>
                  {course.total_cards} {t('courseDetail.cards')}
                </span>
                <span className="flex items-center gap-1.5">
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" /></svg>
                  {course.total_points} {t('courseDetail.points')}
                </span>
                {course.enrollment_count != null && (
                <span className="flex items-center gap-1.5">
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" /></svg>
                  {course.enrollment_count} {t('courseDetail.enrolledCount')}
                </span>
                )}
                {course.reviews_summary.count > 0 && (
                  <span className="flex items-center gap-1.5">
                    <span className="text-amber-400">★</span>
                    {course.reviews_summary.average} ({course.reviews_summary.count})
                  </span>
                )}
              </div>
            </div>

            {/* Enrollment sidebar card */}
            <motion.div
              className="lg:w-80 shrink-0"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.6, delay: 0.2 }}
            >
              <motion.div
                className="glass-card rounded-2xl p-6 text-foreground bg-white/90 dark:bg-white/5"
                whileHover={{ y: -4 }}
                transition={{ duration: 0.2 }}
              >
                <div className="mb-4">
                  <CoursePrice course={course} className="text-3xl font-bold text-primary" estimateClassName="text-sm font-normal text-muted-foreground mt-1" />
                </div>
                {enrollError && <p className="text-destructive text-sm mb-3">{enrollError}</p>}
                {isEnrolled && guided ? (
                  <GuidedPathButton
                    slug={course.slug}
                    started={(course.user_progress?.progress_percentage ?? 0) > 0}
                    size="lg"
                    className="w-full bg-primary hover:bg-primary/90 text-primary-foreground font-semibold"
                  />
                ) : isEnrolled ? (
                  <Button
                    className="w-full bg-primary hover:bg-primary/90 text-primary-foreground font-semibold"
                    size="lg"
                    onClick={() => navigate(`/player/${slug}`)}
                  >
                    {t('courseDetail.continueLearning')} →
                  </Button>
                ) : (
                  <Button
                    className="w-full bg-primary hover:bg-primary/90 text-primary-foreground font-semibold"
                    size="lg"
                    onClick={() => {
                      if (!isAuthenticated) { navigate(`/login?redirect=/courses/${slug}`); return; }
                      // Free courses enroll directly; paid courses go through checkout
                      // (honest payment flow — never a silent paid enrollment).
                      const isPaid = !isFreeCourse(course);
                      if (isPaid) navigate(`/checkout/${slug}`);
                      else enrollMutation.mutate();
                    }}
                    disabled={enrollMutation.isPending}
                  >
                    {enrollMutation.isPending
                      ? t('courseDetail.enrolling')
                      : !isFreeCourse(course)
                        ? t('courseDetail.buyNow', 'Buy now')
                        : t('courseDetail.enrollNow')}
                  </Button>
                )}
                {course.user_progress && (
                  <div className="mt-4">
                    <div className="flex justify-between text-sm text-muted-foreground mb-1">
                      <span>{t('courseDetail.progressLabel')}</span>
                      <span>{Math.round(course.user_progress.progress_percentage)}%</span>
                    </div>
                    <div className="h-2.5 bg-muted rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full progress-gradient"
                        style={{ width: `${course.user_progress.progress_percentage}%` }}
                      />
                    </div>
                    <p className="text-xs text-muted-foreground mt-2">
                      {course.user_progress.cards_revealed} {t('courseDetail.cardsRevealed')} · {course.user_progress.points_earned} {t('courseDetail.ptsEarned')}
                    </p>
                  </div>
                )}
                <div className="mt-5 pt-5 border-t border-border space-y-3 text-sm text-muted-foreground">
                  <div className="flex items-center gap-2">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" /></svg>
                    {course.total_cards} {t('courseDetail.learningCards')}
                  </div>
                  <div className="flex items-center gap-2">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                    {course.duration_hours} {t('courseDetail.hoursTotal')}
                  </div>
                  <div className="flex items-center gap-2">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" /></svg>
                    {course.difficulty}
                  </div>
                  {course.age_group && (
                    <div className="flex items-center gap-2">
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" /></svg>
                      {t('courseDetail.ages')} {course.age_group}
                    </div>
                  )}
                </div>
              </motion.div>
            </motion.div>
          </div>
        </motion.div>
      </div>

      {/* Content tabs */}
      <div className="container mx-auto px-4 py-10">
        <AnimatedTabs defaultValue="overview" tabs={[
          { value: 'overview', label: t('courseDetail.tabs.overview') },
          { value: 'curriculum', label: t('courseDetail.tabs.curriculum') },
          { value: 'reviews', label: t('courseDetail.tabs.reviews') },
        ]}>

          <TabsContent value="overview">
            <motion.div
              className="max-w-3xl space-y-8"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4 }}
            >
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 }}
              >
                <h2 className="text-xl font-bold text-foreground mb-4">{t('courseDetail.aboutCourse')}</h2>
                <p className="text-muted-foreground whitespace-pre-line leading-relaxed">{course.description}</p>
              </motion.div>
              {course.learning_outcomes.length > 0 && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.2 }}
                >
                  <h2 className="text-xl font-bold text-foreground mb-4">{t('courseDetail.whatYouLearn')}</h2>
                  <motion.div
                    className="grid grid-cols-1 md:grid-cols-2 gap-3"
                    variants={{
                      hidden: { opacity: 0 },
                      show: {
                        opacity: 1,
                        transition: { staggerChildren: 0.05 }
                      }
                    }}
                    initial="hidden"
                    animate="show"
                  >
                    {course.learning_outcomes.map((o, i) => (
                      <motion.div
                        key={i}
                        variants={{
                          hidden: { opacity: 0, x: -10 },
                          show: { opacity: 1, x: 0 }
                        }}
                        className="flex gap-3 p-3 rounded-lg bg-muted/30 hover:bg-muted/50 transition-colors"
                      >
                        <span className="text-primary font-bold mt-0.5">✓</span>
                        <span className="text-foreground text-sm">{o}</span>
                      </motion.div>
                    ))}
                  </motion.div>
                </motion.div>
              )}
              {course.prerequisites && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.3 }}
                >
                  <h2 className="text-xl font-bold text-foreground mb-3">{t('courseDetail.prerequisites')}</h2>
                  <p className="text-muted-foreground">{course.prerequisites}</p>
                </motion.div>
              )}

              {/* Knowledge Sources / Citations */}
              <CourseCitations courseId={course.id} />
            </motion.div>
          </TabsContent>

          <TabsContent value="curriculum">
            <motion.div
              className="max-w-3xl"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4 }}
            >
              <h2 className="text-xl font-bold text-foreground mb-6">{t('courseDetail.cardBreakdown')}</h2>
              <motion.div
                className="space-y-4 mb-10"
                variants={{
                  hidden: { opacity: 0 },
                  show: {
                    opacity: 1,
                    transition: { staggerChildren: 0.08 }
                  }
                }}
                initial="hidden"
                animate="show"
              >
                {Object.entries(course.card_breakdown).map(([type, count], i) => {
                  const config: { color: string; key?: string; label?: string; icon: string } = cardTypeConfig[type] || { color: 'bg-gray-500', label: type, icon: '📋' };
                  const percentage = totalCards > 0 ? ((count as number) / totalCards) * 100 : 0;
                  return (
                    <div key={type}>
                      <div className="flex items-center justify-between mb-1.5">
                        <div className="flex items-center gap-2">
                          <span className="text-base">{config.icon}</span>
                          <span className="text-sm font-medium text-foreground capitalize">{t(`landing.cardTypes.${config.key}`)}</span>
                        </div>
                        <span className="text-sm text-muted-foreground">{count as number} ({Math.round(percentage)}%)</span>
                      </div>
                      <AnimatedBar percentage={percentage} color={config.color} delay={i * 100} />
                    </div>
                  );
                })}
              </motion.div>
              {course.preview_cards.length > 0 && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.4 }}
                >
                  <h3 className="font-semibold text-foreground mb-4">{t('courseDetail.previewCards')}</h3>
                  <motion.div
                    className="space-y-3"
                    variants={{
                      hidden: { opacity: 0 },
                      show: {
                        opacity: 1,
                        transition: { staggerChildren: 0.1 }
                      }
                    }}
                    initial="hidden"
                    animate="show"
                  >
                    {course.preview_cards.map((card: CardType) => {
                      const config = cardTypeConfig[card.card_type] || { color: 'bg-gray-500', key: card.card_type, icon: '📋' };
                      return (
                        <motion.div
                          key={card.id}
                          variants={{
                            hidden: { opacity: 0, y: 10 },
                            show: { opacity: 1, y: 0 }
                          }}
                          whileHover={{ scale: 1.02, y: -2 }}
                          className="border border-border rounded-xl p-4 hover:shadow-md transition-shadow"
                        >
                          <div className="flex items-center gap-2 mb-2">
                            <span className={`w-2.5 h-2.5 rounded-full ${config.color}`} />
                            <span className="text-xs font-bold text-muted-foreground uppercase tracking-wide">{t(`landing.cardTypes.${config.key}`)}</span>
                            <span className="text-xs text-muted-foreground ms-auto">{card.points} {t('common.pts')}</span>
                          </div>
                          <h4 className="font-semibold text-foreground">{card.title}</h4>
                          <p className="text-sm text-muted-foreground mt-1">{card.content}</p>
                        </motion.div>
                      );
                    })}
                  </motion.div>
                </motion.div>
              )}
            </motion.div>
          </TabsContent>

          <TabsContent value="reviews">
            <ReviewsSection slug={slug!} summary={course.reviews_summary} t={t} />
          </TabsContent>
        </AnimatedTabs>
      </div>
    </motion.div>
  );
}

function ReviewsSection({ slug, summary, t }: { slug: string; summary: any; t: (key: string) => string }) {
  const { data } = useQuery({
    queryKey: ['reviews', slug],
    queryFn: () => coursesApi.fetchReviews(slug),
  });

  const reviews = data?.data?.results || [];

  return (
    <div className="max-w-3xl">
      <div className="flex items-center gap-4 mb-8 p-6 bg-muted/30 rounded-2xl">
        <div className="text-5xl font-bold text-foreground">{summary.average}</div>
        <div>
          <div className="text-amber-400 text-lg">{'★'.repeat(Math.round(summary.average))}{'☆'.repeat(5 - Math.round(summary.average))}</div>
          <p className="text-sm text-muted-foreground mt-1">{summary.count} {t('courseDetail.reviews')}</p>
        </div>
      </div>
      {reviews.length === 0 ? (
        <p className="text-muted-foreground text-center py-8">{t('courseDetail.noReviews')}</p>
      ) : (
        <div className="space-y-4">
          {reviews.map((r: any) => (
            <div key={r.id} className="border border-border rounded-xl p-5">
              <div className="flex items-center justify-between mb-2">
                <span className="font-medium text-foreground">{r.user_name}</span>
                <span className="text-amber-400 text-sm">{'★'.repeat(r.rating)}</span>
              </div>
              {r.review_text && <p className="text-sm text-muted-foreground">{r.review_text}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
