import { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import LoadingSpinner from '@/components/LoadingSpinner';
import { Button } from '@/components/ui/button';
import { ArrowLeft, ShieldAlert } from 'lucide-react';
import { DirIcon } from '@/components/ui/DirIcon';

/**
 * ProtectedRoute — gate a route behind authentication.
 *
 * While auth state is resolving it shows the shared LoadingSpinner.
 * If the user is not authenticated it redirects to /login, preserving the
 * originally-requested path via ?redirect= so the user lands back after login.
 *
 * This replaces the three divergent per-page guard patterns
 * (Navigate-in-render, useEffect(navigate), and the render-body navigate()
 * anti-pattern in Profile.tsx).
 */
export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return <LoadingSpinner />;
  }

  if (!isAuthenticated) {
    const redirect = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?redirect=${redirect}`} replace />;
  }

  return <>{children}</>;
}

/**
 * AdminRoute — gate a route behind authentication AND staff/superuser.
 *
 * Unauthenticated users are redirected to /login (same as ProtectedRoute).
 * Authenticated-but-not-admin users get a proper Access Denied screen instead
 * of silently landing on the admin shell.
 *
 * NOTE: this is a client-side convenience gate only. The backend /admin/*
 * endpoints enforce authorization server-side (IsAdminUser) — that is the
 * real security boundary.
 */
export function AdminRoute({ children }: { children: ReactNode }) {
  const { user, isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return <LoadingSpinner />;
  }

  if (!isAuthenticated) {
    const redirect = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?redirect=${redirect}`} replace />;
  }

  const isAdmin = Boolean(user?.is_staff || user?.is_superuser);
  if (!isAdmin) {
    return <AccessDenied />;
  }

  return <>{children}</>;
}

/** Shared Access Denied screen for non-admin users hitting an admin route. */
export function AccessDenied() {
  const { t } = useTranslation();
  return (
    <div className="min-h-[70vh] flex items-center justify-center px-4">
      <div className="max-w-md text-center">
        <div className="mx-auto mb-6 flex h-16 w-16 items-center justify-center rounded-full bg-destructive/10">
          <ShieldAlert className="h-8 w-8 text-destructive" />
        </div>
        <h1 className="text-2xl font-bold text-foreground mb-2">
          {t('common.accessDenied')}
        </h1>
        <p className="text-muted-foreground mb-6">{t('common.accessDeniedBody')}</p>
        <Button asChild variant="outline">
          <a href="/dashboard" className="inline-flex items-center gap-2">
            <DirIcon>
              <ArrowLeft className="h-4 w-4" />
            </DirIcon>
            {t('common.backToDashboard')}
          </a>
        </Button>
      </div>
    </div>
  );
}

export default ProtectedRoute;
