import { useTranslation } from 'react-i18next';
import { Lock, CheckCircle2, Circle, CircleDot, ArrowRight } from 'lucide-react';
import type { ExploreCard, ExploreCardState, ExploreModule } from './exploreTree';

export function lockedText(t: (k: string) => string, reason: string | null | undefined): string {
  const key = reason ? `learn.lockedReason.${reason}` : '';
  const text = key ? t(key) : '';
  return text && text !== key ? text : t('learn.lockedReason.default');
}

const ICONS: Record<ExploreCardState, typeof Circle> = {
  done: CheckCircle2,
  current: CircleDot,
  next: ArrowRight,
  open: Circle,
  locked: Lock,
};

function CardButton({ card, onOpen }: { card: ExploreCard; onOpen: (id: number) => void }) {
  const { t } = useTranslation();
  const Icon = ICONS[card.state];
  const stateLabel = t(`learn.explore.state.${card.state}`);
  const locked = card.state === 'locked';
  return (
    <button
      type="button"
      disabled={locked}
      aria-current={card.state === 'current' ? 'step' : undefined}
      onClick={() => onOpen(card.id)}
      className={`flex w-full min-h-11 items-center gap-2 rounded-md px-2 text-start text-sm transition-colors motion-reduce:transition-none hover:bg-teal-50 dark:hover:bg-teal-900/30 focus-visible:outline focus-visible:outline-2 focus-visible:outline-teal-700 disabled:opacity-60 disabled:hover:bg-transparent ${card.state === 'current' ? 'bg-teal-50 dark:bg-teal-900/30 font-semibold' : ''}`}
    >
      <Icon className="h-4 w-4 shrink-0 rtl:-scale-x-100" aria-hidden="true" />
      <span className="flex-1">{card.title}</span>
      <span className="text-xs text-muted-foreground">{stateLabel}</span>
    </button>
  );
}

interface Props {
  tree: ExploreModule[];
  currentLessonId: number | null | undefined;
  onOpen: (cardId: number) => void;
}

/** Explore map: modules, lessons and every card with its state. Picking a card opens it. */
export default function ExploreMap({ tree, currentLessonId, onOpen }: Props) {
  const { t } = useTranslation();
  return (
    <nav aria-label={t('learn.sidebar')} className="w-full md:w-80 shrink-0 border-b md:border-b-0 md:border-e p-4 space-y-3">
      <h2 className="font-bold text-sm uppercase tracking-wide text-muted-foreground">{t('learn.explore.title')}</h2>
      {tree.map(m => (
        <section key={m.id} aria-label={m.title} className="space-y-1">
          <h3 className="text-xs text-muted-foreground">{m.title}</h3>
          <ul className="space-y-2">
            {m.lessons.map(lesson => {
              const locked = lesson.status === 'locked';
              const LessonIcon = locked ? Lock : lesson.status === 'completed' || lesson.status === 'mastered' ? CheckCircle2 : Circle;
              return (
                <li key={lesson.id} aria-current={lesson.id === currentLessonId ? 'step' : undefined} className={locked ? 'opacity-80' : ''}>
                  <div className={`flex items-center gap-2 text-sm ${lesson.id === currentLessonId ? 'font-semibold' : ''}`}>
                    <LessonIcon className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span>{lesson.title}</span>
                    <span className="ms-auto text-xs">{t(`learn.lessonStatus.${lesson.status}`)}</span>
                  </div>
                  {locked && <p className="text-xs mt-1">{lockedText(t, lesson.lockedReason)}</p>}
                  {lesson.cards.length > 0 && (
                    <ul className="mt-1 ms-4 space-y-0.5">
                      {lesson.cards.map(card => (
                        <li key={card.id}><CardButton card={card} onOpen={onOpen} /></li>
                      ))}
                    </ul>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
      ))}
    </nav>
  );
}
