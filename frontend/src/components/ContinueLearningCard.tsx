import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { enrollmentsApi, type Enrollment } from '@/api';
import { pickContinue } from '@/lib/continueLearning';

/** "Continue where you stopped" on the learner home. Real enrollments only; renders nothing when there is none. */
export default function ContinueLearningCard() {
  const { t } = useTranslation();
  const { data } = useQuery({
    queryKey: ['my-enrollments', 'continue'],
    // order=recent: the server sorts by last opened, so the right course is on page 1 even with many enrollments.
    queryFn: () => enrollmentsApi.fetchMyCourses({ order: 'recent' }).then((r) => r.data),
  });
  const list = Array.isArray(data) ? (data as Enrollment[]) : data?.results ?? [];
  const next = pickContinue(list);
  if (!next) return null;
  const pct = Math.round(Number(next.progress_percentage) || 0);

  return (
    <section
      aria-labelledby="continue-learning-title"
      data-testid="continue-learning"
      className="mb-8 rounded-2xl border border-border bg-card text-card-foreground p-5 flex flex-col sm:flex-row sm:items-center gap-4"
    >
      <div className="flex-1 min-w-0">
        <h2 id="continue-learning-title" className="text-sm font-medium text-muted-foreground">
          {t('dashboard.continue.title')}
        </h2>
        <p className="text-lg font-semibold truncate">{next.course_title}</p>
        <div className="mt-2 flex items-center gap-3">
          <div
            className="h-2 flex-1 rounded-full bg-muted overflow-hidden"
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={pct}
            aria-label={t('dashboard.continue.progress', { pct })}
          >
            <div className="h-full bg-primary" style={{ width: `${pct}%` }} />
          </div>
          <span className="text-sm text-muted-foreground tabular-nums">{pct}%</span>
        </div>
      </div>
      <Link
        to={`/player/${next.course_slug}`}
        className="inline-flex items-center justify-center rounded-lg bg-primary text-primary-foreground px-5 py-2.5 font-medium transition-colors duration-hover hover:bg-primary/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        {t('dashboard.continue.button')}
      </Link>
    </section>
  );
}
