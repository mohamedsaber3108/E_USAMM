import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { discussionsApi, type DiscussionThread, type DiscussionPost } from '@/api/discussions';

const statusOf = (err: unknown): number | undefined => (err as { response?: { status?: number } })?.response?.status;

/** P03 A4b: discussion threads for one lesson. Renders nothing while the server flag is off (404). */
export default function DiscussionPanel({ lessonId }: { lessonId: number }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [openId, setOpenId] = useState<number | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState('');
  const [body, setBody] = useState('');
  const [type, setType] = useState<'question' | 'discussion'>('question');
  const [notice, setNotice] = useState('');

  const list = useQuery({
    queryKey: ['discussion-threads', lessonId],
    queryFn: async () => (await discussionsApi.threads(lessonId)).data,
    retry: false,
  });

  const fail = (err: unknown) => setNotice(statusOf(err) === 429 ? t('discussions.tooFast') : t('discussions.error'));

  const create = useMutation({
    mutationFn: () => discussionsApi.createThread(lessonId, { title: title.trim(), body: body.trim(), type }),
    onSuccess: (res) => {
      setTitle('');
      setBody('');
      setShowForm(false);
      setNotice('');
      qc.invalidateQueries({ queryKey: ['discussion-threads', lessonId] });
      setOpenId(res.data.id);
    },
    onError: fail,
  });

  if (list.isError && statusOf(list.error) === 404) return null; // flag off or not enrolled
  if (list.isPending) return null;

  return (
    <section className="container mx-auto px-4 pb-10" data-testid="discussion-panel" aria-label={t('discussions.panelTitle')}>
      <div className="rounded-2xl border bg-white dark:bg-gray-800 p-4 sm:p-6">
        <div className="flex items-center justify-between gap-3 mb-4">
          <h2 className="text-lg font-bold text-gray-900 dark:text-white">{t('discussions.panelTitle')}</h2>
          {openId === null && (
            <button
              type="button"
              onClick={() => setShowForm((v) => !v)}
              className="rounded-md bg-teal-700 text-white text-sm px-3 py-1.5 hover:bg-teal-800"
            >
              {t('discussions.newThread')}
            </button>
          )}
        </div>
        {notice && <p role="alert" className="text-sm text-red-600 mb-3">{notice}</p>}

        {openId !== null ? (
          <ThreadView
            threadId={openId}
            lessonId={lessonId}
            canShare={!!list.data?.can_share_solution}
            onBack={() => setOpenId(null)}
            onError={fail}
          />
        ) : (
          <>
            {showForm && (
              <form
                className="space-y-2 mb-4"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (title.trim()) create.mutate();
                }}
              >
                <select
                  aria-label={t('discussions.typeQuestion')}
                  value={type}
                  onChange={(e) => setType(e.target.value as 'question' | 'discussion')}
                  className="rounded-md border px-2 py-1 text-sm bg-white dark:bg-gray-900"
                >
                  <option value="question">{t('discussions.typeQuestion')}</option>
                  <option value="discussion">{t('discussions.typeDiscussion')}</option>
                </select>
                <input
                  aria-label={t('discussions.titleLabel')}
                  placeholder={t('discussions.titleLabel')}
                  maxLength={200}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full rounded-md border px-3 py-2 text-sm bg-white dark:bg-gray-900"
                />
                <textarea
                  aria-label={t('discussions.bodyLabel')}
                  placeholder={t('discussions.bodyLabel')}
                  maxLength={4000}
                  rows={3}
                  value={body}
                  onChange={(e) => setBody(e.target.value)}
                  className="w-full rounded-md border px-3 py-2 text-sm bg-white dark:bg-gray-900"
                />
                <button
                  type="submit"
                  disabled={!title.trim() || create.isPending}
                  className="rounded-md bg-teal-700 text-white text-sm px-3 py-1.5 disabled:opacity-50"
                >
                  {t('discussions.create')}
                </button>
              </form>
            )}
            {list.data && list.data.results.length === 0 ? (
              <p className="text-sm text-gray-500">{t('discussions.empty')}</p>
            ) : (
              <ul className="divide-y">
                {list.data?.results.map((th: DiscussionThread) => (
                  <li key={th.id}>
                    <button
                      type="button"
                      onClick={() => setOpenId(th.id)}
                      className="w-full text-start py-3 hover:bg-gray-50 dark:hover:bg-gray-700/40 px-2 rounded"
                    >
                      <span className="font-medium text-gray-900 dark:text-white">{th.title}</span>
                      <span className="block text-xs text-gray-500">
                        {th.author_name} · {t('discussions.posts', { count: th.post_count })}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </>
        )}
      </div>
    </section>
  );
}

function ThreadView({
  threadId, lessonId, canShare, onBack, onError,
}: { threadId: number; lessonId: number; canShare: boolean; onBack: () => void; onError: (e: unknown) => void }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [text, setText] = useState('');
  const [asSolution, setAsSolution] = useState(false);
  const [reported, setReported] = useState(false);

  const detail = useQuery({
    queryKey: ['discussion-thread', threadId],
    queryFn: async () => (await discussionsApi.thread(threadId)).data,
    retry: false,
  });
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ['discussion-thread', threadId] });
    qc.invalidateQueries({ queryKey: ['discussion-threads', lessonId] });
  };
  const send = useMutation({
    mutationFn: () => discussionsApi.reply(threadId, { body: text.trim(), kind: asSolution ? 'solution' : 'reply' }),
    onSuccess: () => {
      setText('');
      setAsSolution(false);
      refresh();
    },
    onError,
  });
  const act = useMutation({
    mutationFn: (fn: () => Promise<unknown>) => fn(),
    onSuccess: refresh,
    onError,
  });

  if (!detail.data) return null;
  const { thread, posts } = detail.data;
  const closed = thread.status !== 'open';

  return (
    <div>
      <button type="button" onClick={onBack} className="text-sm text-teal-700 mb-3">
        {t('discussions.back')}
      </button>
      <h3 className="font-bold text-gray-900 dark:text-white">{thread.title}</h3>
      <p className="text-xs text-gray-500 mb-1">{thread.is_mine ? t('discussions.you') : thread.author_name}</p>
      {thread.body && <p className="text-sm whitespace-pre-wrap mb-3">{thread.body}</p>}
      {!thread.is_mine && (
        <button
          type="button"
          className="text-xs text-gray-500 underline mb-3"
          onClick={() => discussionsApi.reportThread(thread.id, 'other').then(() => setReported(true), onError)}
        >
          {t('discussions.report')}
        </button>
      )}
      {reported && <p role="status" className="text-xs text-teal-700 mb-2">{t('discussions.reported')}</p>}

      <ul className="space-y-3 mb-4">
        {posts.map((p: DiscussionPost) => (
          <li
            key={p.id}
            className={`rounded-lg border p-3 ${p.parent_id ? 'ms-6' : ''} ${p.is_accepted ? 'border-emerald-500' : ''}`}
          >
            <div className="flex flex-wrap items-center gap-2 text-xs text-gray-500 mb-1">
              <span>{p.is_mine ? t('discussions.you') : p.author_name}</span>
              {p.kind === 'solution' && (
                <span className="rounded-full bg-primary/10 text-primary px-2 py-0.5">{t('discussions.solutionBadge')}</span>
              )}
              {p.is_accepted && (
                <span className="rounded-full bg-emerald-100 text-emerald-800 px-2 py-0.5">{t('discussions.accepted')}</span>
              )}
            </div>
            <p className="text-sm whitespace-pre-wrap">{p.body}</p>
            <div className="flex flex-wrap gap-3 mt-2 text-xs">
              {(['like', 'helpful'] as const).map((k) => (
                <button
                  key={k}
                  type="button"
                  aria-pressed={p.my_reactions.includes(k)}
                  onClick={() => act.mutate(() => discussionsApi.react(p.id, k))}
                  className={p.my_reactions.includes(k) ? 'font-bold text-teal-700' : 'text-gray-600'}
                >
                  {t(`discussions.${k}`)} {p.reactions[k]}
                </button>
              ))}
              {thread.is_mine && (
                <button type="button" className="text-emerald-700" onClick={() => act.mutate(() => discussionsApi.accept(p.id))}>
                  {t('discussions.accept')}
                </button>
              )}
              {!p.is_mine && (
                <button
                  type="button"
                  className="text-gray-500 underline"
                  onClick={() => discussionsApi.reportPost(p.id, 'other').then(() => setReported(true), onError)}
                >
                  {t('discussions.report')}
                </button>
              )}
            </div>
          </li>
        ))}
      </ul>

      {closed ? (
        <p className="text-sm text-gray-500">{t('discussions.locked')}</p>
      ) : (
        <form
          className="space-y-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (text.trim()) send.mutate();
          }}
        >
          <textarea
            aria-label={t('discussions.reply')}
            placeholder={t('discussions.replyPlaceholder')}
            maxLength={4000}
            rows={3}
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="w-full rounded-md border px-3 py-2 text-sm bg-white dark:bg-gray-900"
          />
          {/* Only a learner who finished their own answer sees the share box. */}
          {canShare && (
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={asSolution} onChange={(e) => setAsSolution(e.target.checked)} />
              {t('discussions.shareSolution')}
            </label>
          )}
          <button
            type="submit"
            disabled={!text.trim() || send.isPending}
            className="rounded-md bg-teal-700 text-white text-sm px-3 py-1.5 disabled:opacity-50"
          >
            {t('discussions.send')}
          </button>
        </form>
      )}
    </div>
  );
}
