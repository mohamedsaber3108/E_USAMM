import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertCircle, CheckCircle2, Clock3, RotateCcw } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { reviewQueueApi, type ReviewQueueItem } from '@/api';

const ratings = [
  { value: 1 as const, key: 'again' },
  { value: 2 as const, key: 'hard' },
  { value: 3 as const, key: 'good' },
  { value: 4 as const, key: 'easy' },
];

function statusOf(error: unknown): number | undefined {
  return (error as { response?: { status?: number } } | null)?.response?.status;
}

function ReviewItemCard({
  item,
  pending,
  onRate,
}: {
  item: ReviewQueueItem;
  pending: boolean;
  onRate: (itemId: number, rating: 1 | 2 | 3 | 4) => void;
}) {
  const { t } = useTranslation();
  return (
    <Card data-testid={`review-item-${item.id}`}>
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <CardTitle className="text-lg text-start break-words">{item.title}</CardTitle>
            <p className="mt-1 text-sm text-text-3 text-start">{item.course}</p>
          </div>
          <Clock3 className="mt-1 h-5 w-5 shrink-0 text-primary" aria-hidden="true" />
        </div>
      </CardHeader>
      <CardContent>
        <p className="mb-3 text-sm text-text-2 text-start">{t('reviewQueue.ratePrompt')}</p>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {ratings.map((rating) => (
            <Button
              key={rating.value}
              type="button"
              variant={rating.value === 3 ? 'default' : 'outline'}
              size="lg"
              loading={pending}
              disabled={pending}
              onClick={() => onRate(item.id, rating.value)}
              aria-label={`${t(`reviewQueue.ratings.${rating.key}`)}: ${item.title}`}
            >
              {t(`reviewQueue.ratings.${rating.key}`)}
            </Button>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

export default function Review() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const reviewQuery = useQuery({
    queryKey: ['review-today'],
    queryFn: async () => {
      await reviewQueueApi.seed();
      return (await reviewQueueApi.today()).data;
    },
    retry: false,
  });
  const rateMutation = useMutation({
    mutationFn: ({ itemId, rating }: { itemId: number; rating: 1 | 2 | 3 | 4 }) =>
      reviewQueueApi.rate(itemId, rating),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['review-today'] }),
  });

  const unavailable = statusOf(reviewQuery.error) === 404;
  const loadFailed = reviewQuery.isError && !unavailable;
  const data = reviewQuery.data;

  return (
    <div className="container mx-auto max-w-3xl px-4 py-8">
      <SEO title={t('reviewQueue.title')} description={t('reviewQueue.description')} url="/review" />
      <header className="mb-6 text-start">
        <h1 className="text-3xl font-bold text-text-1">{t('reviewQueue.title')}</h1>
        <p className="mt-2 text-text-2">{t('reviewQueue.description')}</p>
      </header>

      {reviewQuery.isLoading && (
        <div className="flex justify-center py-16" role="status" aria-label={t('reviewQueue.loading')}>
          <RotateCcw className="h-8 w-8 animate-spin text-primary" aria-hidden="true" />
        </div>
      )}

      {unavailable && (
        <Card data-testid="review-unavailable">
          <CardContent className="py-12 text-center">
            <AlertCircle className="mx-auto mb-4 h-10 w-10 text-state-warning" aria-hidden="true" />
            <p className="text-text-2">{t('reviewQueue.unavailable')}</p>
          </CardContent>
        </Card>
      )}

      {loadFailed && (
        <Card data-testid="review-error">
          <CardContent className="py-12 text-center">
            <AlertCircle className="mx-auto mb-4 h-10 w-10 text-state-danger" aria-hidden="true" />
            <p className="mb-4 text-text-2">{t('reviewQueue.error')}</p>
            <Button type="button" onClick={() => reviewQuery.refetch()}>{t('reviewQueue.retry')}</Button>
          </CardContent>
        </Card>
      )}

      {data && (
        <>
          <div className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-4" aria-label={t('reviewQueue.summary')}>
            <Card><CardContent className="p-4"><p className="text-2xl font-bold text-text-1">{data.total_due}</p><p className="text-sm text-text-3">{t('reviewQueue.due')}</p></CardContent></Card>
            <Card><CardContent className="p-4"><p className="text-2xl font-bold text-text-1">{data.remaining.new}</p><p className="text-sm text-text-3">{t('reviewQueue.newRemaining')}</p></CardContent></Card>
            <Card><CardContent className="p-4"><p className="text-2xl font-bold text-text-1">{data.remaining.reviews}</p><p className="text-sm text-text-3">{t('reviewQueue.reviewRemaining')}</p></CardContent></Card>
            <Card><CardContent className="p-4"><p className="text-2xl font-bold text-text-1">{data.backlog}</p><p className="text-sm text-text-3">{t('reviewQueue.backlog')}</p></CardContent></Card>
          </div>

          {data.items.length === 0 ? (
            <Card data-testid="review-done">
              <CardContent className="py-12 text-center">
                <CheckCircle2 className="mx-auto mb-4 h-12 w-12 text-state-success" aria-hidden="true" />
                <h2 className="text-xl font-semibold text-text-1">{data.total_due ? t('reviewQueue.capReached') : t('reviewQueue.done')}</h2>
                <p className="mt-2 text-text-2">{data.total_due ? t('reviewQueue.capHint') : t('reviewQueue.doneHint')}</p>
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-4">
              {data.items.map((item) => (
                <ReviewItemCard
                  key={item.id}
                  item={item}
                  pending={rateMutation.isPending && rateMutation.variables?.itemId === item.id}
                  onRate={(itemId, rating) => rateMutation.mutate({ itemId, rating })}
                />
              ))}
              {data.backlog > 0 && <p className="text-sm text-text-3 text-start">{t('reviewQueue.backlogHint', { count: data.backlog })}</p>}
              {rateMutation.isError && <p role="alert" className="text-sm text-state-danger text-start">{t('reviewQueue.rateError')}</p>}
            </div>
          )}
        </>
      )}

      <div className="mt-6 text-center">
        <Button asChild variant="outline">
          <Link to="/dashboard">{t('reviewQueue.backToDashboard')}</Link>
        </Button>
      </div>
    </div>
  );
}
