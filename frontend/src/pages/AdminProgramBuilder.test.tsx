import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import enB2 from '@/i18n/modules/b2.en.json';
import arB2 from '@/i18n/modules/b2.ar.json';
import enJson from '@/i18n/en.json';
import arJson from '@/i18n/ar.json';
import appSource from '@/App.tsx?raw';
import AdminProgramBuilder from './AdminProgramBuilder';
import { adminApi } from '@/api/admin';
import { ADMIN_NAV_GROUPS, isNavItemVisible } from '@/admin/design/navConfig';
import { NAV_ITEM_KEYS } from '@/admin/design/navKeys';

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = { is_staff: true, is_superuser: false };
let mockLang = 'en';

const lookup = (tree: unknown, key: string): string | undefined =>
  key.split('.').reduce<unknown>((n, p) => (n && typeof n === 'object' ? (n as Record<string, unknown>)[p] : undefined), tree) as
    | string
    | undefined;

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => {
      const text = lookup(mockLang === 'ar' ? arB2 : enB2, key.replace(/^b2\./, 'b2.')) ?? key;
      return text.replace(/\{\{(\w+)\}\}/g, (_m, k) => String(o?.[k] ?? ''));
    },
    i18n: { language: mockLang },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api/admin', () => ({
  adminApi: {
    builderProbe: vi.fn(),
    programBuilder: {
      createJob: vi.fn(),
      getJob: vi.fn(),
      makeOutline: vi.fn(),
      startSessions: vi.fn(),
      listSessions: vi.fn(),
      listBands: vi.fn(),
      suggestBand: vi.fn(),
      costs: vi.fn(),
    },
  },
}));

const pb = adminApi.programBuilder as unknown as Record<string, ReturnType<typeof vi.fn>>;
const probe = adminApi.builderProbe as unknown as ReturnType<typeof vi.fn>;

const job = { id: 5, title: 'T', brief: {}, status: 'draft', program_id: null };
const outline = {
  id: 9, job_id: 5, number: 1, status: 'draft',
  sessions: [{ order: 0, title_en: 'Intro', title_ar: 'مقدمة', objectives: ['Know the basics'] }],
};
const band = { id: 1, status: 'suggested', low: '1000.00', high: '2000.00', currency: 'EGP', rationale: 'Because.', applied: false };

const wrap = (path = '/admin/programs/builder') => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[path]}>
        <AdminProgramBuilder />
      </MemoryRouter>
    </QueryClientProvider>,
  );
};

const next = () => screen.getByText('Next') as HTMLButtonElement;

async function toOutlineStep() {
  fireEvent.change(await screen.findByLabelText('Program title'), { target: { value: 'My program' } });
  fireEvent.click(screen.getByText('Save brief'));
  await waitFor(() => expect(next().disabled).toBe(false));
  fireEvent.click(next());
  await screen.findByTestId('b2-step-outline');
}

async function toSessionsStep() {
  await toOutlineStep();
  fireEvent.click(screen.getByText('Ask the AI for an outline draft'));
  fireEvent.click(await screen.findByText('Keep this draft and continue'));
  fireEvent.click(next());
  await screen.findByTestId('b2-step-sessions');
}

beforeEach(() => {
  mockUser = { is_staff: true, is_superuser: false };
  mockLang = 'en';
  probe.mockReset().mockResolvedValue({ data: {} });
  for (const fn of Object.values(pb)) fn.mockReset();
  pb.createJob.mockResolvedValue({ data: job });
  pb.makeOutline.mockResolvedValue({ data: outline });
  pb.startSessions.mockResolvedValue({ data: { queued: 1 } });
  pb.listSessions.mockResolvedValue({ data: { results: [] } });
  pb.listBands.mockResolvedValue({ data: { results: [], note: '', note_ar: '' } });
  pb.suggestBand.mockResolvedValue({ data: band });
  pb.costs.mockResolvedValue({
    data: { tokens_in: 120, tokens_out: 60, usd: '0.0123', usd_known_part: '0.0123', usd_reason: '', usd_reason_ar: '', rows: [] },
  });
});

