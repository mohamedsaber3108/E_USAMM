import api from '../api/client';

export interface SimulationTemplate {
  id: number;
  slug: string;
  title: string;
  title_ar?: string;
  description: string;
  thumbnail?: string;
  domain_name?: string;
  category_name?: string;
  difficulty: 'beginner' | 'intermediate' | 'advanced';
  experience_type: string;
  interface_type: string;
  estimated_minutes: number;
  xp_reward: number;
  is_featured: boolean;
  completion_count: number;
  average_score: number;
  simulation_mode?: 'guided' | 'dynamic';
  phase_count?: number;
}

export interface SimulationSession {
  id: number;
  template: number;
  template_title: string;
  template_slug: string;
  mode: 'guided' | 'dynamic';
  current_phase: number;
  current_phase_title: string;
  current_score: number;
  decisions_made: number;
  hints_used: number;
  resources_state: Record<string, number>;
  environment_state: Record<string, any>;
  status: 'in_progress' | 'completed' | 'abandoned' | 'timed_out';
  started_at: string;
  total_time_seconds: number;
}

export interface SimulationResult {
  id: number;
  session: number;
  template_title: string;
  final_score: number;
  final_grade: string;
  strengths: string[];
  weaknesses: string[];
  recommendations: string[];
  decision_patterns: Record<string, any>;
  time_spent_seconds: number;
  phases_completed: number;
  hints_used: number;
  xp_awarded: number;
  completed_at: string;
}

class SimulationService {
  private baseUrl = '/simulations';

  async getTemplates(filters?: {
    domain?: string;
    specialization?: string;
    difficulty?: string;
    type?: string;
    mode?: string;
    featured?: boolean;
  }): Promise<SimulationTemplate[]> {
    const params = new URLSearchParams();
    if (filters?.domain) params.append('domain', filters.domain);
    if (filters?.specialization) params.append('specialization', filters.specialization);
    if (filters?.difficulty) params.append('difficulty', filters.difficulty);
    if (filters?.type) params.append('type', filters.type);
    if (filters?.mode) params.append('mode', filters.mode);
    if (filters?.featured) params.append('featured', 'true');

    const response = await api.get(`${this.baseUrl}/templates/?${params}`);
    return response.data.results || response.data;
  }

  async getFeaturedTemplates(): Promise<SimulationTemplate[]> {
    const response = await api.get(`${this.baseUrl}/templates/featured/`);
    return response.data;
  }

  async getTemplate(slug: string): Promise<any> {
    const response = await api.get(`${this.baseUrl}/templates/${slug}/`);
    return response.data;
  }

  async startSimulation(templateSlug: string): Promise<any> {
    const response = await api.post(`${this.baseUrl}/sessions/start/`, {
      template_slug: templateSlug,
    });
    return response.data;
  }

  async submitDecision(
    sessionId: number,
    decision: {
      decision_type: 'choice' | 'open_ended' | 'code' | 'conversation';
      decision_data: any;
      time_spent_seconds?: number;
    }
  ): Promise<any> {
    const response = await api.post(
      `${this.baseUrl}/sessions/${sessionId}/decide/`,
      decision
    );
    return response.data;
  }

  async requestHint(
    sessionId: number,
    level: number = 1
  ): Promise<{ hint: string; hints_used: number }> {
    const response = await api.post(
      `${this.baseUrl}/sessions/${sessionId}/hint/`,
      { hint_level: level }
    );
    return response.data;
  }

  async abandonSession(sessionId: number): Promise<void> {
    await api.post(`${this.baseUrl}/sessions/${sessionId}/abandon/`);
  }

  async getResult(sessionId: number): Promise<SimulationResult> {
    const response = await api.get(
      `${this.baseUrl}/sessions/${sessionId}/result/`
    );
    return response.data;
  }

  async getLeaderboard(templateSlug: string): Promise<any[]> {
    const response = await api.get(
      `${this.baseUrl}/templates/${templateSlug}/leaderboard/`
    );
    return response.data;
  }

  async getMyHistory(): Promise<SimulationSession[]> {
    const response = await api.get(`${this.baseUrl}/sessions/`);
    return response.data.results || response.data;
  }
}

export const simulationService = new SimulationService();
