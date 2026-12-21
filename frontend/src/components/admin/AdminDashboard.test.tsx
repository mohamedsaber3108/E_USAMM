/**
 * Tests for AdminDashboard component (AR11)
 */
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { AdminDashboard } from './AdminDashboard';

// Mock i18next
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
  }),
}));

describe('AdminDashboard', () => {
  it('renders dashboard title', () => {
    render(<AdminDashboard />);
    expect(screen.getByTestId('admin-dashboard')).toBeInTheDocument();
  });

  it('displays welcome message with user name', () => {
    render(<AdminDashboard userName="Admin" />);
    expect(screen.getByText('admin.dashboard.welcome')).toBeInTheDocument();
  });

  it('displays statistics cards', () => {
    render(<AdminDashboard />);
    
    expect(screen.getByTestId('stat-activeUsers')).toBeInTheDocument();
    expect(screen.getByTestId('stat-totalCourses')).toBeInTheDocument();
    expect(screen.getByTestId('stat-revenue')).toBeInTheDocument();
    expect(screen.getByTestId('stat-pendingOrders')).toBeInTheDocument();
  });

  it('displays custom data', () => {
    render(
      <AdminDashboard
        data={{
          activeUsers: 500,
          totalCourses: 25,
          revenue: 'EGP 1M',
          pendingOrders: 10,
        }}
      />
    );
    
    expect(screen.getByText('500')).toBeInTheDocument();
    expect(screen.getByText('25')).toBeInTheDocument();
  });
});
