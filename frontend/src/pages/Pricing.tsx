import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { DollarSign, Sparkles, Check, Tag } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import client from '@/api/client';

interface PricingItem {
  id: number;
  title: string;
  pricing_type: 'free' | 'paid';
  price: number;
  currency: string;
  formatted_price: string;
  type: 'course' | 'bundle';
  course_count?: number;
  savings?: {
    amount: number;
    percentage: number;
  };
}

export default function PricingPage() {
  const { t } = useTranslation();
  const [courses, setCourses] = useState<PricingItem[]>([]);
  const [bundles, setBundles] = useState<PricingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<'all' | 'free' | 'paid'>('all');

  useEffect(() => {
    fetchPricing();
  }, []);

  const fetchPricing = async () => {
    try {
      const [coursesRes, bundlesRes] = await Promise.all([
        client.get('/api/v1/pricing/courses/'),
        client.get('/api/v1/pricing/bundles/'),
      ]);

      setCourses(coursesRes.data.map((item: any) => ({ ...item, type: 'course' })));
      setBundles(bundlesRes.data.map((item: any) => ({ ...item, type: 'bundle' })));
    } catch (error) {
      console.error('Failed to fetch pricing:', error);
    } finally {
      setLoading(false);
    }
  };

  const allItems = [...courses, ...bundles];
  const filteredItems = allItems.filter(item => {
    if (filter === 'all') return true;
    return item.pricing_type === filter;
  });

  const freeCourses = courses.filter(c => c.pricing_type === 'free').length;
  const paidCourses = courses.filter(c => c.pricing_type === 'paid').length;

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-500"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-background to-primary-50/20 dark:to-primary-950/20">
      {/* Header */}
      <div className="relative overflow-hidden bg-gradient-to-r from-primary-600 to-secondary-600 dark:from-primary-900 dark:to-secondary-900">
        <div className="absolute inset-0 bg-grid-white/10"></div>
        <div className="container mx-auto px-4 py-16 relative">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-center"
          >
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white/10 backdrop-blur-sm text-white mb-6">
              <DollarSign className="w-5 h-5" />
              <span className="font-medium">{t('pricing.header')}</span>
            </div>
            <h1 className="text-4xl md:text-5xl font-bold text-white mb-4">
              {t('pricing.title')}
            </h1>
            <p className="text-xl text-white/90 max-w-2xl mx-auto">
              {t('pricing.subtitle')}
            </p>

            {/* Stats */}
            <div className="flex flex-wrap justify-center gap-6 mt-8">
              <div className="bg-white/10 backdrop-blur-sm rounded-lg px-6 py-3">
                <div className="text-3xl font-bold text-white">{freeCourses}</div>
                <div className="text-sm text-white/80">{t('pricing.freeCourses')}</div>
              </div>
              <div className="bg-white/10 backdrop-blur-sm rounded-lg px-6 py-3">
                <div className="text-3xl font-bold text-white">{paidCourses}</div>
                <div className="text-sm text-white/80">{t('pricing.premiumCourses')}</div>
              </div>
              <div className="bg-white/10 backdrop-blur-sm rounded-lg px-6 py-3">
                <div className="text-3xl font-bold text-white">{bundles.length}</div>
                <div className="text-sm text-white/80">{t('pricing.bundles')}</div>
              </div>
            </div>
          </motion.div>
        </div>
      </div>

      {/* Filters */}
      <div className="container mx-auto px-4 py-8">
        <div className="flex justify-center gap-3">
          {(['all', 'free', 'paid'] as const).map((filterType) => (
            <button
              key={filterType}
              onClick={() => setFilter(filterType)}
              className={`px-6 py-2 rounded-full font-medium transition-all ${
                filter === filterType
                  ? 'bg-primary-600 text-white shadow-lg scale-105'
                  : 'bg-white dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700'
              }`}
            >
              {t(`pricing.filter.${filterType}`)}
            </button>
          ))}
        </div>
      </div>

      {/* Pricing Cards */}
      <div className="container mx-auto px-4 pb-16">
        {filteredItems.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-gray-500 dark:text-gray-400">
              {t('pricing.noItems')}
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredItems.map((item, index) => (
              <motion.div
                key={`${item.type}-${item.id}`}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
                className="bg-white dark:bg-gray-800 rounded-xl shadow-lg hover:shadow-xl transition-all overflow-hidden group"
              >
                {/* Badge */}
                <div className="relative p-6 pb-0">
                  {item.type === 'bundle' ? (
                    <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-gradient-to-r from-purple-500 to-pink-500 text-white text-xs font-medium">
                      <Sparkles className="w-3.5 h-3.5" />
                      Bundle
                    </div>
                  ) : (
                    <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 text-xs font-medium">
                      <Tag className="w-3.5 h-3.5" />
                      Course
                    </div>
                  )}
                </div>

                <div className="p-6">
                  {/* Title */}
                  <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-3 line-clamp-2">
                    {item.title}
                  </h3>

                  {/* Bundle Info */}
                  {item.type === 'bundle' && item.course_count && (
                    <div className="flex items-center gap-2 mb-3 text-sm text-gray-600 dark:text-gray-400">
                      <Check className="w-4 h-4 text-green-500" />
                      <span>{item.course_count} {t('pricing.coursesIncluded')}</span>
                    </div>
                  )}

                  {/* Savings Badge */}
                  {item.savings && (
                    <div className="mb-3 inline-block">
                      <div className="px-3 py-1 rounded-full bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-300 text-sm font-medium">
                        🎉 Save {item.savings.percentage}%
                      </div>
                    </div>
                  )}

                  {/* Price */}
                  <div className="mt-4 mb-6">
                    {item.pricing_type === 'free' ? (
                      <div className="text-4xl font-bold text-green-600 dark:text-green-400">
                        {t('pricing.free')}
                      </div>
                    ) : (
                      <div>
                        <div className="text-4xl font-bold text-gray-900 dark:text-white">
                          {item.formatted_price}
                        </div>
                        {item.savings && (
                          <div className="text-sm text-gray-500 line-through mt-1">
                            {item.currency} {(item.price + item.savings.amount).toFixed(2)}
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  {/* CTA Button */}
                  <button
                    onClick={() => window.location.href = item.type === 'bundle' ? `/bundles/${item.id}` : `/courses/${item.id}`}
                    className="w-full py-3 px-4 rounded-lg font-medium transition-all bg-primary-600 hover:bg-primary-700 text-white shadow-lg hover:shadow-xl hover:scale-105"
                  >
                    {item.pricing_type === 'free' ? t('pricing.startLearning') : t('pricing.viewDetails')}
                  </button>
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
