"""Scoring: combine correctness, quality, security and performance
into 0-100 sub-scores and a weighted overall score.

Weights (spec section 4: structured evaluation scores):
- correctness  40%
- quality      30%
- security     20%
- performance  10%
"""

from __future__ import annotations

from .security import SecurityFindingData, security_score_from_findings
from .static_analysis import StaticAnalysisResult
from .test_runner import TestRunResult

WEIGHTS = {
    "correctness": 0.40,
    "quality": 0.30,
    "security": 0.20,
    "performance": 0.10,
}


def correctness_score(test_run: TestRunResult) -> float:
    if test_run.error is not None and test_run.total == 0:
        return 0.0
    if test_run.total == 0:
        return 0.0
    return round(100.0 * test_run.passed / test_run.total, 2)


def quality_score(static: StaticAnalysisResult) -> float:
    """0-100 from structural signals."""
    if not static.parse_ok:
        return 0.0
    score = 100.0
    # Complexity: average complexity above 5 starts to cost.
    if static.avg_complexity > 5:
        score -= min(25.0, (static.avg_complexity - 5) * 5)
    if static.max_complexity > 10:
        score -= 10.0
    # Documentation.
    score -= (1.0 - static.docstring_coverage) * 15.0
    # Long functions.
    score -= min(15.0, len(static.long_functions) * 5.0)
    # Every recorded maintainability issue costs a little.
    score -= min(20.0, len(static.issues) * 2.0)
    return round(max(0.0, score), 2)


def performance_score(test_run: TestRunResult) -> float:
    """0-100 from wall-clock test duration.

    Fast suites score 100; a suite taking > 10s is penalised linearly.
    """
    if test_run.error is not None:
        return 0.0
    seconds = test_run.duration_seconds
    if seconds <= 1.0:
        return 100.0
    if seconds >= 10.0:
        return 50.0
    return round(100.0 - (seconds - 1.0) * (50.0 / 9.0), 2)


def compute_scores(
    static: StaticAnalysisResult,
    findings: list[SecurityFindingData],
    test_run: TestRunResult,
) -> dict[str, float]:
    correctness = correctness_score(test_run)
    quality = quality_score(static)
    security = security_score_from_findings(findings)
    performance = performance_score(test_run)
    overall = round(
        correctness * WEIGHTS["correctness"]
        + quality * WEIGHTS["quality"]
        + security * WEIGHTS["security"]
        + performance * WEIGHTS["performance"],
        2,
    )
    return {
        "correctness": correctness,
        "quality": quality,
        "security": security,
        "performance": performance,
        "overall": overall,
    }
