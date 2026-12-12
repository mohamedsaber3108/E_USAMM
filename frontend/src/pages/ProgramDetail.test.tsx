import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import ProgramDetail from './ProgramDetail';
import { programsApi } from '@/api';

let lang = 'en';
let authed = true;

function translate(key: string, opts?: Record<string, unknown>) {
  const dict = lang === 'ar' ? ar : en;
  const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
  if (typeof v !== 'string') return key;
  return v.replace('{{count}}', String(opts?.count ?? ''));
}

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: translate, i18n: { language: lang } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: authed }),
}));
vi.mock('@/api', async (orig) => {
  const actual = await orig<typeof import('@/api')>();
  return { ...actual, programsApi: { list: vi.fn(), detail: vi.fn(), enroll: vi.fn(), mine: vi.fn() } };
});

const detail = programsApi.detail as unknown as ReturnType<typeof vi.fn>;
const enroll = programsApi.enroll as unknown as ReturnType<typeof vi.fn>;

const base = {
  slug: 'marketing-diploma', kind: 'diploma', title: 'Marketing Diploma', title_en: 'Marketing Diploma',
  title_ar: 'دبلوم التسويق', description: 'Learn marketing.', outcomes: ['Plan a campaign'],
  level: 'beginner', duration_hours: 40, access_mode: 'free', item_count: 2,
  items: [
    { order: 1, required: true, status: 'completed', locked: false, type: 'course', slug: 'seo-101', title: 'SEO 101' },
    { order: 2, required: true, status: 'not_started', locked: true, type: 'simulation', slug: 'launch-sim', title: 'Launch Sim' },
  ],
  enrollment: null,
};

function show() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/programs/marketing-diploma']}>
        <Routes>
          <Route path="/programs/:slug" element={<ProgramDetail />} />
          <Route path="/login" element={<div>login page</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  lang = 'en';
  authed = true;
  detail.mockReset();
  enroll.mockReset();
});

