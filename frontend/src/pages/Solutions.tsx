import { useTranslation } from 'react-i18next';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  User,
  Building2,
  Landmark,
  ArrowRight,
  CheckCircle2,
  Sparkles,
} from 'lucide-react';
import SEO from '@/components/SEO';
import { Button } from '@/components/ui/button';

export type Audience = 'individuals' | 'business' | 'government';

interface Feature {
  title: string;
  desc: string;
}

const AUDIENCE_META: Record<
  Audience,
  { icon: typeof User; tint: string; ring: string; route: string }
> = {
  individuals: {
    icon: User,
    tint: 'text-primary bg-primary/10',
    ring: 'from-primary/15',
    route: '/solutions/individuals',
  },
  business: {
    icon: Building2,
    tint: 'text-info bg-info/10',
    ring: 'from-info/15',
    route: '/solutions/business',
  },
  government: {
    icon: Landmark,
    tint: 'text-success bg-success/10',
    ring: 'from-success/15',
    route: '/solutions/government',
  },
};

const fadeUp = {
  initial: { opacity: 0, y: 24 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: '-80px' },
};

/**
 * Audience-segmentation landing experience. Renders either the hub
 * (audience === undefined) or a single audience page. Fully bilingual via
 * i18n (features pulled with returnObjects). Reuses the existing design
 * system (tokens, Button, motion) — additive, no new UI libraries.
 */
export default function Solutions({ audience }: { audience?: Audience }) {
  const { t } = useTranslation();
  const navigate = useNavigate();

  if (!audience) {
    return <SolutionsHub />;
  }

  const meta = AUDIENCE_META[audience];
  const Icon = meta.icon;
  const features = t(`solutions.${audience}.features`, { returnObjects: true }) as Feature[];

  return (
    <div className="min-h-screen">
      <SEO
        title={t(`solutions.${audience}.seoTitle`)}
        description={t(`solutions.${audience}.seoDesc`)}
        url={meta.route}
      />

      {/* Hero */}
      <section className="relative overflow-hidden">
        <div
          className={`pointer-events-none absolute inset-0 bg-gradient-to-b ${meta.ring} to-transparent`}
          aria-hidden="true"
        />
        <div className="container relative mx-auto px-6 md:px-8 py-16 md:py-24">
          <motion.div {...fadeUp} transition={{ duration: 0.5 }} className="max-w-2xl">
            <span className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold ${meta.tint}`}>
              <Icon className="h-3.5 w-3.5" aria-hidden="true" />
              {t(`solutions.${audience}.badge`)}
            </span>
            <h1 className="mt-4 text-3xl md:text-5xl font-bold tracking-tight text-foreground">
              {t(`solutions.${audience}.title`)}
            </h1>
            <p className="mt-4 text-lg text-muted-foreground leading-relaxed">
              {t(`solutions.${audience}.subtitle`)}
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button size="lg" onClick={() => navigate('/register')} className="gap-2">
                {t('solutions.cta.primary')}
                <ArrowRight className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />
              </Button>
              <Button size="lg" variant="outline" onClick={() => navigate('/ai-coach')} className="gap-2">
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                {t('solutions.cta.secondary')}
              </Button>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Features */}
      <section className="container mx-auto px-6 md:px-8 py-12 md:py-16">
        <motion.h2 {...fadeUp} transition={{ duration: 0.5 }} className="text-2xl font-bold text-foreground mb-8">
          {t('solutions.common.featuresTitle')}
        </motion.h2>
        <div className="grid gap-5 sm:grid-cols-2">
          {features.map((f, i) => (
            <motion.div
              key={f.title}
              {...fadeUp}
              transition={{ duration: 0.4, delay: i * 0.05 }}
              className="flex items-start gap-4 rounded-2xl border border-border bg-card p-5 shadow-sm"
            >
              <CheckCircle2 className={`mt-0.5 h-6 w-6 shrink-0 ${meta.tint.split(' ')[0]}`} aria-hidden="true" />
              <div>
                <h3 className="text-base font-semibold text-foreground">{f.title}</h3>
                <p className="mt-1 text-sm text-muted-foreground leading-relaxed">{f.desc}</p>
              </div>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Closing CTA */}
      <section className="container mx-auto px-6 md:px-8 pb-20">
        <motion.div
          {...fadeUp}
          transition={{ duration: 0.5 }}
          className="relative overflow-hidden rounded-3xl border border-border bg-gradient-to-br from-primary/[0.08] to-transparent p-8 md:p-12 text-center"
        >
          <h2 className="text-2xl md:text-3xl font-bold text-foreground">
            {t(`solutions.${audience}.title`)}
          </h2>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Button size="lg" onClick={() => navigate('/register')} className="gap-2">
              {t('solutions.cta.primary')}
              <ArrowRight className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />
            </Button>
            <Button size="lg" variant="outline" onClick={() => navigate('/contact')}>
              {t('solutions.cta.contact')}
            </Button>
          </div>
        </motion.div>
      </section>
    </div>
  );
}

function SolutionsHub() {
  const { t } = useTranslation();
  const audiences: Audience[] = ['individuals', 'business', 'government'];

  return (
    <div className="min-h-screen">
      <SEO
        title={t('solutions.hub.seoTitle')}
        description={t('solutions.hub.seoDesc')}
        url="/solutions"
      />

      <section className="relative overflow-hidden">
        <div
          className="pointer-events-none absolute inset-0 bg-gradient-to-b from-primary/[0.06] to-transparent"
          aria-hidden="true"
        />
        <div className="container relative mx-auto px-6 md:px-8 py-16 md:py-24 text-center">
          <motion.div {...fadeUp} transition={{ duration: 0.5 }} className="mx-auto max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              {t('solutions.hub.badge')}
            </span>
            <h1 className="mt-4 text-3xl md:text-5xl font-bold tracking-tight text-foreground">
              {t('solutions.hub.title')}
            </h1>
            <p className="mt-4 text-lg text-muted-foreground leading-relaxed">
              {t('solutions.hub.subtitle')}
            </p>
          </motion.div>
        </div>
      </section>

      <section className="container mx-auto px-6 md:px-8 pb-20">
        <motion.h2 {...fadeUp} transition={{ duration: 0.5 }} className="text-center text-xl font-semibold text-muted-foreground mb-8">
          {t('solutions.hub.chooseAudience')}
        </motion.h2>
        <div className="grid gap-6 md:grid-cols-3">
          {audiences.map((a, i) => {
            const meta = AUDIENCE_META[a];
            const Icon = meta.icon;
            return (
              <motion.div
                key={a}
                {...fadeUp}
                transition={{ duration: 0.4, delay: i * 0.08 }}
              >
                <Link
                  to={meta.route}
                  className="group flex h-full flex-col rounded-3xl border border-border bg-card p-7 shadow-sm transition-all hover:shadow-lg hover:-translate-y-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                >
                  <span className={`flex h-12 w-12 items-center justify-center rounded-xl ${meta.tint}`}>
                    <Icon className="h-6 w-6" aria-hidden="true" />
                  </span>
                  <h3 className="mt-5 text-lg font-bold text-foreground">
                    {t(`solutions.${a}.badge`)}
                  </h3>
                  <p className="mt-2 flex-1 text-sm text-muted-foreground leading-relaxed">
                    {t(`solutions.${a}.subtitle`)}
                  </p>
                  <span className="mt-5 inline-flex items-center gap-1.5 text-sm font-semibold text-primary">
                    {t('solutions.cta.primary')}
                    <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1 rtl:rotate-180 rtl:group-hover:-translate-x-1" aria-hidden="true" />
                  </span>
                </Link>
              </motion.div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
