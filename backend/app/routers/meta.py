from fastapi import APIRouter
from sqlalchemy import text

from app.constants import SUBJECTS
from app.deps import DbSession

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/subjects", response_model=list[str])
def subjects():
    return list(SUBJECTS)


@router.get("/health")
def health(db: DbSession):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
