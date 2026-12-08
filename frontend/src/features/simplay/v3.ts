import type { V3Target } from './operateApi';

/** A lever is open when it has no unlock rule, or the run has reached its step. The server still decides. */
export function leverUnlockTick(unlock: Record<string, number> | undefined, leverId: string): number | null {
  const at = unlock?.[leverId];
  return typeof at === 'number' && Number.isFinite(at) ? at : null;
}

export function isLeverUnlocked(unlock: Record<string, number> | undefined, leverId: string, tick: number): boolean {
  const at = leverUnlockTick(unlock, leverId);
  return at === null || tick >= at;
}

/** Levers that opened exactly at this step, for the announcement. */
export function newlyUnlocked(unlock: Record<string, number> | undefined, tick: number): string[] {
  return Object.keys(unlock ?? {}).filter((id) => leverUnlockTick(unlock, id) === tick && tick > 0);
}

export type TargetStatus = 'on' | 'off' | 'none';

export function targetStatus(value: number | null | undefined, target: V3Target | undefined): TargetStatus {
  if (!target || typeof value !== 'number' || !Number.isFinite(value)) return 'none';
  const good = target.direction === 'down' ? value <= target.value : value >= target.value;
  return good ? 'on' : 'off';
}
