"""Model comparison: score two submissions side by side.

Uses each submission's latest completed evaluation. The winner is the
higher overall score; ties are reported as such. A short textual
summary explains the decision from the sub-scores.
"""

from __future__ import annotations

from ..models import CodeSubmission, Evaluation


def _latest_scores(submission: CodeSubmission) -> dict | None:
    completed = [
        e for e in submission.evaluations if e.status == "completed"
    ]
    if not completed:
        return None
    latest = max(completed, key=lambda e: e.id)
    return {
        "evaluation_id": latest.id,
        "correctness": latest.correctness_score,
        "quality": latest.quality_score,
        "security": latest.security_score,
        "performance": latest.performance_score,
        "overall": latest.overall_score,
    }


def compare_submissions(
    submission_a: CodeSubmission,
    submission_b: CodeSubmission,
) -> dict:
    scores_a = _latest_scores(submission_a)
    scores_b = _latest_scores(submission_b)
    if scores_a is None or scores_b is None:
        raise ValueError(
            "Both submissions need a completed evaluation before "
            "they can be compared."
        )

    overall_a = scores_a["overall"] or 0.0
    overall_b = scores_b["overall"] or 0.0
    if overall_a > overall_b:
        winner = submission_a
        verdict = (
            f"{submission_a.model_name} wins "
            f"({overall_a:.1f} vs {overall_b:.1f})."
        )
    elif overall_b > overall_a:
        winner = submission_b
        verdict = (
            f"{submission_b.model_name} wins "
            f"({overall_b:.1f} vs {overall_a:.1f})."
        )
    else:
        winner = None
        verdict = f"Tie at {overall_a:.1f} overall."

    differences: list[str] = []
    for key in ("correctness", "quality", "security", "performance"):
        a = scores_a[key] or 0.0
        b = scores_b[key] or 0.0
        if a != b:
            leader = submission_a.model_name if a > b else submission_b.model_name
            differences.append(
                f"{leader} leads on {key} ({max(a, b):.1f} vs {min(a, b):.1f})"
            )

    summary = verdict
    if differences:
        summary += " " + "; ".join(differences) + "."

    return {
        "winner_submission_id": winner.id if winner else None,
        "summary": summary,
        "scores_a": scores_a,
        "scores_b": scores_b,
    }
