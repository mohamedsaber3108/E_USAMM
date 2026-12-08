// Owner order 2026-12-07: staff set one user's package and per-feature values. The server decides access
// (pricing.override.grant); a 403 shows a message instead of the forms.
import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { adminApi, type UserEntitlementFeature, type UserEntitlements } from '@/api/admin';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';

const NS = 'adminUserPackages';
const REASON_MAX = 255;
const OVERRIDE_MAX_DAYS = 90; // the server decides (PRICING_OVERRIDE_MAX_DAYS); this is fast feedback

function status(err: unknown): number | undefined {
  return (err as { response?: { status?: number } })?.response?.status;
}

// The server's English text is shown as it came, for any 400 (same default as the other admin pages).
function serverText(err: unknown): string | undefined {
  const data = (err as { response?: { data?: unknown } })?.response?.data;
  if (!data || typeof data !== 'object') return undefined;
  const parts = Object.values(data as Record<string, unknown>).flatMap((v) => (Array.isArray(v) ? v : [v]));
  const text = parts.filter((p) => typeof p === 'string').join(' ');
  return text || undefined;
}

// A local date-time from the input becomes an ISO string; an empty box means "no limit".
function toIso(local: string): string | undefined {
  if (!local) return undefined;
  const d = new Date(local);
  return Number.isNaN(d.getTime()) ? undefined : d.toISOString();
}

