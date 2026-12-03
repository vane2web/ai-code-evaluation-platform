"""Submission + evaluation endpoints.

POST /submissions/{id}/evaluate runs the full evaluation synchronously
(Phase 2 scope). For long-running suites a background-task/queue
version is the natural next step.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import get_current_user
from ..database import get_db
from ..engine.evaluator import evaluate_code, outcome_to_report_json

router = APIRouter(tags=["submissions", "evaluations"])


def _evaluation_out(evaluation: models.Evaluation) -> schemas.EvaluationOut:
    return schemas.EvaluationOut.model_validate(evaluation)


def _evaluation_detail(
    evaluation: models.Evaluation,
) -> schemas.EvaluationDetailOut:
    detail = schemas.EvaluationDetailOut.model_validate(evaluation)
    detail.test_results = [
        schemas.TestResultOut.model_validate(r)
        for r in evaluation.test_results
    ]
    detail.security_findings = [
        schemas.SecurityFindingOut.model_validate(f)
        for f in evaluation.security_findings
    ]
    detail.report_summary = evaluation.report.summary if evaluation.report else None
    return detail


@router.post("/submissions", response_model=schemas.SubmissionOut, status_code=201)
def create_submission(
    payload: schemas.SubmissionCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    project = (
        db.query(models.Project)
        .filter(
            models.Project.id == payload.project_id,
            models.Project.owner_id == user.id,
        )
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    submission = models.CodeSubmission(
        project_id=payload.project_id,
        model_name=payload.model_name,
        language=payload.language,
        code=payload.code,
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)
    return submission


@router.get("/projects/{project_id}/submissions",
            response_model=list[schemas.SubmissionOut])
def list_submissions(
    project_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    project = (
        db.query(models.Project)
        .filter(
            models.Project.id == project_id,
            models.Project.owner_id == user.id,
        )
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return (
        db.query(models.CodeSubmission)
        .filter(models.CodeSubmission.project_id == project_id)
        .order_by(models.CodeSubmission.id.desc())
        .all()
    )


@router.post(
    "/submissions/{submission_id}/evaluate",
    response_model=schemas.EvaluationDetailOut,
)
def evaluate_submission(
    submission_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    submission = (
        db.query(models.CodeSubmission)
        .filter(models.CodeSubmission.id == submission_id)
        .join(models.Project)
        .filter(models.Project.owner_id == user.id)
        .first()
    )
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")

    evaluation = models.Evaluation(
        submission_id=submission.id, status="running"
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)

    try:
        test_cases = [
            {"name": tc.name, "code": tc.code}
            for tc in submission.project.test_cases
        ]
        outcome = evaluate_code(submission.code, test_cases)

        evaluation.status = "completed"
        evaluation.correctness_score = outcome.scores["correctness"]
        evaluation.quality_score = outcome.scores["quality"]
        evaluation.security_score = outcome.scores["security"]
        evaluation.performance_score = outcome.scores["performance"]
        evaluation.overall_score = outcome.scores["overall"]
        evaluation.duration_seconds = outcome.duration_seconds
        evaluation.error_message = outcome.error

        for result in outcome.test_run.results:
            db.add(
                models.TestResult(
                    evaluation_id=evaluation.id,
                    test_name=result.name,
                    passed=result.passed,
                    message=result.message,
                    duration_seconds=result.duration_seconds,
                )
            )
        for finding in outcome.security_findings:
            db.add(
                models.SecurityFinding(
                    evaluation_id=evaluation.id,
                    risk_level=finding.risk_level,
                    category=finding.category,
                    description=finding.description,
                    line_number=finding.line_number,
                    recommendation=finding.recommendation,
                )
            )
        db.add(
            models.EvaluationReport(
                evaluation_id=evaluation.id,
                summary=outcome.summary,
                metrics_json=outcome_to_report_json(outcome),
            )
        )
        db.commit()
        db.refresh(evaluation)
    except Exception as exc:  # pragma: no cover - defensive
        evaluation.status = "failed"
        evaluation.error_message = str(exc)
        db.commit()
        db.refresh(evaluation)
        raise HTTPException(
            status_code=500, detail=f"Evaluation failed: {exc}"
        ) from exc

    return _evaluation_detail(evaluation)


@router.get("/evaluations", response_model=list[schemas.EvaluationOut])
def list_evaluations(
    project_id: int | None = None,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    query = (
        db.query(models.Evaluation)
        .join(models.CodeSubmission)
        .join(models.Project)
        .filter(models.Project.owner_id == user.id)
    )
    if project_id is not None:
        query = query.filter(models.Project.id == project_id)
    return query.order_by(models.Evaluation.id.desc()).limit(100).all()


@router.get(
    "/evaluations/{evaluation_id}",
    response_model=schemas.EvaluationDetailOut,
)
def get_evaluation(
    evaluation_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    evaluation = (
        db.query(models.Evaluation)
        .filter(models.Evaluation.id == evaluation_id)
        .join(models.CodeSubmission)
        .join(models.Project)
        .filter(models.Project.owner_id == user.id)
        .first()
    )
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return _evaluation_detail(evaluation)


@router.get(
    "/evaluations/{evaluation_id}/report",
    response_model=dict,
)
def get_report(
    evaluation_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    evaluation = (
        db.query(models.Evaluation)
        .filter(models.Evaluation.id == evaluation_id)
        .join(models.CodeSubmission)
        .join(models.Project)
        .filter(models.Project.owner_id == user.id)
        .first()
    )
    if not evaluation or not evaluation.report:
        raise HTTPException(status_code=404, detail="Report not found")
    import json

    return json.loads(evaluation.report.metrics_json)
