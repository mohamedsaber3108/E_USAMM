import { useId } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { authApi } from '@/api';
import { Switch } from '@/components/ui/switch';

/**
 * "Show me on the leaderboard". On = visible. Reads and writes profile.leaderboard_opt_out
 * through the signed-in user's own /auth/user/ record (never another learner's).
 */
export default function LeaderboardOptOutSwitch() {
  const { t } = useTranslation();
  const id = useId();
  const qc = useQueryClient();
  const { data, isSuccess } = useQuery({ queryKey: ['user-profile'], queryFn: () => authApi.getUser() });
  const optOut = data?.data?.profile?.leaderboard_opt_out === true;

  const mutation = useMutation({
    mutationFn: (visible: boolean) => authApi.setLeaderboardOptOut(!visible),
    onSuccess: () => {
      // The boards read the flag on the server: refetch them so "Around you" shows the hidden notice.
      void qc.invalidateQueries({ queryKey: ['user-profile'] });
      void qc.invalidateQueries({ queryKey: ['leaderboardNearby'] });
      void qc.invalidateQueries({ queryKey: ['leaderboard'] });
      toast.success(t('leaderboard.optOut.saved'));
    },
    onError: () => toast.error(t('leaderboard.optOut.failed')),
  });

  if (!isSuccess) return null; // never show a switch whose real state is unknown

  return (
    <div className="flex items-center justify-between gap-4">
      <div className="min-w-0">
        <label htmlFor={id} className="font-medium text-gray-900 dark:text-white">{t('leaderboard.optOut.label')}</label>
        <p className="text-sm text-gray-500 dark:text-gray-400">{t('leaderboard.optOut.hint')}</p>
      </div>
      <Switch
        id={id}
        checked={!optOut}
        disabled={mutation.isPending}
        onCheckedChange={(visible) => mutation.mutate(visible)}
      />
    </div>
  );
}
