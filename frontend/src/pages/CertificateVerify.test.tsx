import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import CertificateVerify from './CertificateVerify';
import { certificatesApi, programsApi } from '@/api';

function translate(key: string) {
  const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
  return typeof v === 'string' ? v : key;
}

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: translate, i18n: { language: 'en' } }),
}));
vi.mock('react-helmet-async', () => ({ Helmet: () => null }));
vi.mock('@/api', async (orig) => {
  const actual = await orig<typeof import('@/api')>();
  return {
    ...actual,
    certificatesApi: { ...actual.certificatesApi, verify: vi.fn() },
    programsApi: { ...actual.programsApi, verifyCertificate: vi.fn() },
  };
});

const courseVerify = certificatesApi.verify as unknown as ReturnType<typeof vi.fn>;
const programVerify = programsApi.verifyCertificate as unknown as ReturnType<typeof vi.fn>;

function show() {
  return render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter initialEntries={['/certificates/verify/abc']}>
        <Routes>
          <Route path="/certificates/verify/:certificate_id" element={<CertificateVerify />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('CertificateVerify: program certificates', () => {
  beforeEach(() => {
    courseVerify.mockReset();
    programVerify.mockReset();
  });

  it('falls back to the programs API when the code is not a course certificate', async () => {
    courseVerify.mockRejectedValue({ response: { status: 404 } });
    programVerify.mockResolvedValue({
      data: {
        valid: true,
        certificate: {
          kind: 'program', program_title: 'Marketing Diploma', program_kind: 'diploma',
          recipient_name: 'Sara Ali', issued_at: '2026-12-01T10:00:00Z', verification_code: 'abc',
        },
      },
    });
    show();
    await screen.findByTestId('program-verify');
    expect(screen.getByText('Marketing Diploma')).toBeTruthy();
    expect(screen.getByText('Sara Ali')).toBeTruthy();
    expect(programVerify).toHaveBeenCalledWith('abc');
  });

  it('shows a simulation-verified certificate with its own title', async () => {
    courseVerify.mockRejectedValue({ response: { status: 404 } });
    programVerify.mockResolvedValue({
      data: {
        valid: true,
        certificate: {
          kind: 'simulation', program_title: 'Negotiation verified', program_kind: 'simulation',
          recipient_name: 'Sara Ali', issued_at: '2026-12-01T10:00:00Z', verification_code: 'SIM-AB12',
        },
      },
    });
    show();
    await screen.findByTestId('program-verify');
    expect(screen.getByText(en.certificates.simulationVerifyTitle)).toBeTruthy();
    expect(screen.getByText(en.certificates.simulationCertifies)).toBeTruthy();
    expect(screen.getByText('Negotiation verified')).toBeTruthy();
  });

  it('shows the invalid page when neither API knows the code', async () => {
    courseVerify.mockRejectedValue({ response: { status: 404 } });
    programVerify.mockRejectedValue({ response: { status: 404 } });
    show();
    expect(await screen.findByText(en.certificates.invalidTitle)).toBeTruthy();
    expect(screen.queryByTestId('program-verify')).toBeNull();
  });

  it('shows a revoked program certificate clearly, with only the printed fields', async () => {
    courseVerify.mockRejectedValue({ response: { status: 404 } });
    programVerify.mockResolvedValue({
      data: {
        valid: false, status: 'revoked', message_en: 'Certificate has been revoked', message_ar: 'تم إلغاء هذه الشهادة',
        certificate: {
          kind: 'program', program_title: 'Marketing Diploma', program_kind: 'diploma',
          recipient_name: 'Sara Ali', issued_at: '2026-12-01T10:00:00Z', verification_code: 'abc',
        },
      },
    });
    show();
    await screen.findByTestId('program-verify');
    expect(screen.getByTestId('program-verify-revoked').textContent).toContain(en.programCerts.verifyRevokedTitle);
    expect(screen.getByTestId('program-verify-revoked-note').textContent).toBe('Certificate has been revoked');
    expect(screen.queryByText(en.certificates.validCertificate)).toBeNull();
    expect(screen.getByText('Sara Ali')).toBeTruthy();
    expect(screen.getByText('Marketing Diploma')).toBeTruthy();
  });
});
