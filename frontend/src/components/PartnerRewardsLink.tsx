import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import { partnerRewardsApi } from '@/features/partnerRewards/partnerRewardsApi';

/** Link to the partner rewards page. Shown only when the server answers (it answers 404 while the flag is off). */
export default function PartnerRewardsLink() {
  const { t } = useTranslation();
  const { isSuccess } = useQuery({
    queryKey: ['partner-rewards'],
    queryFn: async () => (await partnerRewardsApi.mine()).data.results,
    retry: false,
  });
  if (!isSuccess) return null;
  return (
    <Link to="/rewards" className="text-sm underline">
      {t('partnerRewards.linkLabel')}
    </Link>
  );
}
