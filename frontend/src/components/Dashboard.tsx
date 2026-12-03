import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api";
import type { DashboardStats, Evaluation } from "../types";
import { formatScore, scoreColor } from "../utils";

export default function Dashboard({
  onSelectEvaluation,
}: {
  onSelectEvaluation: (id: number) => void;
}) {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [evaluations, setEvaluations] = useState<Evaluation[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.dashboardStats(), api.listEvaluations()])
      .then(([s, e]) => {
        setStats(s);
        setEvaluations(e);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  if (error) {
    return (
      <div className="card error">
        Could not load the dashboard. Is the backend running on
        http://localhost:8000? ({error})
      </div>
    );
  }
  if (!stats) return <div className="card">Loading…</div>;

  const chartData = evaluations
    .slice(0, 10)
    .reverse()
    .map((e) => ({
      name: `#${e.id}`,
      overall: e.overall_score ?? 0,
      correctness: e.correctness_score ?? 0,
      quality: e.quality_score ?? 0,
      security: e.security_score ?? 0,
    }));

  const pieData = [
    { name: "Completed", value: stats.completed_evaluations },
    { name: "Failed", value: stats.failed_evaluations },
    {
      name: "Other",
      value: Math.max(
        0,
        stats.total_evaluations -
          stats.completed_evaluations -
          stats.failed_evaluations,
      ),
    },
  ].filter((d) => d.value > 0);

  return (
    <div>
      <div className="stat-grid">
        <div className="stat-card">
          <div className="stat-value">{stats.total_evaluations}</div>
          <div className="stat-label">Total evaluations</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.success_rate}%</div>
          <div className="stat-label">Success rate</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">
            {formatScore(stats.average_overall_score)}
          </div>
          <div className="stat-label">Avg. overall score</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">
            {formatScore(stats.average_quality_score)}
          </div>
          <div className="stat-label">Avg. quality score</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.total_security_findings}</div>
          <div className="stat-label">
            Security findings ({stats.critical_findings} critical)
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.total_submissions}</div>
          <div className="stat-label">
            Submissions in {stats.total_projects} project(s)
          </div>
        </div>
      </div>

      <div className="chart-grid">
        <div className="card">
          <h3>Scores by evaluation</h3>
          {chartData.length === 0 ? (
            <p>No evaluations yet. Submit some code to see charts.</p>
          ) : (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Legend />
                <Bar dataKey="overall" fill="#2563eb" name="Overall" />
                <Bar dataKey="correctness" fill="#22c55e" name="Correctness" />
                <Bar dataKey="quality" fill="#a855f7" name="Quality" />
                <Bar dataKey="security" fill="#f59e0b" name="Security" />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
        <div className="card">
          <h3>Evaluation outcomes</h3>
          {pieData.length === 0 ? (
            <p>No evaluations yet.</p>
          ) : (
            <ResponsiveContainer width="100%" height={280}>
              <PieChart>
                <Pie
                  data={pieData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={90}
                  label
                >
                  {pieData.map((entry, i) => (
                    <Cell
                      key={entry.name}
                      fill={["#22c55e", "#ef4444", "#94a3b8"][i % 3]}
                    />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      <div className="card">
        <h3>Recent evaluations</h3>
        {evaluations.length === 0 ? (
          <p>No evaluations yet.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Status</th>
                <th>Overall</th>
                <th>Correctness</th>
                <th>Quality</th>
                <th>Security</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {evaluations.slice(0, 10).map((e) => (
                <tr
                  key={e.id}
                  className="clickable"
                  onClick={() => onSelectEvaluation(e.id)}
                >
                  <td>#{e.id}</td>
                  <td>{e.status}</td>
                  <td style={{ color: scoreColor(e.overall_score) }}>
                    {formatScore(e.overall_score)}
                  </td>
                  <td>{formatScore(e.correctness_score)}</td>
                  <td>{formatScore(e.quality_score)}</td>
                  <td>{formatScore(e.security_score)}</td>
                  <td>{new Date(e.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
