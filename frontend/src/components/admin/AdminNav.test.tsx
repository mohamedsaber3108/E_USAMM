/**
 * Tests for AdminNav component (AR10)
 */
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { BrowserRouter } from 'react-router-dom';
import { AdminNav } from './AdminNav';

// Mock i18next
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
  }),
}));

const wrapper = ({ children }: { children: React.ReactNode }) => (
  <BrowserRouter>{children}</BrowserRouter>
);

describe('AdminNav', () => {
  it('renders navigation items', () => {
    render(<AdminNav />, { wrapper });
    expect(screen.getByTestId('admin-nav')).toBeInTheDocument();
  });

  it('renders all nav items', () => {
    render(<AdminNav />, { wrapper });
    
    expect(screen.getByTestId('admin-nav-dashboard')).toBeInTheDocument();
    expect(screen.getByTestId('admin-nav-users')).toBeInTheDocument();
    expect(screen.getByTestId('admin-nav-courses')).toBeInTheDocument();
    expect(screen.getByTestId('admin-nav-orders')).toBeInTheDocument();
  });
});
