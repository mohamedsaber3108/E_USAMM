import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';
import { journeyApi } from '@/api';

/**
 * True when the guided path can be opened for this course: a v2 course AND the journey
 * outline answers (it is 404 while JOURNEY_V2_ENABLED is off, 403 when not enrolled).
 * Anything else keeps the classic /player button.
 */
export function useGuidedPath(slug: string | undefined, structureVersion: number | undefined, enabled = true): boolean {
  const on = enabled && !!slug && structureVersion === 2;
  const { isSuccess } = useQuery({
    queryKey: ['journey-outline-probe', slug],
    queryFn: () => journeyApi.outline(slug!),
    enabled: on,
    retry: false,
    staleTime: 60_000,
  });
  return on && isSuccess;
}

/** Link button to /learn/:slug. "Start" before any progress, "Continue" after. */
export default function GuidedPathButton({ slug, started, className, size }: { slug: string; started: boolean; className?: string; size?: 'sm' | 'lg' | 'default' }) {
  const { t } = useTranslation();
  return (
    <Button asChild size={size} className={className}>
      <Link to={`/learn/${slug}`}>{started ? t('learn.entry.continue') : t('learn.entry.start')}</Link>
    </Button>
  );
}
