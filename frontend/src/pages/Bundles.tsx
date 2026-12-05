import { useQuery } from '@tanstack/react-query';
import { bundlesApi, CourseBundle } from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import { Link, Navigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { useTranslation } from 'react-i18next';
import { motion, type Variants } from 'framer-motion';
import { BookOpen, Clock, TrendingUp, Search, Layers, Package, Gamepad2 } from 'lucide-react';
import SEO from '@/components/SEO';
import SortSelect from '@/components/SortSelect';
import { useSortMode } from '@/hooks/useSortMode';
import { sortItems, type SortMode } from '@/lib/listOrder';
import { useState, useMemo } from 'react';

// Domain filter options
const DOMAINS = [
  { key: 'all', label: 'bundles.domains.all', label_ar: 'bundles.domains.all' },
  { key: 'marketing', label: 'bundles.domains.marketing', label_ar: 'bundles.domains.marketing' },
  { key: 'programming', label: 'bundles.domains.programming', label_ar: 'bundles.domains.programming' },
  { key: 'ai', label: 'bundles.domains.ai', label_ar: 'bundles.domains.ai' },
  { key: 'cybersecurity', label: 'bundles.domains.cybersecurity', label_ar: 'bundles.domains.cybersecurity' },
  { key: 'business', label: 'bundles.domains.business', label_ar: 'bundles.domains.business' },
  { key: 'uiux', label: 'bundles.domains.uiux', label_ar: 'bundles.domains.uiux' },
  { key: 'data-analysis', label: 'bundles.domains.dataAnalysis', label_ar: 'bundles.domains.dataAnalysis' },
];

// Animation variants
const containerVariants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08 } },
};

const cardVariants: Variants = {
  hidden: { opacity: 0, y: 30, scale: 0.95 },
  show: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { duration: 0.5, ease: [0.22, 1, 0.36, 1] },
  },
};

const heroVariants: Variants = {
  hidden: { opacity: 0, y: -20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.6, ease: 'easeOut' } },
};

// Difficulty badge styles
const difficultyStyles: Record<string, string> = {
  beginner: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300',
  intermediate: 'bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300',
  advanced: 'bg-rose-100 text-rose-700 dark:bg-rose-900/40 dark:text-rose-300',
};

// Card gradient backgrounds
const cardGradients = [
  'from-teal-500/10 to-cyan-500/10',
  'from-indigo-500/10 to-violet-500/10',
  'from-emerald-500/10 to-teal-500/10',
  'from-amber-500/10 to-orange-500/10',
  'from-blue-500/10 to-indigo-500/10',
  'from-rose-500/10 to-pink-500/10',
];

function getCardGradient(id: number) {
  return cardGradients[id % cardGradients.length];
}

