import { Navigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import { useMyLeague } from '@/hooks/useLeague';
import { httpStatus } from '@/hooks/useProgramsEnabled';

export default function Leagues() {
  const { t, i18n } = useTranslation();
  const dir = i18n.language === 'ar' ? 'rtl' : 'ltr';
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const q = useMyLeague(isAuthenticated);

  if (authLoading) return <div className="min-h-screen" aria-busy="true" />;
  if (!isAuthenticated) return <Navigate to="/login?redirect=/leagues" replace />;
  // 404 means the feature is off.
  if (httpStatus(q.error) === 404) {
    return (
      <div className="container mx-auto px-4 py-12 text-center" dir={dir} data-testid="leagues-off">
        <p className="text-muted-foreground mb-4">{t('leagues.unavailable')}</p>
        <Link to="/leaderboard" className="underline">{t('nav.leaderboard', 'Leaderboard')}</Link>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-3xl" dir={dir}>
      <h1 className="text-3xl font-bold text-foreground mb-2">{t('leagues.title')}</h1>
      <p className="text-muted-foreground mb-6">{t('leagues.subtitle')}</p>

      {q.isLoading && <div role="status" aria-busy="true" className="py-12 text-center text-muted-foreground">…</div>}
      {q.isError && httpStatus(q.error) !== 404 && (
        <p role="alert" className="text-center py-12 text-muted-foreground">{t('leagues.failed')}</p>
      )}

      {q.data && (
        <>
          <div className="rounded-xl border p-4 mb-4" data-testid="league-tier">
            <div className="text-sm text-muted-foreground">{t('leagues.tier')}</div>
            <div className="text-2xl font-semibold">{t(`leagues.tier_${q.data.tier}`)}</div>
            <div className="text-sm text-muted-foreground mt-1">
              {t('leagues.weekEnds', { date: new Date(q.data.week_end).toLocaleDateString(i18n.language) })}
            </div>
            {q.data.last_result && (
              <div className="text-sm mt-1">
                {t('leagues.lastWeek', {
                  rank: q.data.last_result.rank,
                  outcome: t(`leagues.${q.data.last_result.outcome}`),
                })}
              </div>
            )}
          </div>

          {q.data.hidden ? (
            <p className="rounded-xl border p-4" data-testid="league-hidden">
              {t('leagues.hidden')} <Link to="/profile" className="underline">{t('nav.profile', 'Profile')}</Link>
            </p>
          ) : q.data.standings.length === 0 ? (
            <p className="text-center py-8 text-muted-foreground">{t('leagues.empty')}</p>
          ) : (
            <table className="w-full text-start" data-testid="league-table">
              <thead>
                <tr className="text-sm text-muted-foreground">
                  <th className="py-2 text-start">{t('leagues.rank')}</th>
                  <th className="py-2 text-start">{t('leagues.learner')}</th>
                  <th className="py-2 text-end">{t('leagues.xp')}</th>
                </tr>
              </thead>
              <tbody>
                {q.data.standings.map((r) => (
                  <tr key={`${r.rank}-${r.display_name}`} className={r.is_self ? 'font-semibold bg-primary/10' : ''}>
                    <td className="py-2">{r.rank}</td>
                    <td className="py-2">{r.display_name}{r.is_self ? ` (${t('leagues.you')})` : ''}</td>
                    <td className="py-2 text-end">{r.xp}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </div>
  );
}
