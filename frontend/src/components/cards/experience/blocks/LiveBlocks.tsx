import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { BlockProps } from '../types';
import { beatData, clamp, pair } from './elementData';
import { ElementFrame } from './ElementFrame';
import type { LiveProps, LiveState } from './liveState';

/**
 * Live blocks (RQ-063, P21-A3-T2): live_poll, live_quiz, live_word_cloud, live_qa.
 * They draw a LiveState given as a prop and report taps through handlers. No network, no socket here:
 * the live layer (RQ-064/065) supplies both. With no state they show the prompt and a "not live" note,
 * so the same card reads in self-study. Prompt and options come from beat.data, audience text is
 * plain text (React escapes it). Names show only when live.showNames is true.
 */

type Props = BlockProps & LiveProps;

const btn = 'px-3 py-1 border rounded-md text-sm disabled:opacity-50';
const MAX_WORDS = 40;
const MAX_QUESTIONS = 20;
const MAX_WORD_LEN = 24;
const MAX_QUESTION_LEN = 140;

function optionLabels(raw: unknown, lang: BlockProps['lang']): string[] {
  return Array.isArray(raw) ? raw.map(o => pair(o, lang)) : [];
}

function StatusLine({ live }: { live?: LiveState }) {
  const { t } = useTranslation();
  const status = live?.status ?? 'idle';
  return (
    <p data-testid="live-status" data-status={status} role="status" className="text-xs opacity-80">
      {t(`learn.experience.live.status.${status}`)}
      {live?.transport === 'poll' ? ` · ${t('learn.experience.live.polling')}` : ''}
    </p>
  );
}

interface ChoiceProps extends Props {
  quiz: boolean;
}

