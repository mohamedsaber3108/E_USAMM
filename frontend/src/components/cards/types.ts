import type { JourneyAttemptResult, JourneyCardPublic } from '@/api';

export interface CardRendererProps {
  slug: string;
  title: string;
  cardType: JourneyCardPublic['type'];
  detail: JourneyCardPublic | null;
  /** Selected option index for choice cards. */
  choice: number | null;
  onChoice: (index: number) => void;
  /** Free text for action cards. */
  text: string;
  onText: (value: string) => void;
  /** Structured answer for order_steps (id list) and match (id map). null until the learner answers. */
  answer?: unknown;
  onAnswer?: (value: unknown) => void;
  disabled: boolean;
  /** Server answer after submit. Optional fields may be missing. */
  result: JourneyAttemptResult | null;
}
