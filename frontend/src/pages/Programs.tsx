import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { Skeleton } from '@/components/LoadingSpinner';
import { useProgramsList, httpStatus } from '@/hooks/useProgramsEnabled';
import type { ProgramSummary } from '@/api';

export function programTitle(p: ProgramSummary, isAr: boolean) {
  return isAr && p.title_ar ? p.title_ar : p.title_en || p.title;
}

export default function Programs() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { data = [], isLoading, error } = useProgramsList();

  const status = httpStatus(error);
  if (status === 404) {
    // Flag off: the pages do not exist for learners.
    return (
      <div className="min-h-[60vh] flex items-center justify-center px-4" dir={isAr ? 'rtl' : 'ltr'}>
        <div className="text-center max-w-md" role="status">
          <h1 className="text-xl font-semibold">{t('programs.unavailableTitle')}</h1>
          <p className="text-sm text-muted-foreground mt-2">{t('programs.unavailableBody')}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-10 max-w-6xl" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={t('programs.title')} description={t('programs.subtitle')} url="/programs" />
      <h1 className="text-3xl font-bold">{t('programs.title')}</h1>
      <p className="text-muted-foreground mt-2 mb-8">{t('programs.subtitle')}</p>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-40 w-full rounded-xl" />
          ))}
        </div>
      ) : error ? (
        <p role="alert" className="text-sm text-destructive">{t('programs.loadError')}</p>
      ) : data.length === 0 ? (
        <p className="text-muted-foreground">{t('programs.empty')}</p>
      ) : (
        <ul className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {data.map((p) => (
            <li key={p.slug}>
              <Link
                to={`/programs/${p.slug}`}
                className="block h-full rounded-xl border bg-card p-5 hover:shadow-md transition-shadow"
              >
                <div className="flex flex-wrap items-center gap-2 text-xs mb-3">
                  <span className="rounded-full bg-primary/10 text-primary px-2.5 py-1 font-medium">
                    {t(p.kind === 'diploma' ? 'programs.kindDiploma' : 'programs.kindTraining')}
                  </span>
                  {p.access_mode === 'paid' && (
                    <span className="rounded-full bg-amber-100 text-amber-800 px-2.5 py-1 font-medium">
                      {t('programs.paid')}
                    </span>
                  )}
                </div>
                <h2 className="font-semibold text-lg mb-2">{programTitle(p, isAr)}</h2>
                {p.description && (
                  <p className="text-sm text-muted-foreground line-clamp-3 mb-3">{p.description}</p>
                )}
                <p className="text-xs text-muted-foreground">
                  {t('programs.itemCount', { count: p.item_count })}
                  {p.duration_hours ? ` · ${t('programs.hours', { count: p.duration_hours })}` : ''}
                </p>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
