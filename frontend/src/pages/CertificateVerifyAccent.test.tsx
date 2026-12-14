import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import CertificateVerify from './CertificateVerify';
import { certificatesApi, programsApi } from '@/api';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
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

function show(accent: string | null | undefined, kind = 'simulation') {
  courseVerify.mockRejectedValue({ response: { status: 404 } });
  programVerify.mockResolvedValue({
    data: {
      valid: true,
      certificate: {
        kind, program_title: 'T', program_kind: kind, recipient_name: 'Sara Ali',
        issued_at: '2026-12-01T10:00:00Z', verification_code: 'SIM-AB12', accent_color: accent,
      },
    },
  });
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

describe('CertificateVerify: simulation accent colour', () => {
  it('uses the template colour on a simulation certificate', async () => {
    show('#112233');
    const header = await screen.findByTestId('program-verify-header');
    expect(header.style.background).not.toBe('');
  });

  it('ignores a missing or invalid colour and a program certificate', async () => {
    const a = show('red;x');
    expect((await screen.findByTestId('program-verify-header')).getAttribute('style')).toBeNull();
    a.unmount();
    show('#112233', 'program');
    expect((await screen.findByTestId('program-verify-header')).getAttribute('style')).toBeNull();
  });
});
