import { useTranslation } from 'react-i18next';
import type { CardRendererProps } from './types';

/** Detail object in the learner's language (Arabic when present). */
export function localizedDetails(detail: CardRendererProps['detail'], isAr: boolean): Record<string, unknown> {
  const ar = detail?.details_ar;
  return ((isAr && ar && Object.keys(ar).length ? ar : detail?.details) ?? {}) as Record<string, unknown>;
}

const EXTRAS = ['explanation', 'example', 'whyItMatters', 'discussionGoal', 'followUp', 'usageRule', 'learningEffect', 'expectedOutput'];

/** Renderer for every card type without its own component: body text, extras, and the action text box. */
export default function DefaultCard({ cardType, detail, text, onText, disabled }: CardRendererProps) {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const body = isAr && detail?.content_ar ? detail.content_ar : detail?.content;
  const details = localizedDetails(detail, isAr);
  const extras = EXTRAS.filter(k => cardType !== 'quiz' && typeof details[k] === 'string' && details[k]);
  return (
    <div className="space-y-4">
      {body && <p className="leading-relaxed">{body}</p>}
      {extras.map(k => (
        <p key={k} className="text-sm leading-relaxed whitespace-pre-line">{String(details[k])}</p>
      ))}
      {cardType === 'action' && (
        <textarea
          className="w-full border rounded-lg p-3 text-sm min-h-[100px]"
          aria-label={t('learn.answerPlaceholder')}
          placeholder={t('learn.answerPlaceholder')}
          value={text}
          disabled={disabled}
          onChange={e => onText(e.target.value)}
        />
      )}
    </div>
  );
}
