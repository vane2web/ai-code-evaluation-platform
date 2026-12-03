/** Score helpers shared by the dashboard components. */

export function scoreLabel(score: number | null | undefined): string {
  if (score === null || score === undefined) return "—";
  if (score >= 90) return "Excellent";
  if (score >= 70) return "Good";
  if (score >= 50) return "Fair";
  return "Needs work";
}

export function scoreColor(score: number | null | undefined): string {
  if (score === null || score === undefined) return "#888";
  if (score >= 90) return "#22c55e";
  if (score >= 70) return "#84cc16";
  if (score >= 50) return "#f59e0b";
  return "#ef4444";
}

export function riskColor(risk: string): string {
  switch (risk) {
    case "critical":
      return "#dc2626";
    case "high":
      return "#ea580c";
    case "medium":
      return "#f59e0b";
    default:
      return "#22c55e";
  }
}

export function formatScore(score: number | null | undefined): string {
  if (score === null || score === undefined) return "—";
  return score.toFixed(1);
}
