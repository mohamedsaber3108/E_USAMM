import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import {
  adminApi,
  type PeopleImportAction,
  type PeopleImportActionBody,
  type PeopleImportBatch,
  type PeopleImportDryRun,
  type PeopleImportRow,
} from '@/api/admin';

// Staff import of people (P24-A1-T8): paste or upload, check every row, see a dry run, then commit.
// Nothing is written until "Run import". Only the invite action sends an email.
const ACTIONS: PeopleImportAction[] = ['contact', 'create', 'invite', 'enrol', 'tag', 'grant'];
const NEEDS_ADULTS: PeopleImportAction[] = ['invite', 'create'];
const FIELD = 'w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm';
const BTN = 'rounded-md px-3 py-2 text-sm font-medium focus-visible:outline focus-visible:outline-2 focus-visible:outline-teal-600 disabled:opacity-50';
const PRIMARY = `${BTN} bg-teal-600 text-white hover:bg-teal-700`;
const SECONDARY = `${BTN} border border-gray-300 dark:border-gray-600 text-gray-800 dark:text-gray-100`;

function problem(err: unknown, t: (k: string) => string): string {
  const res = (err as { response?: { status?: number; data?: { detail?: string } } })?.response;
  if (res?.status === 403) return t('peopleImport.error.forbidden');
  if (res?.status === 404) return t('peopleImport.error.notFound');
  if (res?.status === 409) return t('peopleImport.error.conflict');
  if (res?.status === 429) return t('peopleImport.error.rateLimit');
  if (res?.status === 400 && res.data?.detail) return res.data.detail; // a plain sentence from the server
  return t('peopleImport.error.generic');
}

interface Props {
  /** Only a super admin may grant access (same rule as the grants screen). */
  canGrant: boolean;
  onClose: () => void;
}

