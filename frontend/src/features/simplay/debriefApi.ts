import client from '@/api/client';
import { sessionsPath } from './operateApi';

// P05 T11/T12: the debrief read model and the saved reflection note.
export interface TimelineRow {
  kind: 'decision' | 'consult';
  id: string;
  tick: number;
  action?: string;
  value?: number;
  advisor?: string;
  cost?: { ticks: number } | null;
  source?: string | null;
  text?: string | null;
}
export interface EvidenceRow {
  competency: string;
  rule: string;
  tick: number;
  positive: boolean;
  weight: number;
  detail: string;
}
export interface Attempt {
  session_id: number;
  completed_at: string | null;
  current: boolean;
  competencies: Record<string, number>;
}
export interface Reflection {
  text: string;
  saved_at: string;
}
export interface Debrief {
  session_id: number;
  scenario: string;
  ticks_played: number;
  timeline: TimelineRow[];
  events: { tick: number; id: string; message: string }[];
  kpis: { start: Record<string, number>; end: Record<string, number> };
  evidence: EvidenceRow[];
  competencies: Record<string, number>;
  radar: { available: boolean };
  expert: { available: boolean };
  attempts: Attempt[];
  reflection: Reflection | null;
}

export const getDebrief = (id: number) =>
  client.get(`${sessionsPath}${id}/debrief/`).then((r) => r.data as Debrief);
export const saveReflection = (id: number, text: string) =>
  client.post(`${sessionsPath}${id}/reflection/`, { text }).then((r) => r.data.reflection as Reflection);
