import { useTranslation } from 'react-i18next';
import type { BlockProps } from '../types';
import { beatData, pair, recs, txt } from './elementData';
import { ElementFrame } from './ElementFrame';

/** Callouts and cards with no motion: source_note, expert_tip, common_mistake, persona_card. */

function Callout({ props, tone, labelKey, text }: { props: BlockProps; tone: string; labelKey: string; text: string }) {
  const { t } = useTranslation();
  return (
    <ElementFrame {...props} ready={text !== ''}>
      <blockquote className={`border-s-4 ps-3 py-1 ${tone}`}>
        <strong className="block text-sm">{t(labelKey)}</strong>
        <span className="text-sm">{text}</span>
      </blockquote>
    </ElementFrame>
  );
}

export function ExpertTip(props: BlockProps) {
  const d = beatData(props.spec.beats[props.beatIndex]);
  return <Callout props={props} tone="border-primary" labelKey="learn.experience.el.tip" text={pair(d.text, props.lang)} />;
}

export function CommonMistake(props: BlockProps) {
  const d = beatData(props.spec.beats[props.beatIndex]);
  return <Callout props={props} tone="border-destructive" labelKey="learn.experience.el.mistake" text={pair(d.text, props.lang)} />;
}

export function SourceNote(props: BlockProps) {
  const { t } = useTranslation();
  const d = beatData(props.spec.beats[props.beatIndex]);
  const source = txt(d.source);
  return (
    <ElementFrame {...props} ready={source !== ''}>
      <span data-testid="source-chip" className="inline-block border rounded-full px-3 py-1 text-xs">
        {t('learn.experience.el.source')}: {source}
      </span>
    </ElementFrame>
  );
}

export function PersonaCard(props: BlockProps) {
  const { t } = useTranslation();
  const { lang } = props;
  const d = beatData(props.spec.beats[props.beatIndex]);
  const who = pair(d.persona, lang);
  const goals = recs(d.goals).map(g => pair(g, lang)).filter(Boolean);
  const pains = recs(d.pains).map(g => pair(g, lang)).filter(Boolean);
  return (
    <ElementFrame {...props} ready={who !== '' && goals.length > 0 && pains.length > 0}>
      <div className="border rounded-lg p-3 space-y-2">
        <figcaption className="font-semibold">{who}</figcaption>
        <section aria-label={t('learn.experience.el.goals')}>
          <h4 className="text-xs font-semibold">{t('learn.experience.el.goals')}</h4>
          <ul data-testid="persona-goals" className="text-sm list-disc ps-5">{goals.map((g, i) => <li key={i}>{g}</li>)}</ul>
        </section>
        <section aria-label={t('learn.experience.el.pains')}>
          <h4 className="text-xs font-semibold">{t('learn.experience.el.pains')}</h4>
          <ul data-testid="persona-pains" className="text-sm list-disc ps-5">{pains.map((g, i) => <li key={i}>{g}</li>)}</ul>
        </section>
      </div>
    </ElementFrame>
  );
}
