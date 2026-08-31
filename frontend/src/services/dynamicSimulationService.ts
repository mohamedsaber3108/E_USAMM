import api from '../api/client';

export interface StartDynamicSimulationRequest {
  template_slug: string;
  seniority_level: 'junior' | 'mid' | 'senior';
  language?: 'en' | 'ar';
}

export interface SimulationTask {
  id: number;
  title: string;
  description: string;
  input_type: 'decision' | 'allocation' | 'creation' | 'analysis' | 'communication' | 'prioritization';
  options?: any[];
  constraints: any;
  context: any;
  status: 'active' | 'completed' | 'skipped';
}

export interface DynamicSimulationSession {
  id: number;
  world_state: {
    company_context: {
      name: string;
      industry?: string;
      size?: string;
      [key: string]: any;
    };
    kpi_values: Record<string, number>;
    stakeholders: Array<{
      id: string;
      name: string;
      role: string;
      mood: 'happy' | 'neutral' | 'concerned' | 'angry';
      context?: string;
      trust_level?: number;
    }>;
    active_projects: Array<{
      id: string;
      name: string;
      status: 'active' | 'completed' | 'pending';
      progress?: number;
      priority?: 'high' | 'medium' | 'low';
    }>;
    world_log: Array<{
      week: number;
      event: string;
      impact?: any;
    }>;
    simulation_day: number;
    simulation_week: number;
    [key: string]: any;
  };
  current_tasks: SimulationTask[];
  score: number;
  template_duration_weeks: number;
  seniority_level: string;
}

export interface SubmitTaskRequest {
  task_id: number;
  response: any;
}

export interface SubmitTaskResponse {
  task_id: number;
  score: number;
  max_score: number;
  feedback: string;
  consequence: string;
  kpi_changes: Record<string, number>;
  stakeholder_reactions: Record<string, any>;
  world_changes: Record<string, any>;
  remaining_tasks: number;
  total_score: number;
  can_advance: boolean;
}

export interface AdvanceTimeResponse {
  simulation_complete?: boolean;
  message: string;
  triggered_events: Array<{
    title: string;
    description: string;
    impact?: string;
  }>;
  new_tasks: Array<{
    id: number;
    title: string;
    input_type: string;
  }>;
  world_state?: any;
}

export interface CompleteSimulationResponse {
  result_id: number;
  final_score: number;
  max_possible: number;
  percentage: number;
  grade: 'A' | 'B' | 'C' | 'D' | 'F';
  xp_awarded: number;
  debrief: {
    strengths: string[];
    weaknesses: string[];
    recommendations: string[];
    decision_patterns: Record<string, any>;
    what_senior_would_do: string[];
    alternative_strategies: string[];
  };
  final_world_state: any;
}

function normalizeSession(data: any): DynamicSimulationSession {
  const worldState = data.world_state || {};

  // Normalize company_context - API may return as object or string
  let companyContext = worldState.company || worldState.company_context || {};
  if (typeof companyContext === 'string') {
    companyContext = { name: companyContext };
  }
  if (worldState.company_name && typeof companyContext === 'object') {
    companyContext.name = companyContext.name || worldState.company_name;
  }

  // Normalize tasks - API uses 'tasks' or 'active_tasks'
  const tasks = data.current_tasks || data.tasks || data.active_tasks || [];

  return {
    id: data.session_id || data.id,
    world_state: {
      company_context: companyContext,
      kpi_values: worldState.kpis || worldState.kpi_values || {},
      stakeholders: worldState.stakeholders || [],
      active_projects: worldState.active_projects || [],
      world_log: worldState.world_log || [],
      simulation_day: worldState.day || worldState.simulation_day || 1,
      simulation_week: worldState.week || worldState.simulation_week || 1,
      ...worldState
    },
    current_tasks: tasks,
    score: data.score || data.current_score || 0,
    template_duration_weeks: data.template_duration_weeks || 12,
    seniority_level: data.seniority_level || 'mid',
  };
}

class DynamicSimulationService {
  private baseUrl = '/simulations/dynamic';

  async startSimulation(request: StartDynamicSimulationRequest): Promise<DynamicSimulationSession> {
    const response = await api.post(`${this.baseUrl}/start/`, request);
    return normalizeSession(response.data);
  }

  async getCurrentTasks(sessionId: number): Promise<DynamicSimulationSession> {
    const response = await api.get(`${this.baseUrl}/${sessionId}/current_tasks/`);
    return normalizeSession(response.data);
  }

  async submitTask(sessionId: number, request: SubmitTaskRequest): Promise<SubmitTaskResponse> {
    const response = await api.post(
      `${this.baseUrl}/${sessionId}/submit_task/`,
      request
    );
    return response.data;
  }

  async advanceTime(sessionId: number): Promise<AdvanceTimeResponse> {
    const response = await api.post(`${this.baseUrl}/${sessionId}/advance_time/`);
    return response.data;
  }

  async completeSimulation(sessionId: number): Promise<CompleteSimulationResponse> {
    const response = await api.post(`${this.baseUrl}/${sessionId}/complete/`);
    return response.data;
  }
}

export const dynamicSimulationService = new DynamicSimulationService();
