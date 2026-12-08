import { useState, type FormEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { staffMfaApi } from '@/api';

export function mfaErrorKey(err: unknown): 'locked' | 'invalidCode' | 'invalidPassword' | 'genericError' {
  const res = (err as { response?: { status?: number; data?: { detail?: string } } })?.response;
  if (res?.status === 429) return 'locked';
  if (res?.status === 400) return 'invalidCode';
  if (res?.status === 403 && res.data?.detail === 'invalid_password') return 'invalidPassword';
  if (res?.status === 403 && res.data?.detail === 'invalid_code') return 'invalidCode';
  return 'genericError';
}

/** Step-up prompt: a fresh code unlocks AI settings writes for the server window. */
export default function StaffStepUp() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [useRecovery, setUseRecovery] = useState(false);
  const [value, setValue] = useState('');
  const [errKey, setErrKey] = useState<string | null>(null);

  const status = useQuery({
    queryKey: ['staff-mfa-status'],
    queryFn: async () => (await staffMfaApi.status()).data,
  });

  const verify = useMutation({
    mutationFn: () => staffMfaApi.verify(useRecovery ? { recovery_code: value.trim() } : { code: value.trim() }),
    onSuccess: () => {
      setValue('');
      setErrKey(null);
      qc.invalidateQueries({ queryKey: ['staff-mfa-status'] });
    },
    onError: (e) => setErrKey(mfaErrorKey(e)),
  });

  if (status.isLoading) return null;
  if (status.isError || !status.data) {
    return <p role="alert" className="mb-4 text-sm text-red-600 text-start">{t('staffMfa.loadFailed')}</p>;
  }
  const s = status.data;

  if (!s.enrolled) {
    return (
      <p role="note" className="mb-4 text-sm text-start" data-testid="stepup-not-enrolled">
        {t('staffMfa.stepUpNotEnrolled')}{' '}
        <Link to="/admin/staff-mfa" className="text-teal-700 underline dark:text-teal-300">
          {t('staffMfa.setupLink')}
        </Link>
      </p>
    );
  }
  if (s.verified_recently) {
    return (
      <p role="status" className="mb-4 text-sm text-green-700 dark:text-green-300 text-start" data-testid="stepup-fresh">
        {t('staffMfa.stepUpFresh', { minutes: s.window_minutes })}
      </p>
    );
  }

  const submit = (e: FormEvent) => {
    e.preventDefault();
    setErrKey(null);
    verify.mutate();
  };
  const ready = useRecovery ? value.trim().length >= 12 : value.length === 6;

  return (
    <form onSubmit={submit} className="mb-4 space-y-2 rounded-md border border-gray-300 p-4 dark:border-gray-600" data-testid="stepup-form">
      <h2 className="text-base font-semibold text-start">{t('staffMfa.stepUpTitle')}</h2>
      <p className="text-sm text-gray-600 dark:text-gray-300 text-start">
        {t('staffMfa.stepUpBody', { minutes: s.window_minutes })}
      </p>
      <label htmlFor="stepup-code" className="block text-sm font-medium text-start">
        {useRecovery ? t('staffMfa.recoveryLabel') : t('staffMfa.codeLabel')}
      </label>
      <input
        id="stepup-code"
        dir="ltr"
        autoComplete="one-time-code"
        inputMode={useRecovery ? 'text' : 'numeric'}
        value={value}
        onChange={(e) => setValue(useRecovery ? e.target.value : e.target.value.replace(/\D/g, '').slice(0, 6))}
        className="w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 font-mono text-sm"
      />
      {errKey && <p role="alert" className="text-sm text-red-600 text-start">{t(`staffMfa.${errKey}`)}</p>}
      <div className="flex flex-wrap items-center gap-3">
        <button type="submit" disabled={!ready || verify.isPending} className="px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50">
          {t('staffMfa.verify')}
        </button>
        <button
          type="button"
          className="text-sm text-teal-700 underline dark:text-teal-300"
          onClick={() => { setUseRecovery(!useRecovery); setValue(''); setErrKey(null); }}
        >
          {useRecovery ? t('staffMfa.useApp') : t('staffMfa.useRecovery')}
        </button>
      </div>
    </form>
  );
}
