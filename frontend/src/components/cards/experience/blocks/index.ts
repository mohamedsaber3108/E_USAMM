import { lazy } from 'react';
import type { ComponentType, LazyExoticComponent } from 'react';
import type { BlockProps } from '../types';

export type BlockComponent = LazyExoticComponent<ComponentType<BlockProps>>;

const scene = lazy(() => import('./SceneBlock'));

/** Lazy named export, so each group of element blocks loads only on a card that uses it. */
const callout = (name: 'ExpertTip' | 'CommonMistake' | 'SourceNote' | 'PersonaCard'): BlockComponent =>
  lazy(() => import('./CalloutBlocks').then(m => ({ default: m[name] })));
const dataEl = (name: 'MetricPanel' | 'AnnotatedChart' | 'TradeoffMatrix'): BlockComponent =>
  lazy(() => import('./DataElementBlocks').then(m => ({ default: m[name] })));
const interactive = (name: 'ToggleCompare' | 'LayeredZoom' | 'TimelineScrub' | 'ConversationSim' | 'DocumentAnnotate'): BlockComponent =>
  lazy(() => import('./InteractiveBlocks').then(m => ({ default: m[name] })));
const second = (name: 'ScaleStepper' | 'FailureInjector' | 'DecisionTree' | 'FrameworkBuilder' | 'SelfExplanation' | 'ConfidenceSlider' | 'CodeTraceStepper'): BlockComponent =>
  lazy(() => import('./SecondBatchBlocks').then(m => ({ default: m[name] })));
const whatIfCompare = (name: 'WhatIfSlider' | 'CompareSplit'): BlockComponent =>
  lazy(() => import('./WhatIfCompareBlocks').then(m => ({ default: m[name] })));
const visual = (name: 'Timeline' | 'HotspotImage' | 'AnalogyBridge' | 'CharacterMoment' | 'SketchnoteSummary'): BlockComponent =>
  lazy(() => import('./VisualBlocks').then(m => ({ default: m[name] })));
// Live blocks (RQ-063). The registry mounts them with no live state, so they read as a plain prompt until the live layer passes props.
const live = (name: 'LivePoll' | 'LiveQuiz' | 'LiveWordCloud' | 'LiveQa'): BlockComponent =>
  lazy(() => import('./LiveBlocks').then(m => ({ default: m[name] })));

/**
 * The block registry (ADR-P17-003, RQ-028): block name to lazy component.
 * Names match the server's BLOCKS in services/scene_spec.py and the list in registry.json (tests check both).
 */
const blocks: Record<string, BlockComponent> = {
  explainer_canvas: scene,
  step_diagram: scene,
  predict_reveal: scene,
  micro_check: scene,
  code_walkthrough: lazy(() => import('./CodeWalkthroughBlock')),
  math_plot: lazy(() => import('./MathPlotBlock')),
  data_story: lazy(() => import('./DataStoryBlock')),
  what_if_slider: whatIfCompare('WhatIfSlider'),
  compare_split: whatIfCompare('CompareSplit'),
  timeline: visual('Timeline'),
  hotspot_image: visual('HotspotImage'),
  analogy_bridge: visual('AnalogyBridge'),
  character_moment: visual('CharacterMoment'),
  sketchnote_summary: visual('SketchnoteSummary'),
  metric_panel: dataEl('MetricPanel'),
  annotated_chart: dataEl('AnnotatedChart'),
  tradeoff_matrix: dataEl('TradeoffMatrix'),
  toggle_compare: interactive('ToggleCompare'),
  layered_zoom: interactive('LayeredZoom'),
  timeline_scrub: interactive('TimelineScrub'),
  conversation_sim: interactive('ConversationSim'),
  document_annotate: interactive('DocumentAnnotate'),
  scale_stepper: second('ScaleStepper'),
  failure_injector: second('FailureInjector'),
  decision_tree: second('DecisionTree'),
  framework_builder: second('FrameworkBuilder'),
  self_explanation: second('SelfExplanation'),
  confidence_slider: second('ConfidenceSlider'),
  code_trace_stepper: second('CodeTraceStepper'),
  live_poll: live('LivePoll'),
  live_quiz: live('LiveQuiz'),
  live_word_cloud: live('LiveWordCloud'),
  live_qa: live('LiveQa'),
  persona_card: callout('PersonaCard'),
  source_note: callout('SourceNote'),
  expert_tip: callout('ExpertTip'),
  common_mistake: callout('CommonMistake'),
};

export const blockNames: string[] = Object.keys(blocks);

/** An unknown block name falls back to the plain block, so a new server name never blanks the card. */
export function getBlock(name: string): BlockComponent {
  return Object.prototype.hasOwnProperty.call(blocks, name) ? blocks[name] : scene;
}
