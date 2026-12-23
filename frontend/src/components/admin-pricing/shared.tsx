import type { LucideIcon } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';

/** Shared styling for the native form controls on the pricing dashboard. */
export const controlClass =
  'rounded-lg border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary/40';

/**
 * Turn an API error into a short, human message. A 403 shows the server text, else the caller's
 * translated fallback (the server enforces `pricing_edit` / `currency_manage`).
 */
export function errorMessage(err: any, fallback: string): string {
  const data = err?.response?.data;
  if (err?.response?.status === 403) return data?.detail || fallback;
  if (typeof data?.detail === 'string') return data.detail;
  if (data && typeof data === 'object') {
    const first = Object.values(data).flat()[0];
    if (typeof first === 'string') return first;
  }
  return fallback;
}

interface KpiProps {
  icon: LucideIcon;
  label: string;
  value: number | undefined;
  tone?: 'good' | 'bad';
}

export function Kpi({ icon: Icon, label, value, tone }: KpiProps) {
  const color = tone === 'bad' ? 'text-destructive' : tone === 'good' ? 'text-success' : 'text-primary';
  return (
    <Card>
      <CardContent className="flex items-center gap-3 p-4">
        <Icon className={`h-5 w-5 shrink-0 ${color}`} aria-hidden="true" />
        <div>
          <div className="text-2xl font-bold text-foreground leading-none">{value ?? '—'}</div>
          <div className="text-xs text-muted-foreground mt-1">{label}</div>
        </div>
      </CardContent>
    </Card>
  );
}

/** Filter state of the Courses tab (sent to the API as query params). */
export interface Filters {
  search: string;
  category: string;
  status: string;
  validity: string;
  price: string;
  ordering: string;
}

export const EMPTY_FILTERS: Filters = {
  search: '', category: '', status: '', validity: '', price: '', ordering: 'category',
};
