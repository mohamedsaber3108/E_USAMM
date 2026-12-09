import client from '@/api/client';

// P05 T6: calls for the operate stage. Paths follow the app mount (simulations/sim/v2/).
export interface Lever {
  var: string;
  min: number;
  max: number;
}
export interface SimEvent {
  id: string;
  tick: number;
  message: string;
}
// P25-A2: optional v3 fields. The server sends `v3` only while the v3 switch is on, and only
// learner-safe (public_state) values. The page never reads anything else from it.
export interface V3Target {
  value: number;
  direction?: 'up' | 'down'; // up = at or above is good (default)
}
export interface V3Alert {
  id: string;
  level: 'info' | 'warning' | 'critical';
  message: string;
}
export interface V3ReportPoint {
  label: string;
  value?: number;
  low?: number;
  median?: number;
  high?: number;
}
export interface V3Report {
  id: string;
  kind: 'bars' | 'band';
  title: string;
  points: V3ReportPoint[];
}
export interface V3View {
  targets?: Record<string, V3Target>; // by KPI name
  alerts?: V3Alert[];
  reports?: V3Report[];
  unlock?: Record<string, number>; // lever id -> first step at which it opens
}
export interface SessionView {
  v3?: V3View;
  session_id: number;
  status: string;
  tick: number;
  ticks_total: number;
  state: Record<string, number>;
  events: SimEvent[];
  levers: Record<string, Lever>;
  pending: Record<string, number>;
}
export interface SeriesPage {
  vars: string[];
  ticks: number[];
  series: Record<string, (number | null)[]>;
  next_start: number | null;
}

export const sessionsPath = '/simulations/sim/v2/sessions/';
const at = (id: number, tail = '') => `${sessionsPath}${id}/${tail}`;

// seed and difficulty are sent only for a Daily Challenge run (P05 T14).
export const createSession = (scenario: string, extra: { seed?: number; difficulty?: string } = {}) =>
  client.post(sessionsPath, { scenario, ...extra }).then((r) => r.data as SessionView);

// P05 T14: Daily Challenge and the seed leaderboard. Both answer 404 while the switch is off.
export interface Daily {
  date: string;
  scenario: string;
  seed: number;
  difficulty: string;
  best: number | null;
}
export interface BoardRow {
  rank: number;
  name: string;
  composite: number;
  is_self: boolean;
}
export interface Board {
  rows: BoardRow[];
  me: { composite: number; rank?: number } | null;
}
export const getDaily = () => client.get('/simulations/sim/v2/daily/').then((r) => r.data as Daily);
export const getBoard = (d: Daily) =>
  client.get('/simulations/sim/v2/leaderboard/', {
    params: { scenario: d.scenario, seed: d.seed, difficulty: d.difficulty },
  }).then((r) => r.data as Board);
export const advance = (id: number, ticks: number) =>
  client.post(at(id, 'advance/'), { ticks }).then((r) => r.data as SessionView);
export const finish = (id: number) => client.post(at(id, 'finish/'), {}).then((r) => r.data);
export const getSeries = (id: number, name: string) =>
  client.get(at(id, 'series/'), { params: { vars: name } }).then((r) => r.data as SeriesPage);

// P05 T8: advisors. cost is shown before the learner confirms a consult.
export interface Advisor {
  key: string;
  name: string;
  viewpoint: string;
  limits: string;
  cost: { ticks: number };
}
export interface ConsultEntry {
  id: string;
  advisor: string;
  tick: number;
  cost: { ticks: number };
  source: string;
  text: string;
}
export interface AdvisorsInfo {
  advisors: Advisor[];
  used: number;
  limit: number | null; // null = unlimited
  remaining: number | null;
  history: ConsultEntry[];
}
export const getAdvisors = (id: number, lang: string) =>
  client.get(at(id, 'advisors/'), { params: { lang } }).then((r) => r.data as AdvisorsInfo);
export const consult = (id: number, consultId: string, advisor: string, lang: string) =>
  client.post(at(id, 'consult/'), { consult_id: consultId, advisor }, { params: { lang } })
    .then((r) => r.data as SessionView & { consult: ConsultEntry });

// P05 T9: what-if forecast. It never changes the session.
export interface ForecastPlan {
  name: string;
  actions: Record<string, number>;
}
export interface Band {
  median: number;
  low: number;
  high: number;
}
export interface ForecastResult {
  from_tick: number;
  to_tick: number;
  runs: number;
  plans: { name: string; final: Record<string, Band> }[];
  used: number;
  remaining: number | null; // null = unlimited
}
export const forecast = (id: number, plans: ForecastPlan[]) =>
  client.post(at(id, 'forecast/'), { plans }).then((r) => r.data as ForecastResult);

// P05 T10: rewind. Both routes answer 404 while the switch is off.
export interface Attempts {
  parent: { session_id: number } | null;
  branches: { session_id: number; branch_point_tick: number | null }[];
  max_branches: number;
}
export const getAttempts = (id: number) =>
  client.get(at(id, 'attempts/')).then((r) => r.data as Attempts);
export const rewind = (id: number, tick: number) =>
  client.post(at(id, 'rewind/'), { tick }).then((r) => r.data as SessionView);

// Action ids must match 1 to 64 letters, digits, - or _.
export function newActionId(): string {
  const c = globalThis.crypto as Crypto | undefined;
  if (c?.randomUUID) return c.randomUUID();
  return `a${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;
}

/**
 * Sends lever changes. A send that failed is retried with the SAME action id
 * (same lever and value), so the server counts it once. A new value gets a new id.
 */
export function createActionSender(sessionId: number) {
  let pending: { key: string; id: string } | null = null;
  return async (lever: string, value: number): Promise<SessionView> => {
    const key = `${lever}:${value}`;
    const id = pending && pending.key === key ? pending.id : newActionId();
    pending = { key, id };
    const r = await client.post(at(sessionId, 'actions/'), { action_id: id, action: lever, value });
    pending = null;
    return r.data as SessionView;
  };
}

export const clampToBounds = (value: number, lever: Lever) =>
  Math.min(lever.max, Math.max(lever.min, Number.isFinite(value) ? value : lever.min));
