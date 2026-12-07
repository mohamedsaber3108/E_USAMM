import { useQuery } from '@tanstack/react-query';
import { programsApi } from '@/api';

export const PROGRAMS_LIST_KEY = ['programs', 'list'] as const;

export function httpStatus(err: unknown): number | undefined {
  return (err as { response?: { status?: number } } | null)?.response?.status;
}

/** The programs list query. A 404 means the flag is off: never retried. */
export function useProgramsList() {
  return useQuery({
    queryKey: PROGRAMS_LIST_KEY,
    queryFn: async () => (await programsApi.list()).data.results ?? [],
    retry: (count, err) => httpStatus(err) !== 404 && count < 2,
    staleTime: 5 * 60 * 1000,
  });
}

/** False only when the API answered 404. While loading or on other errors the link stays hidden. */
export function useProgramsEnabled(): boolean {
  const q = useProgramsList();
  return q.isSuccess;
}
