import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import StakeholderRun from '@/features/simplay/StakeholderRun';

export default function SimulationStakeholders() {
  const { scenario = '' } = useParams<{ scenario: string }>();
  const { t } = useTranslation();
  return (
    <main className="mx-auto max-w-5xl p-6">
      <Link to="/simulations" className="text-sm underline">{t('simStakeholders.back')}</Link>
      <div className="mt-4">
        <StakeholderRun scenario={scenario} />
      </div>
    </main>
  );
}
