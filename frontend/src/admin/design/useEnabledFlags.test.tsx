import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { adminApi } from '@/api/admin';
import { resetCertRulesProbe, useEnabledFlags } from './useEnabledFlags';

vi.mock('@/api/admin', () => ({
  adminApi: { featureFlags: { list: vi.fn() }, certRulesProbe: vi.fn(), assignmentsProbe: vi.fn() },
}));

const list = adminApi.featureFlags.list as unknown as ReturnType<typeof vi.fn>;
const probe = (adminApi as unknown as { certRulesProbe: ReturnType<typeof vi.fn> }).certRulesProbe;

describe('useEnabledFlags: certificate rules switch (RQ-082)', () => {
  beforeEach(() => {
    resetCertRulesProbe();
    probe.mockReset();
  });
  it('is on only when the staff overview answers', async () => {
    list.mockResolvedValue({ data: { modules: [] } });
    probe.mockResolvedValue({ data: {} });
    const on = renderHook(() => useEnabledFlags(true));
    await waitFor(() => expect(on.result.current.loaded).toBe(true));
    expect(on.result.current.isOn('PROGRAMS_CERT_RULES_ENABLED')).toBe(true);

    expect(probe).toHaveBeenCalledTimes(1);

    // A second admin page load in the same session does not probe again.
    const again = renderHook(() => useEnabledFlags(true));
    await waitFor(() => expect(again.result.current.loaded).toBe(true));
    expect(probe).toHaveBeenCalledTimes(1);
    expect(again.result.current.isOn('PROGRAMS_CERT_RULES_ENABLED')).toBe(true);

    resetCertRulesProbe();
    probe.mockRejectedValue({ response: { status: 404 } });
    const off = renderHook(() => useEnabledFlags(true));
    await waitFor(() => expect(off.result.current.loaded).toBe(true));
    expect(off.result.current.isOn('PROGRAMS_CERT_RULES_ENABLED')).toBe(false);
  });

  it('DECKS_ENABLED is on only when the staff deck list answers (E6)', async () => {
    const decks = vi.fn();
    (adminApi as unknown as { decksProbe: unknown }).decksProbe = decks;
    list.mockResolvedValue({ data: { modules: [] } });
    probe.mockRejectedValue({ response: { status: 404 } });
    resetCertRulesProbe();
    decks.mockResolvedValue({ data: [] });
    const on = renderHook(() => useEnabledFlags(true));
    await waitFor(() => expect(on.result.current.loaded).toBe(true));
    expect(on.result.current.isOn('DECKS_ENABLED')).toBe(true);

    resetCertRulesProbe();
    decks.mockRejectedValue({ response: { status: 404 } });
    const off = renderHook(() => useEnabledFlags(true));
    await waitFor(() => expect(off.result.current.loaded).toBe(true));
    expect(off.result.current.isOn('DECKS_ENABLED')).toBe(false);
  });

  it('turns the assignments flag on only when the grading queue probe answers (WG-1)', async () => {
    list.mockResolvedValue({ data: { modules: [] } });
    probe.mockRejectedValue({ response: { status: 404 } });
    const aProbe = (adminApi as unknown as { assignmentsProbe: ReturnType<typeof vi.fn> }).assignmentsProbe;
    resetCertRulesProbe();
    aProbe.mockResolvedValue({ data: { results: [] } });
    const on = renderHook(() => useEnabledFlags(true));
    await waitFor(() => expect(on.result.current.loaded).toBe(true));
    expect(on.result.current.isOn('PROGRAMS_ASSIGNMENTS_ENABLED')).toBe(true);

    resetCertRulesProbe();
    aProbe.mockRejectedValue({ response: { status: 404 } });
    const off = renderHook(() => useEnabledFlags(true));
    await waitFor(() => expect(off.result.current.loaded).toBe(true));
    expect(off.result.current.isOn('PROGRAMS_ASSIGNMENTS_ENABLED')).toBe(false);
  });
});
