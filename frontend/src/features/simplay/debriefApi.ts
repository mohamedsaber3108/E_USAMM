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
// P05 T13: grounded debrief chat. Both routes answer 404 while the switch is off.
export interface ChatMessage {
  id: number;
  role: 'user' | 'assistant';
  text: string;
  cited_ticks: number[];
  source: string;
}
export interface ChatHistory {
  messages: ChatMessage[];
  max_messages: number;
}
export const getChat = (id: number) =>
  client.get(`${sessionsPath}${id}/debrief/chat/`).then((r) => r.data as ChatHistory);
export const askCoach = (id: number, message: string) =>
  client.post(`${sessionsPath}${id}/debrief/chat/`, { message })
    .then((r) => r.data as { message: ChatMessage; reply: ChatMessage });

export const saveReflection = (id: number, text: string) =>
  client.post(`${sessionsPath}${id}/reflection/`, { text }).then((r) => r.data.reflection as Reflection);
