/**
 * Admin User List Component (AR12)
 *
 * User management table with search and i18n support.
 * Item: G (AR10+ Arabic admin UI parts)
 */
import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Search, MoreHorizontal, Eye, Edit, UserX, UserCheck } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';

interface User {
  id: number;
  email: string;
  name: string;
  status: 'active' | 'suspended';
  joined: string;
}

interface AdminUserListProps {
  users?: User[];
  onViewUser?: (userId: number) => void;
  onEditUser?: (userId: number) => void;
  onSuspendUser?: (userId: number) => void;
  onActivateUser?: (userId: number) => void;
}

export function AdminUserList({
  users: initialUsers,
  onViewUser,
  onEditUser,
  onSuspendUser,
  onActivateUser,
}: AdminUserListProps): React.ReactElement {
  const { t } = useTranslation();
  const [search, setSearch] = useState('');

  // Default mock data for testing
  const users = initialUsers || [
    { id: 1, email: 'user1@example.com', name: 'User One', status: 'active' as const, joined: '2024-01-15' },
    { id: 2, email: 'user2@example.com', name: 'User Two', status: 'suspended' as const, joined: '2024-02-20' },
    { id: 3, email: 'user3@example.com', name: 'User Three', status: 'active' as const, joined: '2024-03-10' },
  ];

  const filteredUsers = users.filter(
    (user) =>
      user.email.toLowerCase().includes(search.toLowerCase()) ||
      user.name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-4" data-testid="admin-user-list">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">{t('admin.users.title')}</h1>
      </header>

      <div className="relative">
        <Search className="absolute start-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          type="search"
          placeholder={t('admin.users.searchPlaceholder')}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="ps-10"
          data-testid="user-search-input"
        />
      </div>

      <div className="rounded-lg border">
        <table className="w-full">
          <thead className="border-b bg-muted/50">
            <tr>
              <th className="px-4 py-3 text-start text-sm font-medium">{t('admin.users.email')}</th>
              <th className="px-4 py-3 text-start text-sm font-medium">{t('admin.users.name')}</th>
              <th className="px-4 py-3 text-start text-sm font-medium">{t('admin.users.status')}</th>
              <th className="px-4 py-3 text-start text-sm font-medium">{t('admin.users.joined')}</th>
              <th className="px-4 py-3 text-end text-sm font-medium">{t('admin.users.actions')}</th>
            </tr>
          </thead>
          <tbody>
            {filteredUsers.map((user) => (
              <tr key={user.id} className="border-b last:border-0">
                <td className="px-4 py-3 text-sm">{user.email}</td>
                <td className="px-4 py-3 text-sm">{user.name}</td>
                <td className="px-4 py-3 text-sm">
                  <span
                    className={`inline-flex items-center rounded-full px-2 py-1 text-xs font-medium ${
                      user.status === 'active'
                        ? 'bg-state-success-bg text-state-success'
                        : 'bg-destructive/10 text-destructive'
                    }`}
                    data-testid={`user-status-${user.id}`}
                  >
                    {t(user.status === 'active' ? 'admin.users.active' : 'admin.users.inactive')}
                  </span>
                </td>
                <td className="px-4 py-3 text-sm text-muted-foreground">{user.joined}</td>
                <td className="px-4 py-3 text-end">
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" size="sm" data-testid={`user-menu-${user.id}`}>
                        <MoreHorizontal className="h-4 w-4" />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem onClick={() => onViewUser?.(user.id)}>
                        <Eye className="me-2 h-4 w-4" />
                        {t('admin.users.viewDetails')}
                      </DropdownMenuItem>
                      <DropdownMenuItem onClick={() => onEditUser?.(user.id)}>
                        <Edit className="me-2 h-4 w-4" />
                        {t('admin.users.editUser')}
                      </DropdownMenuItem>
                      {user.status === 'active' ? (
                        <DropdownMenuItem
                          onClick={() => onSuspendUser?.(user.id)}
                          className="text-destructive"
                        >
                          <UserX className="me-2 h-4 w-4" />
                          {t('admin.users.deactivate')}
                        </DropdownMenuItem>
                      ) : (
                        <DropdownMenuItem onClick={() => onActivateUser?.(user.id)}>
                          <UserCheck className="me-2 h-4 w-4" />
                          {t('admin.users.activate')}
                        </DropdownMenuItem>
                      )}
                    </DropdownMenuContent>
                  </DropdownMenu>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default AdminUserList;
