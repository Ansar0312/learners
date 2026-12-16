"""Tutoring-session CRUD, tutor booking overview and recommendations."""
import secrets
from datetime import datetime, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, joinedload

from app.constants import BOOKING_ACTIVE
from app.exceptions import BadRequest, Forbidden, NotFound
from app.models import Booking, Review, TutoringSession, User
from app.schemas.common import UserOut
from app.services.notification_service import notify
from app.schemas.session import (
    RecommendedSessionOut,
    SessionCreate,
    SessionOut,
    SessionUpdate,
    TutorSessionOut,
)

Ratings = dict[int, tuple[float, int]]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def new_meeting_url() -> str:
    """Video-call room on the free Jitsi Meet service: just a hard-to-guess link, no API needed."""
    return f"https://meet.jit.si/learners-{secrets.token_urlsafe(12)}"


def tutor_ratings(db: Session) -> Ratings:
    rows = db.execute(select(Review.tutor_id, func.avg(Review.rating), func.count()).group_by(Review.tutor_id))
    return {tid: (round(float(avg), 1), n) for tid, avg, n in rows}


def _with_active_booking():
    """SELECT session + its active booking (if any) + tutor + student in one query."""
    return (
        select(TutoringSession, Booking)
        .outerjoin(
            Booking,
            and_(Booking.session_id == TutoringSession.id, Booking.status == BOOKING_ACTIVE),
        )
        .options(
            joinedload(TutoringSession.tutor),
            joinedload(Booking.student),
            joinedload(Booking.review),
        )
        .order_by(TutoringSession.starts_at, TutoringSession.id)
    )


def to_out(s: TutoringSession, booking: Booking | None, me: User, ratings: Ratings) -> SessionOut:
    is_mine = s.tutor_id == me.id
    booked_by_me = booking is not None and booking.student_id == me.id
    rating, count = ratings.get(s.tutor_id, (None, 0))
    return SessionOut(
        id=s.id,
        title=s.title,
        subject=s.subject,
        starts_at=s.starts_at,
        place=s.place,
        tutor=UserOut.model_validate(s.tutor),
        is_booked=booking is not None,
        is_mine=is_mine,
        my_booking_id=booking.id if booked_by_me else None,
        has_started=s.starts_at <= _now(),
        is_online=s.is_online,
        meeting_url=s.meeting_url if (is_mine or booked_by_me) else None,
        tutor_rating=rating,
        tutor_reviews=count,
    )


def list_sessions(
    db: Session,
    me: User,
    subject: str | None,
    available_only: bool,
    q: str | None = None,
    include_past: bool = False,
) -> list[SessionOut]:
    stmt = _with_active_booking()
    if subject:
        stmt = stmt.where(TutoringSession.subject == subject)
    if available_only:
        stmt = stmt.where(Booking.id.is_(None))
    if not include_past:
        stmt = stmt.where(TutoringSession.starts_at > _now())
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.join(User, User.id == TutoringSession.tutor_id).where(
            TutoringSession.title.ilike(pattern) | User.username.ilike(pattern) | TutoringSession.place.ilike(pattern)
        )
    ratings = tutor_ratings(db)
    return [to_out(s, b, me, ratings) for s, b in db.execute(stmt).unique().all()]


def get_session_out(db: Session, me: User, session_id: int) -> SessionOut:
    row = db.execute(_with_active_booking().where(TutoringSession.id == session_id)).unique().first()
    if row is None:
        raise NotFound("Session not found.")
    return to_out(row[0], row[1], me, tutor_ratings(db))


def tutor_overview(db: Session, me: User) -> list[TutorSessionOut]:
    rows = db.execute(_with_active_booking().where(TutoringSession.tutor_id == me.id)).unique().all()
    ratings = tutor_ratings(db)
    return [
        TutorSessionOut(
            **to_out(s, b, me, ratings).model_dump(),
            booking_id=b.id if b else None,
            student=UserOut.model_validate(b.student) if b else None,
            review_rating=b.review.rating if b and b.review else None,
        )
        for s, b in rows
    ]


def recommended(db: Session, me: User, limit: int = 3) -> list[RecommendedSessionOut]:
    """Extra feature: simple, explainable recommendations (no machine learning).

    Score = +3 for a subject the student booked before, + tutor's average rating,
    + 1 if it starts within 3 days. Only upcoming, open sessions of other tutors.
    """
    my_subjects = set(
        db.scalars(
            select(TutoringSession.subject)
            .join(Booking, Booking.session_id == TutoringSession.id)
            .where(Booking.student_id == me.id)
        )
    )
    candidates = [
        s for s in list_sessions(db, me, None, available_only=True) if not s.is_mine
    ]
    scored = []
    for s in candidates:
        score, reasons = 0.0, []
        if s.subject in my_subjects:
            score += 3
            reasons.append(f"You studied {s.subject} before")
        if s.tutor_rating:
            score += s.tutor_rating
            if s.tutor_rating >= 4.5:
                reasons.append(f"Top-rated tutor ★ {s.tutor_rating}")
        if (s.starts_at - _now()).days < 3:
            score += 1
            reasons.append("Starts soon")
        reason = " · ".join(reasons[:2]) if reasons else "New session you might like"
        scored.append((score, s.starts_at, RecommendedSessionOut(**s.model_dump(), reason=reason)))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [r for _, _, r in scored[:limit]]


def _get_owned(db: Session, me: User, session_id: int) -> TutoringSession:
    s = db.get(TutoringSession, session_id)
    if s is None:
        raise NotFound("Session not found.")
    if s.tutor_id != me.id:  # ownership is checked on the backend, not trusted from the client
        raise Forbidden("Only the tutor of this session can change it.")
    return s


def _active_booking(db: Session, session_id: int) -> Booking | None:
    return db.scalar(select(Booking).where(Booking.session_id == session_id, Booking.status == BOOKING_ACTIVE))


def create_session(db: Session, me: User, data: SessionCreate) -> SessionOut:
    fields = data.model_dump()
    s = TutoringSession(tutor_id=me.id, **fields)
    s.meeting_url = new_meeting_url() if data.is_online else None
    db.add(s)
    db.commit()
    return get_session_out(db, me, s.id)


def update_session(db: Session, me: User, session_id: int, data: SessionUpdate) -> SessionOut:
    s = _get_owned(db, me, session_id)
    if s.starts_at <= _now():
        raise BadRequest("This session has already started and can't be edited.")
    before = (s.starts_at, s.place, s.is_online)
    for field, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(s, field, value)
    if s.is_online and not s.meeting_url:
        s.meeting_url = new_meeting_url()
    elif not s.is_online:
        s.meeting_url = None
    booking = _active_booking(db, s.id)
    if booking and before != (s.starts_at, s.place, s.is_online):  # tell the student about time/place changes
        notify(db, booking.student_id, "session_changed",
               f"{me.username} changed the time or place of “{s.title}”", s.id, booking.id)
    db.commit()
    return get_session_out(db, me, s.id)


def delete_session(db: Session, me: User, session_id: int) -> None:
    s = _get_owned(db, me, session_id)
    booking = _active_booking(db, session_id)
    if s.starts_at <= _now() and booking:
        raise BadRequest("This session already took place with a student; it is kept for history and reviews.")
    if booking:
        notify(db, booking.student_id, "session_deleted", f"{me.username} cancelled the session “{s.title}”")
    db.delete(s)  # its bookings are deleted by ON DELETE CASCADE
    db.commit()