export default function AdminUserPackages({ userId }: { userId: number }) {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const qc = useQueryClient();
  const key = ['admin-user-entitlements', userId];

  const [reason, setReason] = useState('');
  const [reasonMissing, setReasonMissing] = useState(false);
  const [pkgCode, setPkgCode] = useState('');
  const [validFrom, setValidFrom] = useState('');
  const [validTo, setValidTo] = useState('');
  const [featureKey, setFeatureKey] = useState('');
  const [rawValue, setRawValue] = useState('');
  const [overrideUntil, setOverrideUntil] = useState('');
  const [formError, setFormError] = useState('');

  const q = useQuery({
    queryKey: key,
    queryFn: async () => (await adminApi.userPackages.get(userId)).data,
    retry: false,
  });

  const done = (msg: string) => {
    toast.success(t(`${NS}.${msg}`));
    setReason('');
    setFormError('');
    qc.invalidateQueries({ queryKey: key });
  };
  const failed = (err: unknown) => {
    setFormError(status(err) === 403 ? t(`${NS}.forbidden`) : serverText(err) || t(`${NS}.saveError`));
  };

  const assign = useMutation({
    mutationFn: () =>
      adminApi.userPackages.assign(userId, {
        package_code: pkgCode, starts_at: toIso(validFrom), ends_at: toIso(validTo), reason: reason.trim(),
      }),
    onSuccess: () => done('assigned'),
    onError: failed,
  });
  const cancel = useMutation({
    mutationFn: (id: number) => adminApi.userPackages.cancel(userId, id, reason.trim()),
    onSuccess: () => done('cancelled'),
    onError: failed,
  });
  const addOverride = useMutation({
    mutationFn: (v: { feature_key: string; value: boolean | number | string }) =>
      adminApi.userPackages.addOverride(userId, { ...v, ends_at: toIso(overrideUntil), reason: reason.trim() }),
    onSuccess: () => { setRawValue(''); setOverrideUntil(''); done('overrideAdded'); },
    onError: failed,
  });
  const removeOverride = useMutation({
    mutationFn: (id: number) => adminApi.userPackages.removeOverride(userId, id, reason.trim()),
    onSuccess: () => done('overrideRemoved'),
    onError: failed,
  });

  const busy = assign.isPending || cancel.isPending || addOverride.isPending || removeOverride.isPending;
  const needReason = () => {
    if (reason.trim()) { setReasonMissing(false); return false; }
    setReasonMissing(true);
    return true;
  };

  const data: UserEntitlements | undefined = q.data;
  const nameOf = (o: { name?: string; name_ar?: string }) => (isAr && o.name_ar ? o.name_ar : o.name ?? '');
  const when = (iso: string | null) =>
    iso ? new Date(iso).toLocaleString(isAr ? 'ar-EG' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' }) : '';
  const shown = (f: UserEntitlementFeature) => {
    if (f.value === null) return t(`${NS}.denied`);
    if (f.value_type === 'bool') return t(f.value ? `${NS}.yes` : `${NS}.no`);
    if (f.value_type === 'int' && f.value === -1) return t(`${NS}.unlimited`);
    return String(f.value);
  };

  if (q.isLoading) return <p className="text-sm text-muted-foreground">{t(`${NS}.loading`)}</p>;
  if (q.isError) {
    return (
      <p role="alert" className="text-sm text-destructive">
        {status(q.error) === 403 ? t(`${NS}.forbidden`) : t(`${NS}.loadFailed`)}
      </p>
    );
  }
  if (!data) return null;

  const chosen = data.features.find((f) => f.key === featureKey);
  const submitOverride = () => {
    if (!chosen || needReason()) return;
    const until = toIso(overrideUntil);
    if (!until) { setFormError(t(`${NS}.expiryRequired`)); return; }
    const ms = new Date(until).getTime() - Date.now();
    if (ms <= 0) { setFormError(t(`${NS}.expiryPast`)); return; }
    if (ms > OVERRIDE_MAX_DAYS * 86_400_000) { setFormError(t(`${NS}.expiryTooLong`)); return; }
    let value: boolean | number | string;
    if (chosen.value_type === 'bool') value = rawValue === 'true';
    else if (chosen.value_type === 'int') {
      const n = Number(rawValue);
      if (rawValue.trim() === '' || !Number.isInteger(n) || n < -1) {
        setFormError(t(`${NS}.badNumber`));
        return;
      }
      value = n;
    } else {
      if (!rawValue.trim()) { setFormError(t(`${NS}.badText`)); return; }
      value = rawValue.trim();
    }
    setFormError('');
    addOverride.mutate({ feature_key: chosen.key, value });
  };
  const featureLabel = (k: string) => {
    const f = data.features.find((x) => x.key === k);
    return f ? nameOf(f) || k : k;
  };

  return (
    <section aria-labelledby={`pk-title-${userId}`} className="space-y-4" data-testid="user-packages">
      <h3 id={`pk-title-${userId}`} className="text-sm font-semibold">{t(`${NS}.title`)}</h3>

      <div className="space-y-1">
        <label htmlFor={`pk-reason-${userId}`} className="block text-sm font-medium">{t(`${NS}.reasonLabel`)}</label>
        <Input
          id={`pk-reason-${userId}`}
          value={reason}
          maxLength={REASON_MAX}
          autoComplete="off"
          aria-invalid={reasonMissing}
          onChange={(e) => setReason(e.target.value)}
        />
        {reasonMissing && <p role="alert" className="text-xs text-destructive">{t(`${NS}.reasonRequired`)}</p>}
      </div>
      {formError && <p role="alert" className="text-sm text-destructive">{formError}</p>}

      <div className="space-y-2">
        <h4 className="text-sm font-medium">{t(`${NS}.packagesTitle`)}</h4>
        {data.grants.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t(`${NS}.noPackage`)}</p>
        ) : (
          <ul className="space-y-2 text-sm" data-testid="pk-grants">
            {data.grants.map((g) => (
              <li key={g.id} className="flex flex-wrap items-center gap-2 rounded-md border border-border p-2">
                <span className="font-medium">{nameOf(g) || g.package}</span>
                <Badge variant={g.current ? 'default' : 'outline'}>
                  {g.current ? t(`${NS}.current`) : t(`${NS}.ended`)}
                </Badge>
                <span className="text-xs text-muted-foreground">
                  <bdi>{when(g.starts_at)}</bdi> → {g.ends_at ? <bdi>{when(g.ends_at)}</bdi> : t(`${NS}.noEnd`)}
                </span>
                {g.status !== 'cancelled' && g.status !== 'expired' && (
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={busy}
                    aria-label={t(`${NS}.cancelLabel`, { name: nameOf(g) || g.package })}
                    onClick={() => { if (!needReason()) cancel.mutate(g.id); }}
                  >
                    {t(`${NS}.cancel`)}
                  </Button>
                )}
              </li>
            ))}
          </ul>
        )}

        <form
          className="grid grid-cols-1 gap-2 sm:grid-cols-3"
          data-testid="pk-assign-form"
          onSubmit={(e) => { e.preventDefault(); if (pkgCode && !needReason()) assign.mutate(); }}
        >
          <label className="text-sm">
            {t(`${NS}.package`)}
            <select
              className="mt-1 w-full rounded-md border border-input bg-background p-2 text-sm"
              value={pkgCode}
              onChange={(e) => setPkgCode(e.target.value)}
            >
              <option value="">—</option>
              {data.available_packages.map((p) => (
                <option key={p.code} value={p.code}>{nameOf(p) || p.code}</option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            {t(`${NS}.validFrom`)}
            <Input type="datetime-local" value={validFrom} onChange={(e) => setValidFrom(e.target.value)} />
          </label>
          <label className="text-sm">
            {t(`${NS}.validTo`)}
            <Input type="datetime-local" value={validTo} onChange={(e) => setValidTo(e.target.value)} />
          </label>
          <div className="sm:col-span-3">
            <Button type="submit" size="sm" disabled={!pkgCode || busy}>{t(`${NS}.assign`)}</Button>
          </div>
        </form>
      </div>

      <div className="space-y-2">
        <h4 className="text-sm font-medium">{t(`${NS}.featuresTitle`)}</h4>
        <ul className="grid grid-cols-1 gap-1 text-sm sm:grid-cols-2" data-testid="pk-features">
          {data.features.map((f) => (
            <li key={f.key} className="flex flex-wrap items-center gap-2">
              <span>{nameOf(f) || f.key}</span>
              <bdi className="font-medium">{shown(f)}</bdi>
              {f.overridden && <Badge variant="secondary">{t(`${NS}.overridden`)}</Badge>}
            </li>
          ))}
        </ul>
      </div>

      <div className="space-y-2">
        <h4 className="text-sm font-medium">{t(`${NS}.overridesTitle`)}</h4>
        {data.overrides.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t(`${NS}.noOverrides`)}</p>
        ) : (
          <ul className="space-y-2 text-sm" data-testid="pk-overrides">
            {data.overrides.map((o) => (
              <li key={o.id} className="flex flex-wrap items-center gap-2 rounded-md border border-border p-2">
                <span className="font-medium">{featureLabel(o.feature)}</span>
                <bdi>{o.value === -1 ? t(`${NS}.unlimited`) : typeof o.value === 'boolean' ? t(o.value ? `${NS}.yes` : `${NS}.no`) : String(o.value)}</bdi>
                <Badge variant={o.current ? 'default' : 'outline'}>{o.current ? t(`${NS}.current`) : t(`${NS}.ended`)}</Badge>
                {o.ends_at && <span className="text-xs text-muted-foreground">{t(`${NS}.until`)} <bdi>{when(o.ends_at)}</bdi></span>}
                <span className="w-full break-words text-xs">{o.reason}</span>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={busy}
                  aria-label={t(`${NS}.removeLabel`, { name: featureLabel(o.feature) })}
                  onClick={() => { if (!needReason()) removeOverride.mutate(o.id); }}
                >
                  {t(`${NS}.remove`)}
                </Button>
              </li>
            ))}
          </ul>
        )}

        <form
          className="grid grid-cols-1 gap-2 sm:grid-cols-3"
          noValidate
          data-testid="pk-override-form"
          onSubmit={(e) => { e.preventDefault(); submitOverride(); }}
        >
          <label className="text-sm">
            {t(`${NS}.feature`)}
            <select
              className="mt-1 w-full rounded-md border border-input bg-background p-2 text-sm"
              value={featureKey}
              onChange={(e) => { setFeatureKey(e.target.value); setRawValue(''); }}
            >
              <option value="">—</option>
              {data.features.map((f) => <option key={f.key} value={f.key}>{nameOf(f) || f.key}</option>)}
            </select>
          </label>
          <label className="text-sm">
            {t(`${NS}.value`)}
            {chosen?.value_type === 'bool' ? (
              <select
                className="mt-1 w-full rounded-md border border-input bg-background p-2 text-sm"
                value={rawValue}
                onChange={(e) => setRawValue(e.target.value)}
              >
                <option value="">—</option>
                <option value="true">{t(`${NS}.yes`)}</option>
                <option value="false">{t(`${NS}.no`)}</option>
              </select>
            ) : (
              <Input
                type={chosen?.value_type === 'int' ? 'number' : 'text'}
                min={chosen?.value_type === 'int' ? -1 : undefined}
                step={chosen?.value_type === 'int' ? 1 : undefined}
                value={rawValue}
                disabled={!chosen}
                onChange={(e) => setRawValue(e.target.value)}
              />
            )}
          </label>
          <label className="text-sm">
            {t(`${NS}.validTo`)}
            <Input type="datetime-local" value={overrideUntil} onChange={(e) => setOverrideUntil(e.target.value)} />
          </label>
          <div className="sm:col-span-3">
            {chosen?.value_type === 'int' && <p className="mb-2 text-xs text-muted-foreground">{t(`${NS}.unlimitedHint`)}</p>}
            <Button type="submit" size="sm" disabled={!chosen || rawValue === '' || busy}>{t(`${NS}.addOverride`)}</Button>
          </div>
        </form>
      </div>
    </section>
  );
}
