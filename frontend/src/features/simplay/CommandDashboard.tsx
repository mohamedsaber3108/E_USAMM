import { Line, LineChart, ResponsiveContainer } from 'recharts';
import { useTranslation } from 'react-i18next';
import { formatNumber, usePrefersReducedMotion } from './KpiChart';
import type { V3Alert, V3Target } from './operateApi';
import { targetStatus } from './v3';

interface Props {
  state: Record<string, number>;
  series: Record<string, (number | null)[]>;
  targets?: Record<string, V3Target>;
  alerts?: V3Alert[];
  lang?: string;
}

const MAX_CARDS = 8;

/** P25-A2-T1: one card per KPI (value, target, sparkline) and the alert list. Reads public values only. */
export default function CommandDashboard({ state, series, targets, alerts = [], lang = 'en' }: Props) {
  const { t } = useTranslation();
  const reduced = usePrefersReducedMotion();
  const names = Object.keys(state).sort().slice(0, MAX_CARDS);
  return (
    <section aria-labelledby="sim-dash-h" data-testid="command-dashboard">
      <h2 id="sim-dash-h" className="text-lg font-semibold">{t('simPlayV2.operate.dash.title')}</h2>
      <ul className="mt-2 grid grid-cols-2 gap-3 md:grid-cols-4 list-none p-0">
        {names.map((name) => {
          const target = targets?.[name];
          const status = targetStatus(state[name], target);
          const values = series[name] ?? [];
          const data = values.map((v, i) => ({ i, v }));
          return (
            <li key={name} className="rounded border p-2" data-testid={`kpi-card-${name}`}>
              <div className="text-sm">{name}</div>
              <div className="text-xl font-bold"><bdi dir="ltr">{formatNumber(state[name], lang)}</bdi></div>
              <div className="text-xs">
                {status === 'none'
                  ? t('simPlayV2.operate.dash.noTarget')
                  : (
                    <>
                      {t('simPlayV2.operate.dash.target')}{' '}
                      <bdi dir="ltr">{formatNumber(target?.value, lang)}</bdi>
                      {' · '}
                      <span data-status={status}>
                        {status === 'on' ? t('simPlayV2.operate.dash.onTrack') : t('simPlayV2.operate.dash.offTrack')}
                      </span>
                    </>
                  )}
              </div>
              {data.length > 1 && (
                <div dir="ltr" role="img" aria-label={t('simPlayV2.operate.dash.trend', { name })}
                  style={{ width: '100%', height: 36 }}>
                  <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 120, height: 36 }}>
                    <LineChart data={data}>
                      <Line type="monotone" dataKey="v" stroke="#2563eb" dot={false} strokeWidth={2}
                        isAnimationActive={!reduced} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </li>
          );
        })}
      </ul>
      <h3 className="mt-3 font-semibold">{t('simPlayV2.operate.dash.alerts')}</h3>
      {alerts.length === 0 ? (
        <p role="status" className="text-sm">{t('simPlayV2.operate.dash.noAlerts')}</p>
      ) : (
        <ul className="list-none p-0" aria-live="polite">
          {alerts.map((a) => (
            <li key={a.id} className="mt-1 rounded border p-2 text-sm" data-level={a.level}>
              <strong>{t(`simPlayV2.operate.dash.level.${a.level}`)}:</strong> {a.message}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
