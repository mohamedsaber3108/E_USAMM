import client from '@/api/client';

// P25-F: runs of the kinds decision_tree, negotiation and resource_allocation.
// Every route answers 404 while the v2 or v3 switch is off. The server sends public state only.
export type KindName = 'decision_tree' | 'negotiation' | 'resource_allocation';

export interface KindScenario {
  id: string;
  kind: KindName;
  title: string;
}
export interface TreeView {
  node: string;
  text: string;
  choices: { id: string; label: string }[];
  path: { node: string; text: string; choice: string; label: string }[];
}
export type Offer = Record<string, number>;
export interface NegotiationView {
  role: string;
  counterparty: string;
  issues: { id: string; name: string; unit: string; min: number; max: number; importance: number }[];
}
export interface NegotiationState {
  round: number;
  rounds_total: number;
  standing: Offer;
  standing_value: number;
  history: { by: 'you' | 'them'; offer: Offer }[];
  finished: boolean;
  outcome: 'deal' | 'walk' | 'timeout' | null;
  agreement?: Offer | null;
  score?: number;
}
export interface ResourceView {
  categories: { id: string; name: string; min: number; max: number; weight: number }[];
}
export interface RunState {
  finished: boolean;
  score?: number;
  budget?: number;
  [key: string]: unknown;
}
export interface KindRun {
  session_id: number;
  scenario: string;
  kind: KindName;
  title: string;
  intro: string;
  status: 'in_progress' | 'completed' | string;
  state: RunState;
  view: TreeView | NegotiationView | ResourceView;
  replayed?: boolean;
}
export interface DebriefRow {
  id: string;
  name: string;
  unit?: string;
  value?: number;
}
export interface KindDebriefData {
  session_id: number;
  kind: KindName;
  title: string;
  score: number;
  expert_score: number;
  tips: string[];
  detail: {
    // decision_tree
    steps?: { text: string; label: string; points: number; better: string | null }[];
    points?: number;
    best_points?: number;
    expert_path?: { label: string }[];
    // negotiation
    outcome?: string;
    rounds?: number;
    agreement?: DebriefRow[] | null;
    agreement_value?: number | null;
    batna_value?: number;
    expert_agreement?: DebriefRow[] | null;
    expert_value?: number | null;
    // resource_allocation
    rows?: { id: string; name: string; yours: number; best: number }[];
    budget?: number;
    spent?: number;
    biggest_gap?: string | null;
  };
}

const base = '/simulations/sim/v2/kinds/';
const run = (id: number, tail = '') => `${base}runs/${id}/${tail}`;

export const listKindScenarios = (lang: string) =>
  client.get(`${base}scenarios/`, { params: { lang } }).then((r) => r.data.scenarios as KindScenario[]);
export const startKindRun = (scenario: string, lang: string) =>
  client.post(`${base}runs/`, { scenario }, { params: { lang } }).then((r) => r.data as KindRun);
export const sendKindAction = (id: number, actionId: string, action: Record<string, unknown>, lang: string) =>
  client.post(run(id, 'actions/'), { action_id: actionId, action }, { params: { lang } }).then((r) => r.data as KindRun);
export const getKindDebrief = (id: number, lang: string) =>
  client.get(run(id, 'debrief/'), { params: { lang } }).then((r) => r.data as KindDebriefData);
