import { useState, type FormEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { staffMfaApi } from '@/api';
import { ShieldCheck } from 'lucide-react';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { mfaErrorKey } from '@/components/admin/StaffStepUp';
import { Bdi } from '@/components/ui/Bdi';

const btn = 'px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50';

/** Pull the base32 secret out of an otpauth:// URI. */
export function secretFromUri(uri: string): string {
  const m = /[?&]secret=([^&]+)/i.exec(uri);
  return m ? decodeURIComponent(m[1]) : '';
}

export default function AdminStaffMFA() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const [uri, setUri] = useState('');
  const [code, setCode] = useState('');
  const [password, setPassword] = useState('');
  const [errKey, setErrKey] = useState<string | null>(null);
  const [codes, setCodes] = useState<string[] | null>(null);

  const status = useQuery({
    queryKey: ['staff-mfa-status'],
    queryFn: async () => (await staffMfaApi.status()).data,
    enabled: isAdmin,
  });

  const start = useMutation({
    mutationFn: async () => (await staffMfaApi.enrol(password)).data.otpauth_uri,
    onSuccess: (u) => { setUri(u); setPassword(''); setErrKey(null); },
    onError: (e) => setErrKey(mfaErrorKey(e)),
  });
  const confirm = useMutation({
    mutationFn: async () => (await staffMfaApi.confirm(code)).data.recovery_codes,
    onSuccess: (c) => { setCodes(c); setCode(''); setErrKey(null); },
    onError: (e) => setErrKey(mfaErrorKey(e)),
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={1} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const dir = i18n.language?.startsWith('ar') ? 'rtl' : 'ltr';
  const errLabels: Record<string, string> = {
    locked: t('staffMfa.locked'),
    invalidCode: t('staffMfa.invalidCode'),
    invalidPassword: t('staffMfa.invalidPassword'),
    genericError: t('staffMfa.genericError'),
  };
  const submit = (e: FormEvent) => { e.preventDefault(); setErrKey(null); confirm.mutate(); };
  const done = () => { setCodes(null); setUri(''); qc.invalidateQueries({ queryKey: ['staff-mfa-status'] }); };

  return (
    <div className="container mx-auto px-4 py-8 max-w-xl" dir={dir} data-testid="staffmfa-root">
      <SEO title={t('staffMfa.title')} description={t('staffMfa.subtitle')} url="/admin/staff-mfa" />
      <AdminPageHeader icon={ShieldCheck} iconColor="text-teal-600" title={t('staffMfa.title')} subtitle={t('staffMfa.subtitle')} />

      {status.isError && <p role="alert" className="text-sm text-red-600 text-start">{t('staffMfa.loadFailed')}</p>}
      {errKey && <p role="alert" className="mb-3 text-sm text-red-600 text-start">{errLabels[errKey] ?? errLabels.genericError}</p>}

      {codes ? (
        <section className="space-y-3" data-testid="staffmfa-recovery">
          <h2 className="text-base font-semibold text-start">{t('staffMfa.recoveryTitle')}</h2>
          <p className="text-sm text-start">{t('staffMfa.recoveryBody')}</p>
          <ul dir="ltr" className="grid grid-cols-2 gap-2 font-mono text-sm">
            {codes.map((c) => <li key={c}><Bdi>{c}</Bdi></li>)}
          </ul>
          <button type="button" className={btn} onClick={done}>{t('staffMfa.recoveryDone')}</button>
        </section>
      ) : status.data?.enrolled ? (
        <p role="status" className="text-sm text-start" data-testid="staffmfa-enrolled">
          {t('staffMfa.enrolledNote', { count: status.data.recovery_codes_left })}
        </p>
      ) : status.data && !uri ? (
        <section className="space-y-3">
          <h2 className="text-base font-semibold text-start">{t('staffMfa.startTitle')}</h2>
          <p className="text-sm text-start">{t('staffMfa.startBody')}</p>
          <label htmlFor="staffmfa-password" className="block text-sm font-medium text-start">{t('staffMfa.passwordLabel')}</label>
          <input
            id="staffmfa-password"
            type="password"
            dir="ltr"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm"
          />
          <button type="button" className={btn} disabled={start.isPending || !password} onClick={() => start.mutate()}>
            {t('staffMfa.start')}
          </button>
        </section>
      ) : uri ? (
        <section className="space-y-3">
          <h2 className="text-base font-semibold text-start">{t('staffMfa.startTitle')}</h2>
          <p className="text-sm text-start">
            {t('staffMfa.keyLabel')}: <bdi dir="ltr" className="font-mono break-all" data-testid="staffmfa-key">{secretFromUri(uri)}</bdi>
          </p>
          <p className="text-sm text-start">
            <a href={uri} className="text-teal-700 underline dark:text-teal-300">{t('staffMfa.openApp')}</a>
          </p>
          <form onSubmit={submit} className="space-y-2">
            <h2 className="text-base font-semibold text-start">{t('staffMfa.confirmTitle')}</h2>
            <label htmlFor="staffmfa-code" className="block text-sm font-medium text-start">{t('staffMfa.codeLabel')}</label>
            <input
              id="staffmfa-code"
              dir="ltr"
              inputMode="numeric"
              autoComplete="one-time-code"
              value={code}
              onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
              className="w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 font-mono text-sm"
            />
            <button type="submit" className={btn} disabled={code.length !== 6 || confirm.isPending}>
              {confirm.isPending ? t('staffMfa.confirming') : t('staffMfa.confirm')}
            </button>
          </form>
        </section>
      ) : null}
    </div>
  );
}
