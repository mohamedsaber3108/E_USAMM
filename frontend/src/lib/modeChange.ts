// O19-3.2b follow-up: tell a learner once when a course switched between browse and guided
// since their last visit. Remembered per course in localStorage (no account data).
export type LearningMode = 'browse' | 'guided';

const KEY = (courseId: number | string) => `usam.courseMode.${courseId}`;

/** The mode the learner saw last, then stores the current one. null on a first visit. */
export function readAndRememberMode(courseId: number | string, mode: LearningMode, store: Storage | null = safeStorage()): LearningMode | null {
  if (!store) return null;
  let previous: LearningMode | null = null;
  try {
    const raw = store.getItem(KEY(courseId));
    previous = raw === 'browse' || raw === 'guided' ? raw : null;
    store.setItem(KEY(courseId), mode);
  } catch {
    return null; // storage full or blocked: no notice, nothing breaks
  }
  return previous;
}

/** The notice to show, or null. */
export function modeChangeNotice(previous: LearningMode | null, mode: LearningMode): 'nowGuided' | 'nowBrowse' | null {
  if (!previous || previous === mode) return null;
  return mode === 'guided' ? 'nowGuided' : 'nowBrowse';
}

function safeStorage(): Storage | null {
  try {
    return typeof window !== 'undefined' ? window.localStorage : null;
  } catch {
    return null;
  }
}
