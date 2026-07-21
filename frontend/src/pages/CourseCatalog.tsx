import { useQuery } from '@tanstack/react-query';
import { Link, useSearchParams, useNavigate } from 'react-router-dom';
import { coursesApi, categoriesApi, CourseListItem } from '@/api';
import { Input } from '@/components/ui/input';
import { useState, useMemo, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';

const thumbnailGradients = [
  'from-teal-600 to-teal-800',
  'from-indigo-600 to-indigo-800',
  'from-emerald-600 to-emerald-800',
  'from-violet-600 to-violet-800',
  'from-amber-500 to-orange-600',
  'from-blue-600 to-blue-800',
  'from-rose-500 to-rose-700',
  'from-cyan-600 to-teal-700',
];

const patterns = ['thumbnail-pattern-dots', 'thumbnail-pattern-waves', 'thumbnail-pattern-geo'];

// Stagger animation variants for course grid
const container = {
  hidden: {},
  show: { transition: { staggerChildren: 0.06 } }
};

const item = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.4, ease: [0.22, 1, 0.36, 1] as const } }
};

function getGradient(title: string) {
  const hash = title.split('').reduce((a, c) => a + c.charCodeAt(0), 0);
  return thumbnailGradients[hash % thumbnailGradients.length];
}

function getPattern(title: string) {
  const hash = title.split('').reduce((a, c) => a + c.charCodeAt(0), 0);
  return patterns[Math.floor(hash / 3) % patterns.length];
}

const difficultyClasses: Record<string, string> = {
  beginner: 'badge-beginner',
  intermediate: 'badge-intermediate',
  advanced: 'badge-advanced',
};

/* Masar Guide Banner - Entry point for new users */
const MASAR_BANNER_DISMISSED_KEY = 'masar-guide-banner-dismissed';

function MasarGuideBanner({ onDismiss, t }: { onDismiss: () => void; t: (key: string) => string }) {
  const navigate = useNavigate();

  return (
    <motion.div
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
      transition={{ duration: 0.4, ease: 'easeOut' }}
      className="mb-8"
    >
      <div className="relative bg-gradient-to-r from-teal-50 via-cyan-50 to-teal-50 dark:from-teal-950/30 dark:via-cyan-950/30 dark:to-teal-950/30 border border-teal-200 dark:border-teal-800/50 rounded-2xl p-6 md:p-8 shadow-sm">
        {/* Close button */}
        <button
          onClick={onDismiss}
          className="absolute top-4 end-4 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 transition-colors"
          aria-label="Dismiss"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>

        {/* Content */}
        <div className="flex flex-col md:flex-row items-start md:items-center gap-6">
          {/* Icon */}
          <div className="w-14 h-14 bg-gradient-to-br from-teal-500 to-cyan-600 rounded-xl flex items-center justify-center shadow-lg shadow-teal-200/50 dark:shadow-teal-900/30 shrink-0">
            <span className="text-2xl">🤖</span>
          </div>

          {/* Text */}
          <div className="flex-1">
            <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
              {t('courses.masarGuide.title')}
            </h2>
            <p className="text-gray-600 dark:text-gray-400 text-sm md:text-base">
              {t('courses.masarGuide.desc')}
            </p>
          </div>

          {/* Actions */}
          <div className="flex flex-col sm:flex-row gap-3 w-full md:w-auto">
            <button
              onClick={() => navigate('/ai-coach')}
              className="px-6 py-3 bg-gradient-to-r from-teal-500 to-cyan-600 hover:from-teal-600 hover:to-cyan-700 text-white font-semibold rounded-xl shadow-md shadow-teal-200/50 dark:shadow-teal-900/30 transition-all duration-200 flex items-center justify-center gap-2"
            >
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
              {t('courses.masarGuide.letGuide')}
            </button>
            <button
              onClick={onDismiss}
              className="px-6 py-3 bg-white dark:bg-gray-800 hover:bg-gray-50 dark:hover:bg-gray-700 text-gray-700 dark:text-gray-300 font-medium rounded-xl border border-gray-200 dark:border-gray-600 transition-all duration-200"
            >
              {t('courses.masarGuide.browseMyself')}
            </button>
          </div>
        </div>

        {/* Helper text */}
        <p className="mt-4 text-xs text-gray-500 dark:text-gray-500">
          {t('courses.masarGuide.alreadyKnow')}
        </p>
      </div>
    </motion.div>
  );
}

