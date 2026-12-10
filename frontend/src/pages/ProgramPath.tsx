import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { programPathApi, type LearnerPath, type PathItem } from '@/api/programPath';

type Load = { state: 'loading' } | { state: 'unavailable' } | { state: 'failed' } | { state: 'ready'; data: LearnerPath };

/** Only http(s) links are rendered as links. The server already filters, this is a second guard. */
function safeHref(url: string): string | null {
  return /^https?:\/\//i.test(url) ? url : null;
}

function Item({ item }: { item: PathItem }) {
  const { t } = useTranslation();
  const href = safeHref(item.url);
  return (
    <li className="rounded-lg border p-4">
      <p className="text-xs text-muted-foreground">{t(`programPath.kind.${item.kind}`)}</p>
      <h3 className="font-semibold">{item.title}</h3>
      {item.description && <p className="text-sm text-muted-foreground mt-1">{item.description}</p>}
      {item.kind === 'deck' && item.deck_id ? (
        <Link className="inline-block mt-2 min-h-11 text-primary underline" to={`/decks/${item.deck_id}`}>{t('programPath.openDeck')}</Link>
      ) : href ? (
        <a className="inline-block mt-2 min-h-11 text-primary underline" href={href} target="_blank" rel="noopener noreferrer">{t('programPath.open')}</a>
      ) : null}
    </li>
  );
}

/** /programs/:slug/cohorts/:cohortId/path (P19-A2-T3). Released materials of the learner's own cohort, in order. */
export default function ProgramPath() {
  const { slug = '', cohortId } = useParams();
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const [load, setLoad] = useState<Load>({ state: 'loading' });

  useEffect(() => {
    let live = true;
    const id = Number(cohortId);
    setLoad({ state: 'loading' });
    if (!slug || !Number.isInteger(id) || id <= 0) { setLoad({ state: 'unavailable' }); return; }
    programPathApi.path(slug, id, isAr ? 'ar' : 'en').then(
      res => { if (live) setLoad({ state: 'ready', data: res.data }); },
      err => {
        if (!live) return;
        const code = err?.response?.status;
        setLoad({ state: code === 403 || code === 404 || code === 401 ? 'unavailable' : 'failed' });
      },
    );
    return () => { live = false; };
  }, [slug, cohortId, isAr]);

  if (load.state === 'loading') return <main className="p-6"><p role="status">{t('programPath.loading')}</p></main>;
  if (load.state === 'unavailable') return <main className="p-6"><p role="alert">{t('programPath.unavailable')}</p></main>;
  if (load.state === 'failed') return <main className="p-6"><p role="alert">{t('programPath.failed')}</p></main>;
  const { data } = load;
  return (
    <main className="container mx-auto max-w-3xl px-4 py-8 space-y-6" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={t('programPath.title')} />
      <h1 className="text-2xl font-bold">{t('programPath.title')}: {data.cohort.name}</h1>
      <section aria-labelledby="path-materials" className="space-y-3">
        <h2 id="path-materials" className="text-lg font-semibold">{t('programPath.materials')}</h2>
        {data.items.length === 0 ? (
          <p>{t('programPath.empty')}</p>
        ) : (
          <ol className="space-y-3">{data.items.map(i => <Item key={i.id} item={i} />)}</ol>
        )}
      </section>
      <section aria-labelledby="path-sessions" className="space-y-3">
        <h2 id="path-sessions" className="text-lg font-semibold">{t('programPath.sessions')}</h2>
        {data.live_enabled && <Link className="inline-block min-h-11 text-primary underline" to="/join">{t('liveJoin.link')}</Link>}
        {data.sessions.length === 0 ? (
          <p>{t('programPath.noSessions')}</p>
        ) : (
          <ul className="space-y-2">
            {data.sessions.map(s => (
              <li key={s.id} className="rounded-lg border p-3">
                <span className="font-medium">{s.title}</span>
                {s.starts_at && <span className="text-sm text-muted-foreground"> {new Date(s.starts_at).toLocaleString(i18n.language)}</span>}
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}
