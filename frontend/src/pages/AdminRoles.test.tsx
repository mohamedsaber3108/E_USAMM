import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const api = vi.hoisted(() => ({
  roles: vi.fn(), role: vi.fn(), permissions: vi.fn(), compare: vi.fn(), create: vi.fn(), update: vi.fn(),
  clone: vi.fn(), assign: vi.fn(), unassign: vi.fn(),
}));
vi.mock('@/api/admin', () => ({ adminApi: { access: api } }));
vi.mock('@/components/admin/AdminShared', () => ({
  useAdminGuard: () => ({ user: { is_staff: true }, isLoading: false, isAdmin: true }),
  AdminPageHeader: ({ title, actions }: { title: string; actions?: React.ReactNode }) => <div><h1>{title}</h1>{actions}</div>,
  AdminLoadingSkeleton: () => <div />,
}));
// The real hook asks for a reason and a step-up code; here the reason is given at once.
vi.mock('@/components/admin/aiCost/useGuarded', () => ({
  inputClass: '', btnClass: '', primaryClass: '', dangerClass: '',
  useGuarded: () => ({
    ask: async (c: { run: (r: string) => Promise<unknown>; after?: () => void }) => { await c.run('test reason'); c.after?.(); },
    dialog: null,
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));

import AdminRoles from './AdminRoles';

const roleA = { id: 1, code: 'helpdesk', name: 'Help desk', name_ar: '', is_system: false, permissions: ['pricing.view'], members: 0, member_list: [] };
const roleB = { id: 2, code: 'super_admin', name: 'Super Admin', name_ar: '', is_system: true, permissions: ['pricing.view'], members: 1 };
const perms = [
  { code: 'pricing.view', sensitivity: 'medium', description: '', can_give: true },
  { code: 'pricing.package.publish', sensitivity: 'critical', description: '', can_give: false },
];

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}><MemoryRouter><AdminRoles /></MemoryRouter></QueryClientProvider>,
  );
}

describe('AdminRoles', () => {
  it('lists roles, shows one, and gives it to a person with a reason', async () => {
    api.roles.mockResolvedValue({ data: { results: [roleA, roleB] } });
    api.permissions.mockResolvedValue({ data: { results: perms } });
    api.role.mockResolvedValue({ data: roleA });
    api.assign.mockResolvedValue({ data: {} });
    renderPage();
    fireEvent.click(await screen.findByTestId('role-helpdesk'));
    expect(await screen.findByTestId('role-detail')).toBeTruthy();
    fireEvent.change(screen.getByLabelText('adminRoles.userId'), { target: { value: '12x' } });
    fireEvent.click(screen.getByRole('button', { name: 'adminRoles.assign' }));
    await waitFor(() => expect(api.assign).toHaveBeenCalledWith(1, { user_id: 12, reason: 'test reason', expires_at: null }));
  });

  it('does not offer edit on a built-in role', async () => {
    api.roles.mockResolvedValue({ data: { results: [roleA, roleB] } });
    api.permissions.mockResolvedValue({ data: { results: perms } });
    api.role.mockResolvedValue({ data: roleB });
    renderPage();
    fireEvent.click(await screen.findByTestId('role-super_admin'));
    expect(await screen.findByText('adminRoles.systemNote')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'adminRoles.edit' })).toBeNull();
  });

  it('creates a role, and disables codes the person does not hold', async () => {
    api.roles.mockResolvedValue({ data: { results: [roleA] } });
    api.permissions.mockResolvedValue({ data: { results: perms } });
    api.create.mockResolvedValue({ data: roleA });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: 'adminRoles.newRole' }));
    const boxes = await screen.findAllByRole('checkbox');
    expect((boxes[1] as HTMLInputElement).disabled).toBe(true); // pricing.package.publish: can_give false
    fireEvent.change(screen.getByLabelText('adminRoles.code'), { target: { value: 'newrole' } });
    fireEvent.change(screen.getByLabelText('adminRoles.name'), { target: { value: 'New' } });
    fireEvent.click(boxes[0]);
    fireEvent.click(screen.getByRole('button', { name: 'adminRoles.save' }));
    await waitFor(() => expect(api.create).toHaveBeenCalledWith(
      { code: 'newrole', name: 'New', name_ar: '', permissions: ['pricing.view'], reason: 'test reason' }));
  });
});
