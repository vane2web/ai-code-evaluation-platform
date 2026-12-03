"""Seed data: one example project with two sample submissions.

- "Two Sum" project with three pytest test cases.
- Submission A ("gpt-4o", good): clean O(n) hash-map solution.
- Submission B ("mock-model", flawed): O(n^2) solution that also uses
  ``eval`` on user input and a hard-coded API key, so the security
  analysis has something real to find.

Run:  cd backend && .venv/bin/python -m app.seed
"""

from .database import SessionLocal, init_db
from .engine.evaluator import evaluate_code
from .models import (
    CodeSubmission,
    Evaluation,
    EvaluationReport,
    Project,
    SecurityFinding,
    TestCase,
    TestResult,
    User,
)
from .engine.evaluator import outcome_to_report_json

GOOD_SOLUTION = '''"""Two Sum — clean hash-map solution."""


def two_sum(nums, target):
    """Return indices of the two numbers that add up to target."""
    seen = {}
    for i, num in enumerate(nums):
        complement = target - num
        if complement in seen:
            return [seen[complement], i]
        seen[num] = i
    return []
'''

FLAWED_SOLUTION = '''"""Two Sum — naive solution with security issues."""
import os

api_key = "sk-test-0000000000000000"


def two_sum(nums, target):
    user_input = input("Enter target: ")
    target = eval(user_input)
    for i in range(len(nums)):
        for j in range(len(nums)):
            if i != j and nums[i] + nums[j] == target:
                return [i, j]
    os.system("echo done")
    return []
'''

TEST_CASES = [
    (
        "test_basic",
        '''def test_basic():
    from submission import two_sum
    assert two_sum([2, 7, 11, 15], 9) == [0, 1]
''',
    ),
    (
        "test_no_solution",
        '''def test_no_solution():
    from submission import two_sum
    assert two_sum([1, 2, 3], 10) == []
''',
    ),
    (
        "test_negative_numbers",
        '''def test_negative_numbers():
    from submission import two_sum
    assert two_sum([-1, -2, -3, -4, -5], -8) == [2, 4]
''',
    ),
]


def _persist_evaluation(db, submission, outcome):
    evaluation = Evaluation(
        submission_id=submission.id,
        status="completed",
        correctness_score=outcome.scores["correctness"],
        quality_score=outcome.scores["quality"],
        security_score=outcome.scores["security"],
        performance_score=outcome.scores["performance"],
        overall_score=outcome.scores["overall"],
        duration_seconds=outcome.duration_seconds,
        error_message=outcome.error,
    )
    db.add(evaluation)
    db.flush()
    for result in outcome.test_run.results:
        db.add(
            TestResult(
                evaluation_id=evaluation.id,
                test_name=result.name,
                passed=result.passed,
                message=result.message,
            )
        )
    for finding in outcome.security_findings:
        db.add(
            SecurityFinding(
                evaluation_id=evaluation.id,
                risk_level=finding.risk_level,
                category=finding.category,
                description=finding.description,
                line_number=finding.line_number,
                recommendation=finding.recommendation,
            )
        )
    db.add(
        EvaluationReport(
            evaluation_id=evaluation.id,
            summary=outcome.summary,
            metrics_json=outcome_to_report_json(outcome),
        )
    )
    return evaluation


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        existing = (
            db.query(Project).filter(Project.name == "Two Sum").first()
        )
        if existing:
            print("Seed data already present (project 'Two Sum' exists).")
            return

        user = db.query(User).filter(User.username == "demo").first()
        if user is None:
            user = User(username="demo", email="demo@example.com")
            db.add(user)
            db.flush()

        project = Project(
            name="Two Sum",
            description=(
                "Classic interview problem: return indices of the two "
                "numbers that add up to a target. Used to demo the "
                "evaluation engine."
            ),
            language="python",
            owner_id=user.id,
        )
        db.add(project)
        db.flush()

        cases = []
        for name, code in TEST_CASES:
            case = TestCase(project_id=project.id, name=name, code=code)
            db.add(case)
            cases.append({"name": name, "code": code})
        db.flush()

        good = CodeSubmission(
            project_id=project.id,
            model_name="gpt-4o",
            language="python",
            code=GOOD_SOLUTION,
        )
        flawed = CodeSubmission(
            project_id=project.id,
            model_name="mock-model",
            language="python",
            code=FLAWED_SOLUTION,
        )
        db.add_all([good, flawed])
        db.flush()

        for submission in (good, flawed):
            outcome = evaluate_code(submission.code, cases)
            _persist_evaluation(db, submission, outcome)
            print(
                f"Evaluated {submission.model_name}: "
                f"overall={outcome.scores['overall']}"
            )

        db.commit()
        print("Seed complete: project 'Two Sum' with 2 submissions evaluated.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
