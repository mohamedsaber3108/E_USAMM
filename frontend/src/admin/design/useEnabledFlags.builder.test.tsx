import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { adminApi } from '@/api/admin';
import { resetCertRulesProbe, useEnabledFlags } from './useEnabledFlags';

vi.mock('@/api/admin', () => ({
  adminApi: { featureFlags: { list: vi.fn() }, certRulesProbe: vi.fn(), builderProbe: vi.fn() },
}));

const list = adminApi.featureFlags.list as unknown as ReturnType<typeof vi.fn>;
const cert = adminApi.certRulesProbe as unknown as ReturnType<typeof vi.fn>;
const builder = adminApi.builderProbe as unknown as ReturnType<typeof vi.fn>;

describe('useEnabledFlags: program builder switch (B2)', () => {
  beforeEach(() => {
    resetCertRulesProbe();
    list.mockReset().mockResolvedValue({ data: { modules: [] } });
    cert.mockReset().mockRejectedValue({ response: { status: 404 } });
    builder.mockReset();
  });
  it('is on only when the builder API answers', async () => {
    builder.mockResolvedValue({ data: {} });
    const on = renderHook(() => useEnabledFlags(true));
    await waitFor(() => expect(on.result.current.loaded).toBe(true));
    expect(on.result.current.isOn('PROGRAM_BUILDER_ENABLED')).toBe(true);
    expect(on.result.current.isOn('PROGRAMS_CERT_RULES_ENABLED')).toBe(false);
  });
  it('is off when the builder API answers 404', async () => {
    builder.mockRejectedValue({ response: { status: 404 } });
    const off = renderHook(() => useEnabledFlags(true));
    await waitFor(() => expect(off.result.current.loaded).toBe(true));
    expect(off.result.current.isOn('PROGRAM_BUILDER_ENABLED')).toBe(false);
  });
});
