import { useEffect, useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { DollarSign, Sparkles, Check, Tag } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import client from '@/api/client';
import { formatPriceDecimal, toMinor } from '@/lib/money';
import CurrencySelector from '@/components/CurrencySelector';
import { CoursePrice } from '@/components/CoursePrice';
import type { PriceQuotes } from '@/lib/pricing';
import { useCurrency } from '@/contexts/CurrencyContext';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import LoadingSpinner from '@/components/LoadingSpinner';
import { StatusRegion, liveRegionsEnabled } from '@/components/ui/status-region';

interface PricingItem {
  id: number;
  slug?: string;            // courses are routed by slug
  title: string;
  /** Real course values are free | one_time | both | subscription; bundles use free | paid. */
  pricing_type: string;
  is_free: boolean;
  price: number | string;
  currency: string;
  formatted_price: string;
  price_quotes?: PriceQuotes;
  type: 'course' | 'bundle';
  course_count?: number;
  savings?: {
    amount: number;
    percentage: number;
  };
}

export default function PricingPage() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { formatFromBase, isDisplayOnly, displayCurrency } = useCurrency();
  const [courses, setCourses] = useState<PricingItem[]>([]);
  const [bundles, setBundles] = useState<PricingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<'all' | 'free' | 'paid'>('all');
  const [loadFailed, setLoadFailed] = useState(false);
  const liveOn = liveRegionsEnabled();

  useEffect(() => {
    fetchPricing();
  }, []);

  const fetchPricing = async () => {
    try {
      const [coursesRes, bundlesRes] = await Promise.all([
        client.get('/pricing/courses/'),
        client.get('/pricing/bundles/'),
      ]);

      setCourses(coursesRes.data.map((item: any) => ({ ...item, type: 'course' })));
      setBundles(bundlesRes.data.map((item: any) => ({ ...item, type: 'bundle' })));
    } catch (error) {
      // Non-fatal: empty state renders below.
      setLoadFailed(true);
    } finally {
      setLoading(false);
    }
  };

  const allItems = [...courses, ...bundles];
  // Free/paid is decided by `is_free` (same rule as checkout). The old code compared
  // pricing_type to 'paid', which no real course has (they are 'one_time'), so paid
  // courses were silently dropped from the "paid" filter and the stats.
  const filteredItems = allItems.filter(item => {
    if (filter === 'all') return true;
    return filter === 'free' ? item.is_free : !item.is_free;
  });

  // Flag on: regions stay mounted (empty) through loading; text is added after the load fails.
  const errorRegion = liveOn ? (
    <StatusRegion
      className="text-center"
      politeness={loadFailed ? 'assertive' : 'polite'}
      message={loadFailed ? t('wt14.pricingError') : ''}
    />
  ) : null;
  const freeCourses = courses.filter(c => c.is_free).length;
  const paidCourses = courses.filter(c => !c.is_free).length;

  if (loading) {
    // Flag on: the (empty) error region is mounted during loading too, so the later text is announced.
    if (liveOn) {
      return (
        <>
          {errorRegion}
          <LoadingSpinner />
        </>
      );
    }
    return <LoadingSpinner />;
  }

  return (
    <>
    {errorRegion}
    <div className="min-h-screen bg-background">
      {/* Header */}
      <div className="relative overflow-hidden bg-gradient-to-r from-primary to-teal-700 dark:from-primary/80 dark:to-teal-900">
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
            <h1 className="heading-xl text-white mb-4">
              {t('pricing.title')}
            </h1>
            <p className="body-lg text-white/90 max-w-2xl mx-auto">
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

      {/* Filters + display-currency selector */}
      <div className="container mx-auto px-4 py-8">
        <div className="flex flex-wrap items-center justify-center gap-3">
          {(['all', 'free', 'paid'] as const).map((filterType) => (
            <Button
              key={filterType}
              onClick={() => setFilter(filterType)}
              variant={filter === filterType ? 'default' : 'outline'}
              className="rounded-full"
            >
              {t(`pricing.filter.${filterType}`)}
            </Button>
          ))}
          <CurrencySelector className="ms-2" />
        </div>
        {isDisplayOnly && (
          <p className="mt-3 text-center text-xs text-muted-foreground">
            {t('currency.displayEstimateNote', 'Amounts shown in {{currency}} are display estimates only. Payment is charged in EGP.', { currency: displayCurrency })}
          </p>
        )}
      </div>

      {/* Pricing Cards */}
      <div className="container mx-auto px-4 pb-16">
        {filteredItems.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-muted-foreground">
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
              >
                <Card className="overflow-hidden group h-full hover:shadow-xl hover:shadow-primary/5 transition-all">
                  {/* Badge */}
                  <div className="relative p-6 pb-0">
                    {item.type === 'bundle' ? (
                      <Badge className="gap-1.5 bg-gradient-to-r from-accent-purple to-destructive text-white border-transparent">
                        <Sparkles className="w-3.5 h-3.5" />
                        Bundle
                      </Badge>
                    ) : (
                      <Badge variant="secondary" className="gap-1.5">
                        <Tag className="w-3.5 h-3.5" />
                        Course
                      </Badge>
                    )}
                  </div>

                  <CardContent className="p-6">
                    {/* Title */}
                    <h3 className="text-xl font-bold text-foreground mb-3 text-truncate-2">
                      {item.title}
                    </h3>

                    {/* Bundle Info */}
                    {item.type === 'bundle' && item.course_count && (
                      <div className="flex items-center gap-2 mb-3 text-sm text-muted-foreground">
                        <Check className="w-4 h-4 text-success" />
                        <span>{item.course_count} {t('pricing.coursesIncluded')}</span>
                      </div>
                    )}

                    {/* Savings Badge */}
                    {item.savings && (
                      <div className="mb-3">
                        <Badge className="bg-success/15 text-success border-success/30">
                          🎉 Save {item.savings.percentage}%
                        </Badge>
                      </div>
                    )}

                    {/* Price */}
                    <div className="mt-4 mb-6">
                      {item.is_free ? (
                        <div className="text-4xl font-bold text-success">
                          {t('pricing.free')}
                        </div>
                      ) : item.type === 'course' ? (
                        // Courses: EGP base + server-derived estimate in the chosen currency.
                        <CoursePrice
                          course={item}
                          className="text-4xl font-bold text-foreground"
                          estimateClassName="text-sm font-normal text-muted-foreground mt-1"
                        />
                      ) : (
                        <div>
                          <div className="text-4xl font-bold text-foreground">
                            {item.formatted_price}
                          </div>
                          {item.savings && (
                            <div className="text-sm text-muted-foreground line-through mt-1">
                              {formatPriceDecimal(Number(item.price) + item.savings.amount, item.currency, i18n.language)}
                            </div>
                          )}
                          {/* Display-only estimate in the selected currency (base EGP stays authoritative above). */}
                          {isDisplayOnly && (
                            <div className="text-xs text-muted-foreground mt-1">
                              ≈ {formatFromBase(toMinor(item.price, item.currency || 'EGP'), i18n.language)} <span className="opacity-70">({t('currency.estimate', 'est.')})</span>
                            </div>
                          )}
                        </div>
                      )}
                    </div>

                    {/* CTA Button */}
                    <Button
                      onClick={() => navigate(item.type === 'bundle' ? `/bundles/${item.id}` : `/courses/${item.slug ?? item.id}`)}
                      className="w-full"
                    >
                      {item.is_free ? t('pricing.startLearning') : t('pricing.viewDetails')}
                    </Button>
                  </CardContent>
                </Card>
              </motion.div>
            ))}
          </div>
        )}
      </div>

      {/* Payment / refund legal disclosure at the point of pricing (spec §24). */}
      <div className="container mx-auto px-6 pb-16 max-w-3xl">
        <p className="text-center text-xs text-muted-foreground leading-relaxed">
          {t('pricing.legalNotice', 'Prices are shown in your account currency. Payments are processed securely by our payment provider; we do not store your full card details.')}{' '}
          <Link to="/legal/payment-terms" className="text-primary hover:underline">{t('pricing.paymentTerms', 'Payment Terms')}</Link>
          {' · '}
          <Link to="/legal/refund" className="text-primary hover:underline">{t('pricing.refundPolicy', 'Refund & Cancellation Policy')}</Link>
          {' · '}
          <Link to="/legal/terms" className="text-primary hover:underline">{t('pricing.termsOfService', 'Terms of Service')}</Link>
        </p>
      </div>
    </div>
    </>
  );
}
