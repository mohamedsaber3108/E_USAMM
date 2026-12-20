import { Component, type ErrorInfo, type ReactNode } from 'react';
import { useInRouterContext, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { logger } from '@/lib/logger';

/**
 * WT-15 switch. The server flag WT_ERROR_BOUNDARY_ENABLED has no public (signed-out) read path,
 * and a boundary must work before sign-in, so the real switch is the build variable
 * VITE_WT_ERROR_BOUNDARY (same pattern as WT-05b). Unset or any other value: off.
 */
export function errorBoundaryEnabled(): boolean {
  return import.meta.env.VITE_WT_ERROR_BOUNDARY === 'true';
}

interface Props {
  children: ReactNode;
  /** 'widget' shows nothing when it fails, so one widget never blanks the page. */
  scope?: 'page' | 'widget';
  /** When this value changes, a failed boundary resets (the route path). */
  resetKey?: string;
}

interface State {
  failed: boolean;
}

function Fallback({ onRetry }: { onRetry: () => void }) {
  const { t } = useTranslation();
  return (
    <div role="alert" className="flex min-h-[40vh] items-center justify-center p-8">
      <div className="max-w-md text-center">
        <h1 className="mb-3 text-2xl font-bold text-gray-900 dark:text-white">{t('wt15.title')}</h1>
        <p className="mb-6 text-gray-600 dark:text-gray-300">{t('wt15.body')}</p>
        <div className="flex flex-wrap justify-center gap-3">
          <button type="button" onClick={onRetry} className="rounded-lg bg-teal-700 px-4 py-2 text-white hover:bg-teal-800">
            {t('wt15.retry')}
          </button>
          {/* Plain link: the boundary may sit where the router is not available, and a full load clears bad state. */}
          <a href="/" className="rounded-lg border px-4 py-2 text-gray-800 dark:text-gray-100">
            {t('wt15.home')}
          </a>
        </div>
      </div>
    </div>
  );
}

/** Catches render errors below it. Users never see the message or a stack; both go to the logger only. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { failed: false };

  static getDerivedStateFromError(): State {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    logger.error('[WT-15] render error', error, info.componentStack);
  }

  componentDidUpdate(prev: Props) {
    if (this.state.failed && prev.resetKey !== this.props.resetKey) this.setState({ failed: false });
  }

  render() {
    if (!this.state.failed) return this.props.children;
    if (this.props.scope === 'widget') return null;
    return <Fallback onRetry={() => this.setState({ failed: false })} />;
  }
}

function RouteKeyed({ scope, children }: Omit<Props, 'resetKey'>) {
  const { pathname } = useLocation();
  return (
    <ErrorBoundary scope={scope} resetKey={pathname}>
      {children}
    </ErrorBoundary>
  );
}

/**
 * What App.tsx uses. Flag off: returns the children untouched (same tree as before).
 * Flag on: wraps them and resets on route change when a router is above.
 */
export function Guard({ scope, children }: Omit<Props, 'resetKey'>) {
  const inRouter = useInRouterContext();
  if (!errorBoundaryEnabled()) return <>{children}</>;
  return inRouter ? (
    <RouteKeyed scope={scope}>{children}</RouteKeyed>
  ) : (
    <ErrorBoundary scope={scope}>{children}</ErrorBoundary>
  );
}
