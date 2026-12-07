import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import CertificateVerify from './CertificateVerify';

function translate(key: string) {
  const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
  return typeof v === 'string' ? v : key;
}

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: translate, i18n: { language: 'en' } }),
}));
vi.mock('react-helmet-async', () => ({ Helmet: () => null }));
// A plain function (not a spy) rejects, because a spied rejected promise is reported as an unhandled error.
const state = vi.hoisted(() => ({ reject: null as unknown, spy: null as unknown as ReturnType<typeof vi.fn> }));
vi.mock('@/api', async (orig) => {
  const actual = await orig<typeof import('@/api')>();
  state.spy = vi.fn();
  return {
    ...actual,
    certificatesApi: {
      ...actual.certificatesApi,
      verify: (code: string) => (state.reject ? Promise.reject(state.reject) : state.spy(code)),
    },
  };
});

const verify = state.spy;

// The exact body CertificateVerificationView returns (backend/api/courses/views.py).
const flat = {
  certificate_id: 'EUSAM-2026-ABC123',
  user_name: 'Sara Ali',
  course_title: 'SEO 101',
  issued_date: '2026-11-02T10:00:00Z',
  completion_date: '2026-11-01T10:00:00Z',
  final_score: 90,
  is_valid: true,
  is_revoked: false,
};

function show() {
  return render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter initialEntries={['/certificates/verify/code123']}>
        <Routes>
          <Route path="/certificates/verify/:certificate_id" element={<CertificateVerify />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('CertificateVerify reads the real API shape', () => {
  beforeEach(() => {
    state.reject = null;
    verify.mockReset();
  });

  it('valid: verified=true with the flat certificate shows the certificate', async () => {
    verify.mockResolvedValue({
      data: { verified: true, certificate: flat, message: 'Certificate is valid' },
    });
    show();
    expect(await screen.findByText(en.certificates.validCertificate)).toBeTruthy();
    expect(screen.getByText('Sara Ali')).toBeTruthy();
    expect(screen.getByText('SEO 101')).toBeTruthy();
    expect(screen.getByText('90%')).toBeTruthy();
    // The code comes from the URL, because the API does not send it back.
    expect(screen.getByText('code123')).toBeTruthy();
    expect(screen.queryByText(en.certificates.invalidTitle)).toBeNull();
  });

  it('revoked: verified=false with a certificate shows the invalid page and the API message', async () => {
    verify.mockResolvedValue({
      data: {
        verified: false,
        certificate: { ...flat, is_valid: false, is_revoked: true },
        message: 'Certificate has been revoked',
      },
    });
    show();
    expect(await screen.findByText(en.certificates.invalidTitle)).toBeTruthy();
    expect(screen.getByText('Certificate has been revoked')).toBeTruthy();
    expect(screen.queryByText('Sara Ali')).toBeNull();
  });

  it('invalid: a 404 from the API shows the invalid page', async () => {
    state.reject = Object.assign(new Error('Request failed with status code 404'), {
      response: {
        status: 404,
        data: { verified: false, error: 'Certificate not found or is not publicly verifiable' },
      },
    });
    show();
    expect(await screen.findByText(en.certificates.invalidTitle)).toBeTruthy();
    expect(screen.queryByText(en.certificates.validCertificate)).toBeNull();
  });

  it('old response: valid=true with the nested certificate still works', async () => {
    verify.mockResolvedValue({
      data: {
        valid: true,
        certificate: {
          user: { first_name: 'Omar', last_name: 'Said', email: 'o@t.com' },
          course: { title: 'Data 101', slug: 'data-101' },
          completion_date: '2026-11-01T10:00:00Z',
          final_score: null,
          time_spent_minutes: 130,
          total_xp_earned: 500,
          verification_code: 'oldcode',
        },
      },
    });
    show();
    expect(await screen.findByText('Omar Said')).toBeTruthy();
    expect(screen.getByText('Data 101')).toBeTruthy();
    expect(screen.getByText('2h 10m')).toBeTruthy();
    expect(screen.getByText('oldcode')).toBeTruthy();
  });

  it('a response with neither field is not shown as valid', async () => {
    verify.mockResolvedValue({ data: { certificate: flat } });
    show();
    expect(await screen.findByText(en.certificates.invalidTitle)).toBeTruthy();
  });
});
