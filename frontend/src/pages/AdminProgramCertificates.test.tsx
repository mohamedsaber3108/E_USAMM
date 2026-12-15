import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import client from '@/api/client';
import { programCertsApi } from '@/api/programCerts';
import AdminProgramCertificates from './AdminProgramCertificates';
import AdminCertificateOverview from './AdminCertificateOverview';
import { ADMIN_NAV_GROUPS, isNavItemVisible } from '@/admin/design/navConfig';
import en from '@/i18n/en.json';

let lang = 'en';

function translate(key: string, opts?: Record<string, unknown>) {
  const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
  const plural = (opts?.count as number | undefined) === 1 ? `${key}_one` : `${key}_other`;
  const pv = plural.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
  const s = typeof pv === 'string' ? pv : typeof v === 'string' ? v : key;
  return s.replace(/\{\{(\w+)\}\}/g, (_, n) => String(opts?.[n] ?? ''));
}

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: translate, i18n: { language: lang } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/admin/StaffStepUp', () => ({ default: () => <div data-testid="stepup" /> }));
vi.mock('@/api/client', () => ({ default: { get: vi.fn() } }));
vi.mock('@/api/programCerts', async (orig) => {
  const actual = await orig<typeof import('@/api/programCerts')>();
  return {
    ...actual,
    programCertsApi: { rule: vi.fn(), setRule: vi.fn(), preview: vi.fn(), approve: vi.fn(), overview: vi.fn() },
  };
});

const api = programCertsApi as unknown as Record<string, ReturnType<typeof vi.fn>>;
const get = client.get as unknown as ReturnType<typeof vi.fn>;

const rule = { cohort: 7, min_attendance_percent: 80, require_assignments: true, require_exam: false, require_approval: true };
const preview = {
  rule,
  eligible: 1,
  rows: [
    { user: 11, email: 'ready@t.com', eligible: true, reasons: [], reason_labels: [] },
    {
      user: 12, email: 'held@t.com', eligible: false, reasons: ['attendance'],
      reason_labels: [{ code: 'attendance', en: 'Attendance is below the required percent.', ar: 'نسبة الحضور أقل من المطلوب.' }],
    },
  ],
};

function wrap(node: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{node}</MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  lang = 'en';
  Object.values(api).forEach((f) => f.mockReset());
  get.mockReset();
  get.mockResolvedValue({ data: { results: [{ id: 7, name: 'Spring', program_title_en: 'Marketing', program_title_ar: 'التسويق' }] } });
  api.overview.mockResolvedValue({ data: { programs: [], sponsors: [] } });
  api.rule.mockResolvedValue({ data: { rule } });
  api.preview.mockResolvedValue({ data: preview });
});

async function openCohort() {
  const select = await screen.findByLabelText(en.programCerts.pickCohort);
  fireEvent.change(select, { target: { value: '7' } });
}

describe('AdminProgramCertificates', () => {
  it('shows held learners with their reasons and approves only the ready one after a confirm', async () => {
    api.approve.mockResolvedValue({ data: { issued: [11], skipped: [] } });
    wrap(<AdminProgramCertificates />);
    await openCohort();
    expect(await screen.findByText('Attendance is below the required percent.')).toBeTruthy();
    expect(screen.getByTestId('stepup')).toBeTruthy();
    // The held learner has no checkbox; the ready one does.
    expect(screen.queryByLabelText('held@t.com')).toBeNull();
    fireEvent.click(screen.getByLabelText('ready@t.com'));
    fireEvent.click(screen.getByTestId('cert-approve'));
    expect(api.approve).not.toHaveBeenCalled();
    fireEvent.click(screen.getByTestId('cert-confirm-yes'));
    await waitFor(() => expect(api.approve).toHaveBeenCalledWith(7, [11]));
    expect((await screen.findByTestId('cert-message')).textContent).toContain('1 certificate issued.');
  });

  it('shows the step-up prompt message when the server asks for a fresh code', async () => {
    api.approve.mockRejectedValue({ response: { status: 403, data: { detail: 'Recent second-factor verification required.' } } });
    wrap(<AdminProgramCertificates />);
    await openCohort();
    fireEvent.click(await screen.findByLabelText('ready@t.com'));
    fireEvent.click(screen.getByTestId('cert-approve'));
    fireEvent.click(screen.getByTestId('cert-confirm-yes'));
    expect((await screen.findByTestId('cert-error')).textContent).toBe(en.programCerts.stepUpNeeded);
  });

  it('shows Arabic reasons and right-to-left direction', async () => {
    lang = 'ar';
    const { container } = wrap(<AdminProgramCertificates />);
    await openCohort();
    expect(await screen.findByText('نسبة الحضور أقل من المطلوب.')).toBeTruthy();
    expect(container.querySelector('[data-testid="cert-approval"]')?.getAttribute('dir')).toBe('rtl');
  });

  it('says the feature is not on when the server answers 404', async () => {
    api.overview.mockRejectedValue({ response: { status: 404 } });
    wrap(<AdminProgramCertificates />);
    expect((await screen.findByTestId('cert-off')).textContent).toBe(en.programCerts.notOn);
  });
});

describe('AdminCertificateOverview', () => {
  it('shows program counts and a suppressed sponsor without numbers', async () => {
    api.overview.mockResolvedValue({
      data: {
        programs: [{ program: 1, slug: 'm', title: 'Marketing', enrolled: 10, completed: 6, issued: 4, revoked: 1, waiting: 1 }],
        sponsors: [{ sponsor: 3, name: 'Acme', suppressed: true, min_group_size: 5 }],
      },
    });
    wrap(<AdminCertificateOverview />);
    const row = await screen.findByTestId('cert-prog-1');
    expect(row.textContent).toContain('Marketing');
    expect(row.textContent).toContain('10');
    const sp = screen.getByTestId('cert-sponsor-3');
    expect(sp.textContent).toContain('Fewer than 5 learners');
    expect(sp.textContent).not.toMatch(/\b0\b/);
  });

  it('says the feature is not on when the server answers 404', async () => {
    api.overview.mockRejectedValue({ response: { status: 404 } });
    wrap(<AdminCertificateOverview />);
    expect(await screen.findByTestId('cert-off')).toBeTruthy();
  });
});

describe('nav', () => {
  it('both items are hidden while the flag is off and shown when on', () => {
    const items = ADMIN_NAV_GROUPS.flatMap((g) => g.items).filter((i) => i.flag === 'PROGRAMS_CERT_RULES_ENABLED');
    expect(items.map((i) => i.path)).toEqual(['/admin/programs/certificates', '/admin/programs/certificates/overview']);
    for (const i of items) {
      expect(isNavItemVisible(i, () => false)).toBe(false);
      expect(isNavItemVisible(i, (f) => f === 'PROGRAMS_CERT_RULES_ENABLED')).toBe(true);
    }
  });
});
