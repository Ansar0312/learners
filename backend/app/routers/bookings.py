from fastapi import APIRouter, Query, status

from app.deps import CurrentUser, DbSession
from app.schemas.booking import BookingOut, BookingReviewOut
from app.schemas.review import ReviewCreate
from app.services import booking_service, review_service

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.get("/me", response_model=list[BookingOut])
def my_bookings(
    user: CurrentUser,
    db: DbSession,
    include_cancelled: bool = Query(default=False),
):
    return booking_service.my_bookings(db, user, include_cancelled)


@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(booking_id: int, user: CurrentUser, db: DbSession):
    return booking_service.cancel_booking(db, user, booking_id)


@router.post("/{booking_id}/review", response_model=BookingReviewOut, status_code=status.HTTP_201_CREATED)
def review_booking(booking_id: int, data: ReviewCreate, user: CurrentUser, db: DbSession):
    """Extra feature: the student rates the tutor (1–5) after the session took place."""
    return review_service.create_review(db, user, booking_id, data)
