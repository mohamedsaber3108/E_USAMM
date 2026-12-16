import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Mail } from 'lucide-react';
import SEO from '@/components/SEO';
import { mailboxApi, type MailboxRow } from '@/api';
import { fmtDate, fmtNumber } from '@/lib/formatAdmin';
import { Bdi } from '@/components/ui/Bdi';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { useGuarded, inputClass, btnClass, primaryClass } from '@/components/admin/aiCost/useGuarded';

/**
 * P24-A3-T3 admin mailboxes. Shows each mailbox with "set / not set" and the last update time.
 * The secret is write-only: it is typed into a password field, sent once with a reason after a fresh
 * step-up check, and then cleared. It is never shown, stored or logged here.
 */
function MailboxCard({ box, onSaved }: { box: MailboxRow; onSaved: () => void }) {
  const { t, i18n } = useTranslation();
  const { ask, dialog } = useGuarded();
  const [secret, setSecret] = useState('');
  const when = box.updated_at ? fmtDate(box.updated_at, i18n.language, { withTime: true }) : t('adminMailboxes.never');
  const providerLabels: Record<string, string> = {
    gmail_oauth: t('adminMailboxes.providers.gmail_oauth'),
    gmail_service_account: t('adminMailboxes.providers.gmail_service_account'),
    smtp: t('adminMailboxes.providers.smtp'),
    ses: t('adminMailboxes.providers.ses'),
  };

  const save = () =>
    ask({
      title: t('adminMailboxes.guardTitle'),
      description: t('adminMailboxes.guardNote'),
      confirmLabel: t('adminMailboxes.save'),
      run: async (reason) => {
        try {
          await mailboxApi.setCredential(box.id, { secret, reason });
        } catch (e) {
          // Plain next step instead of the raw server text.
          const s = (e as { response?: { status?: number } })?.response?.status;
          const detail =
            s === 403
              ? t('adminMailboxes.errStepUp')
              : s === 503
                ? t('adminMailboxes.errVault')
                : s === 400
                  ? t('adminMailboxes.errInput')
                  : t('adminMailboxes.errOther');
          throw { response: { data: { detail } } };
        } finally {
          setSecret(''); // never keep the secret after the call, success or not
        }
      },
      after: onSaved,
    });

  return (
    <li
      className="rounded-lg border border-gray-200 dark:border-gray-700 p-4 space-y-3"
      data-testid={`mailbox-${box.id}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-start">
          <h2 className="text-base font-semibold"><Bdi>{box.display_name || box.name}</Bdi></h2>
          <p className="text-sm text-gray-600 dark:text-gray-400"><Bdi dir="ltr">{box.email}</Bdi></p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <span className="rounded-full bg-gray-100 dark:bg-gray-800 px-2 py-0.5">
            <Bdi>{Object.prototype.hasOwnProperty.call(providerLabels, box.provider) ? providerLabels[box.provider] : box.provider}</Bdi>
          </span>
          <span className="rounded-full bg-gray-100 dark:bg-gray-800 px-2 py-0.5">
            {box.is_active ? t('adminMailboxes.active') : t('adminMailboxes.inactive')}
          </span>
        </div>
      </div>
      <p className="text-sm text-gray-600 dark:text-gray-400 text-start">{t('adminMailboxes.purpose')}</p>
      <dl className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-sm text-start">
        <div>
          <dt className="text-gray-500">{t('adminMailboxes.credential')}</dt>
          <dd data-testid={`mailbox-${box.id}-secret`}>
            {box.has_secret ? t('adminMailboxes.secretSet') : t('adminMailboxes.secretNotSet')}
            {!box.has_secret && box.uses_file_fallback && ` (${t('adminMailboxes.fileFallback')})`}
          </dd>
        </div>
        <div>
          <dt className="text-gray-500">{t('adminMailboxes.dailyLimit')}</dt>
          <dd>{fmtNumber(box.daily_send_limit, i18n.language, { useGrouping: false })}</dd>
        </div>
        <div>
          <dt className="text-gray-500">{t('adminMailboxes.lastChecked')}</dt>
          <dd><Bdi>{when}</Bdi></dd>
        </div>
      </dl>
      <div className="flex flex-wrap items-end gap-2">
        <div className="grow max-w-sm">
          <label htmlFor={`mailbox-secret-${box.id}`} className="block text-sm font-medium text-start">
            {box.has_secret ? t('adminMailboxes.replaceLabel') : t('adminMailboxes.newLabel')}
          </label>
          <input
            id={`mailbox-secret-${box.id}`}
            type="password"
            autoComplete="new-password"
            spellCheck={false}
            className={inputClass}
            value={secret}
            onChange={(e) => setSecret(e.target.value)}
          />
        </div>
        <button type="button" className={primaryClass} disabled={!secret} onClick={save} data-testid={`mailbox-${box.id}-save`}>
          {t('adminMailboxes.change')}
        </button>
        {secret && (
          <button type="button" className={btnClass} onClick={() => setSecret('')}>
            {t('adminMailboxes.clear')}
          </button>
        )}
      </div>
      {dialog}
    </li>
  );
}

export default function AdminMailboxes() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const list = useQuery({
    queryKey: ['admin-mailboxes'],
    queryFn: async () => (await mailboxApi.list()).data,
    enabled: isAdmin,
    retry: false,
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={1} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const dir = i18n.language?.startsWith('ar') ? 'rtl' : 'ltr';
  const max = list.data?.max_mailboxes;
  const count = list.data?.results.length ?? 0;

  return (
    <div className="container mx-auto px-4 py-8 max-w-4xl" dir={dir} data-testid="mailboxes-root">
      <SEO title={t('adminMailboxes.title')} description={t('adminMailboxes.subtitle')} url="/admin/ops/mailboxes" />
      <AdminPageHeader icon={Mail} title={t('adminMailboxes.title')} subtitle={t('adminMailboxes.subtitle')} />

      <p
        role="note"
        className="mb-4 rounded-md border border-amber-300 bg-amber-50 dark:bg-amber-950 px-3 py-2 text-sm text-start"
        data-testid="mailboxes-paused"
      >
        {t('adminMailboxes.pausedNote')}
      </p>
      {list.isLoading && <AdminLoadingSkeleton statCards={1} />}
      {list.isError && (
        <p role="alert" className="text-sm text-red-600 text-start" data-testid="mailboxes-error">
          {t('adminMailboxes.loadFailed')}
        </p>
      )}
      {list.data && (
        <>
          <p className="mb-4 text-sm text-start" data-testid="mailboxes-count">
            {typeof max === 'number' && max >= 0
              ? t('adminMailboxes.countOfMax', { count, max })
              : t('adminMailboxes.countOnly', { count })}
            {/* plural forms _one/_other (EN) and _zero.._other (AR) are chosen by i18next from count */}
          </p>
          {list.data.results.length === 0 ? (
            <p className="text-sm text-start" data-testid="mailboxes-empty">{t('adminMailboxes.empty')}</p>
          ) : (
            <ul className="space-y-4">
              {list.data.results.map((b) => (
                <MailboxCard key={b.id} box={b} onSaved={() => qc.invalidateQueries({ queryKey: ['admin-mailboxes'] })} />
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}
