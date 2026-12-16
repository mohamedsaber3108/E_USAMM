// WT-22: "Save data" half of the "Motion and data" setting (WT-40 made the other half).
// Build variable VITE_WT_MOTION_DATA=1 turns it on. Unset: constant false, no storage read,
// no navigator.connection read, no listener (today's behaviour exactly).
// Order: the user's own setting (storage key `motionData`, field `saveData`), else
// navigator.connection.saveData, else false.
// Reduced motion always wins: Save data only ever turns motion and images DOWN, never up.
// shortcut: local storage only, same as WT-40; navigator.connection is missing in Safari and Firefox.
import { useSyncExternalStore } from 'react';
import { motionDataEnabled, readMotionData } from '@/lib/motionData';

type Connection = { saveData?: unknown; addEventListener?: (t: string, cb: () => void) => void; removeEventListener?: (t: string, cb: () => void) => void };

function connection(): Connection | undefined {
  try {
    const c = (navigator as unknown as { connection?: Connection }).connection;
    return c && typeof c === 'object' ? c : undefined;
  } catch {
    return undefined;
  }
}

/** The user's choice, or undefined when they have set nothing. */
export function readSaveDataSetting(): boolean | undefined {
  const v = readMotionData().saveData;
  return typeof v === 'boolean' ? v : undefined;
}

/** User setting if set, else the device hint, else false. Does not look at the build flag. */
export function resolveSaveData(): boolean {
  const setting = readSaveDataSetting();
  if (setting !== undefined) return setting;
  return connection()?.saveData === true;
}

function subscribe(cb: () => void): () => void {
  window.addEventListener('motiondata:change', cb);
  window.addEventListener('storage', cb);
  const c = connection();
  c?.addEventListener?.('change', cb);
  return () => {
    window.removeEventListener('motiondata:change', cb);
    window.removeEventListener('storage', cb);
    c?.removeEventListener?.('change', cb);
  };
}

const noopSubscribe = () => () => {};

export function useSaveData(): boolean {
  const enabled = motionDataEnabled();
  return useSyncExternalStore(
    enabled ? subscribe : noopSubscribe,
    enabled ? () => resolveSaveData() : () => false,
    () => false,
  );
}
