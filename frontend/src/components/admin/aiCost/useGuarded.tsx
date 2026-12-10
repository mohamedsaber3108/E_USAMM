import { useState, type ReactNode } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { staffMfaApi } from '@/api';
import { apiErrorText } from '@/api/aiCost';
import StaffStepUp from '@/components/admin/StaffStepUp';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';

export const inputClass =
  'w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm text-start';
export const btnClass =
  'px-3 py-1.5 text-sm rounded-md bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 disabled:opacity-50';
export const primaryClass = 'px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50';
export const dangerClass = 'px-3 py-1.5 text-sm rounded-md bg-red-700 text-white hover:bg-red-800 disabled:opacity-50';

export interface GuardedAction {
  title: string;
  description?: ReactNode;
  confirmLabel: string;
  danger?: boolean;
  /** Runs after the owner gave a reason and the step-up check is fresh. Throw to show the API error. */
  run: (reason: string) => Promise<unknown>;
  /** Called once the run worked. */
  after?: () => void;
}

/**
 * Every write in the AI Cost Control Center goes through here: a dialog that asks for a reason
 * and for a fresh step-up code (the same StaffStepUp the AI Control page uses). The API enforces
 * both again; its error text is shown as sent.
 */
export function useGuarded() {
  const { t } = useTranslation();
  const [cfg, setCfg] = useState<GuardedAction | null>(null);
  const [reason, setReason] = useState('');
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);

  const status = useQuery({
    queryKey: ['staff-mfa-status'],
    queryFn: async () => (await staffMfaApi.status()).data,
    enabled: !!cfg,
  });
  const mfaOk = !!status.data && (status.data.verified_recently || status.data.required === false);

  const ask = (c: GuardedAction) => {
    setCfg(c);
    setReason('');
    setErr('');
  };

  const confirm = async () => {
    if (!cfg) return;
    setBusy(true);
    setErr('');
    try {
      await cfg.run(reason.trim());
      const after = cfg.after;
      setCfg(null);
      after?.();
    } catch (e) {
      setErr(apiErrorText(e, t('aiCost.saveError')));
    } finally {
      setBusy(false);
    }
  };

  const dialog = (
    <Dialog open={!!cfg} onOpenChange={(o) => { if (!o && !busy) setCfg(null); }}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-lg" data-testid="aic-guard">
        <DialogHeader>
          <DialogTitle className="text-start">{cfg?.title}</DialogTitle>
          <DialogDescription className="text-start">{cfg?.description ?? t('aiCost.guardNote')}</DialogDescription>
        </DialogHeader>
        <StaffStepUp />
        <label htmlFor="aic-guard-reason" className="block text-sm font-medium text-start">
          {t('aiCost.reasonLabel')}
        </label>
        <input
          id="aic-guard-reason"
          type="text"
          maxLength={500}
          autoComplete="off"
          className={inputClass}
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
        {err && <p role="alert" className="text-sm text-red-600 text-start" data-testid="aic-guard-error">{err}</p>}
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            className={cfg?.danger ? dangerClass : primaryClass}
            disabled={busy || !reason.trim() || !mfaOk}
            onClick={confirm}
            data-testid="aic-guard-confirm"
          >
            {cfg?.confirmLabel}
          </button>
          <button type="button" className={btnClass} disabled={busy} onClick={() => setCfg(null)}>
            {t('aiCost.cancel')}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );

  return { ask, dialog };
}
