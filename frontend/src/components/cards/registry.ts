import type { ComponentType } from 'react';
import DefaultCard from './DefaultCard';
import McqCard from './McqCard';
import MatchCard from './MatchCard';
import OrderStepsCard from './OrderStepsCard';
import { withExperience } from './experience/ExperienceCard';
import type { CardRendererProps } from './types';

export type CardRenderer = ComponentType<CardRendererProps>;

/** Exact (type, variant) renderers. Key: "type:variant". */
const variants: Record<string, CardRenderer> = {
  'quiz:mcq': McqCard,
  'quiz:order_steps': OrderStepsCard,
  'quiz:match': MatchCard,
};

/** Family default, used when the variant is blank or unknown. */
const families: Record<string, CardRenderer> = {
  quiz: McqCard,
};

/**
 * Pick the renderer: exact variant, else the family default, else the generic card.
 * With a published scene (hasExperience) the choice is wrapped by the beat player (P17, ADR-P17-003);
 * without one the result is exactly what it was before.
 */
export function getCardRenderer(type: string, variant?: string | null, hasExperience = false): CardRenderer {
  const base = (variant && variants[`${type}:${variant}`]) || families[type] || DefaultCard;
  return hasExperience ? withExperience(base) : base;
}
