import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import SEO from '@/components/SEO';
import { Skeleton } from '@/components/LoadingSpinner';
import { httpStatus } from '@/hooks/useProgramsEnabled';
import { InkPlayer } from '@/components/ink-story';
import { inkApi } from '@/features/ink/inkApi';

/** P27-09: a learner plays one published ink story. Shows a plain notice while the flag is off (server 404). */
export default function InkStoryPage() {
  const { t } = useTranslation();
  const { id } = useParams();
  const storyId = Number(id);
  const { data, isLoading, error } = useQuery({
    queryKey: ['ink-story', storyId],
    queryFn: async () => (await inkApi.read(storyId)).data,
    enabled: Number.isInteger(storyId) && storyId > 0,
    retry: (count, err) => httpStatus(err) !== 404 && count < 2,
  });
  const [url, setUrl] = useState<string | null>(null);

  // InkPlayer loads from a URL. The signed-in request already fetched the JSON, so hand it over as a local blob.
  useEffect(() => {
    if (!data) return undefined;
    const blobUrl = URL.createObjectURL(new Blob([JSON.stringify(data.compiled_json)], { type: 'application/json' }));
    setUrl(blobUrl);
    return () => URL.revokeObjectURL(blobUrl);
  }, [data]);

  if (isLoading) return <div className="p-6" role="status" aria-label={t('inkStory.loading')}><Skeleton className="h-40 w-full" /></div>;
  if (error || !data) {
    const off = httpStatus(error) === 404;
    return (
      <div className="min-h-[60vh] flex items-center justify-center px-4">
        <div className="text-center max-w-md" role="status">
          <h1 className="text-xl font-semibold">{t('inkStory.unavailableTitle')}</h1>
          <p className="text-sm text-muted-foreground mt-2">{t(off ? 'inkStory.unavailableBody' : 'inkStory.loadError')}</p>
        </div>
      </div>
    );
  }
  return (
    <div className="mx-auto max-w-2xl px-4 py-6 text-start">
      <SEO title={data.title} />
      <h1 className="text-2xl font-semibold mb-4">{data.title}</h1>
      {url && <InkPlayer storyUrl={url} className="space-y-3" />}
    </div>
  );
}