export default function PeopleImport({ canGrant, onClose }: Props) {
  const { t } = useTranslation();
  const [text, setText] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [single, setSingle] = useState({ first: '', last: '', email: '', phone: '' });
  const [batch, setBatch] = useState<PeopleImportBatch | null>(null);
  const [busy, setBusy] = useState(false);
  const [action, setAction] = useState<PeopleImportAction>('contact');
  const [courseId, setCourseId] = useState('');
  const [tagId, setTagId] = useState('');
  const [grantKey, setGrantKey] = useState('');
  const [grantDays, setGrantDays] = useState('7');
  const [reason, setReason] = useState('');
  const [adults, setAdults] = useState(false);
  const [dry, setDry] = useState<PeopleImportDryRun | null>(null);
  const [approval, setApproval] = useState<number | null>(null);
  const [edit, setEdit] = useState<{ row: number; email: string; phone: string; first_name: string; last_name: string } | null>(null);

  const refresh = async (id: number) => {
    const res = await adminApi.peopleImport.batch(id);
    setBatch(res.data);
    return res.data;
  };

  // While the job runs, ask again every two seconds until it finishes.
  useEffect(() => {
    if (!batch || batch.status !== 'committing') return;
    const timer = window.setTimeout(() => {
      refresh(batch.id).catch(() => toast.error(t('peopleImport.error.generic')));
    }, 2000);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [batch]);

  const body = (): PeopleImportActionBody => {
    const out: PeopleImportActionBody = { action };
    if (action === 'enrol') out.params = { course_id: Number(courseId) };
    if (action === 'tag') out.params = { tag_id: Number(tagId) };
    if (action === 'grant') out.params = { key: grantKey.trim(), days: Number(grantDays) };
    if (reason.trim()) out.reason = reason.trim();
    if (NEEDS_ADULTS.includes(action)) out.adults_attested = adults;
    return out;
  };

  const run = async (fn: () => Promise<void>) => {
    setBusy(true);
    try {
      await fn();
    } catch (err) {
      toast.error(problem(err, t));
    } finally {
      setBusy(false);
    }
  };

  const addSingle = () => {
    const name = `${single.first} ${single.last}`.trim().replace(/,/g, ' ');
    const clean = (v: string) => v.replace(/[,\n\r]/g, ' ').trim();
    const line = `${name},${clean(single.email)},${clean(single.phone)}`;
    setText((cur) => (cur.trim() ? `${cur.replace(/\n+$/, '')}\n${line}` : `name,email,phone\n${line}`));
    setSingle({ first: '', last: '', email: '', phone: '' });
  };

  const check = () =>
    run(async () => {
      const res = await adminApi.peopleImport.createBatch(file ? { file } : { text });
      setBatch(res.data);
      setDry(null);
      setApproval(null);
    });

  const saveFix = () =>
    run(async () => {
      if (!batch || !edit) return;
      await adminApi.peopleImport.fixRow(batch.id, edit.row, {
        email: edit.email, phone: edit.phone, first_name: edit.first_name, last_name: edit.last_name,
      });
      setEdit(null);
      setDry(null);
      await refresh(batch.id);
    });

  const dryRun = () =>
    run(async () => {
      if (!batch) return;
      const res = await adminApi.peopleImport.dryRun(batch.id, body());
      setDry(res.data);
    });

  const commit = () =>
    run(async () => {
      if (!batch) return;
      const res = await adminApi.peopleImport.commit(batch.id, body());
      if ('approval_required' in res.data) {
        setApproval(res.data.approval_id);
        return;
      }
      setBatch((cur) => (cur ? { ...cur, ...res.data, rows: cur.rows } : cur));
      await refresh(batch.id);
    });

  const undo = () =>
    run(async () => {
      if (!batch) return;
      await adminApi.peopleImport.undo(batch.id);
      await refresh(batch.id);
    });

  const downloadErrors = () =>
    run(async () => {
      if (!batch) return;
      const res = await adminApi.peopleImport.errorsCsv(batch.id);
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `import-${batch.id}-errors.csv`;
      a.click();
      URL.revokeObjectURL(url);
    });

  const paramsOk =
    (action !== 'enrol' || Number(courseId) > 0) &&
    (action !== 'tag' || Number(tagId) > 0) &&
    (action !== 'grant' || (grantKey.trim() !== '' && Number(grantDays) > 0 && reason.trim().length >= 3));
  const adultsOk = !NEEDS_ADULTS.includes(action) || adults;
  const rows: PeopleImportRow[] = batch?.rows ?? [];
  const inPreview = batch?.status === 'preview';
  const outcomes = batch?.counts.outcomes;

  return (
    <section aria-labelledby="people-import-title" className="mb-8 rounded-lg border border-gray-200 dark:border-gray-700 p-4" data-testid="people-import">
      <div className="flex items-center justify-between mb-2">
        <h2 id="people-import-title" className="text-lg font-semibold">{t('peopleImport.title')}</h2>
        <button type="button" className={SECONDARY} onClick={onClose}>{t('peopleImport.close')}</button>
      </div>
      <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">{t('peopleImport.intro')}</p>

      {!batch && (
        <div className="space-y-4">
          <fieldset className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <legend className="text-sm font-medium mb-1">{t('peopleImport.single.title')}</legend>
            {(['first', 'last', 'email', 'phone'] as const).map((k) => (
              <label key={k} className="text-sm">
                {t(`peopleImport.single.${k}`)}
                <input className={FIELD} value={single[k]} onChange={(e) => setSingle({ ...single, [k]: e.target.value })} />
              </label>
            ))}
            <button type="button" className={SECONDARY} onClick={addSingle} disabled={!single.email.trim() && !single.phone.trim()}>
              {t('peopleImport.single.add')}
            </button>
          </fieldset>
          <label className="block text-sm">
            {t('peopleImport.paste')}
            <textarea className={FIELD} rows={6} value={text} placeholder={t('peopleImport.pastePlaceholder')}
              onChange={(e) => setText(e.target.value)} />
          </label>
          <label className="block text-sm">
            {t('peopleImport.file')}
            <input type="file" accept=".csv,.tsv,.txt,.xlsx" className={FIELD} onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </label>
          <button type="button" className={PRIMARY} onClick={check} disabled={busy || (!file && !text.trim())}>
            {t('peopleImport.check')}
          </button>
        </div>
      )}

      {batch && (
        <div className="space-y-4">
          <p className="text-sm" data-testid="people-import-counts">
            {t('peopleImport.counts', {
              total: Number(batch.counts.total ?? 0), fresh: Number(batch.counts.new ?? 0),
              existing: Number(batch.counts.existing ?? 0), duplicate: Number(batch.counts.duplicate ?? 0),
              invalid: Number(batch.counts.invalid ?? 0),
            })}
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t('peopleImport.table.caption')}</caption>
              <thead>
                <tr className="text-start">
                  {['row', 'name', 'email', 'phone', 'status'].map((c) => (
                    <th key={c} scope="col" className="px-2 py-1 text-start">{t(`peopleImport.table.${c}`)}</th>
                  ))}
                  <th scope="col" className="px-2 py-1 text-start">{inPreview ? t('peopleImport.table.fix') : t('peopleImport.table.outcome')}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.row_no} className="border-t border-gray-100 dark:border-gray-800">
                    <td className="px-2 py-1">{r.row_no}</td>
                    <td className="px-2 py-1">{`${r.normalized.first_name ?? ''} ${r.normalized.last_name ?? ''}`.trim() || '-'}</td>
                    <td className="px-2 py-1" dir="ltr">{r.normalized.email || '-'}</td>
                    <td className="px-2 py-1" dir="ltr">{r.normalized.phone || '-'}</td>
                    <td className="px-2 py-1">
                      {t(`peopleImport.status.${r.status}`)}
                      {r.reasons.map((x) => ` · ${t(`peopleImport.reason.${x}`)}`)}
                    </td>
                    <td className="px-2 py-1">
                      {inPreview ? (
                        <button type="button" className={SECONDARY} onClick={() => setEdit({
                          row: r.row_no, email: r.normalized.email ?? '', phone: r.normalized.phone ?? '',
                          first_name: r.normalized.first_name ?? '', last_name: r.normalized.last_name ?? '',
                        })}>{t('peopleImport.table.edit')}</button>
                      ) : (r.outcome ? t(`peopleImport.outcome.${r.outcome}`, { defaultValue: r.outcome }) : '-')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {edit && inPreview && (
            <fieldset className="grid grid-cols-1 sm:grid-cols-2 gap-2 border rounded-md p-3">
              <legend className="text-sm font-medium">{t('peopleImport.table.editRow', { row: edit.row })}</legend>
              {(['first_name', 'last_name', 'email', 'phone'] as const).map((k) => (
                <label key={k} className="text-sm">
                  {t(`peopleImport.fields.${k}`)}
                  <input className={FIELD} value={edit[k]} onChange={(e) => setEdit({ ...edit, [k]: e.target.value })} />
                </label>
              ))}
              <div className="flex gap-2">
                <button type="button" className={PRIMARY} onClick={saveFix} disabled={busy}>{t('peopleImport.table.save')}</button>
                <button type="button" className={SECONDARY} onClick={() => setEdit(null)}>{t('peopleImport.table.cancel')}</button>
              </div>
            </fieldset>
          )}

          {inPreview && (
            <div className="space-y-3">
              <label className="block text-sm">
                {t('peopleImport.action.label')}
                <select className={FIELD} value={action} onChange={(e) => { setAction(e.target.value as PeopleImportAction); setDry(null); setApproval(null); }}>
                  {ACTIONS.filter((a) => a !== 'grant' || canGrant).map((a) => (
                    <option key={a} value={a}>{t(`peopleImport.action.${a}`)}</option>
                  ))}
                </select>
              </label>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                {action === 'invite' ? t('peopleImport.mail.invite') : t('peopleImport.mail.none')}
              </p>
              {action === 'enrol' && (
                <label className="block text-sm">{t('peopleImport.params.course')}
                  <input className={FIELD} inputMode="numeric" value={courseId} onChange={(e) => { setCourseId(e.target.value); setDry(null); }} />
                </label>
              )}
              {action === 'tag' && (
                <label className="block text-sm">{t('peopleImport.params.tag')}
                  <input className={FIELD} inputMode="numeric" value={tagId} onChange={(e) => { setTagId(e.target.value); setDry(null); }} />
                </label>
              )}
              {action === 'grant' && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <label className="block text-sm">{t('peopleImport.params.key')}
                    <input className={FIELD} value={grantKey} onChange={(e) => { setGrantKey(e.target.value); setDry(null); }} />
                  </label>
                  <label className="block text-sm">{t('peopleImport.params.days')}
                    <input className={FIELD} inputMode="numeric" value={grantDays} onChange={(e) => { setGrantDays(e.target.value); setDry(null); }} />
                  </label>
                </div>
              )}
              <label className="block text-sm">{t('peopleImport.params.reason')}
                <input className={FIELD} value={reason} maxLength={300} onChange={(e) => setReason(e.target.value)} />
              </label>
              {NEEDS_ADULTS.includes(action) && (
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={adults} onChange={(e) => setAdults(e.target.checked)} />
                  {t('peopleImport.adults')}
                </label>
              )}
              <div className="flex flex-wrap gap-2">
                <button type="button" className={SECONDARY} onClick={dryRun} disabled={busy || !paramsOk || !adultsOk}>{t('peopleImport.dryRun.button')}</button>
                <button type="button" className={PRIMARY} onClick={commit} disabled={busy || !dry || !paramsOk || !adultsOk}>{t('peopleImport.commit')}</button>
              </div>
              {dry && (
                <ul className="text-sm list-disc ps-5" data-testid="people-import-dry-run">
                  <li>{t('peopleImport.dryRun.apply', { n: dry.would_apply })}</li>
                  {dry.would_reactivate ? <li>{t('peopleImport.dryRun.reactivate', { n: dry.would_reactivate })}</li> : null}
                  {dry.would_skip_existing ? <li>{t('peopleImport.dryRun.existing', { n: dry.would_skip_existing })}</li> : null}
                  {dry.would_skip_not_allowed ? <li>{t('peopleImport.dryRun.notAllowed', { n: dry.would_skip_not_allowed })}</li> : null}
                  {dry.would_skip_no_account ? <li>{t('peopleImport.dryRun.noAccount', { n: dry.would_skip_no_account })}</li> : null}
                  {dry.would_skip_duplicate ? <li>{t('peopleImport.dryRun.duplicate', { n: dry.would_skip_duplicate })}</li> : null}
                  {dry.invalid ? <li>{t('peopleImport.dryRun.invalid', { n: dry.invalid })}</li> : null}
                  {dry.approval_needed ? <li>{t('peopleImport.dryRun.approval')}</li> : null}
                </ul>
              )}
              {approval !== null && <p role="status" className="text-sm font-medium">{t('peopleImport.approvalSent', { id: approval })}</p>}
            </div>
          )}

          {batch.status === 'committing' && (
            <p role="status" className="text-sm">
              {t('peopleImport.running', { done: batch.progress.done ?? 0, total: batch.progress.total ?? 0 })}
            </p>
          )}
          {(batch.status === 'committed' || batch.status === 'undone' || batch.status === 'failed') && (
            <div className="space-y-2">
              <p role="status" className="text-sm font-medium">{t(`peopleImport.batch.${batch.status}`)}</p>
              {outcomes && (
                <ul className="text-sm list-disc ps-5" data-testid="people-import-outcomes">
                  {Object.entries(outcomes).map(([k, n]) => (
                    <li key={k}>{t(`peopleImport.outcome.${k}`, { defaultValue: k })}: {n}</li>
                  ))}
                </ul>
              )}
              <div className="flex flex-wrap gap-2">
                {batch.status === 'committed' && <button type="button" className={SECONDARY} onClick={undo} disabled={busy}>{t('peopleImport.undo')}</button>}
                <button type="button" className={SECONDARY} onClick={downloadErrors} disabled={busy}>{t('peopleImport.errors')}</button>
                <button type="button" className={SECONDARY} onClick={() => { setBatch(null); setText(''); setFile(null); setDry(null); setApproval(null); }}>{t('peopleImport.again')}</button>
              </div>
            </div>
          )}
          {inPreview && (
            <button type="button" className={SECONDARY} onClick={() => { setBatch(null); setDry(null); setApproval(null); }}>{t('peopleImport.startOver')}</button>
          )}
        </div>
      )}
    </section>
  );
}
