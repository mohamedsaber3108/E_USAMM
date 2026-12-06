import { useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { DndContext, KeyboardSensor, PointerSensor, closestCenter, useSensor, useSensors, type DragEndEvent } from '@dnd-kit/core';
import { SortableContext, arrayMove, sortableKeyboardCoordinates, useSortable, verticalListSortingStrategy } from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import type { CardRendererProps } from './types';
import { localizedDetails } from './DefaultCard';
import { itemResults, parseItems, startOrder } from './cardItems';

interface RowProps {
  id: string;
  text: string;
  index: number;
  total: number;
  disabled: boolean;
  inPlace: boolean | undefined;
  onMove: (id: string, delta: number) => void;
}

function Row({ id, text, index, total, disabled, inPlace, onMove }: RowProps) {
  const { t } = useTranslation();
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id, disabled });
  const style = { transform: CSS.Transform.toString(transform), transition };
  return (
    <li
      ref={setNodeRef}
      style={style}
      className={`flex items-center gap-2 border rounded-lg p-2 text-sm min-h-11 ${isDragging ? 'opacity-70' : ''}`}
    >
      <button
        type="button"
        className="min-h-11 min-w-11 cursor-grab border rounded-md"
        aria-label={t('learn.dnd.drag', { item: text })}
        disabled={disabled}
        {...attributes}
        {...listeners}
      >
        <span aria-hidden="true">⠿</span>
      </button>
      <span className="text-xs text-muted-foreground">{t('learn.dnd.step', { n: index + 1 })}</span>
      <span className="flex-1 text-start">{text}</span>
      {inPlace !== undefined && (
        <span className="text-xs font-semibold">{inPlace ? t('learn.dnd.inPlace') : t('learn.dnd.notInPlace')}</span>
      )}
      <button
        type="button"
        className="min-h-11 min-w-11 border rounded-md"
        aria-label={t('learn.dnd.moveUp', { item: text })}
        disabled={disabled || index === 0}
        onClick={() => onMove(id, -1)}
      >
        <span aria-hidden="true">↑</span>
      </button>
      <button
        type="button"
        className="min-h-11 min-w-11 border rounded-md"
        aria-label={t('learn.dnd.moveDown', { item: text })}
        disabled={disabled || index === total - 1}
        onClick={() => onMove(id, 1)}
      >
        <span aria-hidden="true">↓</span>
      </button>
    </li>
  );
}

/**
 * Put steps in order. The answer is the list of item ids in the learner's order.
 * Drag with the pointer or the keyboard sensor (Space, arrows, Space), or use the move buttons.
 * The answer key is never read here: the server grades.
 */
export default function OrderStepsCard({ title, detail, answer, onAnswer, disabled, result }: CardRendererProps) {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const body = isAr && detail?.content_ar ? detail.content_ar : detail?.content;
  const details = localizedDetails(detail, isAr);
  const items = useMemo(() => parseItems(details.items), [details.items]);
  const byId = useMemo(() => new Map(items.map(i => [i.id, i.text])), [items]);
  const initial = useMemo(() => startOrder(items, detail?.id ?? 0), [items, detail?.id]);
  const order =
    Array.isArray(answer) && answer.length === items.length && answer.every(a => typeof a === 'string' && byId.has(a))
      ? (answer as string[])
      : initial;
  const [announce, setAnnounce] = useState('');

  // Make the shown order the answer, so submit works without a move.
  const offered = useRef<string[] | null>(null);
  useEffect(() => {
    if (order === initial && items.length > 0 && onAnswer && offered.current !== initial) {
      offered.current = initial;
      onAnswer(initial);
    }
  }, [order, initial, items.length, onAnswer]);

  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  );

  const place = (from: number, to: number) => {
    if (disabled || to < 0 || to >= order.length || from === to) return;
    const next = arrayMove(order, from, to);
    onAnswer?.(next);
    setAnnounce(t('learn.dnd.moved', { item: byId.get(order[from]) ?? '', position: to + 1, total: order.length }));
  };
  const onMove = (id: string, delta: number) => {
    const from = order.indexOf(id);
    place(from, from + delta);
  };
  const onDragEnd = (e: DragEndEvent) => {
    if (!e.over) return;
    place(order.indexOf(String(e.active.id)), order.indexOf(String(e.over.id)));
  };

  const results = itemResults(result?.per_option_feedback, 'id', 'in_place');
  const explanation = (isAr && result?.explanation_ar) || result?.explanation || '';
  const verdict = result == null || result.is_correct == null ? '' : t(result.is_correct ? 'learn.mcq.correct' : 'learn.mcq.incorrect');

  return (
    <div className="space-y-4">
      {body && <p className="leading-relaxed">{body}</p>}
      {items.length > 0 && (
        <>
          <p className="text-sm text-muted-foreground">{t('learn.dnd.orderHelp')}</p>
          <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={onDragEnd}>
            <SortableContext items={order} strategy={verticalListSortingStrategy}>
              <ol aria-label={title} className="space-y-2">
                {order.map((id, i) => (
                  <Row key={id} id={id} text={byId.get(id) ?? ''} index={i} total={order.length} disabled={disabled} inPlace={results.get(id)} onMove={onMove} />
                ))}
              </ol>
            </SortableContext>
          </DndContext>
        </>
      )}
      <div role="status" aria-live="polite" data-testid="card-status" className="text-sm leading-relaxed whitespace-pre-line">
        {result ? (
          <>
            {verdict && <strong>{verdict} </strong>}
            {explanation && <><strong>{t('learn.mcq.explanation')}: </strong>{explanation}</>}
          </>
        ) : announce}
      </div>
    </div>
  );
}
