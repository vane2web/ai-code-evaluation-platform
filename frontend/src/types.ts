export interface Project {
  id: number;
  name: string;
  description: string;
  language: string;
  owner_id: number;
  created_at: string;
}

export interface Submission {
  id: number;
  project_id: number;
  model_name: string;
  language: string;
  code: string;
  created_at: string;
}

export interface TestResult {
  id: number;
  test_name: string;
  passed: boolean;
  message: string;
  duration_seconds: number | null;
}

export interface SecurityFinding {
  id: number;
  risk_level: "low" | "medium" | "high" | "critical";
  category: string;
  description: string;
  line_number: number | null;
  recommendation: string;
}

export interface Evaluation {
  id: number;
  submission_id: number;
  status: string;
  correctness_score: number | null;
  quality_score: number | null;
  security_score: number | null;
  performance_score: number | null;
  overall_score: number | null;
  duration_seconds: number | null;
  error_message: string | null;
  created_at: string;
  test_results?: TestResult[];
  security_findings?: SecurityFinding[];
  report_summary?: string | null;
}

export interface Comparison {
  id: number;
  project_id: number;
  submission_a_id: number;
  submission_b_id: number;
  winner_submission_id: number | null;
  summary: string;
  created_at: string;
  scores_a?: Record<string, number | null>;
  scores_b?: Record<string, number | null>;
}

export interface DashboardStats {
  total_evaluations: number;
  completed_evaluations: number;
  failed_evaluations: number;
  success_rate: number;
  average_overall_score: number | null;
  average_quality_score: number | null;
  total_security_findings: number;
  critical_findings: number;
  total_projects: number;
  total_submissions: number;
}
