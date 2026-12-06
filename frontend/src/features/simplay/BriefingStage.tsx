import { useTranslation } from 'react-i18next';

export interface BriefingData {
  language: string;
  fallback: boolean;
  briefing: {
    title?: string;
    role?: string;
    context?: string;
    objectives?: string[];
    constraints?: string[];
    success_criteria?: string[];
    tools?: string[];
  };
  is_tutorial: boolean;
}

function List({ title, items }: { title: string; items?: string[] }) {
  if (!items || items.length === 0) return null;
  return (
    <section className="mt-4">
      <h2 className="text-lg font-semibold">{title}</h2>
      <ul className="list-disc ps-6 mt-1">
        {items.map((x, i) => (
          <li key={i}>{x}</li>
        ))}
      </ul>
    </section>
  );
}

export default function BriefingStage({ data, onStart }: { data: BriefingData; onStart: () => void }) {
  const { t } = useTranslation();
  const b = data.briefing;
  return (
    <div>
      <h1 className="text-2xl font-bold">{t('simPlayV2.briefingTitle')}</h1>
      {data.fallback && (
        <p role="status" className="mt-2 text-sm">
          {t('simPlayV2.fallbackNote')}
        </p>
      )}
      {b.title && <p className="mt-2 text-xl">{b.title}</p>}
      {b.role && (
        <section className="mt-4">
          <h2 className="text-lg font-semibold">{t('simPlayV2.role')}</h2>
          <p>{b.role}</p>
        </section>
      )}
      {b.context && (
        <section className="mt-4">
          <h2 className="text-lg font-semibold">{t('simPlayV2.context')}</h2>
          <p>{b.context}</p>
        </section>
      )}
      <List title={t('simPlayV2.objectives')} items={b.objectives} />
      <List title={t('simPlayV2.constraints')} items={b.constraints} />
      <List title={t('simPlayV2.successCriteria')} items={b.success_criteria} />
      <List title={t('simPlayV2.tools')} items={b.tools} />
      <button type="button" className="mt-6 rounded bg-primary px-4 py-2 text-primary-foreground" onClick={onStart}>
        {t('simPlayV2.start')}
      </button>
    </div>
  );
}
