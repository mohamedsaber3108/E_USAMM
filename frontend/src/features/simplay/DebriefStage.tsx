import { useEffect, useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import DebriefChat from './DebriefChat';
import DecisionTimeline from './DecisionTimeline';
import ProfileChart from './ProfileChart';
import { getDebrief, saveReflection, type Debrief } from './debriefApi';

const MAX_REFLECTION = 2000;

export default function DebriefStage({ sessionId }: { sessionId: number }) {
  const { t } = useTranslation();
  const [data, setData] = useState<Debrief | null>(null);
  const [failed, setFailed] = useState(false);
  const [note, setNote] = useState('');
  const [saved, setSaved] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let live = true;
    getDebrief(sessionId)
      .then((d) => {
        if (!live) return;
        setData(d);
        setNote(d.reflection?.text ?? '');
        setSaved(Boolean(d.reflection));
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [sessionId]);

  if (failed) return <p role="alert" className="mt-4">{t('simPlayV2.debrief.loadError')}</p>;
  if (!data) return <p role="status" className="mt-4">{t('simPlayV2.debrief.loading')}</p>;

  const onSave = async (e: FormEvent) => {
    e.preventDefault();
    if (!note.trim() || saving) return;
    setSaving(true);
    setSaveFailed(false);
    try {
      await saveReflection(sessionId, note);
      setSaved(true);
    } catch {
      setSaveFailed(true);
    } finally {
      setSaving(false);
    }
  };

  const kpiNames = Object.keys(data.kpis.end).sort();
  return (
    <div className="mt-4 space-y-8">
      <h1 className="text-2xl font-bold">{t('simPlayV2.debrief.title')}</h1>

      <section aria-labelledby="debrief-kpis">
        <h2 id="debrief-kpis" className="text-lg font-bold">{t('simPlayV2.debrief.kpis')}</h2>
        <table className="mt-2 w-full text-start">
          <thead>
            <tr>
              <th scope="col" className="text-start">{t('simPlayV2.debrief.kpiName')}</th>
              <th scope="col" className="text-start">{t('simPlayV2.debrief.kpiStart')}</th>
              <th scope="col" className="text-start">{t('simPlayV2.debrief.kpiEnd')}</th>
            </tr>
          </thead>
          <tbody>
            {kpiNames.map((n) => (
              <tr key={n}>
                <th scope="row" className="text-start font-normal">{n}</th>
                <td><bdi dir="ltr">{Math.round(data.kpis.start[n] * 100) / 100}</bdi></td>
                <td><bdi dir="ltr">{Math.round(data.kpis.end[n] * 100) / 100}</bdi></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <DecisionTimeline data={data} />

      <section aria-labelledby="debrief-evidence">
        <h2 id="debrief-evidence" className="text-lg font-bold">{t('simPlayV2.debrief.evidence')}</h2>
        {data.evidence.length === 0 ? (
          <p>{t('simPlayV2.debrief.evidenceEmpty')}</p>
        ) : (
          <ul className="mt-2 space-y-1">
            {data.evidence.map((e, i) => (
              <li key={`${e.rule}-${e.tick}-${i}`}>
                <span className="font-bold">{t('simPlayV2.debrief.step')} <bdi dir="ltr">{e.tick}</bdi></span>
                {' - '}{e.competency}: {e.positive ? t('simPlayV2.debrief.good') : t('simPlayV2.debrief.weak')}
                {e.detail ? ` (${e.detail})` : ''}
              </li>
            ))}
          </ul>
        )}
      </section>

      <ProfileChart competencies={data.competencies} radar={data.radar.available} attempts={data.attempts} />

      {!data.expert.available && <p role="note">{t('simPlayV2.debrief.expertNone')}</p>}

      <DebriefChat sessionId={sessionId} />

      <section aria-labelledby="debrief-reflection">
        <h2 id="debrief-reflection" className="text-lg font-bold">{t('simPlayV2.debrief.reflection')}</h2>
        <form onSubmit={onSave} className="mt-2">
          <label htmlFor="sim-reflection" className="block text-sm">{t('simPlayV2.debrief.reflectionHelp')}</label>
          <textarea id="sim-reflection" className="mt-1 w-full rounded border p-2" rows={4}
            maxLength={MAX_REFLECTION} value={note}
            onChange={(e) => { setNote(e.target.value); setSaved(false); }} />
          <button type="submit" className="mt-2 rounded bg-primary px-4 py-2 text-primary-foreground"
            disabled={saving || !note.trim()}>
            {t('simPlayV2.debrief.save')}
          </button>
          {saved && <p role="status">{t('simPlayV2.debrief.saved')}</p>}
          {saveFailed && <p role="alert">{t('simPlayV2.debrief.saveError')}</p>}
        </form>
      </section>
    </div>
  );
}
