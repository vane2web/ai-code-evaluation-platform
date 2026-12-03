import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api";
import type { Comparison, Project, Submission } from "../types";

const SCORE_KEYS = ["correctness", "quality", "security", "performance"];

export default function CompareView() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState<number | "">("");
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [aId, setAId] = useState<number | "">("");
  const [bId, setBId] = useState<number | "">("");
  const [comparison, setComparison] = useState<Comparison | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listProjects().then((list) => {
      setProjects(list);
      if (list.length > 0) setProjectId(list[0].id);
    });
  }, []);

  useEffect(() => {
    if (projectId === "") return;
    api.listSubmissions(projectId).then((list) => {
      setSubmissions(list);
      setAId(list[0]?.id ?? "");
      setBId(list[1]?.id ?? "");
      setComparison(null);
    });
  }, [projectId]);

  async function handleCompare() {
    if (projectId === "" || aId === "" || bId === "") return;
    setBusy(true);
    setError(null);
    try {
      const result = await api.createComparison(projectId, aId, bId);
      setComparison(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  const chartData =
    comparison?.scores_a && comparison?.scores_b
      ? SCORE_KEYS.map((key) => ({
          metric: key,
          [submissions.find((s) => s.id === comparison.submission_a_id)
            ?.model_name ?? "A"]: comparison.scores_a?.[key] ?? 0,
          [submissions.find((s) => s.id === comparison.submission_b_id)
            ?.model_name ?? "B"]: comparison.scores_b?.[key] ?? 0,
        }))
      : [];

  const modelA =
    submissions.find((s) => s.id === comparison?.submission_a_id)?.model_name ??
    "A";
  const modelB =
    submissions.find((s) => s.id === comparison?.submission_b_id)?.model_name ??
    "B";

  return (
    <div className="card">
      <h2>Compare two submissions</h2>
      <p>
        Both submissions need a completed evaluation first. The winner is
        the higher overall score.
      </p>
      <div className="form-row">
        <select
          value={projectId}
          onChange={(e) => setProjectId(Number(e.target.value))}
        >
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        <select value={aId} onChange={(e) => setAId(Number(e.target.value))}>
          {submissions.map((s) => (
            <option key={s.id} value={s.id}>
              {s.model_name} (#{s.id})
            </option>
          ))}
        </select>
        <span>vs</span>
        <select value={bId} onChange={(e) => setBId(Number(e.target.value))}>
          {submissions.map((s) => (
            <option key={s.id} value={s.id}>
              {s.model_name} (#{s.id})
            </option>
          ))}
        </select>
        <button className="btn" onClick={handleCompare} disabled={busy}>
          {busy ? "Comparing…" : "Compare"}
        </button>
      </div>
      {error && <p className="error-text">{error}</p>}
      {comparison && (
        <div>
          <p>
            <strong>{comparison.summary}</strong>
          </p>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="metric" />
              <YAxis domain={[0, 100]} />
              <Tooltip />
              <Legend />
              <Bar dataKey={modelA} fill="#2563eb" />
              <Bar dataKey={modelB} fill="#f59e0b" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
