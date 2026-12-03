"""Pydantic request/response schemas for the REST API."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


# --- Users / Projects -------------------------------------------------------

class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    language: str = "python"


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str
    language: str
    owner_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Submissions ------------------------------------------------------------

class SubmissionCreate(BaseModel):
    project_id: int
    model_name: str = "unknown"
    language: str = "python"
    code: str = Field(..., min_length=1)


class SubmissionOut(BaseModel):
    id: int
    project_id: int
    model_name: str
    language: str
    code: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Test cases -------------------------------------------------------------

class TestCaseCreate(BaseModel):
    project_id: int
    name: str = Field(..., min_length=1, max_length=200)
    code: str = Field(..., min_length=1)


class TestCaseOut(BaseModel):
    id: int
    project_id: int
    name: str
    code: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Evaluations ------------------------------------------------------------

class EvaluationOut(BaseModel):
    id: int
    submission_id: int
    status: str
    correctness_score: float | None
    quality_score: float | None
    security_score: float | None
    performance_score: float | None
    overall_score: float | None
    duration_seconds: float | None
    error_message: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TestResultOut(BaseModel):
    id: int
    test_name: str
    passed: bool
    message: str
    duration_seconds: float | None

    model_config = {"from_attributes": True}


class SecurityFindingOut(BaseModel):
    id: int
    risk_level: str
    category: str
    description: str
    line_number: int | None
    recommendation: str

    model_config = {"from_attributes": True}


class EvaluationDetailOut(EvaluationOut):
    test_results: list[TestResultOut] = []
    security_findings: list[SecurityFindingOut] = []
    report_summary: str | None = None


# --- Comparisons ------------------------------------------------------------

class ComparisonCreate(BaseModel):
    project_id: int
    submission_a_id: int
    submission_b_id: int


class ComparisonOut(BaseModel):
    id: int
    project_id: int
    submission_a_id: int
    submission_b_id: int
    winner_submission_id: int | None
    summary: str
    created_at: datetime
    scores_a: dict | None = None
    scores_b: dict | None = None

    model_config = {"from_attributes": True}


# --- Dashboard --------------------------------------------------------------

class DashboardStats(BaseModel):
    total_evaluations: int
    completed_evaluations: int
    failed_evaluations: int
    success_rate: float
    average_overall_score: float | None
    average_quality_score: float | None
    total_security_findings: int
    critical_findings: int
    total_projects: int
    total_submissions: int
