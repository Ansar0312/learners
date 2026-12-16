"""Extra features: reviews after a session, user profile and certificate data."""
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.constants import BOOKING_ACTIVE
from app.exceptions import BadRequest, Conflict, Forbidden, NotFound
from app.models import Booking, Review, TutoringSession, User
from app.schemas.common import UserOut
from app.schemas.chat import ReplyIn
from app.schemas.review import ProfileOut, ReviewCreate, ReviewOut
from app.services.notification_service import notify


def create_review(db: Session, me: User, booking_id: int, data: ReviewCreate) -> Review:
    booking = db.scalar(
        select(Booking).where(Booking.id == booking_id).options(joinedload(Booking.session), joinedload(Booking.review))
    )
    if booking is None:
        raise NotFound("Booking not found.")
    if booking.student_id != me.id:
        raise Forbidden("Only the student who attended can review this session.")
    if booking.status != BOOKING_ACTIVE:
        raise BadRequest("A cancelled booking can't be reviewed.")
    if booking.session.starts_at > datetime.now(timezone.utc):
        raise BadRequest("You can review a session only after it has taken place.")
    if booking.review is not None:
        raise Conflict("You have already reviewed this session.")
    review = Review(
        booking_id=booking.id,
        author_id=me.id,
        tutor_id=booking.session.tutor_id,
        rating=data.rating,
        comment=data.comment,
    )
    db.add(review)
    notify(db, booking.session.tutor_id, "review_received",
           f"{me.username} rated you {data.rating}★ for “{booking.session.title}”", booking.session_id, booking.id)
    try:
        db.commit()
    except IntegrityError:  # backstop: UNIQUE(booking_id)
        db.rollback()
        raise Conflict("You have already reviewed this session.")
    return review


def get_profile(db: Session, user_id: int) -> ProfileOut:
    user = db.get(User, user_id)
    if user is None:
        raise NotFound("User not found.")
    now = datetime.now(timezone.utc)

    taught = (
        select(TutoringSession.id, Booking.student_id)
        .join(Booking, Booking.session_id == TutoringSession.id)
        .where(TutoringSession.tutor_id == user_id, Booking.status == BOOKING_ACTIVE, TutoringSession.starts_at <= now)
    )
    taught_rows = db.execute(taught).all()
    upcoming = db.scalar(
        select(func.count()).select_from(TutoringSession).where(
            TutoringSession.tutor_id == user_id, TutoringSession.starts_at > now
        )
    )
    attended = db.scalar(
        select(func.count())
        .select_from(Booking)
        .join(TutoringSession, TutoringSession.id == Booking.session_id)
        .where(Booking.student_id == user_id, Booking.status == BOOKING_ACTIVE, TutoringSession.starts_at <= now)
    )
    subjects = sorted(set(db.scalars(select(TutoringSession.subject).where(TutoringSession.tutor_id == user_id))))
    reviews = db.scalars(
        select(Review)
        .where(Review.tutor_id == user_id)
        .options(joinedload(Review.author), joinedload(Review.booking).joinedload(Booking.session))
        .order_by(Review.created_at.desc())
    ).all()
    avg = round(sum(r.rating for r in reviews) / len(reviews), 1) if reviews else None
    breakdown = {str(n): sum(1 for r in reviews if r.rating == n) for n in range(5, 0, -1)}

    return ProfileOut(
        user=UserOut.model_validate(user),
        member_since=user.created_at,
        sessions_taught=len(taught_rows),
        upcoming_sessions=upcoming or 0,
        students_helped=len({student for _, student in taught_rows}),
        sessions_attended=attended or 0,
        average_rating=avg,
        reviews_count=len(reviews),
        rating_breakdown=breakdown,
        subjects=subjects,
        reviews=[
            ReviewOut(
                id=r.id,
                rating=r.rating,
                comment=r.comment,
                created_at=r.created_at,
                author=UserOut.model_validate(r.author),
                session_title=r.booking.session.title,
                session_subject=r.booking.session.subject,
                tutor_reply=r.tutor_reply,
                replied_at=r.replied_at,
            )
            for r in reviews
        ],
        certificate_eligible=len(taught_rows) >= 1,
    )


def reply_to_review(db: Session, me: User, review_id: int, data: ReplyIn) -> Review:
    """Extra feature: the tutor answers a review once (public, shown on the profile)."""
    review = db.scalar(
        select(Review).where(Review.id == review_id).options(joinedload(Review.booking).joinedload(Booking.session))
    )
    if review is None:
        raise NotFound("Review not found.")
    if review.tutor_id != me.id:
        raise Forbidden("Only the tutor who was reviewed can reply.")
    if review.tutor_reply:
        raise Conflict("You have already replied to this review.")
    review.tutor_reply = data.reply
    review.replied_at = datetime.now(timezone.utc)
    notify(db, review.author_id, "review_reply",
           f"{me.username} replied to your review of “{review.booking.session.title}”",
           review.booking.session_id, review.booking_id)
    db.commit()
    return review
