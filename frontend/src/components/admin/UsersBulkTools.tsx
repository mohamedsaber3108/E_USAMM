import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { adminApi } from '@/api/admin';

// P24-A2 T4/T5: filters and bulk actions on the users list. Mounted only while USERS_BULK_ENABLED is on.
export interface UserFilters {
  status: string;
  language: string;
  seen: string; // '', 'in7', 'in30', 'out30', 'out90'
  tag: string;
}
export const NO_FILTERS: UserFilters = { status: '', language: '', seen: '', tag: '' };

const SEEN_PARAMS: Record<string, Record<string, number>> = {
  in7: { seen_within_days: 7 },
  in30: { seen_within_days: 30 },
  out30: { not_seen_for_days: 30 },
  out90: { not_seen_for_days: 90 },
};

export function filterParams(f: UserFilters): Record<string, string | number> {
  return {
    ...(f.status ? { status: f.status } : {}),
    ...(f.language ? { language: f.language } : {}),
    ...(f.tag ? { tag: f.tag } : {}),
    ...(SEEN_PARAMS[f.seen] ?? {}),
  };
}

const selectClass =
  'rounded-md border border-gray-300 bg-white px-2 py-1.5 text-sm dark:border-gray-600 dark:bg-gray-900';

export function UsersFilters({ value, onChange }: { value: UserFilters; onChange: (f: UserFilters) => void }) {
  const { t } = useTranslation();
  const { data: tags } = useQuery({
    queryKey: ['admin-user-tags'],
    queryFn: async () => (await adminApi.users.tags()).data.results,
  });
  const set = (k: keyof UserFilters) => (e: React.ChangeEvent<HTMLSelectElement>) =>
    onChange({ ...value, [k]: e.target.value });
  const active = Object.values(value).some(Boolean);
  return (
    <div className="mb-4 flex flex-wrap items-end gap-3" role="group" aria-label={t('usersBulk.filters')}>
      <label className="text-xs text-gray-500">
        {t('usersBulk.status')}
        <select aria-label={t('usersBulk.status')} className={`${selectClass} mt-1 block`} value={value.status} onChange={set('status')}>
          <option value="">{t('usersBulk.statusAny')}</option>
          <option value="active">{t('usersBulk.statusActive')}</option>
          <option value="inactive">{t('usersBulk.statusInactive')}</option>
          <option value="invited">{t('usersBulk.statusInvited')}</option>
        </select>
      </label>
      <label className="text-xs text-gray-500">
        {t('usersBulk.language')}
        <select className={`${selectClass} mt-1 block`} value={value.language} onChange={set('language')}>
          <option value="">{t('usersBulk.languageAny')}</option>
          <option value="en">{t('usersBulk.langEn')}</option>
          <option value="ar">{t('usersBulk.langAr')}</option>
        </select>
      </label>
      <label className="text-xs text-gray-500">
        {t('usersBulk.seen')}
        <select className={`${selectClass} mt-1 block`} value={value.seen} onChange={set('seen')}>
          <option value="">{t('usersBulk.seenAny')}</option>
          <option value="in7">{t('usersBulk.seen7')}</option>
          <option value="in30">{t('usersBulk.seen30')}</option>
          <option value="out30">{t('usersBulk.unseen30')}</option>
          <option value="out90">{t('usersBulk.unseen90')}</option>
        </select>
      </label>
      <label className="text-xs text-gray-500">
        {t('usersBulk.tag')}
        <select className={`${selectClass} mt-1 block`} value={value.tag} onChange={set('tag')}>
          <option value="">{t('usersBulk.tagAny')}</option>
          {(tags ?? []).map((tag) => (
            <option key={tag.id} value={String(tag.id)}>
              {tag.name}
            </option>
          ))}
        </select>
      </label>
      {active && (
        <button type="button" className="text-sm text-teal-700 underline" onClick={() => onChange(NO_FILTERS)}>
          {t('usersBulk.clear')}
        </button>
      )}
    </div>
  );
}

type Action = 'tag_add' | 'tag_remove' | 'invite' | 'deactivate';

export function UsersBulkBar({
  userIds,
  canDeactivate,
  onClear,
}: {
  userIds: number[];
  canDeactivate: boolean;
  onClear: () => void;
}) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [action, setAction] = useState<Action>('invite');
  const [tagId, setTagId] = useState('');
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const needsTag = action === 'tag_add' || action === 'tag_remove';
  const { data: tags } = useQuery({
    queryKey: ['admin-user-tags'],
    queryFn: async () => (await adminApi.users.tags()).data.results,
    enabled: needsTag,
  });
  if (userIds.length === 0) return null;

  const run = async () => {
    setBusy(true);
    try {
      const { data } = await adminApi.users.bulk({
        action,
        user_ids: userIds,
        params: needsTag ? { tag_id: Number(tagId) } : {},
        reason: reason.trim(),
      });
      if (data.approval_required) {
        toast.message(t('usersBulk.needsApproval', { id: data.approval_id }));
      } else {
        toast.success(t('usersBulk.done', { affected: data.affected, requested: data.requested }));
        qc.invalidateQueries({ queryKey: ['admin-users'] });
      }
      onClear();
      setReason('');
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || t('usersBulk.failed'));
    } finally {
      setBusy(false);
    }
  };

  const reasonOk = needsTag || (reason.trim().length >= 3 && reason.trim().length <= 300);
  const ready = !busy && reasonOk && (!needsTag || tagId !== '');
  return (
    <div className="mb-4 flex flex-wrap items-end gap-3 rounded-lg border border-teal-200 bg-teal-50 p-3 dark:border-teal-800 dark:bg-teal-900/20">
      <span className="text-sm font-medium" aria-live="polite">
        {t('usersBulk.selected', { count: userIds.length })}
      </span>
      <label className="text-xs text-gray-500">
        {t('usersBulk.action')}
        <select
          className={`${selectClass} mt-1 block`}
          value={action}
          onChange={(e) => setAction(e.target.value as Action)}
        >
          <option value="invite">{t('usersBulk.invite')}</option>
          <option value="tag_add">{t('usersBulk.tagAdd')}</option>
          <option value="tag_remove">{t('usersBulk.tagRemove')}</option>
          {canDeactivate && <option value="deactivate">{t('usersBulk.deactivate')}</option>}
        </select>
      </label>
      {needsTag && (
        <select
          aria-label={t('usersBulk.tag')}
          className={selectClass}
          value={tagId}
          onChange={(e) => setTagId(e.target.value)}
        >
          <option value="">{t('usersBulk.chooseTag')}</option>
          {(tags ?? []).map((tag) => (
            <option key={tag.id} value={String(tag.id)}>
              {tag.name}
            </option>
          ))}
        </select>
      )}
      {!needsTag && (
        <input
          aria-label={t('usersBulk.reason')}
          placeholder={t('usersBulk.reason')}
          maxLength={300}
          className={`${selectClass} w-64`}
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
      )}
      <button
        type="button"
        disabled={!ready}
        onClick={run}
        className="rounded-md bg-teal-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-teal-700 disabled:opacity-50"
      >
        {t('usersBulk.run')}
      </button>
      <button type="button" className="text-sm text-teal-700 underline" onClick={onClear}>
        {t('usersBulk.clearSelection')}
      </button>
    </div>
  );
}
