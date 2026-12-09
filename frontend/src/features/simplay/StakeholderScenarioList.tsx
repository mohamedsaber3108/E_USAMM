import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { listStakeholderScenarios, type StakeholderScenario } from './stakeholdersApi';

// Shown on /simulations. Hidden when the API answers 404 (switch off), fails, or lists nothing.
export default function StakeholderScenarioList() {
  const { t, i18n } = useTranslation();
  const lang = (i18n.language || 'en').startsWith('ar') ? 'ar' : 'en';
  const [items, setItems] = useState<StakeholderScenario[]>([]);

  useEffect(() => {
    let live = true;
    Promise.resolve(listStakeholderScenarios(lang))
      .then((list) => live && setItems(Array.isArray(list) ? list : []))
      .catch(() => live && setItems([]));
    return () => {
      live = false;
    };
  }, [lang]);

  if (items.length === 0) return null;
  return (
    <section aria-labelledby="sim-sh-list" className="mb-10" data-testid="stakeholder-scenarios">
      <h2 id="sim-sh-list" className="text-xl font-bold mb-1">{t('simStakeholders.list.title')}</h2>
      <p className="text-muted-foreground mb-4">{t('simStakeholders.list.subtitle')}</p>
      <ul className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {items.map((s) => (
          <li key={s.id} className="rounded-2xl border border-border/60 bg-card p-5">
            <h3 className="font-bold">{s.title}</h3>
            <p className="text-sm text-muted-foreground">
              {t('simStakeholders.list.meta', { rounds: s.rounds, turns: s.turns })}
            </p>
            <Link to={`/simulations/stakeholders/${s.id}`}
              className="mt-3 inline-block rounded bg-primary px-4 py-2 text-primary-foreground focus-ring">
              {t('simStakeholders.list.play')}
              <span className="sr-only"> {s.title}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
