import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  clampToBounds, forecast,
  type ForecastResult, type Lever,
} from './operateApi';

interface Props {
  sessionId: number;
  levers: Record<string, Lever>;
  state: Record<string, number>;
  disabled?: boolean;
}

const PLANS = ['A', 'B'] as const;
const round = (n: number) => Math.round(n * 100) / 100;

// Shows a forecast for two plans from the current step. It never changes the game.
export default function WhatIfPanel({ sessionId, levers, state, disabled }: Props) {
  const { t } = useTranslation();
  const ids = Object.keys(levers).sort();
  const start = (id: string) => state[levers[id].var] ?? levers[id].min;
  const [open, setOpen] = useState(false);
  const [values, setValues] = useState<Record<string, Record<string, string>>>({});
  const [result, setResult] = useState<ForecastResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<'denied' | 'failed' | null>(null);

  if (ids.length === 0) return null;

  const shown = (plan: string, id: string) => values[plan]?.[id] ?? String(round(start(id)));
  const set = (plan: string, id: string, v: string) =>
    setValues((all) => ({ ...all, [plan]: { ...all[plan], [id]: v } }));

  async function run() {
    setBusy(true);
    setError(null);
    try {
      const plans = PLANS.map((p) => ({
        name: t('simPlayV2.whatIf.plan') + ' ' + p,
        actions: Object.fromEntries(ids.map((id) => [id, clampToBounds(Number(shown(p, id)), levers[id])])),
      }));
      setResult(await forecast(sessionId, plans));
    } catch (e) {
      setError((e as { response?: { status?: number } })?.response?.status === 403 ? 'denied' : 'failed');
    } finally {
      setBusy(false);
    }
  }

  const vars = result ? Object.keys(result.plans[0]?.final ?? {}).sort() : [];
  return (
    <section aria-labelledby="sim-whatif" className="mt-4" data-testid="whatif">
      <button type="button" className="rounded border px-4 py-2" aria-expanded={open}
        aria-controls="sim-whatif-body" disabled={disabled} onClick={() => setOpen((o) => !o)}>
        {t('simPlayV2.whatIf.button')}
      </button>
      {open && (
        <div id="sim-whatif-body" className="mt-3">
          <h2 id="sim-whatif" className="text-lg font-bold">{t('simPlayV2.whatIf.title')}</h2>
          <p>{t('simPlayV2.whatIf.help')}</p>
          <div className="mt-2 grid gap-4 sm:grid-cols-2">
            {PLANS.map((p) => (
              <fieldset key={p} className="rounded border p-3">
                <legend className="font-bold">{t('simPlayV2.whatIf.plan')} {p}</legend>
                {ids.map((id) => (
                  <div key={id} className="mt-1">
                    <label htmlFor={`whatif-${p}-${id}`} className="block text-sm">
                      {levers[id].var} (<bdi dir="ltr">{levers[id].min} - {levers[id].max}</bdi>)
                    </label>
                    <input id={`whatif-${p}-${id}`} type="number" inputMode="decimal" dir="ltr"
                      className="w-full rounded border p-1" min={levers[id].min} max={levers[id].max}
                      value={shown(p, id)} onChange={(e) => set(p, id, e.target.value)} />
                  </div>
                ))}
              </fieldset>
            ))}
          </div>
          <button type="button" className="mt-3 rounded bg-primary px-4 py-2 text-primary-foreground"
            disabled={busy} onClick={run}>
            {t('simPlayV2.whatIf.run')}
          </button>
          {error && (
            <p role="alert" className="mt-2">{t(error === 'denied' ? 'simPlayV2.whatIf.denied' : 'simPlayV2.whatIf.error')}</p>
          )}
          {result && (
            <div className="mt-4" aria-live="polite">
              <p>
                {t('simPlayV2.whatIf.resultIntro')} <bdi dir="ltr">{result.to_tick}</bdi>.{' '}
                {t('simPlayV2.whatIf.unchanged')}
              </p>
              <p>
                {result.remaining === null
                  ? t('simPlayV2.whatIf.unlimited')
                  : <>{t('simPlayV2.whatIf.remaining')}: <bdi dir="ltr">{result.remaining}</bdi></>}
              </p>
              <table className="mt-2 w-full text-start">
                <caption className="sr-only">{t('simPlayV2.whatIf.title')}</caption>
                <thead>
                  <tr>
                    <th scope="col" className="text-start">{t('simPlayV2.whatIf.number')}</th>
                    {result.plans.map((p) => (
                      <th key={p.name} scope="col" className="text-start">{p.name}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {vars.map((v) => (
                    <tr key={v}>
                      <th scope="row" className="text-start font-normal">{v}</th>
                      {result.plans.map((p) => (
                        <td key={p.name}>
                          <bdi dir="ltr">
                            {round(p.final[v].median)} ({round(p.final[v].low)} - {round(p.final[v].high)})
                          </bdi>
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mt-1 text-sm">{t('simPlayV2.whatIf.band')}</p>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
