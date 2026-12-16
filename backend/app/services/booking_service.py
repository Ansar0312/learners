"""Booking workflow: book, list my bookings, cancel."""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.constants import BOOKING_ACTIVE, BOOKING_CANCELLED
from app.exceptions import BadRequest, Conflict, Forbidden, NotFound
from app.models import Booking, TutoringSession, User
from app.services.notification_service import notify


def _load_booking(db: Session, booking_id: int) -> Booking | None:
    return db.scalar(
        select(Booking)
        .where(Booking.id == booking_id)
        .options(
            joinedload(Booking.student),
            joinedload(Booking.review),
            joinedload(Booking.session).joinedload(TutoringSession.tutor),
        )
    )


def book_session(db: Session, me: User, session_id: int) -> Booking:
    # Lock the session row so two students booking at the same moment are handled one by one.
    session = db.scalar(
        select(TutoringSession).where(TutoringSession.id == session_id).with_for_update()
    )
    if session is None:
        raise NotFound("Session not found.")
    if session.tutor_id == me.id:
        raise BadRequest("You can't book your own session.")
    if session.starts_at <= datetime.now(timezone.utc):
        raise BadRequest("This session has already started.")

    taken = db.scalar(
        select(Booking.id).where(Booking.session_id == session_id, Booking.status == BOOKING_ACTIVE)
    )
    if taken:
        raise Conflict("Someone already booked this session.")

    booking = Booking(session_id=session_id, student_id=me.id, status=BOOKING_ACTIVE)
    db.add(booking)
    try:
        db.flush()  # get booking.id for the notification
        notify(db, session.tutor_id, "booking_created",
               f"{me.username} booked your session “{session.title}”", session.id, booking.id)
        db.commit()
    except IntegrityError:  # backstop: partial unique index uq_bookings_one_active_per_session
        db.rollback()
        raise Conflict("Someone already booked this session.")
    return _load_booking(db, booking.id)


def my_bookings(db: Session, me: User, include_cancelled: bool = False) -> list[Booking]:
    stmt = (
        select(Booking)
        .join(Booking.session)
        .where(Booking.student_id == me.id)
        .options(
            joinedload(Booking.student),
            joinedload(Booking.review),
            joinedload(Booking.session).joinedload(TutoringSession.tutor),
        )
        .order_by(TutoringSession.starts_at)
    )
    if not include_cancelled:
        stmt = stmt.where(Booking.status == BOOKING_ACTIVE)
    return list(db.scalars(stmt).unique())


def cancel_booking(db: Session, me: User, booking_id: int) -> Booking:
    booking = _load_booking(db, booking_id)
    if booking is None:
        raise NotFound("Booking not found.")
    # Only the student who booked or the tutor of the session may cancel.
    if me.id not in (booking.student_id, booking.session.tutor_id):
        raise Forbidden("Only the student or the tutor can cancel this booking.")
    if booking.status != BOOKING_ACTIVE:
        raise Conflict("This booking is already cancelled.")
    booking.status = BOOKING_CANCELLED
    booking.cancelled_at = datetime.now(timezone.utc)
    other = booking.session.tutor_id if me.id == booking.student_id else booking.student_id
    notify(db, other, "booking_cancelled",
           f"{me.username} cancelled the booking for “{booking.session.title}”", booking.session_id, booking.id)
    db.commit()  # the session is free again: the partial unique index no longer covers this row
    return booking
