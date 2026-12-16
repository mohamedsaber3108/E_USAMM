import { Component, Suspense, useEffect, useRef, useState, type ErrorInfo, type ReactNode } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Menu, X } from 'lucide-react';
import { AdminRoute } from '@/components/ProtectedRoute';
import { AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import AdminEnvBar from '@/components/admin/AdminEnvBar';
import AdminNav from '@/components/admin/AdminNav';
import AdminCommandPalette from '@/components/admin/AdminCommandPalette';
import AdminLangToggle from '@/components/admin/AdminLangToggle';

// Error state: a page that throws shows this inside the frame; the menu keeps working.
class PageErrorBoundary extends Component<
  { retryLabel: string; message: string; children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Admin page error', error, info.componentStack);
  }
  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div role="alert" className="py-16 text-center">
        <p className="mb-4 text-gray-700 dark:text-gray-300">{this.props.message}</p>
        <button
          type="button"
          className="rounded-md border px-4 py-2 text-sm"
          onClick={() => this.setState({ failed: false })}
        >
          {this.props.retryLabel}
        </button>
      </div>
    );
  }
}

let adminFramePainted = false;

function Frame() {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const mainRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);

  // After a menu click the page changes: move focus to the page frame, not <body>.
  // App.tsx remounts the layout on each route change, so the "first admin page"
  // flag lives at module level; the first admin page load keeps the browser's focus.
  useEffect(() => {
    if (!adminFramePainted) {
      adminFramePainted = true;
      return;
    }
    mainRef.current?.focus();
  }, [pathname]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setOpen(false);
        buttonRef.current?.focus();
      }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [open]);

  return (
    <div>
      <AdminEnvBar />
      <div className="lg:flex">
        <aside className="border-b lg:w-64 lg:shrink-0 lg:border-b-0 lg:border-e">
          <AdminCommandPalette />
          <AdminLangToggle />
          <button
            ref={buttonRef}
            type="button"
            className="flex w-full items-center gap-2 px-4 py-3 text-sm font-medium lg:hidden"
            aria-expanded={open}
            aria-controls="admin-nav-panel"
            onClick={() => setOpen((v) => !v)}
          >
            {open ? <X className="h-4 w-4" aria-hidden="true" /> : <Menu className="h-4 w-4" aria-hidden="true" />}
            {t('adminNav.menu')}
          </button>
          <div id="admin-nav-panel" className={`${open ? 'block' : 'hidden'} px-2 py-3 lg:block`}>
            <AdminNav />
          </div>
        </aside>
        {/* App.tsx already has the page <main>; a second one would nest landmarks. */}
        <div id="admin-main" ref={mainRef} tabIndex={-1} className="min-w-0 flex-1 focus:outline-none">
          <PageErrorBoundary key={pathname} message={t('adminNav.error')} retryLabel={t('adminNav.retry')}>
            <Suspense fallback={<div role="status" aria-label={t('adminNav.loading')}><AdminLoadingSkeleton /></div>}>
              <Outlet />
            </Suspense>
          </PageErrorBoundary>
        </div>
      </div>
    </div>
  );
}

/** Layout route: checks admin access, then shows env bar, menu and the page. */
export default function AdminLayout() {
  return (
    <AdminRoute>
      <Frame />
    </AdminRoute>
  );
}
