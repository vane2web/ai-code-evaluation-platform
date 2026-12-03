"""AI Code Evaluation Platform — FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import comparisons, projects, submissions
from .config import settings
from .database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Evaluate, benchmark and compare AI-generated source code: "
        "static analysis, automated tests, security findings, "
        "performance scoring and structured reports."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router, prefix="/api")
app.include_router(submissions.router, prefix="/api")
app.include_router(comparisons.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok", "version": settings.app_version}


@app.get("/api/health")
def api_health():
    return {"status": "ok", "version": settings.app_version}
