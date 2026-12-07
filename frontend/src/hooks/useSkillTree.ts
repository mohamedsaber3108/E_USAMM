import { useQuery } from '@tanstack/react-query';
import { skillTreeApi } from '@/api';
import { httpStatus } from '@/hooks/useProgramsEnabled';

export const SKILL_TREE_KEY = ['skill-tree'] as const;

/** The skill tree query. A 404 means the flag is off: never retried. Runs only when enabled. */
export function useSkillTree(enabled = true) {
  return useQuery({
    queryKey: SKILL_TREE_KEY,
    queryFn: async () => (await skillTreeApi.get()).data,
    enabled,
    retry: (count, err) => httpStatus(err) !== 404 && count < 2,
    staleTime: 5 * 60 * 1000,
  });
}

/** True only when the API answered 200. Hidden while loading, on 404 and on other errors. */
export function useSkillTreeEnabled(isAuthenticated: boolean): boolean {
  return useSkillTree(isAuthenticated).isSuccess;
}
