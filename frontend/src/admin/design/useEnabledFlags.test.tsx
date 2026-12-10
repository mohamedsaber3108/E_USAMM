import { describe, it, expect, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { adminApi } from '@/api/admin';
import { useEnabledFlags } from './useEnabledFlags';

vi.mock('@/api/admin', () => ({
  adminApi: { featureFlags: { list: vi.fn() }, certRulesProbe: vi.fn() },
}));

const list = adminApi.featureFlags.list as unknown as ReturnType<typeof vi.fn>;
const probe = (adminApi as unknown as { certRulesProbe: ReturnType<typeof vi.fn> }).certRulesProbe;

describe('useEnabledFlags: certificate rules switch (RQ-082)', () => {
  it('is on only when the staff overview answers', async () => {
    list.mockResolvedValue({ data: { modules: [] } });
    probe.mockResolvedValue({ data: {} });
    const on = renderHook(() => useEnabledFlags(true));
    await waitFor(() => expect(on.result.current.loaded).toBe(true));
    expect(on.result.current.isOn('PROGRAMS_CERT_RULES_ENABLED')).toBe(true);

    probe.mockRejectedValue({ response: { status: 404 } });
    const off = renderHook(() => useEnabledFlags(true));
    await waitFor(() => expect(off.result.current.loaded).toBe(true));
    expect(off.result.current.isOn('PROGRAMS_CERT_RULES_ENABLED')).toBe(false);
  });
});
