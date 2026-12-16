import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import { CONTENT_URL_RE, h5pApi, playerSrc, safeHttpUrl } from './h5pApi';

/**
 * H5P player (P27-08b). Plays one approved package in a sealed iframe.
 * The frame has sandbox="allow-scripts" and no allow-same-origin, so it has an opaque origin: it cannot read
 * cookies, storage or tokens of the app. It loads only the own-site /h5p-content/ address the server signed.
 * The server answers 404 while H5P_EMBED_ENABLED is off, and then this renders nothing (flag off, nothing shown).
 * shortcut: the signed address lives one hour (TOKEN_TTL_SECONDS); a lesson left open longer needs a reload. 08c adds xAPI.
 */
const MIN_H = 240;
const MAX_H = 2400;
const DEFAULT_H = 480;
const REASONS = ['not_enrolled', 'entitlement_required'] as const;

interface Props {
  courseSlug: string;
  packageId: number;
}

export default function H5PPlayer({ courseSlug, packageId }: Props) {
  const { t } = useTranslation();
  const frame = useRef<HTMLIFrameElement>(null);
  const [height, setHeight] = useState(DEFAULT_H);
  const [frameState, setFrameState] = useState<'loading' | 'ready' | 'error'>('loading');

  const q = useQuery({
    queryKey: ['h5p-url', courseSlug, packageId],
    queryFn: async () => (await h5pApi.signedUrl(courseSlug, packageId)).data,
    retry: false,
    staleTime: 30 * 60 * 1000,
  });

  useEffect(() => {
    const onMessage = (e: MessageEvent) => {
      if (!frame.current || e.source !== frame.current.contentWindow) return;
      const d = e.data as { source?: string; type?: string; value?: number } | null;
      if (!d || d.source !== 'usam-h5p-player') return;
      if (d.type === 'ready') setFrameState('ready');
      else if (d.type === 'error') setFrameState('error');
      else if (d.type === 'height' && Number.isFinite(d.value)) setHeight(Math.min(MAX_H, Math.max(MIN_H, Number(d.value))));
    };
    window.addEventListener('message', onMessage);
    return () => window.removeEventListener('message', onMessage);
  }, []);

  if (q.isLoading) return <p role="status" data-testid="h5p-loading">{t('h5p.loading')}</p>;

  if (q.isError) {
    const err = q.error as { response?: { status?: number; data?: { code?: string } } };
    if (err.response?.status === 404) return null; // flag off, or no such package
    const code = err.response?.data?.code ?? '';
    const known = (REASONS as readonly string[]).includes(code) ? code : 'generic';
    return (
      <p role="alert" data-testid="h5p-unavailable" data-reason={known}>
        {known === 'not_enrolled' ? t('h5p.notEnrolled') : known === 'entitlement_required' ? t('h5p.entitlementRequired') : t('h5p.failed')}
      </p>
    );
  }

  const data = q.data;
  if (!data || !CONTENT_URL_RE.test(data.url)) {
    return <p role="alert" data-testid="h5p-unavailable" data-reason="generic">{t('h5p.failed')}</p>;
  }

  const a = data.attribution;
  const sourceHref = safeHttpUrl(a.source);
  const licenceHref = safeHttpUrl(a.licence_url);

  return (
    <figure className="space-y-2" data-testid="h5p-player">
      <iframe
        ref={frame}
        src={playerSrc(data.url)}
        title={a.title ? t('h5p.frameTitleNamed', { title: a.title }) : t('h5p.frameTitle')}
        sandbox="allow-scripts"
        referrerPolicy="no-referrer"
        loading="lazy"
        style={{ width: '100%', height, border: 0 }}
        className="rounded-md border bg-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
        onError={() => setFrameState('error')}
      />
      {frameState === 'error' && <p role="alert" data-testid="h5p-frame-error">{t('h5p.failed')}</p>}
      <figcaption className="text-xs text-muted-foreground" data-testid="h5p-attribution">
        {a.title}
        {a.author ? ` · ${t('h5p.by', { author: a.author })}` : ''}
        {a.licence && ' · '}
        {a.licence && (licenceHref
          ? <a href={licenceHref} target="_blank" rel="noopener noreferrer" className="underline">{a.licence}</a>
          : a.licence)}
        {sourceHref && (
          <>
            {' · '}
            <a href={sourceHref} target="_blank" rel="noopener noreferrer" className="underline">{t('h5p.source')}</a>
          </>
        )}
      </figcaption>
    </figure>
  );
}
