import type { Enrollment } from '@/api';

/** FE-23: the course the learner touched last that is not finished yet, or null. */
export function pickContinue(enrollments: Enrollment[]): Enrollment | null {
  const open = enrollments.filter((e) => e.status !== 'completed' && Number(e.progress_percentage) < 100);
  if (open.length === 0) return null;
  const time = (e: Enrollment) => Date.parse(e.last_accessed_at || e.enrolled_at || '') || 0;
  return open.reduce((best, e) => (time(e) > time(best) ? e : best));
}
