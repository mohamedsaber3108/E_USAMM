/** Beat state for one scene. Pure, like learnReducer. */
export interface ExperienceState {
  index: number;
  /** Highest beat the learner has reached. */
  furthest: number;
  replays: number;
  total: number;
}

export type ExperienceAction =
  | { type: 'next' }
  | { type: 'back' }
  | { type: 'goto'; index: number }
  | { type: 'replay' };

export function initialExperienceState(total: number): ExperienceState {
  return { index: 0, furthest: 0, replays: 0, total };
}

const clamp = (n: number, total: number) => Math.max(0, Math.min(n, total - 1));

export function experienceReducer(state: ExperienceState, action: ExperienceAction): ExperienceState {
  switch (action.type) {
    case 'next': {
      const index = clamp(state.index + 1, state.total);
      return { ...state, index, furthest: Math.max(state.furthest, index) };
    }
    case 'back':
      return { ...state, index: clamp(state.index - 1, state.total) }; // at beat 0 this is a no-op
    case 'goto': {
      // Dots may go back freely, and forward only to a beat already reached or the next one.
      const wanted = clamp(action.index, state.total);
      if (wanted > state.furthest + 1) return state;
      return { ...state, index: wanted, furthest: Math.max(state.furthest, wanted) };
    }
    case 'replay':
      return { ...state, index: 0, replays: state.replays + 1 };
    default:
      return state;
  }
}

export const isLastBeat = (s: ExperienceState) => s.index >= s.total - 1;
export const reachedEnd = (s: ExperienceState) => s.furthest >= s.total - 1;
