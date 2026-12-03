"""Tests for the isolated test runner and the full evaluator."""

from app.engine.evaluator import evaluate_code
from app.engine.test_runner import run_tests

GOOD = '''def two_sum(nums, target):
    seen = {}
    for i, num in enumerate(nums):
        if target - num in seen:
            return [seen[target - num], i]
        seen[num] = i
    return []
'''

CASES = [
    {
        "name": "test_basic",
        "code": (
            "def test_basic():\n"
            "    from submission import two_sum\n"
            "    assert two_sum([2, 7, 11, 15], 9) == [0, 1]\n"
        ),
    },
    {
        "name": "test_no_solution",
        "code": (
            "def test_no_solution():\n"
            "    from submission import two_sum\n"
            "    assert two_sum([1, 2, 3], 10) == []\n"
        ),
    },
]


def test_runner_passes_good_code():
    result = run_tests(GOOD, CASES)
    assert result.passed == 2
    assert result.failed == 0
    assert result.total == 2
    assert result.error is None


def test_runner_reports_failures():
    bad = "def two_sum(nums, target):\n    return []\n"
    result = run_tests(bad, CASES)
    assert result.failed == 1
    assert result.passed == 1


def test_runner_times_out_slow_code():
    slow = "import time\ntime.sleep(60)\n\ndef two_sum(nums, target):\n    return []\n"
    result = run_tests(slow, CASES, timeout_seconds=2)
    assert result.error is not None
    assert "timed out" in result.error


def test_evaluator_full_pipeline_good_code():
    outcome = evaluate_code(GOOD, CASES)
    assert outcome.scores["correctness"] == 100.0
    assert outcome.scores["overall"] > 80
    assert outcome.security_findings == []
    assert outcome.coverage_percent is not None
    assert 0 <= outcome.coverage_percent <= 100


def test_evaluator_penalises_flawed_code():
    flawed = (
        'import os\napi_key = "sk-test-0000000000"\n\n'
        "def two_sum(nums, target):\n"
        '    x = eval("1")\n'
        "    return []\n"
    )
    outcome = evaluate_code(flawed, CASES)
    assert outcome.scores["security"] < 100
    assert outcome.scores["correctness"] == 50.0
    assert any(
        f.risk_level == "critical" for f in outcome.security_findings
    )


def test_evaluator_handles_syntax_error_gracefully():
    outcome = evaluate_code("def broken(:\n", CASES)
    assert outcome.scores["correctness"] == 0.0
    assert outcome.scores["quality"] == 0.0
    assert outcome.error is not None
