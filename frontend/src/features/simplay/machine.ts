import { setup } from 'xstate';

// P05 T4: stage machine for the v2 simulation player.
// Order is fixed: briefing -> planning -> operate -> debrief. No stage can be skipped.
// /simulations/<slug>/play has the slug before "play", so the prefix list in App.tsx cannot match it.
export const isV2PlayRoute = (path: string) => /^\/simulations\/[^/]+\/play\/?$/.test(path);

// A slug such as marketing-budget-v2 names the scenario marketing_budget_v2.
// shortcut: a leading "v2-" (the template slug the backend creates) is dropped; upgrade when T1 lists the scenario id.
export const scenarioOfSlug = (slug: string) => slug.replace(/^v2-/, '').replace(/-/g, '_');

export const briefingPath = (slug: string) =>
  `/simulations/sim/v2/scenarios/${encodeURIComponent(scenarioOfSlug(slug))}/briefing/`;

export const STAGES = ['briefing', 'planning', 'operate', 'debrief'] as const;
export type Stage = (typeof STAGES)[number];

// START: the briefing's "start session" button. Planning is not built yet, so START goes straight to operate.
// shortcut: remove START (use NEXT) when the planning stage lands (P05 T8+).
export type SimPlayEvent = { type: 'NEXT' } | { type: 'START' };

export const simPlayMachine = setup({
  types: { events: {} as SimPlayEvent },
}).createMachine({
  id: 'simPlayV2',
  initial: 'briefing',
  states: {
    briefing: { on: { NEXT: 'planning', START: 'operate' } },
    planning: { on: { NEXT: 'operate' } },
    operate: { on: { NEXT: 'debrief' } },
    debrief: { type: 'final' },
  },
});
