import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import KindRun from '@/features/simplay/KindRun';

export default function SimulationKinds() {
  const { scenario = '' } = useParams<{ scenario: string }>();
  const { t } = useTranslation();
  return (
    <main className="mx-auto max-w-5xl p-6">
      <Link to="/simulations" className="text-sm underline">{t('simKinds.back')}</Link>
      <div className="mt-4">
        <KindRun scenario={scenario} />
      </div>
    </main>
  );
}
