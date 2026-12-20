import type { ComponentType, ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { ChevronRight, Inbox } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { DirIcon } from '@/components/ui/DirIcon';

export interface EmptyStateAction {
  label: string;
  /** Runs on click or on Enter/Space (a real button). Use this or `to`. */
  onClick?: () => void;
  /** Router path. Renders the action as a link styled as a button. */
  to?: string;
}

export interface EmptyStateProps {
  /** Icon component (lucide style). Default: Inbox. */
  icon?: ComponentType<{ className?: string }>;
  /** Default text comes from i18n (emptyState.defaultTitle). */
  title?: ReactNode;
  /** Default text comes from i18n (emptyState.defaultDescription). */
  description?: ReactNode;
  action?: EmptyStateAction;
  secondaryLink?: { label: string; to: string };
  /** page: full area, big icon. card: inside a card or panel, compact. */
  size?: 'page' | 'card';
  /** Mirror the icon in RTL. Default true (DirIcon). */
  flipIcon?: boolean;
  /**
   * Announce the state politely (role=status). Off by default: most empty states are
   * there on first paint and should not be read out twice. Use it when the state appears
   * after a search or a filter.
   */
  live?: boolean;
  className?: string;
}

const SIZES = {
  page: { box: 'min-h-[50vh] gap-4 px-6 py-16', icon: 'h-14 w-14', ring: 'h-24 w-24', title: 'text-2xl', text: 'text-base' },
  card: { box: 'gap-3 px-4 py-8', icon: 'h-8 w-8', ring: 'h-14 w-14', title: 'text-lg', text: 'text-sm' },
} as const;

export function EmptyState({
  icon: Icon = Inbox,
  title,
  description,
  action,
  secondaryLink,
  size = 'card',
  flipIcon = true,
  live = false,
  className,
}: EmptyStateProps) {
  const { t } = useTranslation();
  const s = SIZES[size];
  const Heading = size === 'page' ? 'h2' : 'h3';
  const live_ = live ? ({ role: 'status', 'aria-live': 'polite' } as const) : {};

  return (
    <div
      data-testid="empty-state"
      data-size={size}
      className={cn('flex flex-col items-center justify-center text-center', s.box, className)}
      {...live_}
    >
      <div className={cn('flex items-center justify-center rounded-full bg-muted text-muted-foreground', s.ring)}>
        <DirIcon flip={flipIcon}>
          <Icon className={s.icon} />
        </DirIcon>
      </div>
      <Heading className={cn('font-semibold text-foreground', s.title)}>{title ?? t('emptyState.defaultTitle')}</Heading>
      <p className={cn('max-w-md text-muted-foreground', s.text)}>{description ?? t('emptyState.defaultDescription')}</p>
      {(action || secondaryLink) && (
        <div className="mt-2 flex flex-wrap items-center justify-center gap-3">
          {action &&
            (action.to ? (
              <Button asChild>
                <Link to={action.to}>{action.label}</Link>
              </Button>
            ) : (
              <Button type="button" onClick={action.onClick}>
                {action.label}
              </Button>
            ))}
          {secondaryLink && (
            <Link
              to={secondaryLink.to}
              className="inline-flex items-center gap-1 rounded-sm text-sm font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            >
              {secondaryLink.label}
              <DirIcon>
                <ChevronRight className="h-4 w-4" />
              </DirIcon>
            </Link>
          )}
        </div>
      )}
    </div>
  );
}

export default EmptyState;
