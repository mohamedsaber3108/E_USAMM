import type { ReactNode } from 'react';
import { useQuery, type UseQueryResult } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import client from '@/api/client';

// Shared bits of the cohort admin page (B3). Existing cohort endpoints only; no new backend.

/** Read one cohort endpoint, e.g. get<Roster>(7, 'roster'). Disabled until `enabled`. */
export function useCohortData<T>(cohortId: number, path: string, enabled = true): UseQueryResult<T> {
  return useQuery<T>({
    queryKey: ['admin-cohort', cohortId, path],
    queryFn: async () => (await client.get<T>(`/programs/admin/cohorts/${cohortId}/${path}/`)).data,
    enabled,
    retry: false,
  });
}

/** Pick the Arabic or English text of a server field pair. */
export function useLocalized() {
  const { i18n } = useTranslation();
  const ar = (i18n.language || '').startsWith('ar');
  return { lang: i18n.language, pick: (en?: string | null, arText?: string | null) => (ar && arText ? arText : en || '') };
}

export function httpStatus(err: unknown): number | undefined {
  return (err as { response?: { status?: number } } | null)?.response?.status;
}

/** Loading, off (404 flag), forbidden (403), error and empty states; renders `children` when there is data. */
export function TabState({
  query,
  empty,
  children,
}: {
  query: Pick<UseQueryResult<unknown>, 'isLoading' | 'isError' | 'error'>;
  empty: boolean;
  children: ReactNode;
}) {
  const { t } = useTranslation();
  if (query.isLoading) return <p role="status">{t('b3.loading')}</p>;
  if (query.isError) {
    const s = httpStatus(query.error);
    return <p role="alert">{s === 404 ? t('b3.state.off') : s === 403 ? t('b3.state.forbidden') : t('b3.state.error')}</p>;
  }
  if (empty) return <p>{t('b3.state.empty')}</p>;
  return <>{children}</>;
}

/** A section with no backend yet: a plain message, no button. */
export function EmptyTab({ message }: { message: string }) {
  return <p className="text-muted-foreground">{message}</p>;
}
