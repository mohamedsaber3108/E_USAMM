import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { enrollmentsApi, journeyApi, type Enrollment } from '@/api';
import { pickContinue } from '@/lib/continueLearning';

const BUTTON_CLASS =
  'inline-flex items-center justify-center rounded-lg bg-primary text-primary-foreground px-5 py-2.5 min-h-11 font-medium transition-colors duration-hover motion-reduce:transition-none hover:bg-primary/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring';

/**
 * "Continue where you stopped" on the learner home. Real enrollments only.
 * Links to the guided path (/learn) for a v2 course whose journey answers, else to the classic player.
 * With no open course it shows a link to /courses.
 */
export default function ContinueLearningCard() {
  const { t } = useTranslation();
  const { data, isSuccess } = useQuery({
    queryKey: ['my-enrollments', 'continue'],
    // order=recent: the server sorts by last opened, so the right course is on page 1 even with many enrollments.
    queryFn: () => enrollmentsApi.fetchMyCourses({ order: 'recent' }).then((r) => r.data),
  });
  const list = Array.isArray(data) ? (data as Enrollment[]) : data?.results ?? [];
  const next = pickContinue(list);

  // shortcut: same check as useGuidedPath on PR 259 (v2 and the journey outline answers), copied small;
  // when PR 259 is on main, replace this with that hook.
  const isV2 = next?.course_structure_version === 2;
  const { isSuccess: journeyOpen } = useQuery({
    queryKey: ['journey-outline-probe', next?.course_slug],
    queryFn: () => journeyApi.outline(next!.course_slug),
    enabled: isV2,
    retry: false,
    staleTime: 60_000,
  });

  if (!next) {
    if (!isSuccess) return null; // loading or failed: show nothing rather than a wrong empty state
    return (
      <section
        aria-labelledby="continue-learning-title"
        data-testid="continue-learning-empty"
        className="mb-8 rounded-2xl border border-border bg-card text-card-foreground p-5 flex flex-col sm:flex-row sm:items-center gap-4"
      >
        <div className="flex-1 min-w-0">
          <h2 id="continue-learning-title" className="text-sm font-medium text-muted-foreground">
            {t('dashboard.continue.title')}
          </h2>
          <p className="text-lg font-semibold">{t('dashboard.continue.empty')}</p>
        </div>
        <Link to="/courses" className={BUTTON_CLASS}>{t('dashboard.continue.browse')}</Link>
      </section>
    );
  }
  const pct = Math.round(Number(next.progress_percentage) || 0);
  const href = isV2 && journeyOpen ? `/learn/${next.course_slug}` : `/player/${next.course_slug}`;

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
      <Link to={href} className={BUTTON_CLASS}>
        {t('dashboard.continue.button')}
      </Link>
    </section>
  );
}
