import { useQuery } from '@tanstack/react-query';
import { gamificationApi } from '@/api';
import { httpStatus } from '@/hooks/useProgramsEnabled';

export const MY_LEAGUE_KEY = ['leagues', 'me'] as const;

/** The league query. A 404 means LEAGUES_ENABLED is off: never retried. */
export function useMyLeague(enabled = true) {
  return useQuery({
    queryKey: MY_LEAGUE_KEY,
    queryFn: async () => (await gamificationApi.fetchMyLeague()).data,
    enabled,
    retry: (count, err) => httpStatus(err) !== 404 && count < 2,
    staleTime: 60 * 1000,
  });
}

/** True only when the API answered. Hidden while loading, on 404 and on other errors. */
export function useLeaguesEnabled(enabled = true): boolean {
  return useMyLeague(enabled).isSuccess;
}
