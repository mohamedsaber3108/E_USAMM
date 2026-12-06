import { useId, useMemo, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { DndContext, KeyboardSensor, PointerSensor, closestCenter, useDraggable, useDroppable, useSensor, useSensors, type DragEndEvent } from '@dnd-kit/core';
import type { CardRendererProps } from './types';
import { localizedDetails } from './DefaultCard';
import { itemResults, parseItems } from './cardItems';

const POOL = '__pool__';

function Chip({ id, text, disabled }: { id: string; text: string; disabled: boolean }) {
  const { attributes, listeners, setNodeRef, transform, isDragging } = useDraggable({ id, disabled });
  const style = transform ? { transform: `translate3d(${transform.x}px, ${transform.y}px, 0)` } : undefined;
  return (
    <div
      ref={setNodeRef}
      style={style}
      className={`inline-block border rounded-md px-3 py-2 text-sm min-h-11 bg-background ${isDragging ? 'opacity-70' : 'cursor-grab'}`}
      {...attributes}
      {...listeners}
    >
      {text}
    </div>
  );
}

function Drop({ id, className, children }: { id: string; className: string; children: ReactNode }) {
  const { setNodeRef, isOver } = useDroppable({ id });
  return <div ref={setNodeRef} className={`${className} ${isOver ? 'border-teal-600 bg-teal-50 dark:bg-teal-900/30' : ''}`}>{children}</div>;
}

/**
 * Match each left item with one right item. The answer is an object { leftId: rightId }.
 * Drag a choice onto a row (pointer or keyboard sensor), or use the select on each row.
 * The answer key is never read here: the server grades.
 */
export default function MatchCard({ title, detail, answer, onAnswer, disabled, result }: CardRendererProps) {
  const { t, i18n } = useTranslation();
  const uid = useId();
  const isAr = i18n.language === 'ar';
  const body = isAr && detail?.content_ar ? detail.content_ar : detail?.content;
  const details = localizedDetails(detail, isAr);
  const left = useMemo(() => parseItems(details.left), [details.left]);
  const right = useMemo(() => parseItems(details.right), [details.right]);
  const rightText = useMemo(() => new Map(right.map(r => [r.id, r.text])), [right]);
  const leftIds = useMemo(() => new Set(left.map(l => l.id)), [left]);
  const pairs: Record<string, string> = {};
  if (answer && typeof answer === 'object' && !Array.isArray(answer)) {
    for (const [k, v] of Object.entries(answer as Record<string, unknown>)) {
      if (leftIds.has(k) && typeof v === 'string' && rightText.has(v)) pairs[k] = v;
    }
  }
  const used = new Set(Object.values(pairs));
  const free = right.filter(r => !used.has(r.id));

  const sensors = useSensors(useSensor(PointerSensor), useSensor(KeyboardSensor));

  /** One choice goes to one row: giving it to a row frees it from any other row. */
  const assign = (leftId: string | null, rightId: string) => {
    if (disabled || !onAnswer) return;
    const next: Record<string, string> = {};
    for (const [k, v] of Object.entries(pairs)) if (v !== rightId) next[k] = v;
    if (leftId) next[leftId] = rightId;
    onAnswer(Object.keys(next).length ? next : null);
  };
  const clear = (leftId: string) => {
    if (disabled || !onAnswer) return;
    const next = { ...pairs };
    delete next[leftId];
    onAnswer(Object.keys(next).length ? next : null);
  };
  const onDragEnd = (e: DragEndEvent) => {
    if (!e.over) return;
    const target = String(e.over.id);
    assign(target === POOL ? null : target, String(e.active.id));
  };

  const results = itemResults(result?.per_option_feedback, 'left_id', 'correct');
  const explanation = (isAr && result?.explanation_ar) || result?.explanation || '';
  const verdict = result == null || result.is_correct == null ? '' : t(result.is_correct ? 'learn.mcq.correct' : 'learn.mcq.incorrect');

  return (
    <div className="space-y-4">
      {body && <p className="leading-relaxed">{body}</p>}
      {left.length > 0 && right.length > 0 && (
        <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={onDragEnd}>
          <p className="text-sm text-muted-foreground">{t('learn.dnd.matchHelp')}</p>
          <ul aria-label={title} className="space-y-2">
            {left.map(l => {
              const picked = pairs[l.id];
              const ok = results.get(l.id);
              const selId = `${uid}-sel-${l.id}`;
              return (
                <li key={l.id} className="border rounded-lg p-2 space-y-2">
                  <div className="flex items-center gap-2">
                    <span className="flex-1 text-start text-sm font-medium">{l.text}</span>
                    {ok !== undefined && (
                      <span className="text-xs font-semibold">{ok ? t('learn.dnd.matchRight') : t('learn.dnd.matchWrong')}</span>
                    )}
                  </div>
                  <Drop id={l.id} className="border border-dashed rounded-md p-2 min-h-11 flex items-center gap-2">
                    {picked ? <Chip id={picked} text={rightText.get(picked) ?? ''} disabled={disabled} /> : <span className="text-xs text-muted-foreground">{t('learn.dnd.dropHere')}</span>}
                    {picked && !disabled && (
                      <button type="button" className="ms-auto min-h-11 min-w-11 border rounded-md text-xs" onClick={() => clear(l.id)} aria-label={t('learn.dnd.clear', { item: l.text })}>
                        <span aria-hidden="true">×</span>
                      </button>
                    )}
                  </Drop>
                  <label htmlFor={selId} className="sr-only">{t('learn.dnd.chooseFor', { item: l.text })}</label>
                  <select
                    id={selId}
                    className="w-full border rounded-md p-2 text-sm min-h-11 bg-background"
                    disabled={disabled}
                    value={picked ?? ''}
                    onChange={e => (e.target.value ? assign(l.id, e.target.value) : clear(l.id))}
                  >
                    <option value="">{t('learn.dnd.choose')}</option>
                    {right.map(r => (
                      <option key={r.id} value={r.id}>{r.text}</option>
                    ))}
                  </select>
                </li>
              );
            })}
          </ul>
          <Drop id={POOL} className="border rounded-lg p-2 flex flex-wrap gap-2 min-h-11">
            {free.map(r => <Chip key={r.id} id={r.id} text={r.text} disabled={disabled} />)}
          </Drop>
        </DndContext>
      )}
      <div role="status" aria-live="polite" data-testid="card-status" className="text-sm leading-relaxed whitespace-pre-line">
        {verdict && <strong>{verdict} </strong>}
        {explanation && <><strong>{t('learn.mcq.explanation')}: </strong>{explanation}</>}
      </div>
    </div>
  );
}