export default function Bundles() {
  const { t, i18n } = useTranslation();
  const { user, isLoading: authLoading } = useAuth();
  const isRTL = i18n.language === 'ar';

  const [activeDomain, setActiveDomain] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  // The bundles API sends no enrollment count, so "Most popular" is not offered here.
  const hideSort: SortMode[] = ['popular'];
  const { mode: sortMode } = useSortMode(hideSort);

  // Fetch bundles
  const { data: response, isLoading, isError } = useQuery({
    queryKey: ['bundles', activeDomain, searchQuery],
    queryFn: () =>
      bundlesApi.fetchAll({
        domain: activeDomain === 'all' ? undefined : activeDomain,
        search: searchQuery || undefined,
      }),
  });
  // The response may be the raw page or an axios response wrapping it; type-only widening.
  const payload: { results?: CourseBundle[]; data?: { results?: CourseBundle[] } } | undefined = response;
  const bundles = payload?.results || payload?.data?.results || [];

  // Filter bundles client-side for instant search feedback
  const filteredBundles = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const list = !q ? bundles : bundles.filter(
      (b: CourseBundle) =>
        b.title.toLowerCase().includes(q) ||
        b.title_ar.includes(q) ||
        b.description.toLowerCase().includes(q) ||
        b.description_ar.includes(q)
    );
    // Sorted in the browser: the bundles API has no ordering parameter for these keys.
    return sortItems(list, sortMode, {
      featured: (b: CourseBundle) => !!b.is_featured,
      inProgress: (b: CourseBundle) => !!b.is_enrolled && (b.user_progress ?? 0) < 100,
      popularity: (b: CourseBundle) => b.enrolled_count ?? 0,
      created: (b: CourseBundle) => Date.parse(b.created_at) || 0,
    });
  }, [bundles, searchQuery, sortMode]);

  return (
    <div className={`min-h-screen bg-gray-50 dark:bg-gray-950 ${isRTL ? 'rtl' : 'ltr'}`}>
      <SEO
        title={t('bundles.seo.title')}
        description={t('bundles.seo.description')}
      />

      {/* Hero Section */}
      <motion.section
        variants={heroVariants}
        initial="hidden"
        animate="show"
        className="relative overflow-hidden bg-gradient-to-br from-teal-600 via-teal-700 to-cyan-800 dark:from-teal-900 dark:via-teal-950 dark:to-gray-950"
      >
        {/* Decorative background elements */}
        <div className="absolute inset-0 opacity-10">
          <div className="absolute top-10 start-10 w-72 h-72 bg-white rounded-full blur-3xl" />
          <div className="absolute bottom-10 end-10 w-96 h-96 bg-cyan-300 rounded-full blur-3xl" />
        </div>

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 md:py-24">
          <div className="text-center">
            <motion.div
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.2, duration: 0.5 }}
              className="inline-flex items-center gap-2 bg-white/10 backdrop-blur-sm border border-white/20 rounded-full px-4 py-2 mb-6"
            >
              <Package className="w-4 h-4 text-teal-200" />
              <span className="text-sm text-teal-100 font-medium">
                {t('bundles.hero.badge')}
              </span>
            </motion.div>

            <h1 className="text-3xl md:text-5xl font-bold text-white mb-4">
              {t('bundles.hero.title')}
            </h1>
            <p className="text-lg md:text-xl text-teal-100/80 max-w-2xl mx-auto">
              {t('bundles.hero.description')}
            </p>
          </div>
        </div>
      </motion.section>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        {/* Search & Filter Bar */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3, duration: 0.5 }}
          className="mb-8 space-y-4"
        >
          {/* Search */}
          <div className="relative max-w-md mx-auto md:mx-0">
            <Search className={`absolute top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400 ${isRTL ? 'right-3' : 'left-3'}`} />
            <input
              type="text"
              placeholder={t('bundles.searchPlaceholder')}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className={`w-full ${isRTL ? 'pr-10 pl-4' : 'pl-10 pr-4'} py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-gray-900 dark:text-gray-100 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-teal-500/50 focus:border-teal-500 transition-all shadow-sm`}
            />
          </div>

          <SortSelect hide={hideSort} />

          {/* Domain Filter Chips */}
          <div className="flex flex-wrap gap-2">
            {DOMAINS.map((domain) => (
              <button
                key={domain.key}
                onClick={() => setActiveDomain(domain.key)}
                className={`px-4 py-2 rounded-full text-sm font-medium transition-all duration-200 ${
                  activeDomain === domain.key
                    ? 'bg-teal-600 text-white shadow-md shadow-teal-200/50 dark:shadow-teal-900/30 scale-105'
                    : 'bg-white dark:bg-gray-800 text-gray-600 dark:text-gray-300 border border-gray-200 dark:border-gray-700 hover:border-teal-300 hover:text-teal-600 dark:hover:text-teal-400'
                }`}
              >
                {t(domain.label)}
              </button>
            ))}
          </div>
        </motion.div>

        {/* Loading State */}
        {isLoading && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[...Array(6)].map((_, i) => (
              <div
                key={i}
                className="h-72 rounded-2xl bg-gray-200 dark:bg-gray-800 animate-pulse"
              />
            ))}
          </div>
        )}

        {/* Error State */}
        {isError && (
          <div className="text-center py-16">
            <p className="text-gray-500 dark:text-gray-400 text-lg">
              {t('bundles.errorLoading')}
            </p>
          </div>
        )}

        {/* Empty State */}
        {!isLoading && !isError && filteredBundles.length === 0 && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="text-center py-20"
          >
            <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-teal-50 dark:bg-teal-900/20 mb-6">
              <Layers className="w-10 h-10 text-teal-500" />
            </div>
            <h3 className="text-xl font-semibold text-gray-700 dark:text-gray-300 mb-2">
              {t('bundles.empty.title')}
            </h3>
            <p className="text-gray-500 dark:text-gray-400 max-w-md mx-auto">
              {t('bundles.empty.description')}
            </p>
          </motion.div>
        )}

        {/* Bundles Grid */}
        {!isLoading && !isError && filteredBundles.length > 0 && (
          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="show"
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
          >
            {filteredBundles.map((bundle: CourseBundle) => (
              <BundleCard key={bundle.id} bundle={bundle} isRTL={isRTL} t={t} />
            ))}
          </motion.div>
        )}
      </div>
    </div>
  );
}

