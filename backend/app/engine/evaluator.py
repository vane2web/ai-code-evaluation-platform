"""Evaluation orchestrator.

Runs, in order: static analysis -> security analysis -> isolated test
execution -> scoring -> structured report. The result is a plain data
object; persistence lives in the API layer so the engine stays
framework-free and unit-testable.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

from ..config import settings
from .scoring import compute_scores
from .security import SecurityFindingData, analyze_security
from .static_analysis import StaticAnalysisResult, analyze_static
from .test_runner import TestRunResult, run_tests


@dataclass
class EvaluationOutcome:
    scores: dict[str, float]
    static: StaticAnalysisResult
    security_findings: list[SecurityFindingData]
    test_run: TestRunResult
    coverage_percent: float | None
    duration_seconds: float
    summary: str
    metrics: dict = field(default_factory=dict)
    error: str | None = None


def _build_summary(
    scores: dict[str, float],
    static: StaticAnalysisResult,
    findings: list[SecurityFindingData],
    test_run: TestRunResult,
) -> str:
    parts = [
        f"Overall score {scores['overall']}/100 "
        f"(correctness {scores['correctness']}, "
        f"quality {scores['quality']}, "
        f"security {scores['security']}, "
        f"performance {scores['performance']})."
    ]
    if test_run.total:
        parts.append(
            f"Tests: {test_run.passed}/{test_run.total} passed."
        )
    if test_run.coverage_percent is not None:
        parts.append(f"Coverage: {test_run.coverage_percent:.1f}%.")
    if not static.parse_ok:
        parts.append(f"Static analysis failed: {static.syntax_error}.")
    else:
        parts.append(
            f"Code: {static.code_lines} lines, "
            f"{static.num_functions} functions, "
            f"avg. complexity {static.avg_complexity:.1f}."
        )
    critical = sum(1 for f in findings if f.risk_level == "critical")
    high = sum(1 for f in findings if f.risk_level == "high")
    if findings:
        parts.append(
            f"Security: {len(findings)} finding(s), "
            f"{critical} critical, {high} high."
        )
    else:
        parts.append("Security: no findings.")
    return " ".join(parts)


def evaluate_code(
    code: str,
    test_cases: list[dict],
    timeout_seconds: int | None = None,
) -> EvaluationOutcome:
    """Evaluate *code* against *test_cases*.

    ``test_cases`` is a list of ``{'name': str, 'code': str}`` dicts.
    Never raises for bad user code — failures are reported in the
    outcome instead.
    """
    started = time.monotonic()
    timeout = timeout_seconds or settings.eval_timeout_seconds

    if len(code.encode("utf-8")) > settings.eval_max_code_bytes:
        return EvaluationOutcome(
            scores={
                "correctness": 0.0,
                "quality": 0.0,
                "security": 0.0,
                "performance": 0.0,
                "overall": 0.0,
            },
            static=analyze_static(code),
            security_findings=[],
            test_run=TestRunResult(error="Submission exceeds size limit."),
            coverage_percent=None,
            duration_seconds=time.monotonic() - started,
            summary="Submission rejected: exceeds the size limit.",
            error="Submission exceeds size limit.",
        )

    static = analyze_static(code)
    findings = analyze_security(code)
    test_run = run_tests(code, test_cases, timeout_seconds=timeout)
    scores = compute_scores(static, findings, test_run)

    outcome = EvaluationOutcome(
        scores=scores,
        static=static,
        security_findings=findings,
        test_run=test_run,
        coverage_percent=test_run.coverage_percent,
        duration_seconds=time.monotonic() - started,
        summary=_build_summary(scores, static, findings, test_run),
        metrics={
            "static": static.quality_signals,
            "tests": {
                "passed": test_run.passed,
                "failed": test_run.failed,
                "total": test_run.total,
                "coverage_percent": test_run.coverage_percent,
                "duration_seconds": round(test_run.duration_seconds, 3),
            },
            "security": {
                "total_findings": len(findings),
                "by_risk": {
                    level: sum(
                        1 for f in findings if f.risk_level == level
                    )
                    for level in ("low", "medium", "high", "critical")
                },
            },
        },
    )
    if test_run.error:
        outcome.error = test_run.error
    elif not static.parse_ok:
        outcome.error = f"Syntax error: {static.syntax_error}"
    return outcome


def outcome_to_report_json(outcome: EvaluationOutcome) -> str:
    return json.dumps(
        {
            "summary": outcome.summary,
            "scores": outcome.scores,
            "metrics": outcome.metrics,
        },
        indent=2,
    )
