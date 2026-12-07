import { lazy } from 'react';
import type { ComponentType, LazyExoticComponent } from 'react';
import type { BlockProps } from '../types';

export type BlockComponent = LazyExoticComponent<ComponentType<BlockProps>>;

const scene = lazy(() => import('./SceneBlock'));

/** Block name to lazy component (ADR-P17-003). Names match the server's BLOCKS list in services/scene_spec.py. */
const blocks: Record<string, BlockComponent> = {
  explainer_canvas: scene,
  step_diagram: scene,
  predict_reveal: scene,
  micro_check: scene,
  code_walkthrough: lazy(() => import('./CodeWalkthroughBlock')),
  math_plot: lazy(() => import('./MathPlotBlock')),
  data_story: lazy(() => import('./DataStoryBlock')),
};

/** An unknown block name falls back to the plain block, so a new server name never blanks the card. */
export function getBlock(name: string): BlockComponent {
  return blocks[name] ?? scene;
}
