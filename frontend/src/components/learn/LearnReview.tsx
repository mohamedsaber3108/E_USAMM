import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { journeyApi, type JourneyCardPublic } from '@/api';
import { getCardRenderer } from '@/components/cards/registry';

/**
 * P02 S2 T06: read-only view of the teaching card a feedback link points to (/learn/<slug>?card=<id>).
 * The server answers with the learner-safe body, so no answer key is here. A card the learner may not
 * open (locked, missing) shows the generic error with a way back.
 */
export default function LearnReview({ slug, cardId }: { slug: string; cardId: number }) {
  const { t, i18n } = useTranslation();
  const [detail, setDetail] = useState<JourneyCardPublic | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let live = true;
    setDetail(null);
    setFailed(false);
    journeyApi.card(slug, cardId).then(
      res => { if (live) setDetail(res.data); },
      () => { if (live) setFailed(true); },
    );
    return () => { live = false; };
  }, [slug, cardId]);

  const Renderer = getCardRenderer(detail?.type ?? '', detail?.variant, !!detail?.experience);
  const title = i18n.language === 'ar' && detail?.title_ar ? detail.title_ar : detail?.title;
  return (
    <main className="max-w-2xl mx-auto p-6 space-y-4">
      <SEO title={t('learn.review.title')} />
      <span className="text-xs uppercase font-bold tracking-wider">{t('learn.review.title')}</span>
      {failed && <p role="alert">{t('learn.failed')}</p>}
      {!detail && !failed && <p role="status">{t('learn.loading')}</p>}
      {detail && (
        <section aria-labelledby="learn-review-title" className="space-y-4">
          <h1 id="learn-review-title" className="text-lg font-semibold">{title}</h1>
          <Renderer
            slug={slug}
            title={detail.title}
            cardType={detail.type}
            detail={detail}
            choice={null}
            onChoice={() => {}}
            text=""
            onText={() => {}}
            disabled
            result={null}
          />
        </section>
      )}
      <Link className="underline text-teal-700 min-h-11 inline-block" to={`/learn/${slug}`}>{t('learn.review.back')}</Link>
    </main>
  );
}
