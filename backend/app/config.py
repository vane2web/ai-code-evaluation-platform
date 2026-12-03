"""Application configuration.

All settings come from environment variables (see .env.example).
No secrets are ever hard-coded here.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "AI Code Evaluation Platform"
    app_version: str = "0.1.0"
    debug: bool = False

    # sqlite:///./app.db by default (dev fallback).
    # For Postgres: postgresql+psycopg2://user:password@host:5432/dbname
    database_url: str = "sqlite:///./app.db"

    # OpenAI integration is optional. When unset, the mock provider is used.
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # Evaluation sandbox limits.
    eval_timeout_seconds: int = 30
    eval_max_code_bytes: int = 200_000

    # Auth-ready placeholder. A real JWT implementation replaces this
    # in a later phase; for now a static demo API key is accepted.
    demo_api_key: str = "demo-key"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