function CourseCard({ course, index, t }: { course: CourseListItem; index: number; t: (key: string) => string }) {
  // Get the best image source with WebP fallback
  const getImageProps = () => {
    // Prefer WebP with srcset for responsive images
    if (course.thumbnail_srcset?.srcset) {
      return {
        srcSet: course.thumbnail_srcset.srcset,
        sizes: course.thumbnail_srcset.sizes,
        src: course.thumbnail_webp || course.thumbnail || '',
      };
    }
    // Fallback to WebP version
    if (course.thumbnail_webp) {
      return { src: course.thumbnail_webp };
    }
    // Fallback to original thumbnail
    if (course.thumbnail) {
      return { src: course.thumbnail };
    }
    return null;
  };

  const imageProps = getImageProps();

  return (
    <motion.div variants={item}>
      <Link to={`/courses/${course.slug}`} className="group block focus-ring rounded-xl">
        <div className="bg-card rounded-xl border border-border/60 dark:border-white/8 overflow-hidden shadow-sm hover:shadow-2xl hover:shadow-primary/5 transition-all duration-500 ease-out hover:-translate-y-2 active:scale-[0.98]">
          {/* Thumbnail */}
          <div className="relative aspect-[16/10] overflow-hidden">
            {imageProps ? (
              <img
                {...imageProps}
                alt={course.title}
                className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
                loading="lazy"
                decoding="async"
              />
            ) : (
              <div className={`w-full h-full bg-gradient-to-br ${getGradient(course.title)} ${getPattern(course.title)} flex items-center justify-center transition-transform duration-500 group-hover:scale-105`}>
                <span className="text-white/20 text-7xl font-bold select-none">
                  {course.title.charAt(0)}
                </span>
              </div>
            )}
            {/* Gradient overlay */}
            <div className="absolute inset-0 bg-gradient-to-t from-black/40 via-transparent to-transparent" />
            {/* Difficulty badge - bottom start, glass */}
            <span className={`absolute bottom-3 start-3 text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-md ${difficultyClasses[course.difficulty] || 'badge-beginner'}`}>
              {course.difficulty}
            </span>
          </div>

          {/* Content */}
          <div className="p-5">
            {/* Category */}
            <p className="text-[10px] font-bold uppercase tracking-widest text-primary mb-2">
              {course.category_name}
            </p>
            {/* Title */}
            <h3 className="text-base font-semibold leading-tight text-card-foreground line-clamp-2 mb-2 group-hover:text-primary transition-colors duration-200">
              {course.title}
            </h3>
            {/* Instructor */}
            <p className="text-sm font-medium text-muted-foreground mb-3">
              {course.instructor_name}
            </p>
            {/* Metadata row 1 */}
            <div className="flex items-center justify-between text-xs font-medium text-muted-foreground mb-1">
              <span className="flex items-center gap-1">
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                {course.duration_hours}h
              </span>
              <span className="flex items-center gap-1">
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" /></svg>
                {course.total_cards} {t('courses.cards')}
              </span>
            </div>
            {/* Pricing */}
            <div className="pt-3 border-t border-border/50 mt-3">
              <span className={`text-lg font-bold ${course.pricing_type === 'free' ? 'text-success' : 'text-primary'}`}>
                {course.pricing_type === 'free' ? t('courses.free') : `$${course.price}`}
              </span>
            </div>

            {/* Progress bar */}
            {course.user_progress && (
              <div className="mt-3">
                <div className="flex justify-between text-[10px] font-medium text-muted-foreground mb-1">
                  <span>{t('courses.progress')}</span>
                  <span>{Math.round(course.user_progress.progress_percentage)}%</span>
                </div>
                <div className="h-2.5 bg-muted rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full progress-gradient transition-all duration-700"
                    style={{ width: `${course.user_progress.progress_percentage}%` }}
                  />
                </div>
              </div>
            )}
          </div>
        </div>
      </Link>
    </motion.div>
  );
}

/* Skeleton card */
function CardSkeleton() {
  return (
    <div className="bg-card rounded-xl border border-border/60 overflow-hidden">
      <div className="aspect-[16/10] bg-muted relative overflow-hidden">
        <div className="absolute inset-0 skeleton-shimmer" />
      </div>
      <div className="p-5 space-y-3">
        <div className="h-3 w-16 bg-muted rounded skeleton-shimmer" />
        <div className="h-5 w-full bg-muted rounded skeleton-shimmer" />
        <div className="h-4 w-24 bg-muted rounded skeleton-shimmer" />
        <div className="h-3 w-full bg-muted rounded skeleton-shimmer" />
      </div>
    </div>
  );
}

