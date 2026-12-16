from fastapi import APIRouter, Query, Response, status

from app.deps import CurrentUser, DbSession
from app.schemas.booking import BookingOut
from app.schemas.session import (
    RecommendedSessionOut,
    SessionCreate,
    SessionOut,
    SessionUpdate,
    Subject,
    TutorSessionOut,
)
from app.services import booking_service, session_service

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("", response_model=list[SessionOut])
def list_sessions(
    user: CurrentUser,
    db: DbSession,
    subject: Subject | None = Query(default=None, description="Filter by subject"),
    available: bool = Query(default=False, description="Only sessions with a free place"),
    q: str | None = Query(default=None, max_length=50, description="Search in title, tutor or place"),
    include_past: bool = Query(default=False, description="Also show sessions that already started"),
):
    return session_service.list_sessions(db, user, subject, available, q, include_past)


@router.get("/recommended", response_model=list[RecommendedSessionOut])
def recommended(user: CurrentUser, db: DbSession):
    """Extra feature: up to 3 open sessions picked for the current user, with a reason."""
    return session_service.recommended(db, user)


@router.get("/mine", response_model=list[TutorSessionOut])
def tutor_overview(user: CurrentUser, db: DbSession):
    """Sessions I tutor, with the student who booked each one."""
    return session_service.tutor_overview(db, user)


@router.get("/{session_id}", response_model=SessionOut)
def get_session(session_id: int, user: CurrentUser, db: DbSession):
    return session_service.get_session_out(db, user, session_id)


@router.post("", response_model=SessionOut, status_code=status.HTTP_201_CREATED)
def create_session(data: SessionCreate, user: CurrentUser, db: DbSession):
    return session_service.create_session(db, user, data)


@router.patch("/{session_id}", response_model=SessionOut)
def update_session(session_id: int, data: SessionUpdate, user: CurrentUser, db: DbSession):
    return session_service.update_session(db, user, session_id, data)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: int, user: CurrentUser, db: DbSession):
    session_service.delete_session(db, user, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{session_id}/book", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def book_session(session_id: int, user: CurrentUser, db: DbSession):
    return booking_service.book_session(db, user, session_id)
