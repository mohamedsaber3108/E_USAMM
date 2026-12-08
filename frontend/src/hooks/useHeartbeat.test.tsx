import { renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const post = vi.fn();
vi.mock('@/api/client', () => ({ default: { post: (...a: unknown[]) => post(...a) } }));

import { HEARTBEAT_MS, useHeartbeat } from './useHeartbeat';

function setVisibility(state: 'visible' | 'hidden') {
  Object.defineProperty(document, 'visibilityState', { value: state, configurable: true });
}

describe('useHeartbeat', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    post.mockReset();
    post.mockResolvedValue({ status: 204 });
    setVisibility('visible');
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('beats now and every minute while visible', async () => {
    renderHook(() => useHeartbeat(true));
    expect(post).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(HEARTBEAT_MS);
    expect(post).toHaveBeenCalledTimes(2);
    expect(post).toHaveBeenCalledWith('/analytics/heartbeat/');
  });

  it('skips beats while the tab is hidden', async () => {
    setVisibility('hidden');
    renderHook(() => useHeartbeat(true));
    await vi.advanceTimersByTimeAsync(HEARTBEAT_MS * 2);
    expect(post).not.toHaveBeenCalled();
  });

  it('does nothing when inactive and stops when active turns false', async () => {
    const { rerender } = renderHook(({ on }) => useHeartbeat(on), { initialProps: { on: true } });
    rerender({ on: false });
    await vi.advanceTimersByTimeAsync(HEARTBEAT_MS * 2);
    expect(post).toHaveBeenCalledTimes(1);
  });

  it('stops for good after a 404 (flag off)', async () => {
    post.mockRejectedValue({ response: { status: 404 } });
    renderHook(() => useHeartbeat(true));
    await vi.advanceTimersByTimeAsync(HEARTBEAT_MS * 3);
    expect(post).toHaveBeenCalledTimes(1);
  });
});
