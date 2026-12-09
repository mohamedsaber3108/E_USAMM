import client from '@/api/client';

// P25-A2-T4 to T6: stakeholder runs. Every route answers 404 while the v2 or v3 switch is off.
// The server sends public state only (trust, mood, turns left). It never sends styles or weights.
export const APPROACHES = ['listen', 'inform', 'negotiate', 'pressure'] as const;
export type Approach = (typeof APPROACHES)[number];
export type Reaction = 'warmer' | 'same' | 'cooler';
export type Mood = 'cold' | 'wary' | 'open' | 'allied';

export interface PanelPerson {
  id: string;
  name: string;
  role: string;
  trust: number;
  mood: Mood;
}
export interface PanelState {
  tick: number;
  turns_total: number;
  turns_left: number;
  stakeholders: PanelPerson[];
}
export interface TurnEntry {
  id: string;
  tick: number;
  stakeholder: string;
  approach: Approach;
  reaction: Reaction;
  text: string;
  source: string;
}
export interface Move {
  tick: number;
  stakeholder: string;
  approach: Approach;
  delta: number;
}
export interface ReportCard {
  round: number;
  kind: 'practice' | 'scored';
  counts: boolean;
  score: number;
  won: boolean;
  turns: number;
  turns_total: number;
  pressure_turns: number;
  stakeholders: { id: string; name: string; start: number; end: number }[];
  best_move: Move | null;
  worst_move: Move | null;
}
export interface RoundRow {
  number: number;
  kind: 'practice' | 'scored';
  status: 'open' | 'closed';
  score: number | null;
  report_card: ReportCard | null;
}
export interface RunView {
  session_id: number;
  scenario: string;
  title: string;
  intro: string;
  status: string;
  plan: { practice: number; scored: number };
  rounds: RoundRow[];
  current: { number: number; kind: 'practice' | 'scored'; state: PanelState; log: TurnEntry[] } | null;
  turn?: TurnEntry;
}
export interface StakeholderScenario {
  id: string;
  title: string;
  turns: number;
  rounds: number;
}
export interface DebriefTurn {
  tick: number;
  stakeholder: string;
  approach: Approach;
  reaction: Reaction;
  trust_before: number;
  trust_after: number;
}
export interface StakeholderDebriefData {
  session_id: number;
  scenario: string;
  focus_round: number;
  what_happened: { round: number; kind: string; score: number; report_card: ReportCard; turns: DebriefTurn[] }[];
  why: { code: string; ticks: number[]; text: string }[];
  experts: { score: number; your_score: number; moves: { stakeholder: string; approach: Approach; text: string }[] };
  next_time: string[];
  can_rerun: boolean;
}

const base = '/simulations/sim/v2/stakeholders/';
const run = (id: number, tail = '') => `${base}runs/${id}/${tail}`;

export const listStakeholderScenarios = (lang: string) =>
  client.get(`${base}scenarios/`, { params: { lang } }).then((r) => r.data.scenarios as StakeholderScenario[]);
export const startRun = (scenario: string, lang: string) =>
  client.post(`${base}runs/`, { scenario }, { params: { lang } }).then((r) => r.data as RunView);
export const sendTurn = (id: number, body: { turn_id: string; stakeholder: string; approach: Approach; message?: string }, lang: string) =>
  client.post(run(id, 'turns/'), body, { params: { lang } }).then((r) => r.data as RunView);
export const closeRound = (id: number, lang: string) =>
  client.post(run(id, 'rounds/close/'), {}, { params: { lang } }).then((r) => r.data as RunView);
export const getStakeholderDebrief = (id: number, lang: string) =>
  client.get(run(id, 'debrief/'), { params: { lang } }).then((r) => r.data as StakeholderDebriefData);
