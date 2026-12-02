// EDU-O19-PRACTICE-STD part 2: show the learner the goal, skill, what counts as done,
// the pass score and the suggested problems to do first. All fields are optional.
import { useTranslation } from 'react-i18next';
import type { PracticeProblemDetail } from '@/api';

type Props = Pick<PracticeProblemDetail, 'objective' | 'skill' | 'completion_criteria' | 'pass_score' | 'prerequisites'>;

export default function PracticeStandardPanel({ objective, skill, completion_criteria, pass_score, prerequisites }: Props) {
  const { t } = useTranslation();
  const before = prerequisites ?? [];
  if (!objective && !skill && !completion_criteria && !before.length && typeof pass_score !== 'number') return null;

  return (
    <section className="rounded-xl border border-border p-4 text-sm space-y-3" data-testid="practice-standard">
      <dl className="grid grid-cols-1 gap-2 sm:grid-cols-[auto_1fr] sm:gap-x-4">
        {objective && (
          <>
            <dt className="font-medium text-foreground">{t('practice.standard.objective')}</dt>
            <dd className="text-foreground/90 whitespace-pre-line">{objective}</dd>
          </>
        )}
        {skill && (
          <>
            <dt className="font-medium text-foreground">{t('practice.standard.skill')}</dt>
            <dd className="text-foreground/90">{skill}</dd>
          </>
        )}
        {completion_criteria && (
          <>
            <dt className="font-medium text-foreground">{t('practice.standard.done')}</dt>
            <dd className="text-foreground/90 whitespace-pre-line">{completion_criteria}</dd>
          </>
        )}
      </dl>
      {typeof pass_score === 'number' && (
        <p className="text-muted-foreground">{t('practice.standard.passScore', { score: pass_score })}</p>
      )}
      {before.length > 0 && (
        <div>
          <p className="font-medium text-foreground">{t('practice.standard.before')}</p>
          <ul className="mt-1 space-y-1">
            {before.map((p) => (
              <li key={p.id} className="flex flex-wrap items-center gap-2">
                <span>{p.title}</span>
                <span className={p.passed ? 'text-success' : 'text-muted-foreground'}>
                  ({p.passed ? t('practice.standard.passed') : t('practice.standard.notYet')})
                </span>
              </li>
            ))}
          </ul>
          <p className="mt-1 text-xs text-muted-foreground">{t('practice.standard.advisory')}</p>
        </div>
      )}
    </section>
  );
}
