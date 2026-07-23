import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || 'https://edu.usamif.com/api/v1';

export interface StartDynamicSimulationRequest {
  template_slug: string;
  seniority_level: 'junior' | 'mid' | 'senior';
  language?: 'en' | 'ar';
}

export interface DynamicSimulationSession {
  id: number;
  simulation_template: {
    id: number;
    title: string;
    slug: string;
    profession_profile: {
      id: number;
      name: string;
      kpis: Array<{
        id: string;
        name: string;
        unit: string;
        good_value: number;
      }>;
    };
  };
  world_state: {
    company_context: {
      name: string;
      industry: string;
      size: string;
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
  current_tasks: Array<{
    id: number;
    title: string;
    description: string;
    input_type: 'decision' | 'allocation' | 'creation' | 'analysis' | 'communication' | 'prioritization';
    options?: any[];
    constraints: any;
    context: any;
    status: 'active' | 'completed' | 'skipped';
  }>;
  score: number;
  status: 'in_progress' | 'completed';
}

export interface SubmitTaskRequest {
  task_id: number;
  response: any;
}

export interface SubmitTaskResponse {
  success: boolean;
  feedback: {
    score: number;
    positive_points: string[];
    improvement_areas: string[];
    consequences: string[];
  };
  changes: {
    kpi_changes: Record<string, number>;
    stakeholder_reactions: Array<{
      stakeholder_id: string;
      mood_change: string;
      reaction: string;
    }>;
  };
  remaining_tasks: number;
}

export interface AdvanceTimeResponse {
  success: boolean;
  triggered_events: Array<{
    title: string;
    description: string;
    impact: string;
  }>;
  new_tasks: Array<{
    id: number;
    title: string;
    input_type: string;
  }>;
  world_state: any;
}

export interface CompleteSimulationResponse {
  success: boolean;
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

class DynamicSimulationService {
  async startSimulation(request: StartDynamicSimulationRequest): Promise<DynamicSimulationSession> {
    const response = await axios.post(`${API_BASE}/simulations/dynamic/start/`, request);
    return response.data;
  }

  async getCurrentTasks(sessionId: number): Promise<DynamicSimulationSession> {
    const response = await axios.get(`${API_BASE}/simulations/dynamic/${sessionId}/current_tasks/`);
    return response.data;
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
