import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { useAuth } from '@/contexts/AuthContext';
import { Bdi } from '@/components/ui/Bdi';

// Live now (P20-A1-T4). Staff only. The API answers 404 while OPS_LIVE_TRACKING_ENABLED is off.
// Numbers and times only. Email shows (and can be searched) for super admins only; other staff see the learner id.

export const LIVE_NOW_POLL_MS = 30_000;
const LIMIT = 100;

interface OnlineRow {
  user_id: number;
  email?: string; // super admins only; the API leaves it out for other staff
  initials?: string;
  last_seen: string;
  minutes_today: number;
  sessions_today: number;
}

export default function AdminLiveNow() {
  const { t, i18n } = useTranslation();
  const { user } = useAuth();
  const isAr = Boolean(i18n.language?.startsWith('ar'));
  const canSeeEmail = Boolean(user?.is_superuser);
  const [q, setQ] = useState('');
  const term = canSeeEmail ? q.trim() : '';

  const online = useQuery({
    queryKey: ['admin-online-now', term],
    queryFn: async () =>
      (
        await client.get<{ count: number; results: OnlineRow[] }>('/analytics/online-now/', {
          params: { limit: LIMIT, ...(term ? { q: term } : {}) },
        })
      ).data,
    retry: false,
    refetchInterval: (query) => {
      const s = (query.state.error as { response?: { status?: number } } | null)?.response?.status;
      return s === 404 || s === 403 || s === 401 ? false : LIVE_NOW_POLL_MS;
    },
    refetchIntervalInBackground: false, // paused while the tab is hidden
  });

  const status = (online.error as { response?: { status?: number } } | null)?.response?.status;
  const rows = online.data?.results ?? [];
  const fmt = (iso: string) => new Date(iso).toLocaleTimeString(isAr ? 'ar' : 'en', { hour: '2-digit', minute: '2-digit' });

  return (
    <div className="container mx-auto px-4 py-8" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={t('adminPresence.title')} description={t('adminPresence.title')} url="/admin/ops/live" />
      <h1 className="text-2xl font-bold">{t('adminPresence.title')}</h1>
      <p className="text-sm text-muted-foreground mb-4">{t('adminPresence.subtitle')}</p>

      {online.isLoading ? (
        <p>{t('adminPresence.loading')}</p>
      ) : status === 404 ? (
        <p>{t('adminPresence.off')}</p>
      ) : status === 403 || status === 401 ? (
        <p>{t('adminPresence.forbidden')}</p>
      ) : online.isError ? (
        <p role="alert">{t('adminPresence.error')}</p>
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-3 mb-4">
            <p className="font-semibold" aria-live="polite">
              {t('adminPresence.onlineCount', { count: online.data?.count ?? 0 })}
            </p>
            {canSeeEmail && (
              <input
                type="search"
                className="rounded border px-3 py-2"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder={t('adminPresence.search')}
                aria-label={t('adminPresence.search')}
              />
            )}
          </div>
          {(online.data?.count ?? 0) > LIMIT && <p className="text-sm mb-2">{t('adminPresence.capped', { limit: LIMIT })}</p>}
          {rows.length === 0 ? (
            <p>{t('adminPresence.empty')}</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b">
                  <th className="text-start py-2">{t('adminPresence.colLearner')}</th>
                  <th className="text-start py-2">{t('adminPresence.colLastSeen')}</th>
                  <th className="text-start py-2">{t('adminPresence.colMinutes')}</th>
                  <th className="text-start py-2">{t('adminPresence.colSessions')}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.user_id} className="border-b">
                    <td className="py-2">
                      {r.email ? (
                        <Bdi dir="ltr">{r.email}</Bdi>
                      ) : (
                        <Bdi>{t('adminPresence.learner', { id: r.user_id }) + (r.initials ? ` (${r.initials})` : '')}</Bdi>
                      )}
                    </td>
                    <td className="py-2"><Bdi>{fmt(r.last_seen)}</Bdi></td>
                    <td className="py-2">{t('adminPresence.minutes', { count: r.minutes_today })}</td>
                    <td className="py-2">{t('adminPresence.sessions', { count: r.sessions_today })}</td>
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
