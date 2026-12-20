import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import { CONTENT_URL_RE, h5pApi, playerSrc, safeHttpUrl } from './h5pApi';

/**
 * H5P player (P27-08b). Plays one approved package in a sealed iframe.
 * The frame has sandbox="allow-scripts" and no allow-same-origin, so it has an opaque origin: it cannot read
 * cookies, storage or tokens of the app. It loads only the own-site /h5p-content/ address the server signed.
 * The server answers 404 while H5P_EMBED_ENABLED is off, and then this renders nothing (flag off, nothing shown).
 * The signed address lives one hour (TOKEN_TTL_SECONDS). When the frame reports a load error, the player asks for a
 * new address once on its own; after that the learner gets "Try again" (new address) and "Continue the lesson".
 * 08c adds xAPI.
 */
const MIN_H = 120;
const MAX_H = 2400;
const DEFAULT_H = 480;
export const LOAD_TIMEOUT_MS = 20000;
const PLANS_PATH = '/pricing'; // existing route in App.tsx
const REASONS = ['not_enrolled', 'entitlement_required'] as const;

interface Props {
  courseSlug: string;
  packageId: number;
  /** Called when the learner chooses to go on without the activity. Without it, the activity is just hidden. */
  onContinue?: () => void;
  /** Test hook. Default 20 s. */
  loadTimeoutMs?: number;
}

type FrameState = 'loading' | 'ready' | 'error' | 'timeout';

export default function H5PPlayer({ courseSlug, packageId, onContinue, loadTimeoutMs = LOAD_TIMEOUT_MS }: Props) {
  const { t, i18n } = useTranslation();
  const isAr = (i18n?.language ?? 'en').startsWith('ar');
  const wrap = useRef<HTMLDivElement>(null);
  const frame = useRef<HTMLIFrameElement>(null);
  const autoRefreshed = useRef(false);
  const [height, setHeight] = useState(DEFAULT_H);
  const [frameState, setFrameState] = useState<FrameState>('loading');
  const [attempt, setAttempt] = useState(0);
  const [skipped, setSkipped] = useState(false);

  const q = useQuery({
    queryKey: ['h5p-url', courseSlug, packageId],
    queryFn: async () => (await h5pApi.signedUrl(courseSlug, packageId)).data,
    retry: false,
    staleTime: 30 * 60 * 1000,
  });
  const refetch = q.refetch;

  // New signed address, new frame.
  const reload = useCallback(async () => {
    setFrameState('loading');
    await refetch();
    setAttempt((n) => n + 1);
  }, [refetch]);
  const reloadRef = useRef(reload);
  reloadRef.current = reload;

  useEffect(() => {
    const onMessage = (e: MessageEvent) => {
      if (!frame.current || e.source !== frame.current.contentWindow) return;
      const d = e.data as { source?: string; type?: string; value?: number } | null;
      if (!d || d.source !== 'usam-h5p-player') return;
      if (d.type === 'ready') {
        autoRefreshed.current = false;
        setFrameState('ready');
      } else if (d.type === 'error') {
        if (!autoRefreshed.current) {
          autoRefreshed.current = true; // the link may have expired: one silent retry with a new link
          void reloadRef.current();
        } else {
          setFrameState('error');
        }
      } else if (d.type === 'height' && Number.isFinite(d.value)) {
        setHeight(Math.min(MAX_H, Math.max(MIN_H, Number(d.value)))); // grows and shrinks
      }
    };
    window.addEventListener('message', onMessage);
    return () => window.removeEventListener('message', onMessage);
  }, []);

  const hasFrame = !!q.data;
  // A lazy frame does not load while far off-screen, so the load timer runs only while it is near the viewport.
  // shortcut: without IntersectionObserver (old browsers, jsdom) the frame counts as near, so the timer always runs.
  const [near, setNear] = useState(typeof IntersectionObserver === 'undefined');
  useEffect(() => {
    const el = frame.current;
    if (!hasFrame || !el || typeof IntersectionObserver === 'undefined') return undefined;
    const io = new IntersectionObserver((entries) => {
      const last = entries[entries.length - 1];
      if (last) setNear(last.isIntersecting);
    }, { rootMargin: '200px' });
    io.observe(el);
    return () => io.disconnect();
  }, [hasFrame, attempt]);

  useEffect(() => {
    if (!hasFrame || !near || frameState !== 'loading') return undefined;
    const id = window.setTimeout(() => setFrameState((s) => (s === 'loading' ? 'timeout' : s)), loadTimeoutMs);
    return () => window.clearTimeout(id);
  }, [hasFrame, near, frameState, attempt, loadTimeoutMs]);

  const shell = (children: ReactNode, testId?: string) => (
    <div ref={wrap} tabIndex={-1} lang={isAr ? 'ar' : 'en'} dir={isAr ? 'rtl' : 'ltr'} data-testid={testId} className="outline-none">
      {children}
    </div>
  );

  const onRetry = () => {
    void reload();
    wrap.current?.focus(); // the buttons disappear: keep the keyboard place
  };
  const onSkip = () => {
    setSkipped(true);
    onContinue?.();
    setTimeout(() => wrap.current?.focus(), 0);
  };

  if (skipped) return shell(<p role="status" data-testid="h5p-skipped">{t('h5p.skipped')}</p>, 'h5p-shell');

  if (q.isLoading) return shell(<p role="status" data-testid="h5p-loading">{t('h5p.loading')}</p>);

  if (q.isError && !q.data) {
    const err = q.error as { response?: { status?: number; data?: { code?: string } } };
    if (err.response?.status === 404) return null; // flag off, or no such package
    const code = err.response?.data?.code ?? '';
    const known = (REASONS as readonly string[]).includes(code) ? code : 'generic';
    return shell(
      <p role="alert" data-testid="h5p-unavailable" data-reason={known}>
        {known === 'not_enrolled' ? t('h5p.notEnrolled') : known === 'entitlement_required' ? t('h5p.entitlementRequired') : t('h5p.failed')}
        {known === 'entitlement_required' && (
          <>
            {' '}
            <a href={PLANS_PATH} className="underline" data-testid="h5p-upgrade-link">{t('h5p.upgrade')}</a>
          </>
        )}
      </p>,
    );
  }

  const data = q.data;
  if (!data || !CONTENT_URL_RE.test(data.url)) {
    return shell(<p role="alert" data-testid="h5p-unavailable" data-reason="generic">{t('h5p.failed')}</p>);
  }

  const a = data.attribution;
  const sourceHref = safeHttpUrl(a.source);
  const licenceHref = safeHttpUrl(a.licence_url);
  const problem = frameState === 'error' || frameState === 'timeout';

  return shell(
    <figure className="space-y-2" data-testid="h5p-player">
      {frameState === 'loading' && <p role="status" data-testid="h5p-frame-loading">{t('h5p.loading')}</p>}
      <iframe
        key={`${data.url}#${attempt}`}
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
      {problem && (
        <div role="alert" data-testid={frameState === 'timeout' ? 'h5p-frame-timeout' : 'h5p-frame-error'}>
          <p>{frameState === 'timeout' ? t('h5p.timeout') : t('h5p.failed')}</p>
          <button type="button" onClick={onRetry} data-testid="h5p-retry" className="underline me-3">{t('h5p.retry')}</button>
          <button type="button" onClick={onSkip} data-testid="h5p-continue" className="underline">{t('h5p.continue')}</button>
        </div>
      )}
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
    </figure>,
    'h5p-shell',
  );
}
