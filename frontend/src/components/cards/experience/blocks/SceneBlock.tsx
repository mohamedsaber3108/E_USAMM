import type { BlockProps } from '../types';

/**
 * Plain block used for every block name until a richer one ships (T11 explainer_canvas, T12 others).
 * Shows the beat text and the labels of the elements the beat touches. Pure: same props, same output.
 * shortcut: no drawing yet. Upgrade when T11 lands.
 */
export default function SceneBlock({ spec, beatIndex, lang, reducedMotion }: BlockProps) {
  const beat = spec.beats[beatIndex];
  if (!beat) return null;
  const byId = new Map(spec.elements.map(e => [e.id, e]));
  const touched = Array.from(new Set(beat.ops.flatMap(o => [o.target, o.to]).filter((id): id is string => !!id)));
  return (
    <div data-testid="scene-block" data-block={beat.block} data-reduced-motion={reducedMotion ? 'true' : 'false'}>
      <p className="text-base leading-relaxed">{beat.text[lang]}</p>
      {touched.length > 0 && (
        <ul className="mt-3 flex flex-wrap gap-2 text-xs">
          {touched.map(id => (
            <li key={id} className="border rounded-md px-2 py-1">{byId.get(id)?.label[lang] ?? id}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
