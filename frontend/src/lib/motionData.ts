// WT-40: in-app "Reduce motion" switch, first half of the "Motion and data" setting.
// Build variable VITE_WT_MOTION_DATA=1 turns it on. Unset means today's behaviour exactly.
// Storage key `motionData` is shared with WT-22 (Save data adds its own field to the same object).
// Reduced motion wins: the OS setting or this switch, whichever asks for less, is final.
// shortcut: local storage only, not synced to the account; upgrade if the owner wants it per user.
import { useSyncExternalStore } from 'react';
import { useReducedMotion as useFramerReducedMotion } from 'framer-motion';

export const MOTION_DATA_KEY = 'motionData';
export const REDUCE_MOTION_CLASS = 'wt-reduce-motion';
const CHANGE_EVENT = 'motiondata:change';

type Stored = { reduceMotion?: boolean } & Record<string, unknown>;

export function motionDataEnabled(value: unknown = import.meta.env.VITE_WT_MOTION_DATA): boolean {
  return value === '1' || value === 'true';
}

export function readMotionData(): Stored {
  try {
    const raw = window.localStorage.getItem(MOTION_DATA_KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    return parsed && typeof parsed === 'object' && !Array.isArray(parsed) ? (parsed as Stored) : {};
  } catch {
    return {};
  }
}

/** Merge a patch into the stored object, so WT-22's fields are kept. */
export function writeMotionData(patch: Stored): void {
  try {
    window.localStorage.setItem(MOTION_DATA_KEY, JSON.stringify({ ...readMotionData(), ...patch }));
  } catch {
    /* storage blocked: the switch just does not persist */
  }
  window.dispatchEvent(new Event(CHANGE_EVENT));
}

function subscribe(cb: () => void): () => void {
  window.addEventListener(CHANGE_EVENT, cb);
  window.addEventListener('storage', cb);
  return () => {
    window.removeEventListener(CHANGE_EVENT, cb);
    window.removeEventListener('storage', cb);
  };
}

/** True when the flag is on and the user switched Reduce motion on. */
export function useReduceMotionSwitch(): boolean {
  // Flag off: no storage read and no listener (constant snapshot, no-op subscribe).
  const enabled = motionDataEnabled();
  const on = useSyncExternalStore(
    enabled ? subscribe : noopSubscribe,
    enabled ? () => (readMotionData().reduceMotion === true ? '1' : '') : () => '',
    () => '',
  );
  return on === '1';
}

function noopSubscribe(): () => void {
  return () => {};
}

/** framer-motion's hook, plus the in-app switch. Flag unset: identical to framer-motion's hook. */
export function useReducedMotion(): boolean | null {
  const os = useFramerReducedMotion();
  const app = useReduceMotionSwitch();
  return app ? true : os;
}
