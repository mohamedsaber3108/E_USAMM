import { Link, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { Skeleton } from '@/components/LoadingSpinner';
import { useAuth } from '@/contexts/AuthContext';
import { programsApi, type ProgramItemRow } from '@/api';
import { httpStatus } from '@/hooks/useProgramsEnabled';
import { programTitle } from './Programs';
import ProgramSessions from '@/components/ProgramSessions';

const STATUS_KEY: Record<string, string> = {
  not_started: 'programs.stateNotStarted',
  in_progress: 'programs.stateInProgress',
  completed: 'programs.stateCompleted',
};

function itemHref(it: ProgramItemRow) {
  return it.type === 'course' ? `/courses/${it.slug}` : `/simulations/${it.slug}`;
}

export default function ProgramDetail() {
  const { slug = '' } = useParams();
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: program, isLoading, error } = useQuery({
    queryKey: ['programs', 'detail', slug],
    queryFn: async () => (await programsApi.detail(slug)).data,
    retry: (count, err) => httpStatus(err) !== 404 && count < 2,
  });

  const enroll = useMutation({
    mutationFn: (confirm18?: boolean) =>
      confirm18 ? programsApi.enroll(slug, { confirm_18: true }) : programsApi.enroll(slug),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['programs', 'detail', slug] }),
  });

  const dir = isAr ? 'rtl' : 'ltr';

  if (isLoading) {
    return (
      <div className="container mx-auto px-4 py-10 max-w-3xl space-y-4" dir={dir}>
        <Skeleton className="h-8 w-2/3" />
        <Skeleton className="h-24 w-full" />
      </div>
    );
  }

  if (httpStatus(error) === 404 || (!program && !error)) {
    // Flag off, unknown slug, or draft: the same not-available page.
    return (
      <div className="min-h-[60vh] flex items-center justify-center px-4" dir={dir}>
        <div className="text-center max-w-md" role="status">
          <h1 className="text-xl font-semibold">{t('programs.unavailableTitle')}</h1>
          <p className="text-sm text-muted-foreground mt-2">{t('programs.unavailableBody')}</p>
          <Link to="/" className="inline-block mt-4 text-primary underline">{t('programs.backHome')}</Link>
        </div>
      </div>
    );
  }
  if (error || !program) {
    return (
      <p role="alert" className="container mx-auto px-4 py-10 text-destructive" dir={dir}>
        {t('programs.loadError')}
      </p>
    );
  }

  const enrolled = !!program.enrollment && program.enrollment.status !== 'dropped';
  const purchaseRequired =
    httpStatus(enroll.error) === 402 ||
    (program.access_mode === 'paid' && !enrolled);
  const progress = Number(program.enrollment?.progress_percentage ?? 0);
  const certificate = program.enrollment?.certificate ?? null;
  const hold = program.enrollment?.certificate_hold ?? null;

  const onEnroll = () => {
    if (!isAuthenticated) {
      navigate(`/login?redirect=/programs/${slug}`);
      return;
    }
    enroll.mutate(undefined);
  };
  const needAge = (enroll.error as { response?: { data?: { code?: string } } } | null)
    ?.response?.data?.code === 'age_confirmation_required';

  return (
    <div className="container mx-auto px-4 py-10 max-w-3xl" dir={dir}>
      <SEO title={programTitle(program, isAr)} description={program.description} url={`/programs/${slug}`} />
      <Link to="/programs" className="text-sm text-primary">{t('programs.backToList')}</Link>

      <div className="flex flex-wrap items-center gap-2 text-xs mt-4 mb-3">
        <span className="rounded-full bg-primary/10 text-primary px-2.5 py-1 font-medium">
          {t(program.kind === 'diploma' ? 'programs.kindDiploma' : 'programs.kindTraining')}
        </span>
        {program.level && <span className="rounded-full bg-muted px-2.5 py-1">{program.level}</span>}
        {program.duration_hours ? (
          <span className="rounded-full bg-muted px-2.5 py-1">
            {t('programs.hours', { count: program.duration_hours })}
          </span>
        ) : null}
      </div>
      <h1 className="text-3xl font-bold">{programTitle(program, isAr)}</h1>
      {program.description && <p className="mt-3 text-muted-foreground">{program.description}</p>}

      {program.outcomes?.length > 0 && (
        <section className="mt-8" aria-labelledby="program-outcomes">
          <h2 id="program-outcomes" className="text-xl font-semibold mb-3">{t('programs.outcomes')}</h2>
          <ul className="list-disc ps-6 space-y-1">
            {program.outcomes.map((o, i) => (
              <li key={i}>{o}</li>
            ))}
          </ul>
        </section>
      )}

      <section className="mt-8" aria-labelledby="program-items">
        <h2 id="program-items" className="text-xl font-semibold mb-3">{t('programs.items')}</h2>
        <ol className="space-y-2">
          {program.items.map((it) => (
            <li
              key={`${it.type}-${it.slug}-${it.order}`}
              className="flex items-center justify-between gap-3 rounded-lg border p-3"
              data-testid="program-item"
            >
              <div className="min-w-0">
                {enrolled && !it.locked ? (
                  <Link to={itemHref(it)} className="font-medium hover:underline">{it.title}</Link>
                ) : (
                  <span className="font-medium">{it.title}</span>
                )}
                <p className="text-xs text-muted-foreground">
                  {t(it.type === 'course' ? 'programs.typeCourse' : 'programs.typeSimulation')}
                  {' · '}
                  {t(it.required ? 'programs.required' : 'programs.optional')}
                  {it.capstone && (
                    <span data-testid="program-capstone" className="ms-1 font-semibold text-primary">
                      {' · '}
                      {t('programs.capstone')}
                    </span>
                  )}
                </p>
              </div>
              <span className="text-xs shrink-0 rounded-full bg-muted px-2.5 py-1">
                {it.locked ? t('programs.stateLocked') : t(STATUS_KEY[it.status] ?? 'programs.stateNotStarted')}
              </span>
            </li>
          ))}
        </ol>
        {program.items.some((it) => it.capstone && it.status !== 'completed') && (
          <p className="mt-2 text-sm text-muted-foreground" data-testid="program-capstone-note">
            {t('programs.capstoneNote')}
          </p>
        )}
      </section>

      <ProgramSessions slug={slug} />

      {enrolled && certificate && (
        <div
          role="status"
          data-testid="program-certificate"
          className="mt-8 rounded-lg border border-green-300 bg-green-50 text-green-900 p-4"
        >
          <p className="font-semibold">{t('programs.certificateEarned')}</p>
          <Link to={certificate.verify_path} className="text-sm underline">
            {t('programs.certificateView')}
          </Link>
        </div>
      )}

      {enrolled && !certificate && hold && (
        <div
          role="status"
          data-testid="program-certificate-hold"
          className="mt-8 rounded-lg border border-amber-300 bg-amber-50 text-amber-900 p-4"
        >
          <p className="font-semibold">{t('programCerts.holdTitle')}</p>
          <p className="text-sm">{t('programCerts.holdBody')}</p>
          <ul className="list-disc ps-5 text-sm">
            {hold.reasons.map((r) => (
              <li key={r.code}>{isAr ? r.ar : r.en}</li>
            ))}
          </ul>
          <p className="mt-2 text-sm">
            {t('programCerts.holdNext')}{' '}
            <Link to="/contact" className="underline">{t('programCerts.holdContact')}</Link>
          </p>
        </div>
      )}

      <div className="mt-8">
        {enrolled ? (
          <p role="status" className="font-medium">
            {t('programs.enrolled')}: {progress}%
          </p>
        ) : purchaseRequired ? (
          <p role="status" className="rounded-lg border border-amber-300 bg-amber-50 text-amber-900 p-4">
            {t('programs.purchaseRequired')}
          </p>
        ) : (
          <button
            type="button"
            onClick={onEnroll}
            disabled={enroll.isPending}
            className="rounded-lg bg-primary text-primary-foreground px-5 py-2.5 font-medium disabled:opacity-60"
          >
            {enroll.isPending ? t('programs.enrolling') : t('programs.enroll')}
          </button>
        )}
        {needAge && !enrolled && (
          <div className="space-y-2 mt-3" data-testid="program-age-gate">
            <p role="alert" className="bg-destructive/10 text-destructive text-sm rounded-lg p-3">
              {t('programs.enrollNeedAge')}
            </p>
            <label className="flex items-start gap-2.5 text-sm text-muted-foreground cursor-pointer">
              <input
                type="checkbox"
                id="program_age_confirmed"
                checked={false}
                disabled={enroll.isPending}
                onChange={(e) => { if (e.target.checked) enroll.mutate(true); }}
                className="mt-0.5 h-4 w-4 rounded border-border text-primary focus:ring-2 focus:ring-primary/40"
              />
              <span>{t('legalConsent.ageConfirm')}</span>
            </label>
          </div>
        )}
        {enroll.isError && !needAge && httpStatus(enroll.error) !== 402 && (
          <p role="alert" className="text-sm text-destructive mt-2">{t('programs.enrollError')}</p>
        )}
      </div>
    </div>
  );
}
