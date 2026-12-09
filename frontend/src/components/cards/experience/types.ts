/** Learner view of a scene (P17, ADR-P17-002). The server removes every server-only block before it reaches here. */
export type Lang = 'en' | 'ar';

export interface TextPair {
  en: string;
  ar: string;
}

export interface SceneElement {
  id: string;
  kind: string;
  x: number;
  y: number;
  style: string;
  label: TextPair;
}

export interface SceneOp {
  op: string;
  target: string;
  to?: string;
}

export interface SceneBeat {
  id: string;
  block: string;
  text: TextPair;
  ops: SceneOp[];
  reveal: 'auto' | 'click' | 'after_check';
  check?: { type: string; prompt: TextPair };
  /** Params of an Element Kit v2 block (metric_panel, toggle_compare, ...). Plain data, checked by the server. */
  data?: Record<string, unknown>;
}

export interface SceneSpec {
  elements: SceneElement[];
  beats: SceneBeat[];
}

export interface ExperiencePayload {
  version: number;
  spec: SceneSpec;
}

/**
 * Block contract (ADR-P17-003): pure, same props give the same output, never blocks navigation.
 * Blocks do not read the reduced-motion media query themselves; they get the flag.
 */
export interface BlockProps {
  spec: SceneSpec;
  beatIndex: number;
  lang: Lang;
  reducedMotion: boolean;
}
