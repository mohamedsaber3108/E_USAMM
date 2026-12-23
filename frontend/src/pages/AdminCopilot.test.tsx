import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/modules/admin-copilot.en.json';
import ar from '@/i18n/modules/admin-copilot.ar.json';
import client from '@/api/client';
import AdminCopilot from './AdminCopilot';

let lang = 'en';
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, opts?: { defaultValue?: string }) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], lang === 'ar' ? ar : en);
      return typeof v === 'string' ? v : opts?.defaultValue ?? key;
    },
    i18n: { language: lang },
  }),
}));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/admin/AdminShared', () => ({
  useAdminGuard: () => ({ user: { is_staff: true }, isLoading: false, isAdmin: true }),
  AdminPageHeader: ({ title }: { title: string }) => <h1>{title}</h1>,
  AdminLoadingSkeleton: () => <div>loading</div>,
}));

const wrap = () =>
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <AdminCopilot />
    </QueryClientProvider>,
  );

const plan = (over: object = {}) => ({
  id: 'p1', status: 'proposed', plan_hash: 'h1', mine: false, admin_email: 'req@test.com', expires_at: null,
  steps: [{ tool: 'unpublish_course', params: { course_id: 5 } }], approved_steps: [], calls: [], ...over,
});

describe('AdminCopilot', () => {
  beforeEach(() => {
    lang = 'en';
    vi.mocked(client.get).mockReset();
    vi.mocked(client.post).mockReset();
  });

  it('proposes a plan from the form', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { results: [] } });
    vi.mocked(client.post).mockResolvedValue({ data: {} });
    wrap();
    fireEvent.change(await screen.findByLabelText(en.adminCopilot.fields.course_id), { target: { value: '5' } });
    fireEvent.click(screen.getByText(en.adminCopilot.addStep));
    fireEvent.click(screen.getByText(en.adminCopilot.propose));
    await waitFor(() =>
      expect(client.post).toHaveBeenCalledWith('/admin/copilot/plans/', { steps: [{ tool: 'publish_course', params: { course_id: 5 } }] }),
    );
  });

  it('an approver approves the plan with the hash they read', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { results: [plan()] } });
    vi.mocked(client.post).mockResolvedValue({ data: {} });
    wrap();
    fireEvent.click(await screen.findByText(en.adminCopilot.approvePlan));
    await waitFor(() => expect(client.post).toHaveBeenCalledWith('/admin/copilot/plans/p1/approve/', { plan_hash: 'h1' }));
  });

  it('approver approves a step; requester runs only an approved step', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { results: [plan({ status: 'approved' })] } });
    vi.mocked(client.post).mockResolvedValue({ data: {} });
    const { unmount } = wrap();
    fireEvent.click(await screen.findByText(`${en.adminCopilot.approveStep} 1`));
    await waitFor(() => expect(client.post).toHaveBeenCalledWith('/admin/copilot/plans/p1/steps/0/approve/', { plan_hash: 'h1' }));
    expect(screen.queryByText(`${en.adminCopilot.runStep} 1`)).toBeNull();
    unmount();

    vi.mocked(client.get).mockResolvedValue({ data: { results: [plan({ status: 'approved', mine: true, approved_steps: [0] })] } });
    wrap();
    expect(screen.queryByText(`${en.adminCopilot.approveStep} 1`)).toBeNull();
    fireEvent.click(await screen.findByText(`${en.adminCopilot.runStep} 1`));
    await waitFor(() => expect(client.post).toHaveBeenCalledWith('/admin/copilot/plans/p1/steps/0/run/', {}));
  });

  it('shows the server refusal text', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { results: [plan()] } });
    vi.mocked(client.post).mockRejectedValue({ response: { status: 403, data: { detail: 'Another person must approve.' } } });
    wrap();
    fireEvent.click(await screen.findByText(en.adminCopilot.approvePlan));
    expect(await screen.findByText('Another person must approve.')).toBeInTheDocument();
  });

  it('shows a notice while the flag is off (404) and renders in Arabic', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    wrap();
    expect(await screen.findByText(en.adminCopilot.unavailableTitle)).toBeInTheDocument();
  });

  it('renders in Arabic', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockResolvedValue({ data: { results: [plan()] } });
    wrap();
    expect(await screen.findByText(ar.adminCopilot.approvePlan)).toBeInTheDocument();
    expect(screen.getByText(ar.adminCopilot.status.proposed)).toBeInTheDocument();
  });
});
