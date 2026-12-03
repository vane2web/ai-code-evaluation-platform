# AI Code Evaluation Platform

A full-stack platform to **evaluate, benchmark, and compare AI-generated
source code**: static analysis, automated test execution, security
findings, performance scoring, structured reports, and an analytics
dashboard.

Built for the Alignerr **Software Engineer — Project Creation** role.

## What it does

- **Code evaluation engine** — submit Python code, get a structured
  score: correctness (40%), quality (30%), security (20%), performance
  (10%).
- **Static analysis** — AST-based: complexity, structure, docstring
  coverage, long functions, common errors.
- **Automated testing** — project test cases run against the submission
  in an isolated subprocess with a timeout; coverage measured when the
  `coverage` package is available.
- **Security analysis** — detects `eval`/`exec`, shell injection,
  unsafe deserialization, hard-coded secrets, SQL string building, weak
  crypto/randomness, with risk levels and recommendations.
- **AI comparison** — compare two submissions side by side; a provider
  interface ships with a **mock provider** (no key needed) and an
  **OpenAI provider** behind the `OPENAI_API_KEY` env var.
- **Analytics dashboard** — totals, success/failure rates, average
  scores, security findings, evaluation history, model-comparison
  charts (Recharts).

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React 18 + TypeScript + Vite + Recharts |
| Backend | Python 3.12 + FastAPI + SQLAlchemy |
| Database | PostgreSQL (Docker) / SQLite (local dev fallback) |
| Testing | pytest + coverage / Vitest |
| Containers | Docker + Docker Compose |
| CI/CD | GitHub Actions |

## Quick start (local dev)

**Backend** (SQLite fallback, no Postgres needed):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed        # demo project "Two Sum" + 2 evaluated submissions
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

**Frontend:**

```bash
cd frontend
npm install
npm run dev               # http://localhost:5173 (proxies /api to :8000)
```

## Run with Docker

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/docs
- PostgreSQL on localhost:5432 (user `postgres`, db `ai_eval`)

The backend container seeds the demo project on first start.

## API summary

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/health` | Health check |
| POST | `/api/projects` | Create a project |
| GET | `/api/projects` | List projects |
| POST | `/api/projects/{id}/test-cases` | Add a test case |
| POST | `/api/submissions` | Submit code |
| POST | `/api/submissions/{id}/evaluate` | Run an evaluation |
| GET | `/api/evaluations` | List evaluations |
| GET | `/api/evaluations/{id}` | Evaluation detail (tests + findings) |
| GET | `/api/evaluations/{id}/report` | Structured report JSON |
| POST | `/api/comparisons` | Compare two submissions |
| GET | `/api/dashboard/stats` | Dashboard aggregates |

Auth is header-based and ready for a real implementation: send
`X-API-Key: demo-key` (see `backend/app/auth.py`). Requests without a
key are treated as the demo user.

## Configure OpenAI (optional)

```bash
cp .env.example .env   # then set OPENAI_API_KEY in .env
```

Without a key the platform uses the built-in mock provider, so
everything works out of the box. **Never commit a real `.env` or API
key.**

## Tests

```bash
cd backend && python -m pytest tests/ -q   # 30 tests
cd frontend && npm test                      # vitest
cd frontend && npm run build                 # production build smoke test
```

CI (`.github/workflows/ci.yml`) runs backend tests and the frontend
build + tests on every push/PR to `main`.

## Project layout

```
ai-code-evaluation-platform/
├── backend/            # FastAPI app
│   ├── app/
│   │   ├── api/        # REST routers (projects, submissions, comparisons)
│   │   ├── engine/     # evaluation engine (static, security, tests, scoring)
│   │   ├── ai/         # provider interface + model comparison
│   │   ├── models.py   # SQLAlchemy entities
│   │   └── seed.py     # demo data
│   └── tests/          # pytest suite
├── frontend/           # React + TypeScript + Vite
│   └── src/
│       ├── components/ # Dashboard, SubmitForm, CompareView, EvaluationDetail
│       ├── api.ts      # typed API client
│       └── utils.ts    # score helpers (+ vitest)
├── docs/
│   └── architecture.md
└── docker-compose.yml
```

See [docs/architecture.md](docs/architecture.md) for the system design.
