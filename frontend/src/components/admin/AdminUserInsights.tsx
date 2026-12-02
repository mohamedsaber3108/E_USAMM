// EDU-ADM-22 part 2: why access, timeline, notes and time-limited grants for one user (staff page).
import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { adminApi, type UserAccess, type UserGrant } from '@/api/admin';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';

import { NS, eventLabel, insightError, iso } from './adminUserInsightsText';

type T = (key: string, opts?: Record<string, unknown>) => string;

function when(iso: string | null | undefined, lang: string): string {
  if (!iso) return '';
  return new Date(iso).toLocaleString(lang === 'ar' ? 'ar-EG' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' });
}

function Loading({ state, t }: { state: { isLoading: boolean; isError: boolean }; t: T }) {
  if (state.isLoading) return <p className="text-sm text-muted-foreground">{t(`${NS}.loading`)}</p>;
  if (state.isError) return <p role="alert" className="text-sm text-destructive">{t(`${NS}.loadFailed`)}</p>;
  return null;
}

export default function AdminUserInsights({ userId, canGrant }: { userId: number; canGrant: boolean }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const qc = useQueryClient();
  const moduleName = (key: string) => t(`${NS}.modules.${key}`, { defaultValue: key });

  const access = useQuery({ queryKey: ['admin-user-access', userId], queryFn: async () => (await adminApi.users.access(userId)).data });
  const timeline = useQuery({ queryKey: ['admin-user-timeline', userId], queryFn: async () => (await adminApi.users.timeline(userId)).data });
  const notes = useQuery({ queryKey: ['admin-user-notes', userId], queryFn: async () => (await adminApi.users.notes(userId)).data });
  const grants = useQuery({ queryKey: ['admin-user-grants', userId], queryFn: async () => (await adminApi.users.grants(userId)).data });

  const refresh = () => {
    for (const k of ['admin-user-access', 'admin-user-timeline', 'admin-user-notes', 'admin-user-grants']) {
      qc.invalidateQueries({ queryKey: [k, userId] });
    }
  };

  const [noteText, setNoteText] = useState('');
  const addNote = useMutation({
    mutationFn: () => adminApi.users.addNote(userId, noteText.trim()),
    onSuccess: () => { setNoteText(''); toast.success(t(`${NS}.noteAdded`)); refresh(); },
    onError: (e) => toast.error(insightError(e, t)),
  });

  const [grantKey, setGrantKey] = useState('');
  const [grantDays, setGrantDays] = useState('7');
  const [grantReason, setGrantReason] = useState('');
  const addGrant = useMutation({
    mutationFn: () => adminApi.users.addGrant(userId, { key: grantKey, days: Number(grantDays), reason: grantReason.trim() }),
    onSuccess: () => { setGrantReason(''); toast.success(t(`${NS}.grantAdded`)); refresh(); },
    onError: (e) => toast.error(insightError(e, t)),
  });
  const revoke = useMutation({
    mutationFn: (g: UserGrant) => adminApi.users.revokeGrant(userId, g.id),
    onSuccess: () => { toast.success(t(`${NS}.grantRevoked`)); refresh(); },
    onError: (e) => toast.error(insightError(e, t)),
  });

  const reasonText = (r: UserAccess['reasons'][number]) => {
    if (r.code === 'group') return t(`${NS}.reason.group`, { name: iso(r.name) });
    if (r.code === 'grant') return t(`${NS}.reason.grant`, { module: moduleName(r.key ?? ''), until: when(r.until, lang) });
    return t(`${NS}.reason.${r.code}`);
  };

  return (
    <Tabs defaultValue="access" className="w-full" dir={typeof i18n.dir === 'function' ? i18n.dir() : undefined}>
      <TabsList className="flex h-auto w-full flex-wrap">
        <TabsTrigger value="access">{t(`${NS}.tabs.access`)}</TabsTrigger>
        <TabsTrigger value="timeline">{t(`${NS}.tabs.timeline`)}</TabsTrigger>
        <TabsTrigger value="notes">{t(`${NS}.tabs.notes`)}</TabsTrigger>
        <TabsTrigger value="grants">{t(`${NS}.tabs.grants`)}</TabsTrigger>
      </TabsList>

      <TabsContent value="access" className="space-y-3">
        <Loading state={access} t={t} />
        {access.data && (
          <>
            <ul className="space-y-1 text-sm" data-testid="access-reasons">
              {access.data.reasons.length === 0
                ? <li>{t(`${NS}.reason.none`)}</li>
                : access.data.reasons.map((r, i) => <li key={i}>{reasonText(r)}</li>)}
            </ul>
            <h4 className="text-sm font-medium">{t(`${NS}.modulesTitle`)}</h4>
            <ul className="grid grid-cols-1 gap-1 text-sm sm:grid-cols-2">
              {access.data.modules.map((m) => (
                <li key={m.key} className="flex flex-wrap items-center gap-2">
                  <span>{moduleName(m.key)}</span>
                  <Badge variant={m.on_for_everyone ? 'secondary' : 'outline'}>
                    {m.on_for_everyone ? t(`${NS}.onForEveryone`) : t(`${NS}.offForEveryone`)}
                  </Badge>
                  {m.granted_until && <Badge>{t(`${NS}.grantedUntil`, { until: when(m.granted_until, lang) })}</Badge>}
                </li>
              ))}
            </ul>
            {!access.data.grants_enforced && <p className="text-xs text-muted-foreground">{t(`${NS}.notEnforced`)}</p>}
          </>
        )}
      </TabsContent>

      <TabsContent value="timeline">
        <Loading state={timeline} t={t} />
        {timeline.data && (
          <>
            {timeline.data.events.length === 0 && <p className="text-sm">{t(`${NS}.empty`)}</p>}
            <ol className="max-h-72 space-y-2 overflow-y-auto text-sm" data-testid="timeline" tabIndex={0} aria-label={t(`${NS}.timelineLabel`)}>
              {timeline.data.events.map((ev, i) => (
                <li key={i} className="border-s-2 border-border ps-3">
                  <div>{eventLabel(ev, t)}</div>
                  <div className="text-xs text-muted-foreground">
                    <time dateTime={ev.at}>{when(ev.at, lang)}</time>
                    {ev.by ? <span> · {t(`${NS}.by`, { email: iso(ev.by) })}</span> : null}
                  </div>
                </li>
              ))}
            </ol>
            <p className="mt-2 text-xs text-muted-foreground">{t(`${NS}.timelineLimit`, { limit: timeline.data.limit })}</p>
          </>
        )}
      </TabsContent>

      <TabsContent value="notes" className="space-y-3">
        <form
          className="space-y-2"
          onSubmit={(e) => { e.preventDefault(); if (noteText.trim()) addNote.mutate(); }}
        >
          <label htmlFor={`note-${userId}`} className="sr-only">{t(`${NS}.notePlaceholder`)}</label>
          <Textarea
            id={`note-${userId}`}
            value={noteText}
            maxLength={2000}
            placeholder={t(`${NS}.notePlaceholder`)}
            onChange={(e) => setNoteText(e.target.value)}
          />
          <div className="flex items-center justify-between gap-2">
            <p className="text-xs text-muted-foreground">{t(`${NS}.noteHelp`)}</p>
            <Button type="submit" size="sm" disabled={!noteText.trim() || addNote.isPending}>{t(`${NS}.noteAdd`)}</Button>
          </div>
        </form>
        <Loading state={notes} t={t} />
        {notes.data && (
          <ul className="max-h-60 space-y-2 overflow-y-auto text-sm" data-testid="notes" tabIndex={0} aria-label={t(`${NS}.notesLabel`)}>
            {notes.data.results.length === 0 && <li>{t(`${NS}.empty`)}</li>}
            {notes.data.results.map((n) => (
              <li key={n.id} className="rounded-md border border-border p-2">
                <p className="whitespace-pre-wrap break-words">{n.text}</p>
                <p className="text-xs text-muted-foreground">
                  {when(n.created_at, lang)}{n.author ? ` · ${t(`${NS}.by`, { email: iso(n.author) })}` : ''}
                </p>
              </li>
            ))}
          </ul>
        )}
      </TabsContent>

      <TabsContent value="grants" className="space-y-3">
        {canGrant ? (
          <form
            className="grid grid-cols-1 gap-2 sm:grid-cols-3"
            onSubmit={(e) => { e.preventDefault(); addGrant.mutate(); }}
            data-testid="grant-form"
          >
            <label className="text-sm">
              {t(`${NS}.grantModule`)}
              <select
                required
                className="mt-1 w-full rounded-md border border-input bg-background p-2 text-sm"
                value={grantKey}
                onChange={(e) => setGrantKey(e.target.value)}
              >
                <option value="">—</option>
                {(access.data?.modules ?? []).map((m) => <option key={m.key} value={m.key}>{moduleName(m.key)}</option>)}
              </select>
            </label>
            <label className="text-sm">
              {t(`${NS}.grantDays`)}
              <Input type="number" min={1} max={90} value={grantDays} onChange={(e) => setGrantDays(e.target.value)} />
            </label>
            <label className="text-sm">
              {t(`${NS}.grantReason`)}
              <Input value={grantReason} maxLength={300} onChange={(e) => setGrantReason(e.target.value)} />
            </label>
            <div className="sm:col-span-3">
              {access.isError && <p role="alert" className="mb-2 text-sm text-destructive">{t(`${NS}.loadFailed`)}</p>}
              <Button type="submit" size="sm" disabled={!grantKey || addGrant.isPending}>{t(`${NS}.grantAdd`)}</Button>
            </div>
          </form>
        ) : (
          <p className="text-sm text-muted-foreground">{t(`${NS}.superuserOnly`)}</p>
        )}
        <Loading state={grants} t={t} />
        {grants.data && (
          <ul className="space-y-2 text-sm" data-testid="grants">
            {grants.data.results.length === 0 && <li>{t(`${NS}.empty`)}</li>}
            {grants.data.results.map((g) => (
              <li key={g.id} className="flex flex-wrap items-center gap-2 rounded-md border border-border p-2">
                <span className="font-medium">{moduleName(g.key)}</span>
                <Badge variant={g.active ? 'default' : 'outline'}>{g.active ? t(`${NS}.grantActive`) : t(`${NS}.grantEnded`)}</Badge>
                <span className="text-xs text-muted-foreground">{t(`${NS}.grantUntil`, { until: when(g.expires_at, lang) })}</span>
                <span className="w-full text-xs">{g.reason}</span>
                {canGrant && g.active && (
                  <Button
                    size="sm"
                    variant="outline"
                    aria-label={t(`${NS}.revokeLabel`, { module: moduleName(g.key) })}
                    onClick={() => { if (window.confirm(t(`${NS}.revokeConfirm`))) revoke.mutate(g); }}
                    disabled={revoke.isPending}
                  >
                    {t(`${NS}.grantRevoke`)}
                  </Button>
                )}
              </li>
            ))}
          </ul>
        )}
      </TabsContent>
    </Tabs>
  );
}
