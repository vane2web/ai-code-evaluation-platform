"""Auth-ready dependency.

Phase 1 ships a deliberately simple scheme: an optional ``X-API-Key``
header. Requests without a key are treated as the seeded demo user, so
the API is usable out of the box; requests with a wrong key are
rejected. A real JWT/OAuth implementation replaces this dependency in
a later phase without changing any endpoint signature.
"""

from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import User

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def get_current_user(
    api_key: str | None = Depends(api_key_header),
    db: Session = Depends(get_db),
) -> User:
    if api_key is not None and api_key != settings.demo_api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    user = db.query(User).filter(User.username == "demo").first()
    if user is None:
        user = User(username="demo", email="demo@example.com")
        db.add(user)
        db.commit()
        db.refresh(user)
    return user
