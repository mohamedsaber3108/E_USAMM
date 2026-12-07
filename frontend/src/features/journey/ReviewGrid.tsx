import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { CheckCircle2 } from 'lucide-react';
import type { ExploreModule } from './exploreTree';

/** Lessons the learner finished. Status comes from the server outline. */
export function completedLessons(tree: ExploreModule[]) {
  return tree.flatMap(m => m.lessons).filter(l => l.status === 'completed' || l.status === 'mastered');
}

/** P01-S2-T02: flip-grid of completed lessons. Each card flips to its summary and objectives. */
export default function ReviewGrid({ tree }: { tree: ExploreModule[] }) {
  const { t, i18n } = useTranslation();
  const [flipped, setFlipped] = useState<Record<number, boolean>>({});
  const lessons = completedLessons(tree);
  const ar = i18n.language.startsWith('ar');
  return (
    <section aria-labelledby="review-title" className="space-y-3">
      <h2 id="review-title" className="text-lg font-semibold">{t('learn.flow.reviewTitle')}</h2>
      {lessons.length === 0 ? (
        <p>{t('learn.flow.reviewEmpty')}</p>
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2">
          {lessons.map(l => {
            const open = !!flipped[l.id];
            const summary = ar && l.summaryAr ? l.summaryAr : l.summary;
            return (
              <li key={l.id} className="rounded-lg border p-3 space-y-2">
                <div className="flex items-center gap-2 font-medium">
                  <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{l.title}</span>
                </div>
                <button
                  type="button"
                  aria-expanded={open}
                  className="min-h-11 text-sm underline text-teal-700 dark:text-teal-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-teal-700"
                  onClick={() => setFlipped(f => ({ ...f, [l.id]: !open }))}
                >
                  {open ? t('learn.flow.flipBack') : t('learn.flow.flip')}
                </button>
                {open && (
                  <div className="text-sm space-y-1">
                    <p className="whitespace-pre-line">{summary || t('learn.flow.noSummary')}</p>
                    {l.objectives.length > 0 && (
                      <ul className="list-disc ps-5">
                        {l.objectives.map((o, i) => <li key={i}>{ar && o.textAr ? o.textAr : o.text}</li>)}
                      </ul>
                    )}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
