import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import Certificates from './Certificates';
import { certificatesApi, programsApi } from '@/api';

const mocks = vi.hoisted(() => ({ lang: 'en' }));

function translate(key: string) {
  const dict = mocks.lang === 'ar' ? ar : en;
  const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
  return typeof v === 'string' ? v : key;
}

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: translate, i18n: { language: mocks.lang } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api', async (orig) => {
  const actual = await orig<typeof import('@/api')>();
  return {
    ...actual,
    certificatesApi: { ...actual.certificatesApi, fetchAll: vi.fn() },
    programsApi: { ...actual.programsApi, myCertificates: vi.fn() },
  };
});

const fetchAll = certificatesApi.fetchAll as unknown as ReturnType<typeof vi.fn>;
const myCertificates = programsApi.myCertificates as unknown as ReturnType<typeof vi.fn>;

const code = 'b'.repeat(64);
const programRow = {
  program_slug: 'marketing-diploma', program_title: 'Marketing Diploma',
  verification_code: code, issued_at: '2026-12-01T10:00:00Z', verify_path: `/certificates/verify/${code}`,
};
const courseCert = {
  id: 1, certificate_id: 'EUSAM-2026-ABCDEF', verification_code: 'c1', course: { id: 3, title: 'SEO 101' },
  completion_date: '2026-11-01T10:00:00Z', final_score: 90, time_spent_minutes: 120,
};

function show() {
  return render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter><Certificates /></MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('Certificates page', () => {
  beforeEach(() => {
    mocks.lang = 'en';
    fetchAll.mockReset();
    myCertificates.mockReset();
  });

  it('lists program certificates beside course certificates, linked to the verify page', async () => {
    fetchAll.mockResolvedValue({ data: [courseCert] });
    myCertificates.mockResolvedValue({ data: { results: [programRow] } });
    show();
    await screen.findByTestId('program-certificates');
    expect(screen.getByText(en.certificates.programSection)).toBeTruthy();
    expect(screen.getByText('Marketing Diploma')).toBeTruthy();
    expect(screen.getAllByText('SEO 101').length).toBeGreaterThan(0);
    expect(screen.getByRole('link', { name: en.certificates.programView })).toHaveAttribute(
      'href', `/certificates/verify/${code}`,
    );
  });

  it('shows program certificates even when there is no course certificate (no empty state)', async () => {
    fetchAll.mockResolvedValue({ data: [] });
    myCertificates.mockResolvedValue({ data: { results: [programRow] } });
    show();
    await screen.findByTestId('program-certificates');
    expect(screen.queryByText(en.certificates.noCertificates)).toBeNull();
  });

  it('hides the program section when the programs API answers 404', async () => {
    fetchAll.mockResolvedValue({ data: [courseCert] });
    myCertificates.mockRejectedValue({ response: { status: 404 } });
    show();
    await screen.findByText('SEO 101', { selector: 'h3' });
    expect(screen.queryByTestId('program-certificates')).toBeNull();
  });

  it('renders the section title in Arabic', async () => {
    mocks.lang = 'ar';
    fetchAll.mockResolvedValue({ data: [] });
    myCertificates.mockResolvedValue({ data: { results: [programRow] } });
    show();
    expect(await screen.findByText(ar.certificates.programSection)).toBeTruthy();
  });

  it('shows program, simulation and course certificates in one page (EN and AR)', async () => {
    const simRow = {
      kind: 'simulation', program_slug: null, program_title: 'Negotiation verified',
      verification_code: 'SIM-AB12', issued_at: '2026-12-02T10:00:00Z', verify_path: '/certificates/verify/SIM-AB12',
    };
    fetchAll.mockResolvedValue({ data: [courseCert] });
    myCertificates.mockResolvedValue({ data: { results: [simRow, { ...programRow, kind: 'program' }] } });
    show();
    await screen.findByTestId('program-certificates');
    expect(screen.getByText(en.certificates.simulationSection)).toBeTruthy();
    expect(screen.getByTestId('cert-kind-simulation').textContent).toBe(en.certificates.kindSimulation);
    expect(screen.getByText('Negotiation verified')).toBeTruthy();
    expect(screen.getByText('Marketing Diploma')).toBeTruthy();
    expect(screen.getAllByText('SEO 101').length).toBeGreaterThan(0);
  });

  it('simulation section title is Arabic in Arabic', async () => {
    mocks.lang = 'ar';
    fetchAll.mockResolvedValue({ data: [] });
    myCertificates.mockResolvedValue({
      data: { results: [{ ...programRow, kind: 'simulation', program_slug: null }] },
    });
    show();
    expect(await screen.findByText(ar.certificates.simulationSection)).toBeTruthy();
    expect(screen.getByTestId('cert-kind-simulation').textContent).toBe(ar.certificates.kindSimulation);
  });

  it('has matching en/ar keys for the new text', () => {
    const pick = (o: Record<string, string>) => Object.keys(o).filter((k) => k.startsWith('program')).sort();
    expect(pick(ar.certificates as Record<string, string>)).toEqual(pick(en.certificates as Record<string, string>));
    const cert = (o: Record<string, string>) => Object.keys(o).filter((k) => k.startsWith('certificate')).sort();
    expect(cert(ar.programs as Record<string, string>)).toEqual(cert(en.programs as Record<string, string>));
  });
});
