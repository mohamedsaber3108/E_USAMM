import { useTranslation } from 'react-i18next';
import type { Attempt } from './debriefApi';

interface Props {
  competencies: Record<string, number>;
  radar: boolean;
  attempts: Attempt[];
}

const pct = (v: number) => Math.round(Math.max(0, Math.min(1, v)) * 100);

// Radar: an SVG polygon, drawn only when the server says 4 or more competencies have evidence.
function Radar({ values }: { values: [string, number][] }) {
  const n = values.length;
  const pts = values.map(([, v], i) => {
    const a = (2 * Math.PI * i) / n - Math.PI / 2;
    const r = 50 * Math.max(0, Math.min(1, v));
    return `${(60 + r * Math.cos(a)).toFixed(1)},${(60 + r * Math.sin(a)).toFixed(1)}`;
  });
  return (
    <svg viewBox="0 0 120 120" role="img" aria-hidden="true" className="h-40 w-40" data-testid="radar">
      <circle cx="60" cy="60" r="50" fill="none" stroke="currentColor" opacity="0.3" />
      <polygon points={pts.join(' ')} fill="currentColor" fillOpacity="0.25" stroke="currentColor" />
    </svg>
  );
}

// Bars always show the numbers as text too, so colour is never the only signal.
export default function ProfileChart({ competencies, radar, attempts }: Props) {
  const { t } = useTranslation();
  const entries = Object.entries(competencies);
  const others = attempts.filter((a) => !a.current);
  const previous = others[0];
  return (
    <section aria-labelledby="debrief-profile">
      <h2 id="debrief-profile" className="text-lg font-bold">{t('simPlayV2.debrief.profile')}</h2>
      {entries.length === 0 ? (
        <p>{t('simPlayV2.debrief.profileEmpty')}</p>
      ) : (
        <>
          <ul className="mt-2 space-y-2">
            {entries.map(([name, v]) => (
              <li key={name}>
                <div className="flex justify-between"><span>{name}</span><bdi dir="ltr">{pct(v)}%</bdi></div>
                <div className="h-2 rounded bg-muted" dir="ltr">
                  <div className="h-2 rounded bg-primary" style={{ width: `${pct(v)}%` }} role="presentation" />
                </div>
                {previous && name in previous.competencies && (
                  <div className="text-sm">
                    {t('simPlayV2.debrief.previous')}: <bdi dir="ltr">{pct(previous.competencies[name])}%</bdi>
                  </div>
                )}
              </li>
            ))}
          </ul>
          {radar && <Radar values={entries} />}
        </>
      )}
      <h3 className="mt-4 font-bold">{t('simPlayV2.debrief.attempts')}</h3>
      {others.length === 0 ? <p>{t('simPlayV2.debrief.attemptsNone')}</p> : (
        <p>{t('simPlayV2.debrief.attemptsCount')}: <bdi dir="ltr">{others.length}</bdi></p>
      )}
    </section>
  );
}
