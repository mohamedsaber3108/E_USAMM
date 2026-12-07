import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { programsApi, type ProgramLink } from '@/api';

function Links({ title, links }: { title: string; links?: ProgramLink[] }) {
  if (!links || links.length === 0) return null;
  return (
    <div className="mt-2">
      <p className="text-xs font-medium">{title}</p>
      <ul className="list-disc ps-5 text-sm">
        {links.map((l) => (
          <li key={l.url}>
            <a href={l.url} target="_blank" rel="noopener noreferrer" className="text-primary underline">
              {l.title}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Sessions of a program. Hidden when there are none or the programs flag is off (404). */
export default function ProgramSessions({ slug }: { slug: string }) {
  const { t } = useTranslation();
  const { data } = useQuery({
    queryKey: ['programs', 'sessions', slug],
    queryFn: async () => (await programsApi.sessions(slug)).data.results ?? [],
    retry: false,
  });
  if (!data || data.length === 0) return null;
  const locked = data.some((s) => !s.links_visible);

  return (
    <section className="mt-8" aria-labelledby="program-sessions" data-testid="program-sessions">
      <h2 id="program-sessions" className="text-xl font-semibold mb-3">{t('programs.sessions')}</h2>
      <ol className="space-y-2">
        {data.map((s) => (
          <li key={s.order} className="rounded-lg border p-3" data-testid="program-session">
            <p className="font-medium">{s.title}</p>
            <p className="text-xs text-muted-foreground">
              {s.starts_at ? new Date(s.starts_at).toLocaleString() + ' · ' : ''}
              {t('programs.sessionMinutes', { count: s.duration_minutes })}
            </p>
            {s.description && <p className="text-sm mt-1">{s.description}</p>}
            {s.join_url && (
              <a href={s.join_url} target="_blank" rel="noopener noreferrer" className="inline-block mt-2 text-sm text-primary underline">
                {t('programs.sessionJoin')}
              </a>
            )}
            <Links title={t('programs.sessionPrework')} links={s.prework} />
            <Links title={t('programs.sessionMaterials')} links={s.materials} />
          </li>
        ))}
      </ol>
      {locked && (
        <p className="mt-2 text-sm text-muted-foreground" data-testid="program-sessions-locked">
          {t('programs.sessionEnrolToSee')}
        </p>
      )}
    </section>
  );
}
