/**
 * Tests for AdminUserList component (AR12)
 */
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { BrowserRouter } from 'react-router-dom';
import { AdminUserList } from './AdminUserList';

// Mock i18next
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
  }),
}));

const wrapper = ({ children }: { children: React.ReactNode }) => (
  <BrowserRouter>{children}</BrowserRouter>
);

describe('AdminUserList', () => {
  it('renders user list', () => {
    render(<AdminUserList />, { wrapper });
    expect(screen.getByTestId('admin-user-list')).toBeInTheDocument();
  });

  it('displays search input', () => {
    render(<AdminUserList />, { wrapper });
    expect(screen.getByTestId('user-search-input')).toBeInTheDocument();
  });

  it('filters users by search', () => {
    const users = [
      { id: 1, email: 'alice@example.com', name: 'Alice', status: 'active' as const, joined: '2024-01-01' },
      { id: 2, email: 'bob@example.com', name: 'Bob', status: 'active' as const, joined: '2024-01-02' },
    ];
    
    render(<AdminUserList users={users} />, { wrapper });
    
    const searchInput = screen.getByTestId('user-search-input');
    fireEvent.change(searchInput, { target: { value: 'alice' } });
    
    expect(screen.getByText('alice@example.com')).toBeInTheDocument();
  });

  it('displays user status', () => {
    const users = [
      { id: 1, email: 'user@example.com', name: 'User', status: 'active' as const, joined: '2024-01-01' },
    ];
    
    render(<AdminUserList users={users} />, { wrapper });
    
    expect(screen.getByTestId('user-status-1')).toBeInTheDocument();
    expect(screen.getByTestId('user-status-1')).toHaveTextContent('admin.users.active');
  });

  it('renders user action menu', () => {
    const users = [
      { id: 1, email: 'user@example.com', name: 'User', status: 'active' as const, joined: '2024-01-01' },
    ];
    
    render(<AdminUserList users={users} />, { wrapper });
    
    expect(screen.getByTestId('user-menu-1')).toBeInTheDocument();
  });
});
