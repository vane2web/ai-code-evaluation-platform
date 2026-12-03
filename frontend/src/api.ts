import type {
  Comparison,
  DashboardStats,
  Evaluation,
  Project,
  Submission,
} from "./types";

const API_BASE =
  import.meta.env.VITE_API_URL ?? "http://localhost:8000/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options?.headers ?? {}) },
    ...options,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`API ${response.status}: ${detail}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  listProjects: () => request<Project[]>("/projects"),
  createProject: (name: string, description: string) =>
    request<Project>("/projects", {
      method: "POST",
      body: JSON.stringify({ name, description, language: "python" }),
    }),
  listSubmissions: (projectId: number) =>
    request<Submission[]>(`/projects/${projectId}/submissions`),
  createSubmission: (projectId: number, modelName: string, code: string) =>
    request<Submission>("/submissions", {
      method: "POST",
      body: JSON.stringify({
        project_id: projectId,
        model_name: modelName,
        language: "python",
        code,
      }),
    }),
  evaluateSubmission: (submissionId: number) =>
    request<Evaluation>(`/submissions/${submissionId}/evaluate`, {
      method: "POST",
    }),
  listEvaluations: (projectId?: number) =>
    request<Evaluation[]>(
      projectId ? `/evaluations?project_id=${projectId}` : "/evaluations",
    ),
  getEvaluation: (evaluationId: number) =>
    request<Evaluation>(`/evaluations/${evaluationId}`),
  createComparison: (projectId: number, aId: number, bId: number) =>
    request<Comparison>("/comparisons", {
      method: "POST",
      body: JSON.stringify({
        project_id: projectId,
        submission_a_id: aId,
        submission_b_id: bId,
      }),
    }),
  dashboardStats: () => request<DashboardStats>("/dashboard/stats"),
};
