import { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Users } from 'lucide-react';
import SEO from '@/components/SEO';
import { adminApi } from '@/api/admin';
import { Card, CardContent } from '@/components/ui/card';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { useGuarded, inputClass, btnClass } from '@/components/admin/aiCost/useGuarded';

type Tab = 'overview' | 'access' | 'learning';
const MIN_SEARCH = 3;
const REVEAL_MS = 60_000;

export default function AdminDirectory() {
  const { t, i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const { ask, dialog } = useGuarded();
  const [search, setSearch] = useState('');
  const [applied, setApplied] = useState('');
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<number | null>(null);
  const [tab, setTab] = useState<Tab>('overview');
  const [revealed, setRevealed] = useState<{ id: number; email: string; name: string } | null>(null);

  // Revealed personal data lives in React state only, for REVEAL_MS. It is dropped when another person
  // is picked, when the tab is hidden, when the page is left, and when the time is up.
  useEffect(() => {
    if (!revealed) return undefined;
    const timer = window.setTimeout(() => setRevealed(null), REVEAL_MS);
    const onHide = () => { if (document.hidden) setRevealed(null); };
    document.addEventListener('visibilitychange', onHide);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener('visibilitychange', onHide);
    };
  }, [revealed]);
  useEffect(() => { setRevealed(null); }, [selected]);
  useEffect(() => () => setRevealed(null), []);

  const list = useQuery({
    queryKey: ['access-directory', applied, page],
    queryFn: async () => (await adminApi.access.directory({ search: applied || undefined, page })).data,
    enabled: !!isAdmin,
  });
  const detail = useQuery({
    queryKey: ['access-directory-detail', selected],
    queryFn: async () => (await adminApi.access.directoryDetail(selected as number)).data,
    enabled: !!isAdmin && selected !== null,
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={1} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const fmt = (iso: string | null) =>
    iso ? new Date(iso).toLocaleDateString(i18n.language?.startsWith('ar') ? 'ar-EG' : 'en-US') : '-';
  const tooShort = search.trim().length > 0 && search.trim().length < MIN_SEARCH;
  const d = detail.data;
  const shown = revealed && revealed.id === selected ? revealed : null;

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('adminDirectory.title')} description={t('adminDirectory.subtitle')} url="/admin/access/directory" />
      <AdminPageHeader icon={Users} iconColor="text-teal-600" title={t('adminDirectory.title')} subtitle={t('adminDirectory.subtitle')} />

      <form className="mb-4 flex gap-2" role="search"
        onSubmit={(e) => { e.preventDefault(); if (!tooShort) { setApplied(search.trim()); setPage(1); } }}>
        <input aria-label={t('adminDirectory.search')} className={inputClass} value={search} onChange={(e) => setSearch(e.target.value)} />
        <button type="submit" className={btnClass} disabled={tooShort}>{t('adminDirectory.searchButton')}</button>
      </form>
      {tooShort && <p className="mb-2 text-xs text-gray-500 text-start">{t('adminDirectory.minSearch', { count: MIN_SEARCH })}</p>}
      {list.data && !list.data.can_reveal && <p className="mb-2 text-xs text-gray-500 text-start">{t('adminDirectory.exactOnly')}</p>}

      <div className="grid gap-6 md:grid-cols-2">
        <section aria-label={t('adminDirectory.listLabel')}>
          {list.isError && <p role="alert" className="text-sm text-red-600 text-start">{t('adminDirectory.loadFailed')}</p>}
          {list.data && list.data.results.length === 0 && <p className="text-gray-500 text-start">{t('adminDirectory.empty')}</p>}
          <ul className="space-y-2">
            {(list.data?.results ?? []).map((u) => (
              <li key={u.id}>
                <button type="button" data-testid={`dir-${u.id}`} aria-pressed={selected === u.id}
                  onClick={() => { setSelected(u.id); setTab('overview'); }}
                  className={`w-full text-start px-3 py-2 rounded-md border ${selected === u.id ? 'border-teal-700' : 'border-gray-200 dark:border-gray-700'}`}>
                  <bdi dir="ltr" className="font-mono text-sm">{u.email}</bdi>
                  <span className="block text-xs text-gray-500">
                    {u.name} · {u.is_active ? t('adminDirectory.active') : t('adminDirectory.suspended')}
                    {u.is_staff ? ` · ${t('adminDirectory.staff')}` : ''}
                  </span>
                </button>
              </li>
            ))}
          </ul>
          {list.data && list.data.total_pages > 1 && (
            <div className="mt-3 flex items-center gap-2 text-sm">
              <button type="button" className={btnClass} disabled={page <= 1} onClick={() => setPage(page - 1)}>{t('adminDirectory.prev')}</button>
              <span>{page} / {list.data.total_pages}</span>
              <button type="button" className={btnClass} disabled={page >= list.data.total_pages} onClick={() => setPage(page + 1)}>{t('adminDirectory.next')}</button>
            </div>
          )}
        </section>

        <section>
          {d ? (
            <Card><CardContent className="space-y-3 py-4 text-start" data-testid="dir-detail">
              <div role="tablist" aria-label={t('adminDirectory.tabs')} className="flex gap-2">
                {([
                  ['overview', t('adminDirectory.tab.overview')],
                  ['access', t('adminDirectory.tab.access')],
                  ['learning', t('adminDirectory.tab.learning')],
                ] as [Tab, string][]).map(([k, text]) => (
                  <button key={k} type="button" role="tab" aria-selected={tab === k} className={btnClass} onClick={() => setTab(k)}>
                    {text}
                  </button>
                ))}
              </div>
              {tab === 'overview' && (
                <div className="space-y-2 text-sm">
                  <p><bdi dir="ltr">{shown ? shown.email : d.overview.email}</bdi></p>
                  <p>{shown ? shown.name : d.overview.name}</p>
                  <p className="text-xs text-gray-500">{t('adminDirectory.joined')}: {fmt(d.overview.date_joined)} · {t('adminDirectory.lastLogin')}: {fmt(d.overview.last_login)}</p>
                  {shown && <p className="text-xs text-amber-700">{t('adminDirectory.revealTimeout')}</p>}
                  {!shown && d.can_reveal && (
                    <button type="button" className={btnClass}
                      onClick={() => ask({ title: t('adminDirectory.revealTitle'), description: t('adminDirectory.revealNote'),
                        confirmLabel: t('adminDirectory.reveal'),
                        run: async (reason) => {
                          const r = (await adminApi.access.reveal(d.overview.id, reason)).data;
                          setRevealed({ id: r.id, email: r.email, name: `${r.first_name} ${r.last_name}`.trim() });
                        } })}>
                      {t('adminDirectory.reveal')}
                    </button>
                  )}
                </div>
              )}
              {tab === 'access' && (
                <div className="space-y-2 text-sm">
                  <h3 className="font-medium">{t('adminDirectory.roles')}</h3>
                  {d.access.roles.length === 0 ? <p className="text-gray-500">{t('adminDirectory.none')}</p> : (
                    <ul>{d.access.roles.map((r) => <li key={r.code}><bdi dir="ltr" className="font-mono">{r.code}</bdi>{r.expires_at ? ` · ${t('adminDirectory.until')} ${fmt(r.expires_at)}` : ''}</li>)}</ul>
                  )}
                  <h3 className="font-medium">{t('adminDirectory.grants')}</h3>
                  {d.access.grants.length === 0 ? <p className="text-gray-500">{t('adminDirectory.none')}</p> : (
                    <ul>{d.access.grants.map((g) => <li key={g.code}><bdi dir="ltr" className="font-mono">{g.code}</bdi></li>)}</ul>
                  )}
                </div>
              )}
              {tab === 'learning' && (
                <p className="text-sm">{t('adminDirectory.enrollments', { count: d.learning.total })}</p>
              )}
            </CardContent></Card>
          ) : (
            <p className="text-gray-500 text-start">{t('adminDirectory.pick')}</p>
          )}
        </section>
      </div>
      {dialog}
    </div>
  );
}