function Choices({ quiz, ...props }: ChoiceProps) {
  const { t } = useTranslation();
  const { lang, reducedMotion, live, handlers } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const labels = optionLabels(d.options, lang);
  const question = pair(d.question, lang);
  const [picked, setPicked] = useState<number | null>(null);
  const status = live?.status ?? 'idle';
  const mine = live?.mine ?? picked ?? undefined;
  const canVote = status === 'open' && mine === undefined;
  // A quiz hides the counts while it is open and shows the right option only after reveal.
  const showCounts = !!live?.counts && (!quiz || status === 'closed' || status === 'revealed');
  const counts = labels.map((_, i) => Math.max(0, live?.counts?.[i] ?? 0));
  const total = counts.reduce((a, b) => a + b, 0);
  const correct = quiz && status === 'revealed' ? live?.correct : undefined;
  return (
    <ElementFrame {...props} ready={labels.length >= 2 && labels.length <= 6 && !!question && labels.every(Boolean)}>
      <p data-testid="live-question" className="font-medium">{question}</p>
      <ul className="space-y-2">
        {labels.map((label, i) => {
          const pct = total ? Math.round((counts[i] / total) * 100) : 0;
          return (
            <li key={i}>
              <button type="button" data-testid={`live-option-${i}`} aria-pressed={mine === i} disabled={!canVote}
                data-correct={correct === undefined ? undefined : correct === i ? 'true' : 'false'}
                onClick={() => { setPicked(i); handlers?.onVote?.(i); }}
                className={`${btn} w-full text-start relative overflow-hidden ${mine === i ? 'ring-2 ring-primary' : ''}`}>
                {showCounts && (
                  <span aria-hidden="true" data-testid={`live-bar-${i}`} data-pct={pct}
                    className={`absolute inset-y-0 start-0 bg-primary/20 ${reducedMotion ? '' : 'transition-all duration-300'}`}
                    style={{ width: `${clamp(pct, 0, 100)}%` }} />
                )}
                <span className="relative flex justify-between gap-2">
                  <span>{label}{correct === i ? ` · ${t('learn.experience.live.correct')}` : ''}</span>
                  {showCounts && <span data-testid={`live-count-${i}`}>{counts[i]}</span>}
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      {mine !== undefined && <p data-testid="live-mine" className="text-sm">{t('learn.experience.live.yourAnswer', { name: labels[mine] ?? '' })}</p>}
      <StatusLine live={live} />
    </ElementFrame>
  );
}

export function LivePoll(props: Props) { return <Choices {...props} quiz={false} />; }
export function LiveQuiz(props: Props) { return <Choices {...props} quiz />; }

/** One short text answer: used by the word cloud and by the question box. */
function TextSend({ id, label, max, disabled, onSend }: { id: string; label: string; max: number; disabled: boolean; onSend?: (v: string) => void }) {
  const { t } = useTranslation();
  const [value, setValue] = useState('');
  const [sent, setSent] = useState(0);
  const clean = value.trim();
  return (
    <form className="flex gap-2" onSubmit={e => { e.preventDefault(); if (!clean || disabled) return; onSend?.(clean); setSent(sent + 1); setValue(''); }}>
      <input data-testid={`${id}-input`} aria-label={label} maxLength={max} value={value} disabled={disabled}
        onChange={e => setValue(e.target.value)} className="border rounded-md px-2 py-1 text-sm flex-1" />
      <button type="submit" data-testid={`${id}-send`} disabled={disabled || !clean} className={btn}>{t('learn.experience.live.send')}</button>
      {sent > 0 && <span data-testid={`${id}-sent`} role="status" className="text-sm self-center">{t('learn.experience.live.sent')}</span>}
    </form>
  );
}

export function LiveWordCloud(props: Props) {
  const { t } = useTranslation();
  const { lang, reducedMotion, live, handlers } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const prompt = pair(d.prompt, lang);
  const words = (live?.words ?? []).slice(0, MAX_WORDS);
  const max = Math.max(1, ...words.map(w => w.count));
  const names = live?.showNames === true;
  return (
    <ElementFrame {...props} ready={!!prompt}>
      <p data-testid="live-question" className="font-medium">{prompt}</p>
      <ul aria-label={t('learn.experience.live.wordsLabel')} className="flex flex-wrap gap-x-3 gap-y-1 min-h-[3rem]">
        {words.length === 0 && <li data-testid="live-empty" className="text-sm opacity-70">{t('learn.experience.live.noAnswers')}</li>}
        {words.map((w, i) => (
          <li key={`${w.text}-${i}`} data-testid={`live-word-${i}`} data-count={w.count}
            className={reducedMotion ? '' : 'transition-all duration-300'}
            style={{ fontSize: `${Math.round(14 + 18 * (clamp(w.count, 0, max) / max))}px` }}>
            {w.text.slice(0, MAX_WORD_LEN)}
            {names && w.by ? <small data-testid={`live-by-${i}`} className="ms-1 opacity-70">({w.by})</small> : null}
          </li>
        ))}
      </ul>
      <TextSend id="live-word" label={t('learn.experience.live.wordLabel')} max={MAX_WORD_LEN} disabled={live?.status !== 'open'} onSend={handlers?.onWord} />
      <StatusLine live={live} />
    </ElementFrame>
  );
}

export function LiveQa(props: Props) {
  const { t } = useTranslation();
  const { lang, live, handlers } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const prompt = pair(d.prompt, lang);
  const questions = [...(live?.questions ?? [])].sort((a, b) => b.votes - a.votes).slice(0, MAX_QUESTIONS);
  const names = live?.showNames === true;
  const [upvoted, setUpvoted] = useState<string[]>([]);
  const open = live?.status === 'open';
  return (
    <ElementFrame {...props} ready={!!prompt}>
      <p data-testid="live-question" className="font-medium">{prompt}</p>
      <TextSend id="live-ask" label={t('learn.experience.live.askLabel')} max={MAX_QUESTION_LEN} disabled={!open} onSend={handlers?.onAsk} />
      <ol aria-label={t('learn.experience.live.questionsLabel')} className="space-y-1">
        {questions.length === 0 && <li data-testid="live-empty" className="text-sm opacity-70">{t('learn.experience.live.noAnswers')}</li>}
        {questions.map((q, i) => (
          <li key={q.id} data-testid={`live-q-${i}`} className="border rounded-md p-2 text-sm flex items-center justify-between gap-2">
            <span>
              {q.text.slice(0, MAX_QUESTION_LEN)}
              {names && q.by ? <small data-testid={`live-q-by-${i}`} className="ms-1 opacity-70">({q.by})</small> : null}
            </span>
            <button type="button" data-testid={`live-up-${i}`} disabled={!open || upvoted.includes(q.id)} className={btn}
              aria-label={t('learn.experience.live.upvote')}
              onClick={() => { setUpvoted([...upvoted, q.id]); handlers?.onUpvote?.(q.id); }}>
              ▲ {q.votes}
            </button>
          </li>
        ))}
      </ol>
      <StatusLine live={live} />
    </ElementFrame>
  );
}
