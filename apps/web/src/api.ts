const API_BASE = "http://localhost:8000/api";

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`API error ${res.status}: ${err}`);
  }
  return res.json();
}

export interface User {
  id: string; name: string; daily_capacity_hours: number;
  preferences: Record<string, unknown>; created_at: string; updated_at: string;
}

export interface Goal {
  id: string; title: string; description?: string; importance: string;
  status: string; progress: number; deadline?: string; user_id: string;
  projects: Project[]; created_at: string; updated_at: string;
}

export interface Project {
  id: string; title: string; description?: string; status: string;
  priority: string; deadline?: string; goal_id: string;
  tasks: Task[]; created_at: string; updated_at: string;
}

export interface Task {
  id: string; title: string; description?: string; status: string;
  priority: number; estimated_duration: number; actual_duration: number;
  deadline?: string; scheduled_date?: string; project_id: string;
  completed_at?: string; created_at: string; updated_at: string;
}

export interface Activity {
  id: string; timestamp: string; duration: number; category: string;
  source: string; outcome?: string; energy_level?: number;
  context: Record<string, unknown>; created_at: string;
}

export interface Prediction {
  id: string; prediction_type: string; target_entity_id: string;
  predicted_value: Record<string, unknown>; confidence: number;
  evidence: Record<string, unknown>; provenance: Record<string, unknown>;
  created_at: string;
}

export interface Recommendation {
  id: string; text: string; category: string; priority: string;
  status: string; trigger_reason?: string; provenance: Record<string, unknown>;
  confidence: number; created_at: string; updated_at: string;
}

export interface TwinState {
  user: { name: string; daily_capacity_hours: number };
  data_quality: { completeness: number; freshness: number; consistency: number; coverage: number; overall_quality_score: number };
  goals: { id: string; title: string; progress: number; status: string; importance: string; deadline?: string }[];
  projects: { id: string; title: string; status: string; deadline?: string }[];
  tasks: { id: string; title: string; status: string; priority: number; estimated_duration: number; scheduled_date?: string; deadline?: string }[];
  predictions: Prediction[];
  pending_recommendations: { text: string; category: string; priority: string }[];
  workload_analysis: {
    capacity_hours: number; scheduled_task_hours: number; meeting_hours: number;
    total_load_hours: number; load_ratio: number; completed_tasks: number;
    total_tasks: number; diagnostic_issues: string[];
  };
  goal_stats: {
    goal_id: string; title: string; progress: number; status: string;
    importance: string; deadline?: string; total_tasks: number; completed_tasks: number;
  }[];
}

export interface ChatResponse {
  response: string; fact: string; inference: string;
  prediction: string; recommendation: string; simulation?: string;
}

export interface SimulationResponse {
  scenario_a_status_quo: Record<string, unknown>;
  scenario_b_projected: Record<string, unknown>;
  impact_diff: Record<string, unknown>;
  recommendation: string;
}

// ── API Methods ──
export const api = {
  getUser: () => apiFetch<User>("/user"),
  createUser: (data: { name: string; daily_capacity_hours: number }) =>
    apiFetch<User>("/user", { method: "POST", body: JSON.stringify(data) }),

  getGoals: () => apiFetch<Goal[]>("/goals"),
  createGoal: (data: Record<string, unknown>) =>
    apiFetch<Goal>("/goals", { method: "POST", body: JSON.stringify(data) }),
  updateGoal: (id: string, data: Record<string, unknown>) =>
    apiFetch<Goal>(`/goals/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteGoal: (id: string) =>
    apiFetch(`/goals/${id}`, { method: "DELETE" }),

  getProjects: () => apiFetch<Project[]>("/projects"),
  createProject: (goalId: string, data: Record<string, unknown>) =>
    apiFetch<Project>(`/projects?goal_id=${goalId}`, { method: "POST", body: JSON.stringify(data) }),
  updateProject: (id: string, data: Record<string, unknown>) =>
    apiFetch<Project>(`/projects/${id}`, { method: "PATCH", body: JSON.stringify(data) }),

  getTasks: () => apiFetch<Task[]>("/tasks"),
  createTask: (projectId: string, data: Record<string, unknown>) =>
    apiFetch<Task>(`/tasks?project_id=${projectId}`, { method: "POST", body: JSON.stringify(data) }),
  updateTask: (id: string, data: Record<string, unknown>) =>
    apiFetch<Task>(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(data) }),

  getActivities: () => apiFetch<Activity[]>("/activities"),
  createActivity: (data: Record<string, unknown>) =>
    apiFetch<Activity>("/activities", { method: "POST", body: JSON.stringify(data) }),

  getTwinState: () => apiFetch<TwinState>("/twin/state"),
  createSnapshot: () => apiFetch("/twin/snapshot", { method: "POST" }),

  getPredictions: () => apiFetch<Prediction[]>("/predictions"),
  getDataQuality: () => apiFetch<{ completeness: number; freshness: number; consistency: number; coverage: number; overall_quality_score: number }>("/predictions/quality"),

  getWorkloadAnalysis: () => apiFetch("/analytics/workload"),
  getGoalsAnalysis: () => apiFetch("/analytics/goals"),

  getRecommendations: () => apiFetch<Recommendation[]>("/recommendations"),
  updateRecommendation: (id: string, status: string) =>
    apiFetch<Recommendation>(`/recommendations/${id}`, { method: "PATCH", body: JSON.stringify({ status }) }),

  runSimulation: (data: Record<string, unknown>) =>
    apiFetch<SimulationResponse>("/simulations", { method: "POST", body: JSON.stringify(data) }),

  chat: (message: string, energyLevel?: number) =>
    apiFetch<ChatResponse>("/ai/chat", {
      method: "POST",
      body: JSON.stringify({ message, energy_level: energyLevel }),
    }),
  getLifeBrief: () => apiFetch<ChatResponse>("/ai/brief"),

  submitFeedback: (entityType: string, entityId: string, rating: number, comments?: string) =>
    apiFetch("/feedback", {
      method: "POST",
      body: JSON.stringify({ entity_type: entityType, entity_id: entityId, rating, comments }),
    }),
};
