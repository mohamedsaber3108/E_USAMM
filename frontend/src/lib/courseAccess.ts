/** RQ-104: the API answers 403 with code course_access_locked when flag entitlements.course_access is on. */
export interface CourseAccessLockedBody {
  code: 'course_access_locked';
  detail?: string;
  detail_en?: string;
  detail_ar?: string;
  upsell_key?: string;
  upsell?: string[];
}

/** The 403 body when the error is a course-access lock, else null. */
export function courseAccessLocked(err: unknown): CourseAccessLockedBody | null {
  const res = (err as { response?: { status?: number; data?: unknown } } | null)?.response;
  const data = res?.data as Partial<CourseAccessLockedBody> | undefined;
  return res?.status === 403 && data?.code === 'course_access_locked' ? (data as CourseAccessLockedBody) : null;
}
