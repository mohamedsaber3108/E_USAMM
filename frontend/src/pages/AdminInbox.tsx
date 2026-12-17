import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { adminApi, type AdminInboxRow } from '@/api/admin';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Bell, Loader2 } from 'lucide-react';
import { fmtNumber } from '@/lib/formatAdmin';
import { Bdi } from '@/components/ui/Bdi';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import InboxMailPanel, { useInboxMail } from '@/components/admin/InboxMailPanel';

type View = 'open' | 'acked' | 'mail';

const SEVERITY_CLASS: Record<AdminInboxRow['severity'], string> = {
  info: 'bg-blue-100 text-blue-800 border-blue-200 dark:bg-blue-900/30 dark:text-blue-200',
  warning: 'bg-amber-100 text-amber-900 border-amber-300 dark:bg-amber-900/30 dark:text-amber-200',
  critical: 'bg-red-100 text-red-800 border-red-200 dark:bg-red-900/30 dark:text-red-200',
};

export default function AdminInbox() {
  const { t, i18n } = useTranslation();
  const { user, isLoading: authLoading, isAdmin } = useAdminGuard();
  // C6: the mail tab shows only when the mail list loads and INBOX_AI_DRAFT_ENABLED is on.
  const mailProbe = useInboxMail(false, !!isAdmin);
  const mailOn = mailProbe.data?.ai_draft_enabled === true;
  const queryClient = useQueryClient();
  const [view, setView] = useState<View>('open');
  const [ackError, setAckError] = useState(false);

  const { data, isLoading, isError, refetch, isFetching } = useQuery({
    queryKey: ['admin-inbox', view],
    queryFn: async () => (await adminApi.inbox.list(view === 'acked' ? 'acked' : 'open')).data,
    enabled: !!isAdmin && view !== 'mail',
  });

  const ack = useMutation({
    mutationFn: (id: number) => adminApi.inbox.ack(id),
    onMutate: () => setAckError(false),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-inbox'] }),
    onError: () => setAckError(true),
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={1} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const rows = data?.results ?? [];
  const fmt = (iso: string) => new Date(iso).toLocaleString(i18n.language?.startsWith('ar') ? 'ar-EG' : 'en-US');
  const severityLabels: Record<AdminInboxRow['severity'], string> = {
    info: t('adminInbox.severity.info'),
    warning: t('adminInbox.severity.warning'),
    critical: t('adminInbox.severity.critical'),
  };
  const tab = (v: View) =>
    `px-3 py-1.5 text-sm rounded-md ${view === v ? 'bg-teal-700 text-white' : 'bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700'}`;

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('adminInbox.title')} description={t('adminInbox.subtitle')} url="/admin/inbox" />
      <AdminPageHeader
        icon={Bell}
        iconColor="text-teal-600"
        title={t('adminInbox.title')}
        subtitle={t('adminInbox.subtitle')}
        actions={
          <button
            type="button"
            onClick={() => refetch()}
            disabled={isFetching}
            className="px-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 flex items-center gap-2 disabled:opacity-50"
          >
            {isFetching && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}
            {t('adminInbox.refresh')}
          </button>
        }
      />

      <div role="group" aria-label={t('adminInbox.viewLabel')} className="mb-4 flex gap-2">
        <button type="button" aria-pressed={view === 'open'} className={tab('open')} onClick={() => setView('open')}>
          {t('adminInbox.open')}
          {view === 'open' && data ? ` (${fmtNumber(data.open_count, i18n.language)})` : ''}
        </button>
        <button type="button" aria-pressed={view === 'acked'} className={tab('acked')} onClick={() => setView('acked')}>
          {t('adminInbox.acked')}
        </button>
        {mailOn && (
          <button type="button" aria-pressed={view === 'mail'} className={tab('mail')} onClick={() => setView('mail')}>
            {t('adminInbox.mail.tab')}
          </button>
        )}
      </div>

      {ackError && (
        <p role="alert" className="mb-4 text-sm text-red-600 text-start">
          {t('adminInbox.ackFailed')}
        </p>
      )}

      {view === 'mail' && mailOn ? (
        <InboxMailPanel userId={(user as { id?: number } | undefined)?.id} />
      ) : isLoading ? (
        <div className="flex justify-center py-20" role="status" aria-label={t('adminInbox.loading')}>
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
        </div>
      ) : isError ? (
        <p role="alert" className="text-gray-500 dark:text-gray-400 text-start">{t('adminInbox.loadFailed')}</p>
      ) : rows.length === 0 ? (
        <p className="text-gray-500 dark:text-gray-400 text-start">{t('adminInbox.empty')}</p>
      ) : (
        <ul className="space-y-3">
          {rows.map((n) => (
            <li key={n.id}>
              <Card data-testid={`inbox-${n.id}`}>
                <CardContent className="flex items-start justify-between gap-4 py-4 text-start">
                  <div className="space-y-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge className={SEVERITY_CLASS[n.severity]}>{severityLabels[n.severity] ?? <Bdi>{String(n.severity)}</Bdi>}</Badge>
                      <bdi dir="ltr" className="font-mono text-xs text-gray-500 dark:text-gray-400">{n.category}</bdi>
                      {n.count > 1 && (
                        <span className="text-xs text-gray-500 dark:text-gray-400">
                          {t('adminInbox.repeated', { count: n.count })}
                        </span>
                      )}
                    </div>
                    <p className="font-medium break-words"><Bdi>{n.title}</Bdi></p>
                    {n.body && <p className="text-sm text-gray-600 dark:text-gray-300 break-words"><Bdi>{n.body}</Bdi></p>}
                    <p className="text-xs text-gray-500 dark:text-gray-400">
                      {t('adminInbox.lastSeen')}: <bdi>{fmt(n.last_seen_at)}</bdi>
                    </p>
                  </div>
                  {n.status === 'open' && (
                    <button
                      type="button"
                      aria-label={t('adminInbox.ackKey', { title: n.title })}
                      disabled={ack.isPending}
                      onClick={() => ack.mutate(n.id)}
                      className="shrink-0 px-3 py-1.5 text-sm rounded-md bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 disabled:opacity-50"
                    >
                      {t('adminInbox.ack')}
                    </button>
                  )}
                </CardContent>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
