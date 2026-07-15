import { useQuery } from '@tanstack/react-query';
import { useAuth } from '@/contexts/AuthContext';
import { gamificationApi } from '@/api';
import { useTranslation } from 'react-i18next';

export default function StreakWidget() {
  const { t } = useTranslation();
  const { isAuthenticated } = useAuth();

  const { data: streak } = useQuery({
    queryKey: ['daily-streak'],
    queryFn: () => gamificationApi.fetchStreak(),
    enabled: isAuthenticated,
  });

  const currentStreak = streak?.data?.current_streak || 0;
  const longestStreak = streak?.data?.longest_streak || 0;

  return (
    <div className="bg-gradient-to-br from-orange-500 to-red-500 rounded-xl p-4 text-white shadow-lg">
      <div className="flex items-center gap-3">
        <div className="text-4xl">🔥</div>
        <div>
          <div className="text-3xl font-bold">{currentStreak}</div>
          <div className="text-sm opacity-90">{t('streak.days')}</div>
        </div>
      </div>
      {longestStreak > 0 && (
        <div className="mt-2 text-xs opacity-75">
          {t('streak.longest')}: {longestStreak} {t('streak.days')}
        </div>
      )}
    </div>
  );
}