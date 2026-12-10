import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import { aiCostApi, apiErrorText } from '@/api/aiCost';
import type { LimitRow } from '@/api/aiCost';
import { Badge } from '@/components/ui/badge';
import OverrideForm from './OverrideForm';
import { btnClass, useGuarded } from './useGuarded';

/** Learner 360 / user details: the AI limit of one user. Super Admin only (the API enforces it too). */
export default function UserAILimitPanel({ userId, isStaff }: { userId: number; isStaff: boolean }) {
  const { t } = useTranslation();
  const { user } = useAuth();
  const qc = useQueryClient();
  const { ask, dialog } = useGuarded();
  const allowed = !!user?.is_superuser;
  const [editing, setEditing] = useState<LimitRow | null>(null);

  const q = useQuery({
    queryKey: ['aic-limits'],
    queryFn: async () => (await aiCostApi.limits()).data,
    enabled: allowed,
  });
  if (!allowed) return null;

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ['aic-limits'] });
    qc.invalidateQueries({ queryKey: ['aic-summary'] });
  };
  const rows = (q.data?.results ?? []).filter((r) => r.level === 'user' && r.target === String(userId));

  return (
    <section aria-labelledby={`aic-user-h-${userId}`} data-testid="aic-user-panel" className="space-y-3">
      <h3 id={`aic-user-h-${userId}`} className="text-base font-semibold text-start">{t('aiCost.userPanelTitle')}</h3>
      {q.isLoading ? (
        <p role="status" className="text-sm text-gray-500 text-start">{t('aiCost.loading')}</p>
      ) : q.isError ? (
        <p role="alert" className="text-sm text-red-600 text-start">{apiErrorText(q.error, t('aiCost.loadFailed'))}</p>
      ) : rows.length === 0 ? (
        <p className="text-sm text-gray-500 dark:text-gray-400 text-start" data-testid="aic-user-none">{t('aiCost.userNoOverride')}</p>
      ) : (
        <ul className="space-y-1 text-sm text-start">
          {rows.map((r) => (
            <li key={r.id} className="flex flex-wrap items-center gap-2">
              <Badge>{r.override_type ? t(`aiCost.overrides.${r.override_type}`) : t('aiCost.levels.user')}</Badge>
              <bdi dir="ltr">{r.amount} {t(`aiCost.metrics.${r.metric}`)} / {t(`aiCost.periods.${r.period}`)}</bdi>
              <button type="button" className={btnClass} onClick={() => setEditing(r)}>{t('aiCost.editOverride')}</button>
              <button
                type="button"
                className={btnClass}
                onClick={() =>
                  ask({
                    title: t('aiCost.deleteLimit'),
                    description: t('aiCost.deleteNote'),
                    confirmLabel: t('aiCost.delete'),
                    danger: true,
                    run: (reason) => aiCostApi.deleteLimit(r.id, reason),
                    after: refresh,
                  })
                }
              >
                {t('aiCost.removeOverride')}
              </button>
            </li>
          ))}
        </ul>
      )}
      <OverrideForm
        key={editing?.id ?? 'new'}
        idPrefix={`aic-user-${userId}`}
        allowUnlimited={isStaff}
        initial={editing ?? undefined}
        submitLabel={t('aiCost.setOverride')}
        onSubmit={(b) =>
          ask({
            title: t('aiCost.setOverride'),
            confirmLabel: t('aiCost.save'),
            run: (reason) => aiCostApi.userOverrides({ ...b, user_ids: [userId], reason }),
            after: () => { setEditing(null); refresh(); },
          })
        }
      />
      {dialog}
    </section>
  );
}
