import client from '@/api/client';

// P27-09: ink stories. The server answers 404 on every route while INK_STORY_ENABLED is off.
export interface InkStoryRow {
  id: number;
  title: string;
  status: 'draft' | 'published';
  created_at: string;
  updated_at: string;
}
export interface InkStoryFull extends InkStoryRow {
  compiled_json: Record<string, unknown>;
}

export const inkApi = {
  read: (id: number) => client.get<InkStoryFull>(`/ink-stories/${id}/`),
  adminList: () => client.get<InkStoryRow[]>('/admin/ink-stories/'),
  adminImport: (title: string, compiledJson: string) =>
    client.post<InkStoryRow>('/admin/ink-stories/', { title, compiled_json: compiledJson }),
  adminPublish: (id: number) => client.post<InkStoryRow>(`/admin/ink-stories/${id}/publish/`),
};

/** The stable error code of a failed import, or '' when there is none. */
export const inkErrorCode = (err: unknown): string => {
  const code = (err as { response?: { data?: { code?: unknown } } })?.response?.data?.code;
  return typeof code === 'string' ? code : '';
};
