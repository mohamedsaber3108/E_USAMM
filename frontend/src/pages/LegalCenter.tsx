import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { motion } from 'framer-motion';
import {
  FileText, Shield, Cookie, RefreshCcw, CreditCard, Sparkles,
  ScrollText, ChevronRight, AlertTriangle, ArrowLeft,
  Database, Lock, Share2, Globe, Building2, Landmark,
} from 'lucide-react';
import SEO from '@/components/SEO';
import { legalApi, type PolicyVersionDTO } from '@/api';

/**
 * Legal Center.
 *  - /legal          index of all policies
 *  - /legal/:slug    a single policy, rendered from the versioned backend text
 * Bilingual (resolves lang from i18n), honest about draft/review status.
 */

const POLICY_META: Record<string, { icon: typeof FileText; slug: string }> = {
  terms: { icon: FileText, slug: 'terms' },
  privacy: { icon: Shield, slug: 'privacy' },
  cookies: { icon: Cookie, slug: 'cookies' },
  refund: { icon: RefreshCcw, slug: 'refund' },
  payment_terms: { icon: CreditCard, slug: 'payment-terms' },
  ai_data: { icon: Sparkles, slug: 'ai-data-use' },
  acceptable_use: { icon: ScrollText, slug: 'acceptable-use' },
  data_retention: { icon: Database, slug: 'data-retention' },
  security: { icon: Lock, slug: 'security' },
  third_party: { icon: Share2, slug: 'third-party' },
  intl_transfers: { icon: Globe, slug: 'international-transfers' },
  business_terms: { icon: Building2, slug: 'business-terms' },
  government_terms: { icon: Landmark, slug: 'government-terms' },
};

export default function LegalCenter() {
  const { slug } = useParams<{ slug?: string }>();
  return slug ? <PolicyView slug={slug} /> : <LegalIndex />;
}

