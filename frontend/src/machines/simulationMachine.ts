import { setup, assign } from 'xstate';

export interface SimulationContext {
  sessionId: number | null;
  templateSlug: string | null;
  currentPhase: any | null;
  narrative: string;
  resources: Record<string, number>;
  score: number;
  decisionsMode: number;
  hintsUsed: number;
  evaluation: any | null;
  error: string | null;
  result: any | null;
  hintText: string | null;
}

export type SimulationEvent =
  | { type: 'START'; templateSlug: string }
  | { type: 'LOADED'; data: any }
  | { type: 'LOAD_ERROR'; error: string }
  | { type: 'DECIDE'; decision: any }
  | { type: 'DECISION_RESULT'; data: any }
  | { type: 'DECISION_ERROR'; error: string }
  | { type: 'REQUEST_HINT'; level?: number }
  | { type: 'HINT_RECEIVED'; hint: string; hintsUsed: number }
  | { type: 'HINT_ERROR'; error: string }
  | { type: 'CONTINUE' }
  | { type: 'ABANDON' }
  | { type: 'RETRY' }
  | { type: 'BACK_TO_LIST' };

export const simulationMachine = setup({
  types: {
    context: {} as SimulationContext,
    events: {} as SimulationEvent,
  },
}).createMachine({
  id: 'simulation',
  initial: 'idle',
  context: {
    sessionId: null,
    templateSlug: null,
    currentPhase: null,
    narrative: '',
    resources: {},
    score: 0,
    decisionsMode: 0,
    hintsUsed: 0,
    evaluation: null,
    error: null,
    result: null,
    hintText: null,
  },
  states: {
    idle: {
      on: {
        START: {
          target: 'loading',
          actions: assign({
            templateSlug: ({ event }) => event.templateSlug,
            error: () => null,
          }),
        },
      },
    },
    loading: {
      on: {
        LOADED: {
          target: 'active',
          actions: assign({
            sessionId: ({ event }) => event.data.id,
            currentPhase: ({ event }) => event.data.current_phase_data,
            narrative: ({ event }) => event.data.current_narrative,
            resources: ({ event }) => event.data.resources_state || {},
            score: ({ event }) => event.data.current_score || 0,
            decisionsMode: ({ event }) => event.data.decisions_made || 0,
            hintsUsed: ({ event }) => event.data.hints_used || 0,
          }),
        },
        LOAD_ERROR: {
          target: 'error',
          actions: assign({
            error: ({ event }) => event.error,
          }),
        },
      },
    },
    active: {
      on: {
        DECIDE: {
          target: 'deciding',
        },
        REQUEST_HINT: {
          target: 'requestingHint',
        },
        ABANDON: {
          target: 'abandoned',
        },
      },
    },
    deciding: {
      on: {
        DECISION_RESULT: [
          {
            target: 'completed',
            guard: ({ event }) => event.data.session?.status === 'completed' || event.data.final_score !== undefined,
            actions: assign({
              score: ({ event }) => event.data.session?.current_score ?? event.data.final_score ?? 0,
              evaluation: ({ event }) => event.data.evaluation,
              result: ({ event }) => event.data,
            }),
          },
          {
            target: 'transitioning',
            actions: assign({
              evaluation: ({ event }) => event.data.evaluation,
              currentPhase: ({ event }) => event.data.next_phase,
              narrative: ({ event }) => event.data.next_phase?.narrative || '',
              resources: ({ event }) => event.data.session?.resources_state || {},
              score: ({ event }) => event.data.session?.current_score || 0,
              decisionsMode: ({ event }) => event.data.session?.decisions_made || 0,
            }),
          },
        ],
        DECISION_ERROR: {
          target: 'active',
          actions: assign({
            error: ({ event }) => event.error,
          }),
        },
      },
    },
    transitioning: {
      on: {
        CONTINUE: {
          target: 'active',
          actions: assign({
            evaluation: () => null,
            hintText: () => null,
          }),
        },
      },
    },
    requestingHint: {
      on: {
        HINT_RECEIVED: {
          target: 'active',
          actions: assign({
            hintsUsed: ({ event }) => event.hintsUsed,
            hintText: ({ event }) => event.hint,
          }),
        },
        HINT_ERROR: {
          target: 'active',
          actions: assign({
            error: ({ event }) => event.error,
          }),
        },
      },
    },
    completed: {
      on: {
        RETRY: {
          target: 'loading',
          actions: assign({
            sessionId: () => null,
            currentPhase: () => null,
            narrative: () => '',
            resources: () => ({}),
            score: () => 0,
            decisionsMode: () => 0,
            hintsUsed: () => 0,
            evaluation: () => null,
            error: () => null,
            result: () => null,
            hintText: () => null,
          }),
        },
        BACK_TO_LIST: 'idle',
      },
    },
    abandoned: {
      on: {
        BACK_TO_LIST: 'idle',
        RETRY: {
          target: 'loading',
          actions: assign({
            sessionId: () => null,
            currentPhase: () => null,
            narrative: () => '',
            resources: () => ({}),
            score: () => 0,
            decisionsMode: () => 0,
            hintsUsed: () => 0,
            evaluation: () => null,
            error: () => null,
            result: () => null,
            hintText: () => null,
          }),
        },
      },
    },
    error: {
      on: {
        RETRY: {
          target: 'loading',
          actions: assign({
            error: () => null,
          }),
        },
        BACK_TO_LIST: {
          target: 'idle',
          actions: assign({
            error: () => null,
          }),
        },
      },
    },
  },
});
