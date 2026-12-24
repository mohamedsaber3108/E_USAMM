import { useQuery } from '@tanstack/react-query';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { coursesApi, categoriesApi } from '@/api';
import { Input } from '@/components/ui/input';
import { useState, useMemo, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import { StatusRegion, liveRegionsEnabled } from '@/components/ui/status-region';
import { SkeletonGrid, CourseCardSkeleton } from '@/components/LoadingSkeletons';
import CourseCard from '@/components/CourseCard';
import SortSelect from '@/components/SortSelect';
import { useSortMode } from '@/hooks/useSortMode';
import { sortItems, type SortMode } from '@/lib/listOrder';

/* Masar Guide Banner - Entry point for new users */
const MASAR_BANNER_DISMISSED_KEY = 'masar-guide-banner-dismissed';

const container = {
  hidden: {},
  show: { transition: { staggerChildren: 0.06 } }
};
const item = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.4, ease: [0.22, 1, 0.36, 1] as const } }
};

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
          aria-label={t('wt12.dismiss')}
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

/* Skeleton card */

export default function CourseCatalog() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { isAuthenticated, user } = useAuth();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  // The URL is the one source of truth, so Back restores the search box too.
  const search = searchParams.get('search') || '';
  const [filtersOpen, setFiltersOpen] = useState(false);
  const difficulty = searchParams.get('difficulty') || '';
  const categoryId = searchParams.get('category') || '';
  // The courses API sends enrollment_count to staff only, so "Most popular" is offered to staff only.
  const hideSort: SortMode[] = user?.is_staff ? [] : ['popular'];
  const { mode: sortMode } = useSortMode(hideSort);

  // Redirect to categories if no category is selected - courses must be accessed through categories
  useEffect(() => {
    if (!categoryId && !search && !difficulty) {
      navigate('/categories', { replace: true });
    }
  }, [categoryId, search, difficulty, navigate]);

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
    // The API orders featured first, then newest. "newest" asks it for pure newest.
    if (sortMode === 'newest') p.ordering = '-created_at';
    return p;
  }, [search, difficulty, categoryId, sortMode]);

  const liveOn = liveRegionsEnabled();
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['courses', params],
    queryFn: () => coursesApi.fetchAll(params),
  });

  const apiCourses = useMemo(() => data?.data?.results || [], [data]);
  // Sorted in the browser (the API has no enrollment or progress ordering).
  // "newest" is done by the API (no date in the list payload); ties keep API order.
  const courses = useMemo(
    () =>
      sortItems(apiCourses, sortMode, {
        featured: (c) => !!c.is_featured,
        inProgress: (c) => !!c.user_progress && c.user_progress.progress_percentage < 100,
        popularity: (c) => c.enrollment_count ?? 0,
      }),
    [apiCourses, sortMode],
  );
  const categories = categoriesData?.data || [];

  const updateFilter = (key: string, value: string, replace = false) => {
    const p = new URLSearchParams(searchParams);
    if (value) p.set(key, value);
    else p.delete(key);
    setSearchParams(p, { replace });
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
                aria-label={t('wt12.catalogSearch')}
                value={search}
                onChange={e => updateFilter('search', e.target.value, true)}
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
          <div className="flex justify-end mb-6">
            <SortSelect hide={hideSort} />
          </div>
          {liveOn && (
            <StatusRegion
              className="mb-4"
              politeness={isError ? 'assertive' : 'polite'}
              message={isError ? t('wt14.catalogError') : !isLoading && courses.length === 0 ? t('wt14.catalogEmpty') : ''}
            />
          )}
          {isLoading ? (
            <SkeletonGrid count={6} CardComponent={CourseCardSkeleton} />
          ) : isError && courses.length === 0 ? (
            // A failed request is not an empty catalogue: say so and offer a retry.
            <div className="text-center py-20" role={liveOn ? undefined : 'alert'} data-testid="catalog-error">
              <p className="text-lg font-medium text-foreground mb-4">{t('wt14.catalogError')}</p>
              <button
                type="button"
                onClick={() => refetch()}
                className="rounded-lg border border-border px-5 py-2 text-sm font-medium text-foreground hover:bg-accent"
              >
                {t('catalogRetry.button')}
              </button>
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
          ) : (
            // Flat grid of courses for selected category
            <motion.div
              variants={container}
              initial="hidden"
              animate="show"
              className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4 gap-8"
            >
              {courses.map((c) => (
                <motion.div key={c.id} variants={item} whileHover={{ y: -8 }} transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}>
                  <CourseCard course={c} />
                </motion.div>
              ))}
            </motion.div>
          )}
        </main>
      </div>
    </div>
  );
}
