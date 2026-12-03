"""Model-comparison + dashboard-stats endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..ai.comparison import compare_submissions
from ..auth import get_current_user
from ..database import get_db

router = APIRouter(tags=["comparisons", "dashboard"])


@router.post("/comparisons", response_model=schemas.ComparisonOut, status_code=201)
def create_comparison(
    payload: schemas.ComparisonCreate,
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

    submission_a = (
        db.query(models.CodeSubmission)
        .filter(
            models.CodeSubmission.id == payload.submission_a_id,
            models.CodeSubmission.project_id == payload.project_id,
        )
        .first()
    )
    submission_b = (
        db.query(models.CodeSubmission)
        .filter(
            models.CodeSubmission.id == payload.submission_b_id,
            models.CodeSubmission.project_id == payload.project_id,
        )
        .first()
    )
    if not submission_a or not submission_b:
        raise HTTPException(status_code=404, detail="Submission not found")
    if submission_a.id == submission_b.id:
        raise HTTPException(
            status_code=400, detail="Cannot compare a submission with itself"
        )

    try:
        result = compare_submissions(submission_a, submission_b)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    comparison = models.ModelComparison(
        project_id=payload.project_id,
        submission_a_id=submission_a.id,
        submission_b_id=submission_b.id,
        winner_submission_id=result["winner_submission_id"],
        summary=result["summary"],
    )
    db.add(comparison)
    db.commit()
    db.refresh(comparison)

    out = schemas.ComparisonOut.model_validate(comparison)
    out.scores_a = result["scores_a"]
    out.scores_b = result["scores_b"]
    return out


@router.get("/comparisons", response_model=list[schemas.ComparisonOut])
def list_comparisons(
    project_id: int | None = None,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    query = (
        db.query(models.ModelComparison)
        .join(models.Project)
        .filter(models.Project.owner_id == user.id)
    )
    if project_id is not None:
        query = query.filter(models.ModelComparison.project_id == project_id)
    return query.order_by(models.ModelComparison.id.desc()).limit(50).all()


@router.get("/dashboard/stats", response_model=schemas.DashboardStats)
def dashboard_stats(
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    evaluations = (
        db.query(models.Evaluation)
        .join(models.CodeSubmission)
        .join(models.Project)
        .filter(models.Project.owner_id == user.id)
    )
    total = evaluations.count()
    completed = evaluations.filter(
        models.Evaluation.status == "completed"
    ).count()
    failed = evaluations.filter(models.Evaluation.status == "failed").count()
    avg_overall = (
        db.query(func.avg(models.Evaluation.overall_score))
        .join(models.CodeSubmission)
        .join(models.Project)
        .filter(
            models.Project.owner_id == user.id,
            models.Evaluation.status == "completed",
        )
        .scalar()
    )
    avg_quality = (
        db.query(func.avg(models.Evaluation.quality_score))
        .join(models.CodeSubmission)
        .join(models.Project)
        .filter(
            models.Project.owner_id == user.id,
            models.Evaluation.status == "completed",
        )
        .scalar()
    )
    findings = (
        db.query(models.SecurityFinding)
        .join(models.Evaluation)
        .join(models.CodeSubmission)
        .join(models.Project)
        .filter(models.Project.owner_id == user.id)
    )
    total_findings = findings.count()
    critical = findings.filter(
        models.SecurityFinding.risk_level == "critical"
    ).count()
    total_projects = (
        db.query(models.Project)
        .filter(models.Project.owner_id == user.id)
        .count()
    )
    total_submissions = (
        db.query(models.CodeSubmission)
        .join(models.Project)
        .filter(models.Project.owner_id == user.id)
        .count()
    )
    return schemas.DashboardStats(
        total_evaluations=total,
        completed_evaluations=completed,
        failed_evaluations=failed,
        success_rate=round(100.0 * completed / total, 1) if total else 0.0,
        average_overall_score=(
            round(float(avg_overall), 2) if avg_overall is not None else None
        ),
        average_quality_score=(
            round(float(avg_quality), 2) if avg_quality is not None else None
        ),
        total_security_findings=total_findings,
        critical_findings=critical,
        total_projects=total_projects,
        total_submissions=total_submissions,
    )
