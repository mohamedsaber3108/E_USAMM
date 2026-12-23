import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import SEO from '@/components/SEO';
import { Bot } from 'lucide-react';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { httpStatus } from '@/hooks/useProgramsEnabled';
import {
  COPILOT_TOOLS,
  copilotApi,
  copilotErrorText,
  type CopilotPlan,
  type CopilotStep,
  type CopilotTool,
} from '@/features/copilot/copilotApi';

type Action = { (): Promise<unknown> };

// Which argument fields each tool takes, and whether the value is a number.
const FIELDS: Record<CopilotTool, { name: string; number: boolean }[]> = {
  publish_course: [{ name: 'course_id', number: true }],
  unpublish_course: [{ name: 'course_id', number: true }],
  send_notification: [
    { name: 'user_id', number: true },
    { name: 'subject', number: false },
    { name: 'body', number: false },
  ],
  add_course_to_bundle: [
    { name: 'bundle_id', number: true },
    { name: 'course_id', number: true },
  ],
};

/** Copilot: propose a plan, a second staff member approves it and each step, the requester runs it. */
export default function AdminCopilot() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const [tool, setTool] = useState<CopilotTool>(COPILOT_TOOLS[0]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [steps, setSteps] = useState<CopilotStep[]>([]);

  const list = useQuery({
    queryKey: ['admin-copilot-plans'],
    queryFn: async () => (await copilotApi.list()).data.results,
    enabled: !!isAdmin,
    retry: (count, err) => ![403, 404].includes(httpStatus(err) ?? 0) && count < 2,
  });
  const refresh = () => qc.invalidateQueries({ queryKey: ['admin-copilot-plans'] });

  const propose = useMutation({
    mutationFn: async () => copilotApi.propose(steps),
    onSuccess: () => {
      setSteps([]);
      refresh();
    },
  });
  const act = useMutation({
    mutationFn: async (fn: Action) => fn(),
    onSettled: refresh,
  });

  if (authLoading) return <AdminLoadingSkeleton />;
  if (!isAdmin) return null;

  const status = httpStatus(list.error);
  if (status === 404 || status === 403) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center px-4">
        <div className="text-center max-w-md" role="status">
          <h1 className="text-xl font-semibold">{t(status === 404 ? 'adminCopilot.unavailableTitle' : 'adminCopilot.forbiddenTitle')}</h1>
          <p className="text-sm text-muted-foreground mt-2">{t(status === 404 ? 'adminCopilot.unavailableBody' : 'adminCopilot.forbiddenBody')}</p>
        </div>
      </div>
    );
  }

  const fields = FIELDS[tool];
  const complete = fields.every((f) => (values[f.name] ?? '').trim() !== '' && (!f.number || Number(values[f.name]) > 0));
  const toolNames: Record<string, string> = {
    publish_course: t('adminCopilot.tools.publish_course'),
    unpublish_course: t('adminCopilot.tools.unpublish_course'),
    send_notification: t('adminCopilot.tools.send_notification'),
    add_course_to_bundle: t('adminCopilot.tools.add_course_to_bundle'),
  };
  const fieldLabels: Record<string, string> = {
    course_id: t('adminCopilot.fields.course_id'),
    user_id: t('adminCopilot.fields.user_id'),
    subject: t('adminCopilot.fields.subject'),
    body: t('adminCopilot.fields.body'),
    bundle_id: t('adminCopilot.fields.bundle_id'),
  };
  const statusNames: Record<string, string> = {
    proposed: t('adminCopilot.status.proposed'),
    approved: t('adminCopilot.status.approved'),
    running: t('adminCopilot.status.running'),
    done: t('adminCopilot.status.done'),
    failed: t('adminCopilot.status.failed'),
    cancelled: t('adminCopilot.status.cancelled'),
    expired: t('adminCopilot.status.expired'),
  };
  const toolName = (k: string) => toolNames[k] ?? k;
  const addStep = () => {
    const params: Record<string, string | number> = {};
    fields.forEach((f) => {
      params[f.name] = f.number ? Number(values[f.name]) : values[f.name].trim();
    });
    setSteps([...steps, { tool, params }]);
    setValues({});
  };
  const input = 'w-full rounded-md border bg-background p-2';
  const failure = (err: unknown) => copilotErrorText(err) || t('adminCopilot.errorGeneric');
  const btn = 'rounded-md bg-primary px-3 py-1.5 text-primary-foreground disabled:opacity-50';

  const planActions = (p: CopilotPlan) => (
    <div className="flex flex-wrap gap-2">
      {!p.mine && p.status === 'proposed' && (
        <button type="button" className={btn} disabled={act.isPending} onClick={() => act.mutate(() => copilotApi.approvePlan(p))}>
          {t('adminCopilot.approvePlan')}
        </button>
      )}
      {(p.status === 'approved' || p.status === 'running') &&
        p.steps.map((_, i) => {
          const approved = p.approved_steps.includes(i);
          if (!p.mine && !approved) {
            return (
              <button key={`a${i}`} type="button" className={btn} disabled={act.isPending} onClick={() => act.mutate(() => copilotApi.approveStep(p, i))}>
                {t('adminCopilot.approveStep')} {i + 1}
              </button>
            );
          }
          if (p.mine && approved) {
            return (
              <button key={`r${i}`} type="button" className={btn} disabled={act.isPending} onClick={() => act.mutate(() => copilotApi.runStep(p, i))}>
                {t('adminCopilot.runStep')} {i + 1}
              </button>
            );
          }
          return null;
        })}
    </div>
  );

  return (
    <div className="mx-auto max-w-4xl px-4 py-6 space-y-6 text-start">
      <SEO title={t('adminCopilot.title')} />
      <AdminPageHeader icon={Bot} title={t('adminCopilot.title')} subtitle={t('adminCopilot.subtitle')} />

      <section className="rounded-md border p-4 space-y-3" aria-labelledby="copilot-propose">
        <h2 id="copilot-propose" className="font-medium">{t('adminCopilot.proposeTitle')}</h2>
        <label htmlFor="copilot-tool" className="text-sm font-medium block">{t('adminCopilot.tool')}</label>
        <select id="copilot-tool" className={input} value={tool} onChange={(e) => { setTool(e.target.value as CopilotTool); setValues({}); }}>
          {COPILOT_TOOLS.map((k) => <option key={k} value={k}>{toolName(k)}</option>)}
        </select>
        {fields.map((f) => (
          <div key={f.name}>
            <label htmlFor={`copilot-${f.name}`} className="text-sm font-medium block">{fieldLabels[f.name]}</label>
            <input id={`copilot-${f.name}`} type={f.number ? 'number' : 'text'} min={f.number ? 1 : undefined} className={input}
              value={values[f.name] ?? ''} onChange={(e) => setValues({ ...values, [f.name]: e.target.value })} />
          </div>
        ))}
        <button type="button" className={btn} disabled={!complete} onClick={addStep}>{t('adminCopilot.addStep')}</button>

        {steps.length > 0 && (
          <ol className="list-decimal ps-5 text-sm space-y-1">
            {steps.map((s, i) => (
              <li key={i}>
                {toolName(s.tool)}: <span dir="ltr">{Object.entries(s.params).map(([k, v]) => `${k}=${v}`).join(', ')}</span>
              </li>
            ))}
          </ol>
        )}
        <button type="button" className={btn} disabled={steps.length === 0 || propose.isPending} onClick={() => propose.mutate()}>
          {t('adminCopilot.propose')}
        </button>
        {propose.isSuccess && <p role="status" className="text-sm">{t('adminCopilot.proposed')}</p>}
        {propose.isError && <p role="alert" className="text-sm text-destructive">{failure(propose.error)}</p>}
      </section>

      <section className="space-y-3" aria-labelledby="copilot-plans">
        <h2 id="copilot-plans" className="font-medium">{t('adminCopilot.plansTitle')}</h2>
        {act.isError && <p role="alert" className="text-sm text-destructive">{failure(act.error)}</p>}
        {list.isLoading ? (
          <AdminLoadingSkeleton />
        ) : list.error ? (
          <p role="alert" className="text-sm text-destructive">{t('adminCopilot.loadError')}</p>
        ) : (list.data ?? []).length === 0 ? (
          <p className="text-sm text-muted-foreground">{t('adminCopilot.empty')}</p>
        ) : (
          (list.data ?? []).map((p) => (
            <article key={p.id} className="rounded-md border p-4 space-y-2" aria-label={`${t('adminCopilot.plan')} ${p.id.slice(0, 8)}`}>
              <header className="flex flex-wrap justify-between gap-2 text-sm">
                <span dir="ltr">{p.admin_email}</span>
                <span className="font-medium">{statusNames[p.status] ?? p.status}</span>
              </header>
              <ol className="list-decimal ps-5 text-sm space-y-1">
                {p.steps.map((s, i) => (
                  <li key={i}>
                    {toolName(s.tool)}: <span dir="ltr">{Object.entries(s.params ?? {}).map(([k, v]) => `${k}=${v}`).join(', ')}</span>
                    {p.approved_steps.includes(i) && <span className="ms-2 text-muted-foreground">({t('adminCopilot.stepApproved')})</span>}
                  </li>
                ))}
              </ol>
              {p.expires_at && <p className="text-xs text-muted-foreground">{t('adminCopilot.expires')} {new Date(p.expires_at).toLocaleString(i18n.language)}</p>}
              {p.calls.length > 0 && (
                <ul className="text-sm">
                  {p.calls.map((c, i) => (
                    <li key={i} dir="ltr">{c.tool}: {c.status}{c.result ? `, ${c.result}` : ''}</li>
                  ))}
                </ul>
              )}
              {planActions(p)}
            </article>
          ))
        )}
      </section>
    </div>
  );
}