describe('AdminProgramBuilder wizard', () => {
  it('walks the five steps with back and next, and next waits for each step', async () => {
    pb.listSessions
      .mockResolvedValueOnce({ data: { results: [] } })
      .mockResolvedValue({ data: { results: [{ id: 1, session_order: 0, status: 'queued', issues: [], error: null }] } });
    wrap();
    expect((await screen.findByTestId('b2-step-of')).textContent).toBe('Step 1 of 5');
    expect(next().disabled).toBe(true); // brief not saved yet
    await toOutlineStep();
    expect(pb.createJob).toHaveBeenCalledWith({
      title: 'My program', audience: '', goal: '', level: 'beginner', language: 'en', session_count: 8,
    });
    expect(next().disabled).toBe(true); // outline not made
    fireEvent.click(screen.getByText('Ask the AI for an outline draft'));
    expect((await screen.findByTestId('b2-outline-draft')).textContent).toBe('Draft. Not published.');
    expect(pb.makeOutline).toHaveBeenCalledWith(5);
    expect(next().disabled).toBe(true); // a draft is not kept until the admin says so
    fireEvent.click(screen.getByText('Keep this draft and continue'));
    expect(next().disabled).toBe(false);
    fireEvent.click(next());
    await screen.findByTestId('b2-step-sessions');
    expect(next().disabled).toBe(true); // no session jobs yet
    fireEvent.click(screen.getByText('Start the session jobs'));
    await waitFor(() => expect(pb.startSessions).toHaveBeenCalledWith(9));
    await screen.findByTestId('b2-session-list');
    fireEvent.click(next());
    await screen.findByTestId('b2-step-price');
    fireEvent.click(next());
    await screen.findByTestId('b2-step-cost');
    expect((await screen.findByTestId('b2-cost-total')).textContent).toContain('0.0123');
    expect(next().disabled).toBe(true); // last step
    fireEvent.click(screen.getByText('Back'));
    await screen.findByTestId('b2-step-price');
    expect((screen.getByTestId('b2-step-of')).textContent).toBe('Step 4 of 5');
  });

  it('never sets a price: nothing is asked or written until the admin clicks, and a band is shown as not applied', async () => {
    pb.listSessions.mockResolvedValue({ data: { results: [{ id: 1, session_order: 0, status: 'queued', issues: [], error: null }] } });
    wrap();
    await toSessionsStep();
    fireEvent.click(screen.getByText('Start the session jobs'));
    await screen.findByTestId('b2-session-list');
    fireEvent.click(next());
    await screen.findByTestId('b2-step-price');
    expect(pb.suggestBand).not.toHaveBeenCalled();
    expect(screen.getByTestId('b2-price-note').textContent).toContain('Nothing is applied here');
    expect(screen.queryByRole('spinbutton')).toBeNull(); // no price field
    expect(Object.keys(pb)).not.toContain('decide'); // the wizard has no call that writes a price
    pb.listBands.mockResolvedValue({ data: { results: [band], note: '', note_ar: '' } });
    fireEvent.click(screen.getByText('Ask the AI to explain a price band'));
    await waitFor(() => expect(pb.suggestBand).toHaveBeenCalledWith(5));
    expect((await screen.findByTestId('b2-band-list')).textContent).toContain('1000.00 to 2000.00 EGP');
    expect(screen.getByText('Not applied')).toBeTruthy();
  });

  it('shows the API error text (English) and keeps the step', async () => {
    pb.createJob.mockRejectedValue({ response: { status: 400, data: { detail: 'A value is not valid.', detail_ar: 'قيمة غير صالحة.' } } });
    wrap();
    fireEvent.change(await screen.findByLabelText('Program title'), { target: { value: 'X' } });
    fireEvent.click(screen.getByText('Save brief'));
    expect((await screen.findByTestId('b2-message')).textContent).toBe('A value is not valid.');
    expect(next().disabled).toBe(true);
  });

  it('shows the Arabic API error and an Arabic, right-to-left page', async () => {
    mockLang = 'ar';
    pb.createJob.mockRejectedValue({ response: { status: 400, data: { detail: 'A value is not valid.', detail_ar: 'قيمة غير صالحة.' } } });
    wrap();
    expect((await screen.findByTestId('b2-root')).getAttribute('dir')).toBe('rtl');
    expect(screen.getByRole('heading').textContent).toBe('منشئ البرامج');
    fireEvent.change(await screen.findByLabelText('عنوان البرنامج'), { target: { value: 'س' } });
    fireEvent.click(screen.getByText('حفظ الملخص'));
    expect((await screen.findByTestId('b2-message')).textContent).toBe('قيمة غير صالحة.');
  });

  it('uses a plain message when the error has no text', async () => {
    pb.makeOutline.mockRejectedValue({ response: { status: 502 } });
    wrap();
    await toOutlineStep();
    fireEvent.click(screen.getByText('Ask the AI for an outline draft'));
    expect((await screen.findByTestId('b2-message')).textContent).toBe('Something went wrong. Please try again.');
  });

  it('asks for a title before saving', async () => {
    wrap();
    fireEvent.click(await screen.findByText('Save brief'));
    expect(await screen.findByText('Enter a title.')).toBeTruthy();
    expect(pb.createJob).not.toHaveBeenCalled();
  });

  it('resumes a saved job from the address', async () => {
    pb.getJob.mockResolvedValue({ data: { ...job, outlines: [outline] } });
    wrap('/admin/programs/builder?job=5');
    await screen.findByTestId('b2-step-outline');
    expect(pb.getJob).toHaveBeenCalledWith(5);
    expect(await screen.findByText('Intro')).toBeTruthy();
  });

  it('flag off: the page says so and calls nothing else', async () => {
    probe.mockRejectedValue({ response: { status: 404 } });
    wrap();
    expect((await screen.findByTestId('b2-off')).textContent).toBe('The program builder is switched off.');
    expect(screen.queryByTestId('b2-step-brief')).toBeNull();
    for (const fn of Object.values(pb)) expect(fn).not.toHaveBeenCalled();
  });

  it('no permission: the page says so', async () => {
    probe.mockRejectedValue({ response: { status: 403 } });
    wrap();
    expect(await screen.findByTestId('b2-forbidden')).toBeTruthy();
  });

  it('non-staff: nothing is called', () => {
    mockUser = { is_staff: false, is_superuser: false };
    wrap();
    expect(probe).not.toHaveBeenCalled();
    expect(screen.queryByTestId('b2-step-brief')).toBeNull();
  });
});