// Bundle Card Component
function BundleCard({
  bundle,
  isRTL,
  t,
}: {
  bundle: CourseBundle;
  isRTL: boolean;
  t: (key: string, opts?: Record<string, unknown>) => string;
}) {
  const title = isRTL ? bundle.title_ar : bundle.title;
  const description = isRTL ? bundle.description_ar : bundle.description;
  const domain = isRTL ? bundle.domain_ar : bundle.domain;

  return (
    <motion.div variants={cardVariants}>
      <Link
        to={`/bundles/${bundle.id}`}
        className="group block h-full"
      >
        <div
          className={`relative h-full rounded-2xl border border-gray-200 dark:border-gray-700/50 bg-white dark:bg-gray-900 overflow-hidden transition-all duration-300 hover:shadow-xl hover:shadow-teal-100/50 dark:hover:shadow-teal-900/20 hover:-translate-y-1 hover:border-teal-300 dark:hover:border-teal-700`}
        >
          {/* Top Gradient Band */}
          <div
            className={`h-2 bg-gradient-to-r ${getCardGradient(bundle.id)}`}
          />

          {/* Card Content */}
          <div className="p-6">
            {/* Domain & Difficulty Row */}
            <div className="flex items-center justify-between mb-3">
              {domain && (
                <span className="text-xs font-medium text-teal-600 dark:text-teal-400 bg-teal-50 dark:bg-teal-900/30 px-2.5 py-1 rounded-full">
                  {domain}
                </span>
              )}
              <span
                className={`text-xs font-medium px-2.5 py-1 rounded-full ${
                  difficultyStyles[bundle.skill_level] || difficultyStyles.beginner
                }`}
              >
                {t(`bundles.difficulty.${bundle.skill_level}`)}
              </span>
            </div>

            {/* Title */}
            <h3 className="text-lg font-bold text-gray-900 dark:text-white mb-2 line-clamp-2 group-hover:text-teal-600 dark:group-hover:text-teal-400 transition-colors">
              {title}
            </h3>

            {/* Description */}
            <p className="text-sm text-gray-500 dark:text-gray-400 line-clamp-2 mb-4">
              {description}
            </p>

            {/* Meta Info */}
            <div className="flex items-center gap-4 text-xs text-gray-500 dark:text-gray-400 mb-4">
              <span className="inline-flex items-center gap-1">
                <BookOpen className="w-3.5 h-3.5" />
                {t('bundles.card.courses', { count: bundle.course_count })}
              </span>
              {bundle.simulation_count && bundle.simulation_count > 0 && (
                <span className="inline-flex items-center gap-1">
                  <Gamepad2 className="w-3.5 h-3.5" />
                  {t('bundles.card.simulations', { count: bundle.simulation_count })}
                </span>
              )}
              {bundle.estimated_hours && (
                <span className="inline-flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5" />
                  {t('bundles.card.hours', { count: bundle.estimated_hours })}
                </span>
              )}
              <span className="inline-flex items-center gap-1">
                <TrendingUp className="w-3.5 h-3.5" />
                {t('bundles.card.enrolled', { count: bundle.enrolled_count })}
              </span>
            </div>

            {/* Progress Bar (if enrolled) */}
            {bundle.is_enrolled && bundle.user_progress !== undefined && (
              <div className="mt-auto">
                <div className="flex items-center justify-between text-xs mb-1.5">
                  <span className="text-teal-600 dark:text-teal-400 font-medium">
                    {t('bundles.card.progress')}
                  </span>
                  <span className="text-gray-500 dark:text-gray-400">
                    {bundle.user_progress}%
                  </span>
                </div>
                <div className="h-2 bg-gray-100 dark:bg-gray-800 rounded-full overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${bundle.user_progress}%` }}
                    transition={{ duration: 0.8, delay: 0.3, ease: 'easeOut' }}
                    className="h-full bg-gradient-to-r from-teal-500 to-cyan-500 rounded-full"
                  />
                </div>
              </div>
            )}

            {/* Enroll Button (if not enrolled) */}
            {!bundle.is_enrolled && (
              <Button
                variant="outline"
                className="w-full mt-2 border-teal-200 dark:border-teal-800 text-teal-600 dark:text-teal-400 hover:bg-teal-50 dark:hover:bg-teal-900/30 group-hover:border-teal-400 transition-all"
              >
                {t('bundles.card.viewBundle')}
              </Button>
            )}
          </div>
        </div>
      </Link>
    </motion.div>
  );
}
