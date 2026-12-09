import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminStaffMFA, { secretFromUri } from './AdminStaffMFA';
import StaffStepUp from '@/components/admin/StaffStepUp';
import { staffMfaApi } from '@/api';

let mockLang = 'en';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: true }, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => (o ? `${key}${JSON.stringify(o)}` : key),
    i18n: { language: mockLang },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api', () => ({
  staffMfaApi: { status: vi.fn(), enrol: vi.fn(), confirm: vi.fn(), verify: vi.fn() },
}));

const base = { window_minutes: 10, recovery_codes_left: 10, required: false };
const wrap = (ui: React.ReactNode) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
};

function flat(o: unknown, p = ''): string[] {
  return Object.entries(o as Record<string, unknown>).flatMap(([k, v]) =>
    typeof v === 'object' && v ? flat(v, `${p}${k}.`) : [`${p}${k}`],
  );
}

beforeEach(() => {
  mockLang = 'en';
  Object.values(staffMfaApi).forEach((f) => vi.mocked(f).mockReset());
});

describe('i18n', () => {
  it('has the same staffMfa keys in EN and AR and a nav label', () => {
    expect(flat((en as any).staffMfa).sort()).toEqual(flat((ar as any).staffMfa).sort());
    expect((en as any).adminNav.items.staffMfa).toBeTruthy();
    expect((ar as any).adminNav.items.staffMfa).toBeTruthy();
    expect(JSON.stringify((en as any).staffMfa).toLowerCase()).not.toContain('coming soon');
  });
});

describe('secretFromUri', () => {
  it('reads the key', () => {
    expect(secretFromUri('otpauth://totp/x?secret=ABC234&issuer=E')).toBe('ABC234');
    expect(secretFromUri('otpauth://totp/x')).toBe('');
  });
});

describe('AdminStaffMFA enrolment', () => {
  it('start, confirm, then shows recovery codes once', async () => {
    vi.mocked(staffMfaApi.status).mockResolvedValue({ data: { ...base, enrolled: false, verified_recently: false } } as never);
    vi.mocked(staffMfaApi.enrol).mockResolvedValue({ data: { otpauth_uri: 'otpauth://totp/x?secret=JBSWY3DP' } } as never);
    vi.mocked(staffMfaApi.confirm).mockResolvedValue({ data: { recovery_codes: ['aaaa-bbbb-cccc'] } } as never);
    wrap(<AdminStaffMFA />);
    const start = await screen.findByText('staffMfa.start');
    expect((start as HTMLButtonElement).disabled).toBe(true); // no password yet
    fireEvent.change(screen.getByLabelText('staffMfa.passwordLabel'), { target: { value: 'pw12345!' } });
    fireEvent.click(start);
    expect((await screen.findByTestId('staffmfa-key')).textContent).toBe('JBSWY3DP');
    expect(staffMfaApi.enrol).toHaveBeenCalledWith('pw12345!');
    fireEvent.change(screen.getByLabelText('staffMfa.codeLabel'), { target: { value: '123456' } });
    fireEvent.click(screen.getByText('staffMfa.confirm'));
    expect(await screen.findByText('aaaa-bbbb-cccc')).toBeTruthy();
    expect(staffMfaApi.confirm).toHaveBeenCalledWith('123456');
  });

  it('shows a wrong-code message', async () => {
    vi.mocked(staffMfaApi.status).mockResolvedValue({ data: { ...base, enrolled: false, verified_recently: false } } as never);
    vi.mocked(staffMfaApi.enrol).mockResolvedValue({ data: { otpauth_uri: 'otpauth://totp/x?secret=AAAA' } } as never);
    vi.mocked(staffMfaApi.confirm).mockRejectedValue({ response: { status: 400 } });
    wrap(<AdminStaffMFA />);
    fireEvent.change(await screen.findByLabelText('staffMfa.passwordLabel'), { target: { value: 'pw12345!' } });
    fireEvent.click(await screen.findByText('staffMfa.start'));
    fireEvent.change(await screen.findByLabelText('staffMfa.codeLabel'), { target: { value: '000000' } });
    fireEvent.click(screen.getByText('staffMfa.confirm'));
    expect((await screen.findByRole('alert')).textContent).toBe('staffMfa.invalidCode');
  });

  it('shows a wrong-password message', async () => {
    vi.mocked(staffMfaApi.status).mockResolvedValue({ data: { ...base, enrolled: false, verified_recently: false } } as never);
    vi.mocked(staffMfaApi.enrol).mockRejectedValue({ response: { status: 403, data: { detail: 'invalid_password' } } });
    wrap(<AdminStaffMFA />);
    fireEvent.change(await screen.findByLabelText('staffMfa.passwordLabel'), { target: { value: 'nope' } });
    fireEvent.click(await screen.findByText('staffMfa.start'));
    expect((await screen.findByRole('alert')).textContent).toBe('staffMfa.invalidPassword');
  });

  it('is RTL in Arabic', async () => {
    mockLang = 'ar';
    vi.mocked(staffMfaApi.status).mockResolvedValue({ data: { ...base, enrolled: true, verified_recently: false } } as never);
    wrap(<AdminStaffMFA />);
    await screen.findByTestId('staffmfa-enrolled');
    expect(screen.getByTestId('staffmfa-root').getAttribute('dir')).toBe('rtl');
  });
});

describe('StaffStepUp', () => {
  it('points to enrolment when not enrolled', async () => {
    vi.mocked(staffMfaApi.status).mockResolvedValue({ data: { ...base, enrolled: false, verified_recently: false } } as never);
    wrap(<StaffStepUp />);
    const note = await screen.findByTestId('stepup-not-enrolled');
    expect(note.querySelector('a')?.getAttribute('href')).toBe('/admin/staff-mfa');
  });

  it('shows the prompt, sends the code, and handles lock', async () => {
    vi.mocked(staffMfaApi.status).mockResolvedValue({ data: { ...base, enrolled: true, verified_recently: false } } as never);
    vi.mocked(staffMfaApi.verify).mockRejectedValue({ response: { status: 429 } });
    wrap(<StaffStepUp />);
    fireEvent.change(await screen.findByLabelText('staffMfa.codeLabel'), { target: { value: '123456' } });
    fireEvent.click(screen.getByText('staffMfa.verify'));
    await waitFor(() => expect(staffMfaApi.verify).toHaveBeenCalledWith({ code: '123456' }));
    expect((await screen.findByRole('alert')).textContent).toBe('staffMfa.locked');
  });

  it('accepts a recovery code', async () => {
    vi.mocked(staffMfaApi.status).mockResolvedValue({ data: { ...base, enrolled: true, verified_recently: false } } as never);
    vi.mocked(staffMfaApi.verify).mockResolvedValue({ data: { verified: true } } as never);
    wrap(<StaffStepUp />);
    fireEvent.click(await screen.findByText('staffMfa.useRecovery'));
    fireEvent.change(screen.getByLabelText('staffMfa.recoveryLabel'), { target: { value: 'aaaa-bbbb-cccc' } });
    fireEvent.click(screen.getByText('staffMfa.verify'));
    await waitFor(() => expect(staffMfaApi.verify).toHaveBeenCalledWith({ recovery_code: 'aaaa-bbbb-cccc' }));
  });

  it('shows fresh state with no form', async () => {
    vi.mocked(staffMfaApi.status).mockResolvedValue({ data: { ...base, enrolled: true, verified_recently: true } } as never);
    wrap(<StaffStepUp />);
    await screen.findByTestId('stepup-fresh');
    expect(screen.queryByTestId('stepup-form')).toBeNull();
  });
});
