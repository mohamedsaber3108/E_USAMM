import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Package, ArrowRight, Sparkles } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import client from '@/api/client';

interface Bundle {
  id: number;
  title: string;
  title_ar: string;
  description: string;
  description_ar: string;
  course_count: number;
  estimated_hours: number;
  domain: string;
  courses: Array<{
    id: number;
    title: string;
    difficulty: string;
  }>;
}

export default function BundlesSection() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const [bundles, setBundles] = useState<Bundle[]>([]);
  const [loading, setLoading] = useState(true);
  const [hasAttemptedFetch, setHasAttemptedFetch] = useState(false);

  useEffect(() => {
    if (!hasAttemptedFetch) {
      fetchBundles();
    }
  }, [hasAttemptedFetch]);

  const fetchBundles = async () => {
    try {
      setHasAttemptedFetch(true);
      console.log('[BundlesSection] Fetching bundles from API...');
      const response = await client.get('bundles/landing/');
      console.log('[BundlesSection] API Response:', response.data);
      const bundlesData = response.data.results || response.data || [];
      console.log('[BundlesSection] Bundles count:', bundlesData.length);
      setBundles(bundlesData);
    } catch (error) {
      console.error('[BundlesSection] Failed to fetch bundles:', error);
    } finally {
      setLoading(false);
    }
  };

  console.log('[BundlesSection] Render - loading:', loading, 'bundles.length:', bundles.length, 'hasAttemptedFetch:', hasAttemptedFetch);

  if (loading) {
    console.log('[BundlesSection] Still loading...');
    return null;
  }

  if (bundles.length === 0) {
    console.log('[BundlesSection] No bundles available');
    return null; // Don't show section if no bundles
  }

  return (
    <section className="py-20 bg-gradient-to-b from-background to-primary-50/30 dark:to-primary-950/30">
      <div className="container mx-auto px-4">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-12"
        >
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 mb-4">
            <Package className="w-4 h-4" />
            <span className="text-sm font-medium">{t('landing.bundles.badge')}</span>
          </div>
          <h2 className="text-4xl font-bold text-gray-900 dark:text-white mb-4">
            {t('landing.bundles.title')}
          </h2>
          <p className="text-xl text-gray-600 dark:text-gray-300 max-w-2xl mx-auto">
            {t('landing.bundles.subtitle')}
          </p>
        </motion.div>

        {/* Bundles Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {bundles.map((bundle, index) => (
            <motion.div
              key={bundle.id}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: index * 0.1 }}
            >
              <Link
                to={`/bundles/${bundle.id}`}
                className="block group"
              >
                <div className="relative h-full bg-white dark:bg-gray-800 rounded-2xl shadow-lg hover:shadow-2xl transition-all duration-300 overflow-hidden border border-gray-200 dark:border-gray-700 hover:border-primary-500 dark:hover:border-primary-500">
                  {/* Gradient Overlay */}
                  <div className="absolute inset-0 bg-gradient-to-br from-primary-500/10 to-secondary-500/10 opacity-0 group-hover:opacity-100 transition-opacity" />

                  {/* Content */}
                  <div className="relative p-6">
                    {/* Badge */}
                    <div className="flex items-center gap-2 mb-4">
                      <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-gradient-to-r from-purple-500 to-pink-500 text-white text-xs font-medium">
                        <Sparkles className="w-3.5 h-3.5" />
                        {t('landing.bundles.bundle')}
                      </div>
                    </div>

                    {/* Title */}
                    <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-3 line-clamp-2 group-hover:text-primary-600 dark:group-hover:text-primary-400 transition-colors">
                      {isAr ? bundle.title_ar || bundle.title : bundle.title}
                    </h3>

                    {/* Description */}
                    <p className="text-sm text-gray-600 dark:text-gray-300 mb-4 line-clamp-2">
                      {isAr ? bundle.description_ar || bundle.description : bundle.description}
                    </p>

                    {/* Stats */}
                    <div className="flex items-center gap-4 text-sm text-gray-600 dark:text-gray-400 mb-4">
                      <div className="flex items-center gap-1">
                        <Package className="w-4 h-4" />
                        <span>{bundle.course_count} {t('landing.bundles.courses')}</span>
                      </div>
                      {bundle.estimated_hours > 0 && (
                        <div className="flex items-center gap-1">
                          <span>⏱</span>
                          <span>{bundle.estimated_hours}h</span>
                        </div>
                      )}
                    </div>

                    {/* Domain Tag */}
                    {bundle.domain && (
                      <div className="inline-block px-3 py-1 rounded-full bg-gray-100 dark:bg-gray-700 text-xs font-medium text-gray-700 dark:text-gray-300 mb-4">
                        {bundle.domain}
                      </div>
                    )}

                    {/* CTA */}
                    <div className="flex items-center gap-2 text-primary-600 dark:text-primary-400 font-medium group-hover:gap-3 transition-all">
                      <span>{t('landing.bundles.explore')}</span>
                      <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
                    </div>
                  </div>
                </div>
              </Link>
            </motion.div>
          ))}
        </div>

        {/* View All Link */}
        {bundles.length > 0 && (
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="text-center mt-12"
          >
            <Link
              to="/bundles"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-full bg-primary-600 hover:bg-primary-700 text-white font-medium transition-all hover:scale-105 shadow-lg"
            >
              <span>{t('landing.bundles.viewAll')}</span>
              <ArrowRight className="w-5 h-5" />
            </Link>
          </motion.div>
        )}
      </div>
    </section>
  );
}
