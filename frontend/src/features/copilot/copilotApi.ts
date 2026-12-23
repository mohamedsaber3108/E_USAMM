import client from '@/api/client';

// Copilot plans (API: backend/api/admin_ai/views_copilot_execute.py). Every route answers 404 while
// ADMIN_COPILOT_WRITE_ENABLED is off. Approve calls must send the plan_hash that was read.
export const COPILOT_TOOLS = ['publish_course', 'unpublish_course', 'send_notification', 'add_course_to_bundle'] as const;
export type CopilotTool = (typeof COPILOT_TOOLS)[number];

export interface CopilotStep {
  tool: CopilotTool;
  params: Record<string, string | number>;
}

export interface CopilotPlan {
  id: string;
  status: 'proposed' | 'approved' | 'running' | 'done' | 'failed' | 'cancelled' | 'expired';
  plan_hash: string;
  steps: CopilotStep[];
  expires_at: string | null;
  mine: boolean;
  admin_email: string;
  approved_steps: number[];
  calls: { tool: string; status: string; result: string }[];
}

const base = '/admin/copilot/plans/';

export const copilotApi = {
  list: () => client.get<{ results: CopilotPlan[] }>(base),
  propose: (steps: CopilotStep[]) => client.post(base, { steps }),
  approvePlan: (p: CopilotPlan) => client.post(`${base}${p.id}/approve/`, { plan_hash: p.plan_hash }),
  approveStep: (p: CopilotPlan, step: number) => client.post(`${base}${p.id}/steps/${step}/approve/`, { plan_hash: p.plan_hash }),
  runStep: (p: CopilotPlan, step: number) => client.post(`${base}${p.id}/steps/${step}/run/`, {}),
};

/** Server refusal text (already in the request language) or ''. */
export const copilotErrorText = (err: unknown): string => {
  const d = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
  return typeof d === 'string' ? d : '';
};
