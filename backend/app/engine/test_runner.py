"""Isolated test execution for submitted code.

The submission and the project's test cases are written to a fresh
temporary directory and executed with ``pytest`` in a subprocess, with
a hard timeout. The platform never imports untrusted code into its own
process. Coverage is measured with the ``coverage`` package when it is
installed; otherwise it is reported as ``None`` instead of failing.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field


@dataclass
class SingleTestResult:
    name: str
    passed: bool
    message: str = ""
    duration_seconds: float | None = None


@dataclass
class TestRunResult:
    passed: int = 0
    failed: int = 0
    total: int = 0
    duration_seconds: float = 0.0
    coverage_percent: float | None = None
    results: list[SingleTestResult] = field(default_factory=list)
    error: str | None = None


_SUMMARY_RE = re.compile(r"=+ (\d+) passed(?:, (\d+) failed)?")
_FAILED_RE = re.compile(r"FAILED (\S+) - (.*)")
_PASSED_RE = re.compile(r"(\S+)::(\S+) PASSED")
_DURATION_RE = re.compile(r"(\S+)::(\S+) .* in ([\d.]+)s")


def _parse_pytest_output(output: str) -> list[SingleTestResult]:
    results: list[SingleTestResult] = []
    for line in output.splitlines():
        # Verbose pytest lines look like: test_x.py::test_y PASSED
        if " PASSED" in line:
            name = line.split(" PASSED")[0].strip().split("::")[-1]
            results.append(SingleTestResult(name=name, passed=True))
        elif line.startswith("FAILED "):
            parts = line[len("FAILED "):].split(" - ", 1)
            name = parts[0].split("::")[-1]
            message = parts[1] if len(parts) > 1 else ""
            results.append(
                SingleTestResult(name=name, passed=False, message=message)
            )
    return results


def run_tests(
    submission_code: str,
    test_cases: list[dict],
    timeout_seconds: int = 30,
    submission_module: str = "submission",
) -> TestRunResult:
    """Run *test_cases* (each ``{'name': ..., 'code': ...}``) against
    *submission_code* in an isolated temp directory."""
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="eval_") as tmpdir:
        submission_path = os.path.join(tmpdir, f"{submission_module}.py")
        with open(submission_path, "w", encoding="utf-8") as fh:
            fh.write(submission_code)

        test_path = os.path.join(tmpdir, "test_submission.py")
        with open(test_path, "w", encoding="utf-8") as fh:
            fh.write(
                "import sys, os\n"
                "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n"
            )
            for case in test_cases:
                fh.write("\n" + case["code"].strip() + "\n")

        # Coverage is best-effort: use it when the package is present.
        coverage_cmd: list[str] = []
        try:
            import coverage  # noqa: F401

            coverage_cmd = [
                sys.executable,
                "-m",
                "coverage",
                "run",
                "--source",
                submission_module,
                "-m",
                "pytest",
            ]
        except ImportError:
            coverage_cmd = [sys.executable, "-m", "pytest"]

        cmd = coverage_cmd + [
            "-v",
            "--tb=line",
            "-p",
            "no:cacheprovider",
            test_path,
        ]
        try:
            proc = subprocess.run(
                cmd,
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            output = proc.stdout + proc.stderr
        except subprocess.TimeoutExpired:
            return TestRunResult(
                error=f"Test execution timed out after {timeout_seconds}s",
                duration_seconds=time.monotonic() - started,
            )
        except Exception as exc:  # pragma: no cover - defensive
            return TestRunResult(
                error=f"Could not run tests: {exc}",
                duration_seconds=time.monotonic() - started,
            )

        duration = time.monotonic() - started
        results = _parse_pytest_output(output)
        passed = sum(1 for r in results if r.passed)
        failed = sum(1 for r in results if not r.passed)

        # Fallback: if verbose parsing found nothing, read the summary line.
        if not results:
            match = _SUMMARY_RE.search(output)
            if match:
                passed = int(match.group(1))
                failed = int(match.group(2) or 0)
            elif proc.returncode != 0:
                return TestRunResult(
                    passed=0,
                    failed=len(test_cases),
                    total=len(test_cases),
                    duration_seconds=duration,
                    error=output.strip()[-2000:] or "Tests failed to run.",
                )

        coverage_percent: float | None = None
        if coverage_cmd and coverage_cmd[1] == "-m" and "coverage" in coverage_cmd:
            try:
                cov_proc = subprocess.run(
                    [sys.executable, "-m", "coverage", "json", "-o", "-"],
                    cwd=tmpdir,
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                if cov_proc.returncode == 0:
                    data = json.loads(cov_proc.stdout)
                    coverage_percent = float(
                        data["totals"]["percent_covered"]
                    )
            except Exception:
                coverage_percent = None

        error = None
        if proc.returncode != 0 and failed == 0 and passed == 0:
            error = output.strip()[-2000:] or "Tests failed to run."

        return TestRunResult(
            passed=passed,
            failed=failed,
            total=len(results) if results else max(passed + failed, 0),
            duration_seconds=duration,
            coverage_percent=coverage_percent,
            results=results,
            error=error,
        )
