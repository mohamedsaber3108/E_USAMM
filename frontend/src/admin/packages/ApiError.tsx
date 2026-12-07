import { errorLines } from './money';

export interface ApiErrorInfo {
  status?: number;
  lines: string[];
}

/** Read status and text lines from an axios-style error. 400 and 409 bodies come from the API as is. */
export function readApiError(err: unknown): ApiErrorInfo {
  const r = (err as { response?: { status?: number; data?: unknown } })?.response;
  return { status: r?.status, lines: errorLines(r?.data) };
}

export default function ApiError({ error, fallback }: { error: ApiErrorInfo | null; fallback: string }) {
  if (!error) return null;
  const lines = error.lines.length ? error.lines : [fallback];
  return (
    <div role="alert" data-testid="api-error" className="rounded-md border border-red-300 bg-red-50 p-3 text-sm text-red-700 dark:bg-red-950/30 dark:text-red-300 text-start">
      {error.status ? <bdi dir="ltr" className="font-mono text-xs me-2">{error.status}</bdi> : null}
      {lines.map((l, i) => (
        <p key={i} className="break-words">{l}</p>
      ))}
    </div>
  );
}
