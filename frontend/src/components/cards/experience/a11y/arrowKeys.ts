import type { KeyboardEvent } from 'react';

/**
 * Keyboard model of the card blocks (P27-07a): arrow keys step through a group, Home and End jump,
 * Enter and Space use the native button, Esc leaves the group and gives focus back to the caller.
 * In a right-to-left language the left arrow moves forward.
 * Pure: returns the next index, or null when the key is not ours.
 */
export function nextIndex(key: string, current: number, count: number, rtl: boolean): number | null {
  if (count <= 0) return null;
  const fwd = rtl ? 'ArrowLeft' : 'ArrowRight';
  const back = rtl ? 'ArrowRight' : 'ArrowLeft';
  if (key === fwd || key === 'ArrowDown') return Math.min(current + 1, count - 1);
  if (key === back || key === 'ArrowUp') return Math.max(current - 1, 0);
  if (key === 'Home') return 0;
  if (key === 'End') return count - 1;
  return null;
}

/**
 * onKeyDown handler for a button group. `pick` selects the item; focus follows the selection.
 * `onEscape` (optional) runs on Esc, for example to return focus to the block frame.
 */
export function groupKeyHandler(opts: {
  current: number;
  count: number;
  rtl: boolean;
  pick: (i: number) => void;
  onEscape?: () => void;
}) {
  return (e: KeyboardEvent<HTMLElement>) => {
    if (e.key === 'Escape') {
      opts.onEscape?.();
      return;
    }
    const next = nextIndex(e.key, opts.current, opts.count, opts.rtl);
    if (next === null) return;
    e.preventDefault();
    opts.pick(next);
    const buttons = e.currentTarget.querySelectorAll<HTMLElement>('button');
    buttons[next]?.focus();
  };
}
