import { useEffect, useState } from "react";
import { api } from "../api";
import type { Evaluation, Project, Submission } from "../types";
import { formatScore } from "../utils";

export default function SubmitForm({
  onEvaluated,
}: {
  onEvaluated: (evaluation: Evaluation) => void;
}) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState<number | "">("");
  const [modelName, setModelName] = useState("gpt-4o");
  const [code, setCode] = useState("");
  const [newProjectName, setNewProjectName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Evaluation | null>(null);

  useEffect(() => {
    api
      .listProjects()
      .then((list) => {
        setProjects(list);
        if (list.length > 0) setProjectId(list[0].id);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  async function handleCreateProject() {
    if (!newProjectName.trim()) return;
    setError(null);
    try {
      const project = await api.createProject(
        newProjectName.trim(),
        "Created from the dashboard",
      );
      setProjects((prev) => [project, ...prev]);
      setProjectId(project.id);
      setNewProjectName("");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (projectId === "" || !code.trim()) return;
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const submission: Submission = await api.createSubmission(
        projectId,
        modelName.trim() || "unknown",
        code,
      );
      const evaluation = await api.evaluateSubmission(submission.id);
      setResult(evaluation);
      onEvaluated(evaluation);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card">
      <h2>Submit code for evaluation</h2>
      <div className="form-row">
        <input
          value={newProjectName}
          onChange={(e) => setNewProjectName(e.target.value)}
          placeholder="New project name"
        />
        <button className="btn secondary" onClick={handleCreateProject}>
          Create project
        </button>
      </div>
      <form onSubmit={handleSubmit}>
        <label>
          Project
          <select
            value={projectId}
            onChange={(e) => setProjectId(Number(e.target.value))}
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({p.language})
              </option>
            ))}
          </select>
        </label>
        <label>
          Model name
          <input
            value={modelName}
            onChange={(e) => setModelName(e.target.value)}
            placeholder="e.g. gpt-4o, claude-3, mock-model"
          />
        </label>
        <label>
          Python code
          <textarea
            value={code}
            onChange={(e) => setCode(e.target.value)}
            rows={14}
            spellCheck={false}
            placeholder={'def two_sum(nums, target):\n    ...'}
          />
        </label>
        <button className="btn" type="submit" disabled={busy}>
          {busy ? "Evaluating…" : "Run evaluation"}
        </button>
      </form>
      {error && <p className="error-text">{error}</p>}
      {result && (
        <div className="result-box">
          <strong>Evaluation #{result.id} completed.</strong> Overall score{" "}
          {formatScore(result.overall_score)} / 100 — correctness{" "}
          {formatScore(result.correctness_score)}, quality{" "}
          {formatScore(result.quality_score)}, security{" "}
          {formatScore(result.security_score)}, performance{" "}
          {formatScore(result.performance_score)}.
        </div>
      )}
    </div>
  );
}
