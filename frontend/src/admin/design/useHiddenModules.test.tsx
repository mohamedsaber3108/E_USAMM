import { describe, it, expect, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';

const modules = vi.fn();
vi.mock('@/api/admin', () => ({ adminApi: { modules: () => modules() } }));

import { useHiddenModules } from './useHiddenModules';

describe('useHiddenModules', () => {
  it('returns the keys the server marks not visible', async () => {
    modules.mockResolvedValue({
      data: { modules: [{ key: 'bundles', visible: false, reason: 'disabled' }, { key: 'courses', visible: true, reason: '' }] },
    });
    const { result } = renderHook(() => useHiddenModules(true));
    await waitFor(() => expect(result.current).toEqual(['bundles']));
  });

  it('hides nothing when the call fails', async () => {
    modules.mockRejectedValue(new Error('down'));
    const { result } = renderHook(() => useHiddenModules(true));
    await waitFor(() => expect(modules).toHaveBeenCalled());
    expect(result.current).toEqual([]);
  });

  it('makes no call when not staff', () => {
    modules.mockClear();
    renderHook(() => useHiddenModules(false));
    expect(modules).not.toHaveBeenCalled();
  });
});
