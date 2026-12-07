import client from './client';

export interface DiscussionThread {
  id: number;
  lesson_id: number | null;
  type: 'question' | 'discussion';
  title: string;
  body: string;
  author_name: string;
  is_mine: boolean;
  status: 'open' | 'locked' | 'hidden';
  pinned: boolean;
  post_count: number;
  created_at: string;
}

export interface DiscussionPost {
  id: number;
  parent_id: number | null;
  kind: 'reply' | 'solution';
  body: string;
  author_name: string;
  is_mine: boolean;
  is_accepted: boolean;
  reactions: { like: number; helpful: number };
  my_reactions: string[];
  created_at: string;
}

export interface DiscussionReport {
  id: number;
  target: 'thread' | 'post';
  thread_id: number;
  lesson_id: number | null;
  excerpt: string;
  target_author_name: string;
  target_hidden: boolean;
  reporter_name: string;
  reason: 'spam' | 'abuse' | 'off_topic' | 'other';
  note: string;
  status: 'open' | 'actioned' | 'dismissed';
  created_at: string;
}

const B = '/discussions';

export const discussionsApi = {
  threads: (lessonId: number) =>
    client.get<{ results: DiscussionThread[]; can_share_solution: boolean }>(`${B}/lessons/${lessonId}/threads/`),
  createThread: (lessonId: number, data: { title: string; body?: string; type: string }) =>
    client.post<DiscussionThread>(`${B}/lessons/${lessonId}/threads/`, data),
  thread: (id: number) =>
    client.get<{ thread: DiscussionThread; posts: DiscussionPost[] }>(`${B}/threads/${id}/`),
  reply: (threadId: number, data: { body: string; kind?: 'reply' | 'solution'; parent_id?: number }) =>
    client.post<DiscussionPost>(`${B}/threads/${threadId}/posts/`, data),
  accept: (postId: number) => client.post<{ id: number; is_accepted: boolean }>(`${B}/posts/${postId}/accept/`),
  react: (postId: number, kind: 'like' | 'helpful') => client.post(`${B}/posts/${postId}/react/`, { kind }),
  reportPost: (postId: number, reason: string) => client.post(`${B}/posts/${postId}/report/`, { reason }),
  reportThread: (threadId: number, reason: string) => client.post(`${B}/threads/${threadId}/report/`, { reason }),
  moderation: {
    list: (status: string) => client.get<{ results: DiscussionReport[] }>(`${B}/moderation/reports/`, { params: { status } }),
    hide: (id: number) => client.post(`${B}/moderation/reports/${id}/hide/`),
    dismiss: (id: number) => client.post(`${B}/moderation/reports/${id}/dismiss/`),
  },
};