function LegalIndex() {
  const { t, i18n } = useTranslation();
  const [policies, setPolicies] = useState<PolicyVersionDTO[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    legalApi
      .getCurrentPolicies({ lang: i18n.language })
      .then((res) => setPolicies(res.data.policies))
      .catch(() => setPolicies([]))
      .finally(() => setLoading(false));
  }, [i18n.language]);

  return (
    <div className="min-h-screen">
      <SEO title={t('legal.seoTitle')} description={t('legal.seoDesc')} url="/legal" />
      <nav aria-label="Breadcrumb" className="container mx-auto px-6 md:px-8 pt-6">
        <ol className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <li><Link to="/" className="hover:text-foreground">{t('nav.home')}</Link></li>
          <li aria-hidden="true"><ChevronRight className="h-3.5 w-3.5 rtl:rotate-180" /></li>
          <li className="text-foreground font-medium">{t('legal.title')}</li>
        </ol>
      </nav>

      <header className="container mx-auto px-6 md:px-8 pt-6 pb-8 max-w-2xl">
        <h1 className="text-3xl md:text-4xl font-bold tracking-tight text-foreground">{t('legal.title')}</h1>
        <p className="mt-3 text-lg text-muted-foreground leading-relaxed">{t('legal.subtitle')}</p>
      </header>

      <div className="container mx-auto px-6 md:px-8 pb-20">
        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[...Array(6)].map((_, i) => <div key={i} className="h-28 rounded-2xl bg-muted animate-pulse" />)}
          </div>
        ) : policies.length === 0 ? (
          <div className="rounded-2xl border border-border bg-card p-10 text-center">
            <p className="text-muted-foreground">{t('legal.notPublished')}</p>
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {policies.map((p, i) => {
              const meta = POLICY_META[p.policy_type] ?? { icon: FileText, slug: p.policy_type };
              const Icon = meta.icon;
              return (
                <motion.div
                  key={p.policy_type}
                  initial={{ opacity: 0, y: 14 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.3, delay: Math.min(i * 0.04, 0.3) }}
                >
                  <Link
                    to={`/legal/${meta.slug}`}
                    className="group flex h-full flex-col rounded-2xl border border-border bg-card p-5 shadow-sm transition-all hover:shadow-md hover:-translate-y-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  >
                    <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10 text-primary">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </span>
                    <h2 className="mt-4 font-semibold text-foreground">{p.title}</h2>
                    <span className="mt-2 inline-flex items-center gap-1 text-sm font-medium text-primary">
                      {t('legal.read')}
                      <ChevronRight className="h-4 w-4 rtl:rotate-180 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
                    </span>
                  </Link>
                </motion.div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

function PolicyView({ slug }: { slug: string }) {
  const { t, i18n } = useTranslation();
  const [policy, setPolicy] = useState<PolicyVersionDTO | null>(null);
  const [loading, setLoading] = useState(true);
  // 'none'  -> resolved OK
  // 'unpublished' -> the policy exists but has no published version yet
  // 'missing'      -> no such policy slug
  const [missState, setMissState] = useState<'none' | 'unpublished' | 'missing'>('none');

  useEffect(() => {
    setLoading(true);
    setMissState('none');
    legalApi
      .getPolicy(slug, { lang: i18n.language })
      .then((res) => setPolicy(res.data))
      .catch((err) => {
        // A known policy with no published version returns 404 "No published version."
        // A genuinely unknown slug returns 404 "Policy not found." Distinguish the two
        // so a valid-but-draft policy shows the honest "being finalized" message rather
        // than a misleading "not found". Never exposes any draft content.
        const detail = String(err?.response?.data?.detail ?? '').toLowerCase();
        setMissState(detail.includes('no published') ? 'unpublished' : 'missing');
      })
      .finally(() => setLoading(false));
  }, [slug, i18n.language]);

  if (loading) {
    return (
      <div className="container mx-auto px-6 md:px-8 py-16 max-w-3xl space-y-4">
        <div className="h-8 w-1/3 rounded bg-muted animate-pulse" />
        {[...Array(8)].map((_, i) => <div key={i} className="h-4 rounded bg-muted animate-pulse" />)}
      </div>
    );
  }

  if (missState !== 'none' || !policy) {
    const message = missState === 'unpublished' ? t('legal.notPublished') : t('legal.notFound');
    return (
      <div className="container mx-auto px-6 md:px-8 py-20 text-center">
        <p className="text-muted-foreground">{message}</p>
        <Link to="/legal" className="mt-4 inline-flex items-center gap-1 text-primary hover:underline">
          <ArrowLeft className="h-4 w-4 rtl:rotate-180" /> {t('legal.backToCenter')}
        </Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen">
      <SEO title={`${policy.title} | USAM`} description={t('legal.seoDesc')} url={`/legal/${slug}`} />
      <nav aria-label="Breadcrumb" className="container mx-auto px-6 md:px-8 pt-6 max-w-3xl">
        <ol className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <li><Link to="/" className="hover:text-foreground">{t('nav.home')}</Link></li>
          <li aria-hidden="true"><ChevronRight className="h-3.5 w-3.5 rtl:rotate-180" /></li>
          <li><Link to="/legal" className="hover:text-foreground">{t('legal.title')}</Link></li>
          <li aria-hidden="true"><ChevronRight className="h-3.5 w-3.5 rtl:rotate-180" /></li>
          <li className="text-foreground font-medium truncate">{policy.title}</li>
        </ol>
      </nav>

      <article className="container mx-auto px-6 md:px-8 py-8 max-w-3xl">
        <h1 className="text-3xl font-bold tracking-tight text-foreground">{policy.title}</h1>
        <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
          <span>{t('legal.version')}: {policy.version}</span>
          {policy.effective_date && <span>· {t('legal.effective')}: {policy.effective_date}</span>}
        </div>

        {policy.requires_legal_review && (
          <div className="mt-5 flex items-start gap-3 rounded-xl border border-warning/40 bg-warning/10 p-4">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-warning" aria-hidden="true" />
            <p className="text-sm leading-relaxed text-foreground/90">{t('legal.draftNotice')}</p>
          </div>
        )}

        <div className="prose prose-sm dark:prose-invert mt-6 max-w-none">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{policy.body}</ReactMarkdown>
        </div>
      </article>
    </div>
  );
}
