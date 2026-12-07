import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { analyticsApi } from '@/api';

/** Mastery, study time and review days from real events. Renders nothing while the switch is off. */
export default function LearnerInsightsCard() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { data } = useQuery({
    queryKey: ['learnerInsights'],
    queryFn: () => analyticsApi.getMyInsights(),
    retry: false,
  });
  const body = data?.data;
  if (!body || !body.enabled) return null;
  const { mastery, time, review } = body;
  const pct = Math.round(mastery.average_mastery * 100);

  return (
    <Card className="mb-8" data-testid="learner-insights">
      <CardHeader>
        <CardTitle className="text-lg">{t('learnerInsights.title')}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {mastery.concepts_tracked === 0 ? (
          <p>{t('learnerInsights.noConcepts')}</p>
        ) : (
          <>
            <p>{t('learnerInsights.mastered', { done: mastery.concepts_mastered, total: mastery.concepts_tracked })}</p>
            <Progress value={pct} className="h-2" />
            <p>{t('learnerInsights.average', { pct })}</p>
            <p>{t('learnerInsights.misconceptions', { count: mastery.misconceptions })}</p>
            {mastery.weakest.length > 0 && (
              <div>
                <p className="font-medium">{t('learnerInsights.weakest')}</p>
                <ul className="list-disc ps-5">
                  {mastery.weakest.map((w) => (
                    <li key={w.name_en}>
                      {isAr && w.name_ar ? w.name_ar : w.name_en} ({Math.round(w.p_mastery * 100)}%)
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
        <p>{t('learnerInsights.time', { days: time.days, minutes: time.minutes })}</p>
        <p>{t('learnerInsights.review', { days: review.window_days, count: review.days_reviewed })}</p>
      </CardContent>
    </Card>
  );
}
