// WT-14: one shared live region. Callers render it only when liveRegionsEnabled() is true,
// so with VITE_WT_LIVE_REGIONS unset the markup is exactly what it was before.
// shortcut: build-time flag only (no admin endpoint); the backend WT_LIVE_REGIONS_ENABLED stays registered and off.

/** True when the build variable VITE_WT_LIVE_REGIONS is set to anything but empty, "0" or "false". */
export function liveRegionsEnabled(): boolean {
  const v = String(import.meta.env.VITE_WT_LIVE_REGIONS ?? '').trim().toLowerCase();
  return v !== '' && v !== '0' && v !== 'false';
}

interface StatusRegionProps {
  message: string;
  /** polite = role=status (success, info). assertive = role=alert (errors). */
  politeness?: 'polite' | 'assertive';
  className?: string;
}

/**
 * Two regions that stay mounted and start empty: role=status (polite) and role=alert (assertive).
 * Only the one matching `politeness` gets the message; the other is cleared. Roles never change.
 */
export function StatusRegion({ message, politeness = 'polite', className = '' }: StatusRegionProps) {
  const assertive = politeness === 'assertive';
  return (
    <>
      <div
        role="status"
        aria-live="polite"
        aria-atomic="true"
        data-testid="status-region"
        className={`text-sm text-muted-foreground ${className}`}
      >
        {assertive ? '' : message}
      </div>
      <div
        role="alert"
        aria-live="assertive"
        aria-atomic="true"
        data-testid="status-region-alert"
        className={`text-sm text-destructive ${className}`}
      >
        {assertive ? message : ''}
      </div>
    </>
  );
}
