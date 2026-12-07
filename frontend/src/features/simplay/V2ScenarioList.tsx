import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import client from '@/api/client';
import DailyCard from './DailyCard';

export interface V2Scenario {
  id: string;
  title: string;
  ticks: number;
}

// The play route takes the scenario id with dashes (marketing_budget_v2 -> marketing-budget-v2).
export const playSlugOf = (id: string) => id.replace(/_/g, '-');

// Shown on /simulations. The whole section is hidden when the API answers 404 (flag off),
// answers anything else bad, or lists nothing.
export default function V2ScenarioList() {
  const { t } = useTranslation();
  const [items, setItems] = useState<V2Scenario[]>([]);

  useEffect(() => {
    let live = true;
    client
      .get('/simulations/sim/v2/scenarios/')
      .then((r) => {
        if (live && Array.isArray(r.data?.scenarios)) setItems(r.data.scenarios);
      })
      .catch(() => live && setItems([]));
    return () => {
      live = false;
    };
  }, []);

  if (items.length === 0) return null;
  return (
    <section aria-labelledby="sim-v2-list" className="mb-10" data-testid="v2-scenarios">
      <h2 id="sim-v2-list" className="text-xl font-bold mb-1">{t('simPlayV2.list.title')}</h2>
      <p className="text-muted-foreground mb-4">{t('simPlayV2.list.subtitle')}</p>
      <DailyCard />
      <ul className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {items.map((s) => (
          <li key={s.id} className="rounded-2xl border border-border/60 bg-card p-5">
            <h3 className="font-bold">{s.title}</h3>
            <p className="text-sm text-muted-foreground">
              {t('simPlayV2.list.steps')}: <bdi dir="ltr">{s.ticks}</bdi>
            </p>
            <Link to={`/simulations/${playSlugOf(s.id)}/play`}
              className="mt-3 inline-block rounded bg-primary px-4 py-2 text-primary-foreground focus-ring">
              {t('simPlayV2.list.play')}
              <span className="sr-only"> {s.title}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
