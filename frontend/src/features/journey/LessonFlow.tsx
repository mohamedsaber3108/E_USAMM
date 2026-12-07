import { useTranslation } from 'react-i18next';
import type { ExploreLesson } from './exploreTree';

/** Pick the Arabic text when the UI is Arabic and it exists. */
function pick(lang: string, en: string, ar: string): string {
  return lang.startsWith('ar') && ar ? ar : en;
}

/** P01-S2-T01: shown above the first card of a lesson. Nothing renders when the lesson has no data to show. */
export function LessonStart({ lesson }: { lesson: ExploreLesson }) {
  const { t, i18n } = useTranslation();
  if (lesson.objectives.length === 0 && !lesson.minutes) return null;
  return (
    <section aria-labelledby="lesson-start-title" className="rounded-lg border bg-teal-50/50 dark:bg-teal-900/20 p-4 space-y-2">
      <h2 id="lesson-start-title" className="font-semibold">{t('learn.flow.startTitle')}: {lesson.title}</h2>
      {lesson.minutes ? <p className="text-sm">{t('learn.flow.minutes', { count: lesson.minutes })}</p> : null}
      {lesson.objectives.length > 0 && (
        <>
          <p className="text-sm font-medium">{t('learn.flow.objectives')}</p>
          <ul className="list-disc ps-5 text-sm space-y-1">
            {lesson.objectives.map((o, i) => (
              <li key={i}>
                <span className="font-semibold">{t(`learn.flow.bloom.${o.bloom}`)}</span>
                {': '}
                {pick(i18n.language, o.text, o.textAr)}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

/** P01-S2-T01: shown after the last card of a lesson is answered. `nextLesson` is null on the last lesson. */
export function LessonEnd({ lesson, mastery, nextLesson }: { lesson: ExploreLesson; mastery: number; nextLesson: ExploreLesson | null }) {
  const { t, i18n } = useTranslation();
  const summary = pick(i18n.language, lesson.summary, lesson.summaryAr);
  return (
    <section aria-labelledby="lesson-end-title" className="rounded-lg border bg-teal-50/50 dark:bg-teal-900/20 p-4 space-y-2">
      <h2 id="lesson-end-title" className="font-semibold">{t('learn.flow.endTitle')}: {lesson.title}</h2>
      {summary && (
        <>
          <p className="text-sm font-medium">{t('learn.flow.takeaways')}</p>
          <p className="text-sm whitespace-pre-line">{summary}</p>
        </>
      )}
      <p className="text-sm">{t('learn.flow.mastery', { percent: Math.round(mastery * 100) })}</p>
      <p className="text-sm">{nextLesson ? t('learn.flow.nextLesson', { title: nextLesson.title }) : t('learn.flow.courseDone')}</p>
    </section>
  );
}
