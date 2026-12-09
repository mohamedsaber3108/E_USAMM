import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { programPathApi, type TeachData, type TeachMaterial } from '@/api/programPath';

type Load = { state: 'loading' } | { state: 'unavailable' } | { state: 'failed' } | { state: 'ready'; data: TeachData };

function Row({ m, decksOn, isAr }: { m: TeachMaterial; decksOn: boolean; isAr: boolean }) {
  const { t } = useTranslation();
  const title = isAr && m.title_ar ? m.title_ar : m.title_en;
  const d = m.deck;
  const presentable = decksOn && d !== null;
  return (
    <li className="rounded-lg border p-4">
      <p className="text-xs text-muted-foreground">{t(`programPath.kind.${m.kind}`)}</p>
      <h3 className="font-semibold">{title}</h3>
      <p className="text-sm">{m.released ? t('programPath.teach.released') : t('programPath.teach.notReleased')}</p>
      {m.kind === 'deck' && d === null && <p className="text-sm text-destructive">{t('programPath.teach.deckMissing')}</p>}
      {d && (
        <p className="text-sm">
          {t('programPath.teach.deckStatus', { status: t(d.status === 'published' ? 'programPath.teach.published' : 'programPath.teach.draft') })}
          {d.ai_generated && !d.approved && <> · {t('programPath.teach.needsApproval')}</>}
        </p>
      )}
      {m.kind === 'deck' && d && !decksOn && <p className="text-sm">{t('programPath.teach.decksOff')}</p>}
      {presentable && d && (
        <div className="mt-2 flex flex-wrap gap-3">
          <Link className="min-h-11 inline-flex items-center text-primary underline" to={`/present/${d.id}`}>{t('programPath.teach.present')}</Link>
          <Link className="min-h-11 inline-flex items-center text-primary underline" to={`/present/${d.id}/console`}>{t('programPath.teach.console')}</Link>
        </div>
      )}
    </li>
  );
}

/** /teach/cohorts/:cohortId (P19-A2-T4). Instructors of the cohort and staff only; the server answers 401/403/404. */
export default function ProgramTeach() {
  const { cohortId } = useParams();
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const [load, setLoad] = useState<Load>({ state: 'loading' });

  useEffect(() => {
    let live = true;
    const id = Number(cohortId);
    setLoad({ state: 'loading' });
    if (!Number.isInteger(id) || id <= 0) { setLoad({ state: 'unavailable' }); return; }
    programPathApi.teach(id).then(
      res => { if (live) setLoad({ state: 'ready', data: res.data }); },
      err => {
        if (!live) return;
        const code = err?.response?.status;
        setLoad({ state: code === 401 || code === 403 || code === 404 ? 'unavailable' : 'failed' });
      },
    );
    return () => { live = false; };
  }, [cohortId]);

  if (load.state === 'loading') return <main className="p-6"><p role="status">{t('programPath.teach.loading')}</p></main>;
  if (load.state === 'unavailable') return <main className="p-6"><p role="alert">{t('programPath.teach.unavailable')}</p></main>;
  if (load.state === 'failed') return <main className="p-6"><p role="alert">{t('programPath.teach.failed')}</p></main>;
  const { data } = load;
  return (
    <main className="container mx-auto max-w-3xl px-4 py-8 space-y-6" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={t('programPath.teach.title')} />
      <h1 className="text-2xl font-bold">{t('programPath.teach.title')}: {data.cohort.name}</h1>
      <section aria-labelledby="teach-materials" className="space-y-3">
        <h2 id="teach-materials" className="text-lg font-semibold">{t('programPath.teach.materials')}</h2>
        {data.materials.length === 0 ? (
          <p>{t('programPath.teach.empty')}</p>
        ) : (
          <ol className="space-y-3">{data.materials.map(m => <Row key={m.id} m={m} decksOn={data.decks_enabled} isAr={isAr} />)}</ol>
        )}
      </section>
      <section aria-labelledby="teach-sessions" className="space-y-3">
        <h2 id="teach-sessions" className="text-lg font-semibold">{t('programPath.teach.sessions')}</h2>
        <ul className="space-y-2">
          {data.sessions.map(s => (
            <li key={s.id} className="rounded-lg border p-3">
              <span className="font-medium">{isAr && s.title_ar ? s.title_ar : s.title_en}</span>
              {s.starts_at && <span className="text-sm text-muted-foreground"> {new Date(s.starts_at).toLocaleString(i18n.language)}</span>}
              {s.is_cancelled && <span className="text-sm"> · {t('programPath.teach.cancelled')}</span>}
              {!s.is_published && <span className="text-sm"> · {t('programPath.teach.unpublished')}</span>}
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
