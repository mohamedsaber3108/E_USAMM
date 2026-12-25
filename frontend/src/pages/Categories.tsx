import { useQuery } from '@tanstack/react-query';
import QueryErrorState from '@/components/QueryErrorState';
import { Link } from 'react-router-dom';
import type { Variants } from 'framer-motion';
import { motion } from '@/lib/motion';
import { useTranslation } from 'react-i18next';
import { categoriesApi } from '@/api';
import { CategoryIcon, getCategoryColors } from '@/components/CategoryIcon';
import SEO from '@/components/SEO';

const container = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08 } }
};

const item: Variants = {
  hidden: { opacity: 0, y: 30, scale: 0.9 },
  show: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.5, ease: [0.22, 1, 0.36, 1] } }
};

export default function Categories() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';

  const { data: categoriesData, isLoading, isError, refetch } = useQuery({
    queryKey: ['categories'],
    queryFn: () => categoriesApi.fetchAll(),
  });

  const categories = categoriesData?.data || [];
  const rootCategories = categories.filter((cat: any) => !cat.parent);

  return (
    <div className="min-h-screen bg-gradient-to-b from-background via-muted/20 to-background">
      <SEO
        title={t('nav.categories')}
        description={t('categories.seoDescription', 'Browse courses by category - Technology, Business, Design, and more')}
        url="/categories"
      />

      <div className="max-w-7xl mx-auto px-6 md:px-8 py-12 md:py-20">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-center mb-16"
        >
          <motion.span
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="inline-flex items-center gap-2 text-xs font-semibold text-primary uppercase tracking-[0.2em] mb-4"
          >
            <span className="w-8 h-px bg-primary/40" />
            {t('categories.browseByTopic')}
            <span className="w-8 h-px bg-primary/40" />
          </motion.span>

          <div className="flex items-center justify-center gap-3 mb-4">
            <motion.div
              animate={{
                rotate: [0, 10, -10, 0],
                scale: [1, 1.1, 1],
              }}
              transition={{
                duration: 3,
                repeat: Infinity,
                ease: 'easeInOut',
              }}
            >
              <svg className="w-10 h-10 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zm10 0a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zm10 0a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
              </svg>
            </motion.div>
            <h1 className="text-4xl md:text-5xl font-bold text-foreground">{t('categories.findYourPath')}</h1>
          </div>
          <p className="text-lg text-muted-foreground">
            {t('categories.subtitle', { count: rootCategories.length })}
          </p>
        </motion.div>

        {/* Loading State */}
        {isError && !categoriesData ? (
          <QueryErrorState onRetry={refetch} testId="categories-error" />
        ) : isLoading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-6">
            {[1, 2, 3, 4, 5, 6, 7, 8].map(i => (
              <div key={i} className="bg-card rounded-2xl border border-border/60 p-8">
                <div className="w-16 h-16 bg-muted rounded-xl mb-4 skeleton-shimmer mx-auto" />
                <div className="h-6 bg-muted rounded mb-2 skeleton-shimmer" />
              </div>
            ))}
          </div>
        ) : (
          /* Flat Categories Grid - All categories as individual cards */
          <motion.div
            variants={container}
            initial="hidden"
            animate="show"
            className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-6"
            data-tour="categories-grid"
          >
            {categories.flatMap((cat: any) => {
              // Show both parent categories and their subcategories as individual cards
              const allCats = cat.subcategories?.length ? cat.subcategories : [cat];
              return allCats;
            }).map((cat: any, index: number) => {
              const categorySlug = cat.slug || cat.name?.toLowerCase().replace(/\s+/g, '-').replace(/_/g, '-') || '';

              return (
                <motion.div
                  key={cat.id}
                  variants={item}
                >
                  <Link
                    to={`/courses?category=${cat.id}`}
                    className="group block"
                  >
                    <motion.div
                      className="flex flex-col items-center gap-4 p-6 rounded-2xl border-2 border-border/60 dark:border-white/8 bg-card hover:bg-card/80 transition-all duration-500 text-center cursor-pointer relative overflow-hidden shadow-sm hover:shadow-xl hover:shadow-primary/10 hover:border-primary/30 h-full"
                      whileHover={{
                        y: -12,
                        scale: 1.05,
                        transition: { duration: 0.3 },
                      }}
                      whileTap={{ scale: 0.95 }}
                    >
                      {/* Hover glow effect */}
                      <motion.div
                        className="absolute inset-0 bg-gradient-to-br from-teal-400/10 to-cyan-400/5 opacity-0 group-hover:opacity-100 transition-opacity duration-500"
                      />

                      {/* Animated icon container */}
                      <motion.div
                        className="relative z-10"
                        whileHover={{ rotate: [0, -10, 10, 0], scale: 1.1 }}
                        transition={{ duration: 0.5 }}
                      >
                        <CategoryIcon type={categorySlug} size={32} />
                      </motion.div>

                      {/* Category name */}
                      <span className="text-sm font-bold leading-tight relative z-10 text-foreground group-hover:text-primary transition-colors duration-300">
                        {cat.name}
                      </span>

                      {/* Arrow indicator on hover */}
                      <motion.div
                        className="absolute bottom-2 end-2 text-primary opacity-0 group-hover:opacity-100"
                        initial={{ x: -10 }}
                        whileHover={{ x: 0 }}
                        transition={{ duration: 0.3 }}
                      >
                        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                        </svg>
                      </motion.div>
                    </motion.div>
                  </Link>
                </motion.div>
              );
            })}
          </motion.div>
        )}
      </div>
    </div>
  );
}
