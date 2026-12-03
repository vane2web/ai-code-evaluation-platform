# Architecture

## Overview

The platform is a classic three-tier application with an isolated
evaluation engine. The engine never imports untrusted code into the
API process: test execution happens in a fresh subprocess with a hard
timeout.

## Diagram

```mermaid
flowchart LR
    U[User / Browser] --> FE[React + TypeScript\nVite + Recharts]
    FE -->|REST / JSON| API[FastAPI\napp.main]
    API --> AUTH[Auth dependency\nX-API-Key, demo user]
    API --> DB[(PostgreSQL\nor SQLite dev fallback)]
    API --> ENG[Evaluation Engine]
    ENG --> SA[Static analysis\nAST]
    ENG --> SEC[Security analysis\npatterns + AST]
    ENG --> TR[Test runner\npytest subprocess\n+ coverage]
    ENG --> SC[Scoring\n40/30/20/10]
    API --> AI[AI providers]
    AI --> MOCK[Mock provider\nno key needed]
    AI --> OAI[OpenAI provider\nOPENAI_API_KEY]
```

## Request flows

### Evaluate a submission

```
POST /api/submissions/{id}/evaluate
  -> load submission + project test cases
  -> engine.evaluate_code()
       static analysis (AST) ──> metrics + issues
       security analysis ──────> findings (risk + recommendation)
       test runner ────────────> pytest in temp dir, timeout, coverage
       scoring ────────────────> correctness/quality/security/performance
  -> persist Evaluation + TestResults + SecurityFindings + Report
  -> return EvaluationDetail
```

### Compare two models

```
POST /api/comparisons
  -> load latest completed evaluation of each submission
  -> compare overall + sub-scores, pick winner (or tie)
  -> persist ModelComparison, return summary + both score sets
```

## Data model

- **users** — demo user for now; real auth is a later phase.
- **projects** — a coding task (name, description, language).
- **test_cases** — pytest functions belonging to a project.
- **code_submissions** — code + model name, linked to a project.
- **evaluations** — one run of the engine: 4 sub-scores + overall.
- **test_results** — per-test pass/fail, linked to an evaluation.
- **security_findings** — risk level, category, line, recommendation.
- **model_comparisons** — winner + summary for two submissions.
- **evaluation_reports** — human summary + full metrics JSON.

## Security notes

- Submitted code is **never imported** by the API process. It is
  written to a temporary directory and executed only by `pytest` in a
  subprocess with a configurable timeout (`eval_timeout_seconds`).
- The security analyser is pattern/AST based and runs before any
  execution, so dangerous submissions are flagged even if their tests
  fail to run.
- Full Docker isolation of the test runner (one container per
  evaluation, no network) is the planned Phase 5 hardening; the
  current subprocess + timeout model is the documented interim.
- No secrets in code: the OpenAI key comes only from the environment
  (`.env`, never committed).

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./app.db` | SQLAlchemy DSN (Postgres in Docker) |
| `OPENAI_API_KEY` | _(empty)_ | Enables the OpenAI provider |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model used by the OpenAI provider |
| `DEMO_API_KEY` | `demo-key` | Accepted `X-API-Key` header value |
| `EVAL_TIMEOUT_SECONDS` | `30` | Max seconds for a test run |
| `EVAL_MAX_CODE_BYTES` | `200000` | Max submission size |
