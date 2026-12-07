import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { getAttempts, rewind, type Attempts, type SessionView } from './operateApi';

interface Props {
  sessionId: number;
  tick: number;
  disabled?: boolean;
  onView: (next: SessionView) => void;
}

// Starts a new run from an earlier step. Shows nothing while the server switch is off (404).
export default function RewindPanel({ sessionId, tick, disabled, onView }: Props) {
  const { t } = useTranslation();
  const [info, setInfo] = useState<Attempts | null>(null);
  const [value, setValue] = useState('0');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  useEffect(() => {
    let live = true;
    setInfo(null);
    getAttempts(sessionId).then((a) => live && setInfo(Array.isArray(a?.branches) ? a : null)).catch(() => live && setInfo(null));
    return () => {
      live = false;
    };
  }, [sessionId]);

  if (!info) return null;
  const full = info.branches.length >= info.max_branches;
  const n = Number(value);
  const valid = Number.isInteger(n) && n >= 0 && n <= tick;

  async function go() {
    setBusy(true);
    setError(false);
    try {
      onView(await rewind(sessionId, n));
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="sim-rewind" className="mt-4" data-testid="rewind">
      <h2 id="sim-rewind" className="text-lg font-bold">{t('simPlayV2.rewind.title')}</h2>
      <p>{t('simPlayV2.rewind.help')}</p>
      <label htmlFor="sim-rewind-tick" className="block text-sm">{t('simPlayV2.rewind.step')}</label>
      <input id="sim-rewind-tick" type="number" inputMode="numeric" dir="ltr" min={0} max={tick}
        className="rounded border p-1" value={value} onChange={(e) => setValue(e.target.value)} />
      <button type="button" className="ms-2 rounded border px-4 py-2"
        disabled={disabled || busy || full || !valid} onClick={go}>
        {t('simPlayV2.rewind.go')}
      </button>
      <p className="mt-1 text-sm">
        {t('simPlayV2.rewind.branches')}: <bdi dir="ltr">{info.branches.length} {t('simPlayV2.rewind.of')} {info.max_branches}</bdi>
      </p>
      {full && <p role="status">{t('simPlayV2.rewind.full')}</p>}
      {error && <p role="alert">{t('simPlayV2.rewind.error')}</p>}
    </section>
  );
}
