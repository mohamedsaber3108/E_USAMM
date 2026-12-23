import { useTranslation } from 'react-i18next';
import type { TreeView } from './kindsApi';

interface Props {
  view: TreeView;
  busy: boolean;
  onChoose: (choice: string) => void;
}

// One node of the story: its text and one button per branch. Points are never shown while playing.
export default function DecisionTreePlay({ view, busy, onChoose }: Props) {
  const { t } = useTranslation();
  return (
    <section aria-labelledby="kind-tree" data-testid="kind-tree">
      <h2 id="kind-tree" className="text-lg font-bold">{t('simKinds.tree.choose')}</h2>
      <p className="mt-2" data-testid="kind-tree-text">{view.text}</p>
      <ul className="mt-3 grid gap-2">
        {view.choices.map((c) => (
          <li key={c.id}>
            <button type="button" disabled={busy} onClick={() => onChoose(c.id)}
              className="w-full rounded border border-border/60 bg-card p-3 text-start focus-ring hover:bg-muted disabled:opacity-50">
              {c.label}
            </button>
          </li>
        ))}
      </ul>
      <h3 className="mt-4 font-semibold">{t('simKinds.tree.pathTitle')}</h3>
      <ol className="mt-1 list-decimal ps-5 space-y-1" aria-live="polite" data-testid="kind-tree-path">
        {view.path.length === 0 && <li className="list-none text-sm text-muted-foreground">{t('simKinds.tree.pathEmpty')}</li>}
        {view.path.map((p, i) => (
          <li key={`${p.node}-${i}`} className="text-sm">{p.label}</li>
        ))}
      </ol>
    </section>
  );
}
