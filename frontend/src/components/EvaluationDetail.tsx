import { useEffect, useState } from "react";
import { api } from "../api";
import type { Evaluation } from "../types";
import { formatScore, riskColor, scoreColor } from "../utils";

export default function EvaluationDetail({
  evaluationId,
  onBack,
}: {
  evaluationId: number;
  onBack: () => void;
}) {
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getEvaluation(evaluationId)
      .then(setEvaluation)
      .catch((err: Error) => setError(err.message));
  }, [evaluationId]);

  if (error) return <div className="card error">{error}</div>;
  if (!evaluation) return <div className="card">Loading…</div>;

  const scores: Array<[string, number | null]> = [
    ["Correctness", evaluation.correctness_score],
    ["Quality", evaluation.quality_score],
    ["Security", evaluation.security_score],
    ["Performance", evaluation.performance_score],
  ];

  return (
    <div>
      <button className="btn secondary" onClick={onBack}>
        ← Back
      </button>
      <div className="card">
        <h2>
          Evaluation #{evaluation.id}{" "}
          <span
            style={{
              color: scoreColor(evaluation.overall_score),
              fontSize: "1.4rem",
            }}
          >
            {formatScore(evaluation.overall_score)} / 100
          </span>
        </h2>
        <p>
          Status: <strong>{evaluation.status}</strong> · Submission #
          {evaluation.submission_id} ·{" "}
          {evaluation.duration_seconds !== null &&
            `${evaluation.duration_seconds.toFixed(2)}s`}
        </p>
        {evaluation.report_summary && <p>{evaluation.report_summary}</p>}
        {evaluation.error_message && (
          <p className="error-text">{evaluation.error_message}</p>
        )}
        <div className="score-grid">
          {scores.map(([label, value]) => (
            <div key={label} className="score-box">
              <div
                className="score-value"
                style={{ color: scoreColor(value) }}
              >
                {formatScore(value)}
              </div>
              <div className="score-label">{label}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <h3>Test results</h3>
        {(evaluation.test_results ?? []).length === 0 ? (
          <p>No test results recorded.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Test</th>
                <th>Result</th>
                <th>Message</th>
              </tr>
            </thead>
            <tbody>
              {evaluation.test_results!.map((t) => (
                <tr key={t.id}>
                  <td>{t.test_name}</td>
                  <td style={{ color: t.passed ? "#22c55e" : "#ef4444" }}>
                    {t.passed ? "PASSED" : "FAILED"}
                  </td>
                  <td>{t.message}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="card">
        <h3>Security findings</h3>
        {(evaluation.security_findings ?? []).length === 0 ? (
          <p>No security findings. 🎉</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Risk</th>
                <th>Category</th>
                <th>Description</th>
                <th>Line</th>
                <th>Recommendation</th>
              </tr>
            </thead>
            <tbody>
              {evaluation.security_findings!.map((f) => (
                <tr key={f.id}>
                  <td style={{ color: riskColor(f.risk_level) }}>
                    <strong>{f.risk_level.toUpperCase()}</strong>
                  </td>
                  <td>{f.category}</td>
                  <td>{f.description}</td>
                  <td>{f.line_number ?? "—"}</td>
                  <td>{f.recommendation}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
