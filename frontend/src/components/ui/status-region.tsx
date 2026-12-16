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

/** The region element stays mounted and only its text changes, so screen readers announce the change. */
export function StatusRegion({ message, politeness = 'polite', className = '' }: StatusRegionProps) {
  const assertive = politeness === 'assertive';
  return (
    <div
      role={assertive ? 'alert' : 'status'}
      aria-live={assertive ? 'assertive' : 'polite'}
      aria-atomic="true"
      data-testid="status-region"
      className={`text-sm ${assertive ? 'text-destructive' : 'text-muted-foreground'} ${className}`}
    >
      {message}
    </div>
  );
}
