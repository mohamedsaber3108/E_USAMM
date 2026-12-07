import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { MessageSquareWarning } from 'lucide-react';
import SEO from '@/components/SEO';
import { discussionsApi, type DiscussionReport } from '@/api/discussions';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';

type View = 'open' | 'actioned' | 'dismissed';
const VIEWS: View[] = ['open', 'actioned', 'dismissed'];

/** P03 A4b: staff list of reported discussion threads and replies. */
export default function AdminDiscussions() {
  const { t, i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const qc = useQueryClient();
  const [view, setView] = useState<View>('open');

  const { data, isError } = useQuery({
    queryKey: ['admin-discussion-reports', view],
    queryFn: async () => (await discussionsApi.moderation.list(view)).data.results,
    enabled: !!isAdmin,
    retry: false,
  });
  const act = useMutation({
    mutationFn: (v: { id: number; hide: boolean }) =>
      v.hide ? discussionsApi.moderation.hide(v.id) : discussionsApi.moderation.dismiss(v.id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin-discussion-reports'] }),
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={3} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const rows: DiscussionReport[] = data ?? [];
  const fmt = (iso: string) => new Date(iso).toLocaleString(i18n.language?.startsWith('ar') ? 'ar-EG' : 'en-US');
  const tab = (on: boolean) =>
    `px-4 py-2 text-sm rounded-md ${on ? 'bg-teal-700 text-white' : 'bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700'}`;

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('discussions.mod.title')} description={t('discussions.mod.subtitle')} url="/admin/discussions" />
      <AdminPageHeader
        icon={MessageSquareWarning}
        title={t('discussions.mod.title')}
        subtitle={t('discussions.mod.subtitle')}
      />
      <div className="flex gap-2 mb-4" role="tablist">
        {VIEWS.map((v) => (
          <button key={v} role="tab" aria-selected={view === v} className={tab(view === v)} onClick={() => setView(v)}>
            {t(`discussions.mod.${v}`)}
          </button>
        ))}
      </div>
      {isError && <p role="alert" className="text-sm text-red-600">{t('discussions.mod.error')}</p>}
      {!isError && rows.length === 0 && <p className="text-sm text-gray-500">{t('discussions.mod.empty')}</p>}
      <ul className="space-y-3">
        {rows.map((r) => (
          <li key={r.id} className="rounded-lg border bg-white dark:bg-gray-800 p-4" data-testid="report-row">
            <div className="flex flex-wrap gap-2 text-xs text-gray-500 mb-1">
              <span className="font-semibold">{t(`discussions.mod.${r.target}`)}</span>
              <span>{t(`discussions.mod.reason.${r.reason}`)}</span>
              <span>{r.target_author_name}</span>
              <span>{fmt(r.created_at)}</span>
            </div>
            <p className="text-sm whitespace-pre-wrap">{r.excerpt}</p>
            {r.note && <p className="text-xs text-gray-500 mt-1">{r.note}</p>}
            {r.status === 'open' && (
              <div className="flex gap-2 mt-3">
                <button
                  type="button"
                  disabled={act.isPending}
                  onClick={() => act.mutate({ id: r.id, hide: true })}
                  className="rounded-md bg-red-600 text-white text-sm px-3 py-1.5 disabled:opacity-50"
                >
                  {t('discussions.mod.hide')}
                </button>
                <button
                  type="button"
                  disabled={act.isPending}
                  onClick={() => act.mutate({ id: r.id, hide: false })}
                  className="rounded-md border text-sm px-3 py-1.5 disabled:opacity-50"
                >
                  {t('discussions.mod.dismiss')}
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