export default function CourseCatalog() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [search, setSearch] = useState(searchParams.get('search') || '');
  const [filtersOpen, setFiltersOpen] = useState(false);
  const difficulty = searchParams.get('difficulty') || '';
  const categoryId = searchParams.get('category') || '';

  // Masar guide banner state
  const [showMasarBanner, setShowMasarBanner] = useState(false);

  useEffect(() => {
    const bannerDismissed = localStorage.getItem(MASAR_BANNER_DISMISSED_KEY) === 'true';
    const hasActiveFilters = search || difficulty || categoryId;
    if (isAuthenticated && !bannerDismissed && !hasActiveFilters) {
      setShowMasarBanner(true);
    } else {
      setShowMasarBanner(false);
    }
  }, [isAuthenticated, search, difficulty, categoryId]);

  const handleDismissBanner = () => {
    setShowMasarBanner(false);
    localStorage.setItem(MASAR_BANNER_DISMISSED_KEY, 'true');
  };

  const { data: categoriesData } = useQuery({
    queryKey: ['categories'],
    queryFn: () => categoriesApi.fetchAll(),
  });

  const params = useMemo(() => {
    const p: Record<string, any> = { page_size: 100 };
    if (search) p.search = search;
    if (difficulty) p.difficulty = difficulty;
    if (categoryId) p.category = categoryId;
    return p;
  }, [search, difficulty, categoryId]);

  const { data, isLoading } = useQuery({
    queryKey: ['courses', params],
    queryFn: () => coursesApi.fetchAll(params),
  });

  const courses = data?.data?.results || [];
  const categories = categoriesData?.data || [];

  const updateFilter = (key: string, value: string) => {
    const p = new URLSearchParams(searchParams);
    if (value) p.set(key, value);
    else p.delete(key);
    setSearchParams(p);
  };

  return (
    <div className="max-w-7xl mx-auto px-6 md:px-8 py-12 md:py-20">
      <SEO
        title={t('courses.title')}
        description={t('courses.subtitle')}
        url="/courses"
      />
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-10"
      >
        <h1 className="text-4xl md:text-5xl font-bold text-foreground mb-3" dir={isAr ? 'rtl' : 'ltr'}>{t('courses.title')}</h1>
        <p className="text-lg text-muted-foreground" dir={isAr ? 'rtl' : 'ltr'}>{t('courses.subtitle')}</p>
      </motion.div>

      {/* Masar Guide Banner */}
      <AnimatePresence>
        {showMasarBanner && <MasarGuideBanner onDismiss={handleDismissBanner} t={t} />}
      </AnimatePresence>

      <div className="flex flex-col lg:flex-row gap-10">
        {/* Filters sidebar */}
        <aside className="lg:w-72 shrink-0">
          {/* Mobile filter toggle */}
          <button
            className="lg:hidden w-full flex items-center justify-between p-4 glass-card rounded-xl mb-4"
            onClick={() => setFiltersOpen(!filtersOpen)}
          >
            <span className="font-semibold text-sm text-foreground flex items-center gap-2">
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z" /></svg>
              {t('courses.filter')}
              {(difficulty || categoryId) && <span className="w-2 h-2 rounded-full bg-primary" />}
            </span>
            <svg className={`w-4 h-4 transition-transform ${filtersOpen ? 'rotate-180' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" /></svg>
          </button>
          <AnimatePresence>
          {(filtersOpen || typeof window !== 'undefined') && (
          <motion.div
            initial={false}
            animate={{ height: 'auto', opacity: 1 }}
            className={`lg:sticky lg:top-24 space-y-6 glass-card rounded-xl p-5 ${!filtersOpen ? 'hidden lg:block' : ''}`}
          >
            {/* Search */}
            <div>
              <h3 className="font-semibold text-sm text-foreground mb-2">{t('courses.search').replace('...', '')}</h3>
              <Input
                placeholder={t('courses.search')}
                value={search}
                onChange={e => {
                  setSearch(e.target.value);
                  updateFilter('search', e.target.value);
                }}
                className="bg-background/50 focus-ring"
              />
            </div>

            {/* Difficulty */}
            <div>
              <h3 className="font-semibold text-sm text-foreground mb-3">{t('courses.difficulty')}</h3>
              <div className="space-y-2">
                {['beginner', 'intermediate', 'advanced'].map(d => (
                  <label key={d} className="flex items-center gap-3 cursor-pointer group/filter" onClick={() => updateFilter('difficulty', difficulty === d ? '' : d)}>
                    <div className={`w-4 h-4 rounded-full border-2 transition-all duration-200 flex items-center justify-center ${
                      difficulty === d ? 'border-primary bg-primary' : 'border-muted-foreground/30 group-hover/filter:border-primary/50'
                    }`}>
                      {difficulty === d && <div className="w-1.5 h-1.5 rounded-full bg-white" />}
                    </div>
                    <span className="text-sm font-medium text-foreground capitalize">{t(`courses.${d}`)}</span>
                  </label>
                ))}
                {difficulty && (
                  <button
                    className="text-xs font-medium text-primary hover:underline mt-1"
                    onClick={() => updateFilter('difficulty', '')}
                  >
                    {t('courses.clearFilter')}
                  </button>
                )}
              </div>
            </div>

            {/* Categories */}
            {categories.length > 0 && (
              <div>
                <h3 className="font-semibold text-sm text-foreground mb-3">{t('courses.category')}</h3>
                <div className="space-y-2 max-h-64 overflow-y-auto pe-1">
                  {categories.map(cat => (
                    <div key={cat.id}>
                      <label className="flex items-center gap-3 cursor-pointer group/filter" onClick={() => updateFilter('category', categoryId === String(cat.id) ? '' : String(cat.id))}>
                        <div className={`w-4 h-4 rounded-full border-2 transition-all duration-200 flex items-center justify-center ${
                          categoryId === String(cat.id) ? 'border-primary bg-primary' : 'border-muted-foreground/30 group-hover/filter:border-primary/50'
                        }`}>
                          {categoryId === String(cat.id) && <div className="w-1.5 h-1.5 rounded-full bg-white" />}
                        </div>
                        <span className="text-sm font-medium text-foreground">{cat.name}</span>
                      </label>
                      {cat.subcategories?.map(sub => (
                        <label key={sub.id} className="flex items-center gap-3 cursor-pointer ms-6 mt-1 group/filter" onClick={() => updateFilter('category', categoryId === String(sub.id) ? '' : String(sub.id))}>
                          <div className={`w-3.5 h-3.5 rounded-full border-2 transition-all duration-200 flex items-center justify-center ${
                            categoryId === String(sub.id) ? 'border-primary bg-primary' : 'border-muted-foreground/30 group-hover/filter:border-primary/50'
                          }`}>
                            {categoryId === String(sub.id) && <div className="w-1.5 h-1.5 rounded-full bg-white" />}
                          </div>
                          <span className="text-sm text-muted-foreground">{sub.name}</span>
                        </label>
                      ))}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </motion.div>
          )}
          </AnimatePresence>
        </aside>

        {/* Course grid */}
        <main className="flex-1">
          {isLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-8">
              {[1, 2, 3, 4, 5, 6].map(i => <CardSkeleton key={i} />)}
            </div>
          ) : courses.length === 0 ? (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-center py-20"
            >
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-muted flex items-center justify-center">
                <svg className="w-8 h-8 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" /></svg>
              </div>
              <p className="text-lg font-medium text-foreground mb-1" dir={isAr ? 'rtl' : 'ltr'}>{t('courses.noResults')}</p>
              <p className="text-sm text-muted-foreground" dir={isAr ? 'rtl' : 'ltr'}>{t('courses.noResultsHint')}</p>
            </motion.div>
          ) : categoryId ? (
            // Single category selected - show flat grid
            <motion.div
              variants={container}
              initial="hidden"
              animate="show"
              className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4 gap-8"
            >
              {courses.map((c, i) => <CourseCard key={c.id} course={c} index={i} t={t} />)}
            </motion.div>
          ) : (
            // No filter - group courses by category
            <div className="space-y-12">
              {(() => {
                // Group courses by category
                const grouped = courses.reduce((acc: Record<string, CourseListItem[]>, course) => {
                  const categoryName = course.category_name || 'Uncategorized';
                  if (!acc[categoryName]) acc[categoryName] = [];
                  acc[categoryName].push(course);
                  return acc;
                }, {});

                return Object.entries(grouped).map(([categoryName, categoryCourses], groupIndex) => (
                  <motion.div
                    key={categoryName}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5, delay: groupIndex * 0.1 }}
                  >
                    {/* Category Header */}
                    <div className="flex items-center gap-3 mb-6 pb-3 border-b border-border/50">
                      <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center">
                        <svg className="w-5 h-5 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                        </svg>
                      </div>
                      <div>
                        <h2 className="text-2xl font-bold text-foreground">{categoryName}</h2>
                        <p className="text-sm text-muted-foreground">{categoryCourses.length} {categoryCourses.length === 1 ? t('courses.course') : t('courses.courses')}</p>
                      </div>
                    </div>

                    {/* Courses Grid */}
                    <motion.div
                      variants={container}
                      initial="hidden"
                      animate="show"
                      className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4 gap-8"
                    >
                      {categoryCourses.map((c, i) => <CourseCard key={c.id} course={c} index={i} t={t} />)}
                    </motion.div>
                  </motion.div>
                ));
              })()}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
