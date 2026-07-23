import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || 'https://edu.usamif.com/api/v1';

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
    }>;
    simulation_day: number;
    simulation_week: number;
    [key: string]: any;
  };
  current_tasks: SimulationTask[];
  score: number;
}

export interface SubmitTaskRequest {
  task_id: number;
  response: any;
}

export interface SubmitTaskResponse {
  feedback: {
    score: number;
    positive_points: string[];
    improvement_areas: string[];
    consequences: string[];
  };
  remaining_tasks: number;
}

export interface AdvanceTimeResponse {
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
  world_state: any;
}

export interface CompleteSimulationResponse {
  debrief: {
    final_score: number;
    grade: 'A' | 'B' | 'C' | 'D' | 'F';
    xp_earned: number;
    strengths: string[];
    weaknesses: string[];
    recommendations: string[];
    decision_patterns: {
      strongest_area: string;
      weakest_area: string;
      risk_profile: string;
      stakeholder_management: string;
      strategic_thinking: string;
    };
    what_senior_would_do: string;
    alternative_strategies: string[];
  };
  world_state: any;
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
      simulation_day: worldState.day || worldState.simulation_day || 1,
      simulation_week: worldState.week || worldState.simulation_week || 1,
      ...worldState
    },
    current_tasks: tasks,
    score: data.score || data.current_score || 0
  };
}

class DynamicSimulationService {
  async startSimulation(request: StartDynamicSimulationRequest): Promise<DynamicSimulationSession> {
    const response = await axios.post(`${API_BASE}/simulations/dynamic/start/`, request);
    return normalizeSession(response.data);
  }

  async getCurrentTasks(sessionId: number): Promise<DynamicSimulationSession> {
    const response = await axios.get(`${API_BASE}/simulations/dynamic/${sessionId}/current_tasks/`);
    return normalizeSession(response.data);
  }

  async submitTask(sessionId: number, request: SubmitTaskRequest): Promise<SubmitTaskResponse> {
    const response = await axios.post(
      `${API_BASE}/simulations/dynamic/${sessionId}/submit_task/`,
      request
    );
    return response.data;
  }

  async advanceTime(sessionId: number): Promise<AdvanceTimeResponse> {
    const response = await axios.post(`${API_BASE}/simulations/dynamic/${sessionId}/advance_time/`);
    return response.data;
  }

  async completeSimulation(sessionId: number): Promise<CompleteSimulationResponse> {
    const response = await axios.post(`${API_BASE}/simulations/dynamic/${sessionId}/complete/`);
    return response.data;
  }
}

export const dynamicSimulationService = new DynamicSimulationService();
