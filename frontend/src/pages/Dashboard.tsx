import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import LoadingSpinner from '@/components/LoadingSpinner';

/**
 * Dashboard - Main entry point for authenticated users
 *
 * For now, this redirects to /my-learning
 * TODO: Build dedicated Dashboard with:
 * - Quick actions
 * - Masar suggestions
 * - Daily streak widget
 * - Recent activity
 * - Upcoming recommendations
 */
export default function Dashboard() {
  const { isAuthenticated, isLoading } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (!isLoading) {
      if (!isAuthenticated) {
        navigate('/login');
      } else {
        // For now, redirect to My Learning
        // In Phase 13.4, this will be a dedicated Dashboard page
        navigate('/my-learning');
      }
    }
  }, [isAuthenticated, isLoading, navigate]);

  return <LoadingSpinner />;
}