describe('B2 wiring', () => {
  const flat = (o: unknown, p = ''): string[] =>
    Object.entries(o as Record<string, unknown>).flatMap(([k, v]) => (typeof v === 'object' && v ? flat(v, `${p}${k}.`) : [`${p}${k}`]));

  it('EN and AR have the same keys, and the Arabic has Arabic letters', () => {
    expect(flat(arB2).sort()).toEqual(flat(enB2).sort());
    for (const k of flat(arB2)) expect(lookup(arB2, k)).toMatch(/[\u0600-\u06FF]/);
  });

  it('the route exists and the menu entry shows only when the flag is on', () => {
    expect(appSource).toContain('path="/admin/programs/builder"');
    const item = ADMIN_NAV_GROUPS.flatMap((g) => g.items).find((i) => i.labelKey === 'programBuilder')!;
    expect(item.path).toBe('/admin/programs/builder');
    expect(isNavItemVisible(item, () => false)).toBe(false);
    expect(isNavItemVisible(item, (f) => f === 'PROGRAM_BUILDER_ENABLED')).toBe(true);
    expect(NAV_ITEM_KEYS.programBuilder).toBe('adminNav.items.programBuilder');
    expect(lookup(enJson, NAV_ITEM_KEYS.programBuilder)).toBe('Program builder');
    expect(lookup(arJson, NAV_ITEM_KEYS.programBuilder)).toMatch(/[\u0600-\u06FF]/);
  });
});