describe('ProgramDetail', () => {
  it('shows outcomes, item states and the enrol button (EN)', async () => {
    detail.mockResolvedValue({ data: base });
    show();
    expect(await screen.findByText('Plan a campaign')).toBeTruthy();
    expect(screen.getAllByTestId('program-item')).toHaveLength(2);
    expect(screen.getByText(en.programs.stateCompleted)).toBeTruthy();
    expect(screen.getByText(en.programs.stateLocked)).toBeTruthy();
    expect(screen.getByRole('button', { name: en.programs.enroll })).toBeTruthy();
  });

  it('renders Arabic with dir=rtl', async () => {
    lang = 'ar';
    detail.mockResolvedValue({ data: base });
    const { container } = show();
    expect(await screen.findByText('دبلوم التسويق')).toBeTruthy();
    expect(screen.getByRole('button', { name: ar.programs.enroll })).toBeTruthy();
    expect(container.querySelector('[dir="rtl"]')).not.toBeNull();
  });

  it('enrol calls the API', async () => {
    detail.mockResolvedValue({ data: base });
    enroll.mockResolvedValue({ data: { status: 'active' } });
    show();
    fireEvent.click(await screen.findByRole('button', { name: en.programs.enroll }));
    await waitFor(() => expect(enroll).toHaveBeenCalledWith('marketing-diploma'));
  });

  it('403 age_confirmation_required shows the 18+ box; ticking it retries with confirm_18', async () => {
    detail.mockResolvedValue({ data: base });
    enroll
      .mockRejectedValueOnce({ response: { status: 403, data: { code: 'age_confirmation_required' } } })
      .mockResolvedValueOnce({ data: { status: 'active' } });
    show();
    fireEvent.click(await screen.findByRole('button', { name: en.programs.enroll }));
    const box = await screen.findByLabelText(en.legalConsent.ageConfirm);
    expect(screen.getByText(en.programs.enrollNeedAge)).toBeTruthy();
    fireEvent.click(box);
    await waitFor(() => expect(enroll).toHaveBeenLastCalledWith('marketing-diploma', { confirm_18: true }));
    await waitFor(() => expect(screen.queryByTestId('program-age-gate')).toBeNull());
  });

  it('age box is Arabic in Arabic', async () => {
    lang = 'ar';
    detail.mockResolvedValue({ data: base });
    enroll.mockRejectedValue({ response: { status: 403, data: { code: 'age_confirmation_required' } } });
    show();
    fireEvent.click(await screen.findByRole('button', { name: ar.programs.enroll }));
    expect(await screen.findByLabelText(ar.legalConsent.ageConfirm)).toBeTruthy();
    expect(screen.getByText(ar.programs.enrollNeedAge)).toBeTruthy();
  });

  it('signed-out user is sent to login, no enrol call', async () => {
    authed = false;
    detail.mockResolvedValue({ data: base });
    show();
    fireEvent.click(await screen.findByRole('button', { name: en.programs.enroll }));
    expect(await screen.findByText('login page')).toBeTruthy();
    expect(enroll).not.toHaveBeenCalled();
  });

  it('paid program shows the purchase-required state, no enrol button', async () => {
    detail.mockResolvedValue({ data: { ...base, access_mode: 'paid' } });
    show();
    expect(await screen.findByText(en.programs.purchaseRequired)).toBeTruthy();
    expect(screen.queryByRole('button', { name: en.programs.enroll })).toBeNull();
  });

  it('a 402 from enrol shows the purchase-required state', async () => {
    detail.mockResolvedValue({ data: base });
    enroll.mockRejectedValue({ response: { status: 402, data: { code: 'purchase_required' } } });
    show();
    fireEvent.click(await screen.findByRole('button', { name: en.programs.enroll }));
    expect(await screen.findByText(en.programs.purchaseRequired)).toBeTruthy();
  });

  it('shows "Certificate earned" with a verify link when the enrollment has a certificate', async () => {
    const code = 'a'.repeat(64);
    detail.mockResolvedValue({
      data: {
        ...base,
        enrollment: {
          status: 'completed', progress_percentage: 100, enrolled_at: 'x', completed_at: 'y',
          certificate: { verification_code: code, issued_at: 'z', verify_path: `/certificates/verify/${code}` },
        },
      },
    });
    show();
    const badge = await screen.findByTestId('program-certificate');
    expect(badge.textContent).toContain(en.programs.certificateEarned);
    expect(screen.getByRole('link', { name: en.programs.certificateView })).toHaveAttribute(
      'href', `/certificates/verify/${code}`,
    );
  });

  it('shows the earned text in Arabic', async () => {
    lang = 'ar';
    detail.mockResolvedValue({
      data: {
        ...base,
        enrollment: {
          status: 'completed', progress_percentage: 100, enrolled_at: 'x', completed_at: 'y',
          certificate: { verification_code: 'c', issued_at: 'z', verify_path: '/certificates/verify/c' },
        },
      },
    });
    show();
    expect(await screen.findByText(ar.programs.certificateEarned)).toBeTruthy();
  });

  it('shows no certificate badge while the program is not finished', async () => {
    detail.mockResolvedValue({
      data: { ...base, enrollment: { status: 'active', progress_percentage: 50, enrolled_at: 'x', completed_at: null, certificate: null } },
    });
    show();
    await screen.findByText(en.programs.enrolled, { exact: false });
    expect(screen.queryByTestId('program-certificate')).toBeNull();
  });

  it('shows why the certificate is held, in plain words, and no earned badge (RQ-082)', async () => {
    detail.mockResolvedValue({
      data: {
        ...base,
        enrollment: {
          status: 'completed', progress_percentage: 100, enrolled_at: 'x', completed_at: 'y', certificate: null,
          certificate_hold: { reasons: [{ code: 'exam', en: 'The final exam is not passed yet.', ar: 'لم تجتز الاختبار النهائي بعد.' }] },
        },
      },
    });
    show();
    const box = await screen.findByTestId('program-certificate-hold');
    expect(box.textContent).toContain(en.programCerts.holdTitle);
    expect(box.textContent).toContain('The final exam is not passed yet.');
    expect(box.textContent).toContain(en.programCerts.holdNext);
    expect(screen.getByRole('link', { name: en.programCerts.holdContact })).toHaveAttribute('href', '/contact');
    expect(screen.queryByTestId('program-certificate')).toBeNull();
  });

  it('marks the capstone item and shows the note until it is done (EN and AR)', async () => {
    const items = [base.items[0], { ...base.items[1], locked: false, capstone: true }];
    detail.mockResolvedValue({ data: { ...base, items } });
    show();
    expect((await screen.findByTestId('program-capstone')).textContent).toContain(en.programs.capstone);
    expect(screen.getByTestId('program-capstone-note').textContent).toBe(en.programs.capstoneNote);
  });

  it('capstone label is Arabic in Arabic', async () => {
    lang = 'ar';
    const items = [base.items[0], { ...base.items[1], locked: false, capstone: true }];
    detail.mockResolvedValue({ data: { ...base, items } });
    show();
    expect((await screen.findByTestId('program-capstone')).textContent).toContain(ar.programs.capstone);
  });

  it('no capstone note once the capstone is completed', async () => {
    const items = [base.items[0], { ...base.items[1], locked: false, capstone: true, status: 'completed' }];
    detail.mockResolvedValue({ data: { ...base, items } });
    show();
    await screen.findByTestId('program-capstone');
    expect(screen.queryByTestId('program-capstone-note')).toBeNull();
  });

  it('a 404 (flag off) shows the not-available page', async () => {
    detail.mockRejectedValue({ response: { status: 404 } });
    show();
    expect(await screen.findByText(en.programs.unavailableTitle)).toBeTruthy();
  });
});
