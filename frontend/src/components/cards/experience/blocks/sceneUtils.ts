import type { SceneBeat, SceneElement, SceneSpec } from '../types';

/** Ids the beat points at with highlight or pulse. */
export function focusIds(beat: SceneBeat | undefined): Set<string> {
  const ids = new Set<string>();
  for (const o of beat?.ops ?? []) {
    if (o.op === 'highlight' || o.op === 'pulse') ids.add(o.target);
  }
  return ids;
}

/** Ids that a later beat adds. They stay hidden until that beat is reached. */
export function notYetAdded(spec: SceneSpec, beatIndex: number): Set<string> {
  const ids = new Set<string>();
  spec.beats.forEach((b, i) => {
    if (i > beatIndex) for (const o of b.ops) if (o.op === 'add') ids.add(o.target);
  });
  return ids;
}

/** Connect ops from the first beat up to and including this one. */
export function connectionsUpTo(spec: SceneSpec, beatIndex: number): Array<{ from: string; to: string }> {
  const out: Array<{ from: string; to: string }> = [];
  spec.beats.slice(0, beatIndex + 1).forEach(b => {
    for (const o of b.ops) if (o.op === 'connect' && o.to) out.push({ from: o.target, to: o.to });
  });
  return out;
}

export function byPosition(a: SceneElement, b: SceneElement): number {
  return a.y - b.y || a.x - b.x;
}
