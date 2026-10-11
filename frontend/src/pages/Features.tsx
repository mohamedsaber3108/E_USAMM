import { useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion } from 'framer-motion';
import { ArrowRight, Lock, Sparkles, ChevronRight } from 'lucide-react';
import SEO from '@/components/SEO';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  FEATURE_CATALOG,
  FEATURE_CATEGORIES,
  featuresByCategory,
  type CatalogFeature,
} from '@/lib/featureCatalog';

/**
 * /features — the central "Explore" page. Groups every real, implemented
 * capability by user goal, with a public overview and a direct "use it" link
 * for each. Anchor ids (e.g. #practice) make per-feature deep links work.
 * Bilingual (EN/AR, RTL-safe), themed, responsive, reduced-motion aware.
 */
export default function Features() {
  const { t } = useTranslation();
  const location = useLocation();
  const prefersReduced = useReducedMotion();

  // Smooth-scroll to an anchored feature when arriving via /features#id
  useEffect(() => {
    if (!location.hash) return;
    const id = location.hash.slice(1);
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: prefersReduced ? 'auto' : 'smooth', block: 'start' });
    }
  }, [location.hash, prefersReduced]);

  return (
    <div className="min-h-screen">
      <SEO
        title={t('features.seoTitle')}
        description={t('features.seoDesc')}
        url="/features"
      />

      {/* Breadcrumb */}
      <nav aria-label="Breadcrumb" className="container mx-auto px-6 md:px-8 pt-6">
        <ol className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <li><Link to="/" className="hover:text-foreground">{t('nav.home')}</Link></li>
          <li aria-hidden="true"><ChevronRight className="h-3.5 w-3.5 rtl:rotate-180" /></li>
          <li className="text-foreground font-medium">{t('features.title')}</li>
        </ol>
      </nav>

      {/* Hero */}
      <header className="container mx-auto px-6 md:px-8 pt-6 pb-10">
        <motion.div
          initial={prefersReduced ? false : { opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="max-w-2xl"
        >
          <span className="inline-flex items-center gap-2 rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            {t('features.badge')}
          </span>
          <h1 className="mt-4 text-3xl md:text-4xl font-bold tracking-tight text-foreground">
            {t('features.title')}
          </h1>
          <p className="mt-3 text-lg text-muted-foreground leading-relaxed">
            {t('features.subtitle')}
          </p>
        </motion.div>
      </header>

      {/* Category sections */}
      <div className="container mx-auto px-6 md:px-8 pb-20 space-y-14">
        {FEATURE_CATEGORIES.map((cat) => {
          const items = featuresByCategory(cat.id);
          if (items.length === 0) return null;
          return (
            <section key={cat.id} aria-labelledby={`cat-${cat.id}`}>
              <h2
                id={`cat-${cat.id}`}
                className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground mb-5"
              >
                {t(`features.categories.${cat.i18nKey}`)}
              </h2>
              <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
                {items.map((f, i) => (
                  <FeatureCard key={f.id} feature={f} index={i} reduced={!!prefersReduced} />
                ))}
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
}

function FeatureCard({ feature, index, reduced }: { feature: CatalogFeature; index: number; reduced: boolean }) {
  const { t } = useTranslation();
  const Icon = feature.icon;
  const name = t(`features.items.${feature.i18nKey}.name`);
  const desc = t(`features.items.${feature.i18nKey}.desc`);

  const statusLabel =
    feature.status === 'live'
      ? null
      : feature.status === 'beta'
        ? t('features.status.beta')
        : t('features.status.partial');

  return (
    <motion.article
      id={feature.id}
      initial={reduced ? false : { opacity: 0, y: 16 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-60px' }}
      transition={{ duration: 0.4, delay: Math.min(index * 0.04, 0.24) }}
      className="scroll-mt-24 flex h-full flex-col rounded-2xl border border-border bg-card p-5 shadow-sm"
    >
      <div className="flex items-center justify-between">
        <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10 text-primary">
          <Icon className="h-5 w-5" aria-hidden="true" />
        </span>
        <div className="flex items-center gap-1.5">
          {statusLabel && (
            <Badge variant="secondary" className="text-[10px] uppercase tracking-wide">{statusLabel}</Badge>
          )}
          {feature.access === 'auth' && (
            <span
              className="inline-flex items-center gap-1 rounded-md bg-muted px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground"
              title={t('features.access.authTitle')}
            >
              <Lock className="h-3 w-3" aria-hidden="true" />
              {t('features.access.auth')}
            </span>
          )}
        </div>
      </div>

      <h3 className="mt-4 text-base font-semibold text-foreground">{name}</h3>
      <p className="mt-1.5 flex-1 text-sm leading-relaxed text-muted-foreground">{desc}</p>

      {feature.limitation && (
        <p className="mt-3 rounded-lg bg-warning/10 px-3 py-2 text-xs leading-relaxed text-warning-foreground/90 dark:text-warning">
          {t(`features.items.${feature.i18nKey}.limitation`, feature.limitation)}
        </p>
      )}

      <div className="mt-5 flex items-center gap-3">
        <Button asChild size="sm" className="gap-1.5">
          <Link to={feature.appRoute} aria-label={`${t('features.useFeature')}: ${name}`}>
            {t('features.useFeature')}
            <ArrowRight className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />
          </Link>
        </Button>
      </div>
    </motion.article>
  );
}
